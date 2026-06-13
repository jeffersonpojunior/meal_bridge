"""Seed demo data so the app looks alive on first run. Idempotent: it only seeds
an empty database, and it leaves any data you create yourself untouched."""

import db
import service


KITCHENS = [
    ("Bairro Community Kitchen", "Lisbon"),
    ("Hope & Stove", "Porto"),
    ("Eastside Meals Co-op", "Lisbon"),
    ("Riverside Kitchen", "Coimbra"),
]

FAMILIES = [
    ("The Okafor household", "Lisbon", 2, 3, "halal",
     "Both parents lost shifts when the factory cut hours. Three kids under 10."),
    ("The Rivera household", "Porto", 1, 2, "vegetarian",
     "Single mum studying nights to retrain; tight on grocery money until term ends."),
    ("Mr. Lindqvist", "Coimbra", 1, 0, "gluten-free",
     "Pensioner recovering from surgery, unable to shop or cook for a few weeks."),
    ("The Bauer household", "Lisbon", 2, 2, "",
     "Between jobs after a layoff; bridging until the new role starts next month."),
    ("The Santos household", "Porto", 2, 4, "vegetarian,halal",
     "Large family hit by a rent increase; four children and very little slack."),
]

# Pre-build a couple of completed sponsorships so the ledger & timelines aren't empty.
DEMO_SPONSORS = [
    # (family_index, donor_name, donor_email, advance_to_status)
    (0, "Amara D.", "amara@example.com", "delivered"),
    (2, "Quiet Giver", "anon@example.com", "cooking"),
]


def run():
    conn = db.connect()
    already = conn.execute("SELECT COUNT(*) AS c FROM families").fetchone()["c"]
    if already:
        conn.close()
        return
    for name, city in KITCHENS:
        conn.execute("INSERT INTO kitchens (name, city) VALUES (?,?)", (name, city))
    conn.commit()
    conn.close()

    plan_ids = []
    for dn, city, a, c, diet, story in FAMILIES:
        _, pid = service.create_family(dn, city, a, c, diet, story)
        plan_ids.append(pid)

    for fam_idx, donor, email, target in DEMO_SPONSORS:
        sid = service.sponsor_plan(plan_ids[fam_idx], donor, email)
        # Walk the sponsorship forward to its demo status.
        order = service.STATUS_FLOW
        while True:
            cur = service.get_sponsorship(sid)["sponsorship"]["status"]
            if order.index(cur) >= order.index(target):
                break
            service.advance(sid)
