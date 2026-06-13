"""Business logic: the verbs of MealBridge.

Kept separate from the web layer so it can be unit-tested and reused.
"""

import db
import mealplanner

# A sponsorship moves through these states; index gives ordering for timelines.
STATUS_FLOW = ["pledged", "funded", "cooking", "delivered"]


# ---------------------------------------------------------------- families ---

def create_family(display_name, city, adults, children, dietary="", story=""):
    """Register a family and immediately generate their first weekly meal plan."""
    conn = db.connect()
    try:
        cur = conn.execute(
            "INSERT INTO families (display_name, city, adults, children, dietary, story, created_at)"
            " VALUES (?,?,?,?,?,?,?)",
            (display_name, city, adults, children, dietary, story, db.now()),
        )
        family_id = cur.lastrowid
        plan_id = _generate_plan_for(conn, family_id, adults, children, dietary)
        conn.commit()
        return family_id, plan_id
    finally:
        conn.close()


def _generate_plan_for(conn, family_id, adults, children, dietary, week_label="This week"):
    servings, meals, total = mealplanner.generate(adults, children, dietary)
    cur = conn.execute(
        "INSERT INTO meal_plans (family_id, week_label, total_cost, servings, status, created_at)"
        " VALUES (?,?,?,?,'open',?)",
        (family_id, week_label, total, servings, db.now()),
    )
    plan_id = cur.lastrowid
    for m in meals:
        conn.execute(
            "INSERT INTO plan_meals (plan_id, day, meal_name, cost_per_serv, servings, tags)"
            " VALUES (?,?,?,?,?,?)",
            (plan_id, m["day"], m["name"], m["cost_per_serv"], m["servings"], m["tags"]),
        )
    return plan_id


def list_families():
    conn = db.connect()
    try:
        rows = conn.execute("SELECT * FROM families ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# --------------------------------------------------------------- meal plans ---

def get_plan(plan_id):
    conn = db.connect()
    try:
        plan = conn.execute("SELECT * FROM meal_plans WHERE id=?", (plan_id,)).fetchone()
        if not plan:
            return None
        family = conn.execute("SELECT * FROM families WHERE id=?", (plan["family_id"],)).fetchone()
        meals = conn.execute("SELECT * FROM plan_meals WHERE plan_id=? ORDER BY id", (plan_id,)).fetchall()
        sponsorship = conn.execute(
            "SELECT * FROM sponsorships WHERE plan_id=? ORDER BY id DESC LIMIT 1", (plan_id,)
        ).fetchone()
        return {
            "plan": dict(plan),
            "family": dict(family),
            "meals": [dict(m) for m in meals],
            "sponsorship": dict(sponsorship) if sponsorship else None,
        }
    finally:
        conn.close()


def open_plans():
    """Plans still waiting for a sponsor, oldest first (longest-waiting served first)."""
    conn = db.connect()
    try:
        rows = conn.execute(
            "SELECT mp.*, f.display_name, f.city, f.dietary, f.adults, f.children, f.story"
            " FROM meal_plans mp JOIN families f ON f.id = mp.family_id"
            " WHERE mp.status='open' ORDER BY mp.created_at ASC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# -------------------------------------------------------------- sponsorship ---

def _get_or_create_donor(conn, name, email):
    row = conn.execute("SELECT * FROM donors WHERE email=?", (email,)).fetchone()
    if row:
        return row["id"]
    cur = conn.execute(
        "INSERT INTO donors (name, email, created_at) VALUES (?,?,?)",
        (name, email, db.now()),
    )
    return cur.lastrowid


def sponsor_plan(plan_id, donor_name, donor_email):
    """Create a sponsorship for a specific plan and auto-assign a local kitchen."""
    conn = db.connect()
    try:
        plan = conn.execute("SELECT * FROM meal_plans WHERE id=?", (plan_id,)).fetchone()
        if not plan:
            raise ValueError("Plan not found.")
        if plan["status"] != "open":
            raise ValueError("That meal plan is already sponsored.")
        family = conn.execute("SELECT * FROM families WHERE id=?", (plan["family_id"],)).fetchone()

        donor_id = _get_or_create_donor(conn, donor_name, donor_email)
        kitchen = _nearest_kitchen(conn, family["city"])

        cur = conn.execute(
            "INSERT INTO sponsorships (donor_id, plan_id, kitchen_id, amount, status, created_at)"
            " VALUES (?,?,?,?,'funded',?)",
            (donor_id, plan_id, kitchen["id"] if kitchen else None, plan["total_cost"], db.now()),
        )
        sponsorship_id = cur.lastrowid
        conn.execute("UPDATE meal_plans SET status='sponsored' WHERE id=?", (plan_id,))

        db.log_event(conn, sponsorship_id, "pledged",
                     f"{donor_name} pledged ${plan['total_cost']:.2f} for {family['display_name']}.")
        db.log_event(conn, sponsorship_id, "funded",
                     f"Payment confirmed. Assigned to {kitchen['name'] if kitchen else 'a partner kitchen'}.")
        conn.commit()
        return sponsorship_id
    finally:
        conn.close()


def open_pledge(donor_name, donor_email):
    """A donor who doesn't pick a family: auto-match to the longest-waiting plan."""
    waiting = open_plans()
    if not waiting:
        raise ValueError("Every family is currently sponsored -- thank you! Check back soon.")
    return sponsor_plan(waiting[0]["id"], donor_name, donor_email)


def advance(sponsorship_id):
    """Move a sponsorship to the next fulfilment stage (kitchen / delivery workflow)."""
    conn = db.connect()
    try:
        s = conn.execute("SELECT * FROM sponsorships WHERE id=?", (sponsorship_id,)).fetchone()
        if not s:
            raise ValueError("Sponsorship not found.")
        idx = STATUS_FLOW.index(s["status"])
        if idx >= len(STATUS_FLOW) - 1:
            return s["status"]  # already delivered
        new_status = STATUS_FLOW[idx + 1]
        conn.execute("UPDATE sponsorships SET status=? WHERE id=?", (new_status, sponsorship_id))
        detail = {
            "cooking": "Kitchen has started preparing the meals.",
            "delivered": "Meals delivered to the family. Receipt confirmed.",
        }.get(new_status, new_status)
        db.log_event(conn, sponsorship_id, new_status, detail)
        conn.commit()
        return new_status
    finally:
        conn.close()


def get_sponsorship(sponsorship_id):
    conn = db.connect()
    try:
        s = conn.execute("SELECT * FROM sponsorships WHERE id=?", (sponsorship_id,)).fetchone()
        if not s:
            return None
        donor = conn.execute("SELECT * FROM donors WHERE id=?", (s["donor_id"],)).fetchone()
        kitchen = conn.execute("SELECT * FROM kitchens WHERE id=?", (s["kitchen_id"],)).fetchone()
        events = conn.execute(
            "SELECT * FROM events WHERE sponsorship_id=? ORDER BY id", (sponsorship_id,)
        ).fetchall()
        plan_bundle = get_plan(s["plan_id"])
        return {
            "sponsorship": dict(s),
            "donor": dict(donor),
            "kitchen": dict(kitchen) if kitchen else None,
            "events": [dict(e) for e in events],
            "plan_bundle": plan_bundle,
        }
    finally:
        conn.close()


def _nearest_kitchen(conn, city):
    """Prefer a kitchen in the same city; otherwise any partner kitchen."""
    row = conn.execute("SELECT * FROM kitchens WHERE city=? LIMIT 1", (city,)).fetchone()
    if row:
        return dict(row)
    row = conn.execute("SELECT * FROM kitchens LIMIT 1").fetchone()
    return dict(row) if row else None


# ------------------------------------------------------------------ ledger ---

def ledger():
    """The full public record: every sponsorship, who, how much, and its status."""
    conn = db.connect()
    try:
        rows = conn.execute(
            "SELECT s.id, s.amount, s.status, s.created_at,"
            "       d.name AS donor_name, f.display_name AS family_name, f.city,"
            "       k.name AS kitchen_name, mp.id AS plan_id"
            " FROM sponsorships s"
            " JOIN donors d ON d.id = s.donor_id"
            " JOIN meal_plans mp ON mp.id = s.plan_id"
            " JOIN families f ON f.id = mp.family_id"
            " LEFT JOIN kitchens k ON k.id = s.kitchen_id"
            " ORDER BY s.created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def stats():
    conn = db.connect()
    try:
        total_raised = conn.execute("SELECT COALESCE(SUM(amount),0) AS s FROM sponsorships").fetchone()["s"]
        delivered = conn.execute("SELECT COUNT(*) AS c FROM sponsorships WHERE status='delivered'").fetchone()["c"]
        families_helped = conn.execute("SELECT COUNT(DISTINCT family_id) AS c FROM meal_plans mp"
                                       " JOIN sponsorships s ON s.plan_id=mp.id").fetchone()["c"]
        waiting = conn.execute("SELECT COUNT(*) AS c FROM meal_plans WHERE status='open'").fetchone()["c"]
        meals_funded = conn.execute(
            "SELECT COALESCE(SUM(pm.servings),0) AS c FROM plan_meals pm"
            " JOIN meal_plans mp ON mp.id = pm.plan_id WHERE mp.status='sponsored'"
        ).fetchone()["c"]
        return {
            "total_raised": round(total_raised, 2),
            "delivered": delivered,
            "families_helped": families_helped,
            "waiting": waiting,
            "meals_funded": meals_funded,
        }
    finally:
        conn.close()
