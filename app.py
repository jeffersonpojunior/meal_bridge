"""MealBridge web server -- standard-library only.

Run:  python3 app.py        (then open http://localhost:8000)
"""

import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import db
import service
import templates as T
from templates import esc

PORT = 8000


# ============================================================ page renderers ==

def page_home(flash=None):
    s = service.stats()
    waiting = service.open_plans()[:3]
    waiting_html = "".join(T.family_card(p) for p in waiting) or \
        '<p class="muted">Every family is currently sponsored. 🎉</p>'
    body = f"""
    <div class="hero">
      <h1>Sponsor a family's meals — and see exactly where it goes.</h1>
      <p class="lead">MealBridge connects you directly to a real household. We auto-build their
      balanced weekly meal plan, show you the per-meal cost, hand it to a local kitchen, and track it
      all the way to delivery. No lump-sum black box.</p>
      <div class="row" style="margin-top:18px">
        <a class="btn" href="/donate">Sponsor a meal plan</a>
        <a class="btn ghost" href="/ledger">See the public ledger</a>
      </div>
    </div>
    <div class="grid cols-3">
      <div class="card"><div class="muted">Raised &amp; traced</div><div class="stat">${s['total_raised']:.2f}</div></div>
      <div class="card"><div class="muted">Servings funded</div><div class="stat">{s['meals_funded']}</div></div>
      <div class="card"><div class="muted">Families helped</div><div class="stat alt">{s['families_helped']}</div></div>
    </div>
    <h2>Families waiting this week <span class="muted" style="font-size:15px">({s['waiting']} open)</span></h2>
    <div class="grid cols-2">{waiting_html}</div>
    <p style="margin-top:18px"><a href="/families">See all families →</a></p>
    """
    return T.layout("Home", body, flash)


def page_families(flash=None):
    plans = service.open_plans()
    cards = "".join(T.family_card(p) for p in plans) or \
        '<p class="muted">No open meal plans right now — everyone is sponsored.</p>'
    body = f"""<h1>Families waiting for a sponsor</h1>
    <p class="lead">Listed longest-waiting first. Open a card to see the full auto-generated meal plan
    and the exact cost before you commit a cent.</p>
    <div class="grid cols-2" style="margin-top:18px">{cards}</div>"""
    return T.layout("Families", body, flash)


def page_plan(plan_id, flash=None):
    b = service.get_plan(plan_id)
    if not b:
        return None
    plan, fam, meals = b["plan"], b["family"], b["meals"]
    dietary = "".join(f'<span class="tag">{esc(t.strip())}</span>'
                      for t in fam["dietary"].split(",") if t.strip()) or '<span class="muted">no restrictions</span>'
    is_open = plan["status"] == "open"

    if is_open:
        action = f"""
        <form class="stack" method="post" action="/plan/{plan_id}/sponsor" style="margin-top:14px">
          <div class="row">
            <div><label>Your name</label><input name="donor_name" required></div>
            <div><label>Email (for your receipt &amp; updates)</label><input name="donor_email" type="email" required></div>
          </div>
          <button class="btn" type="submit">Sponsor this week — ${plan['total_cost']:.2f}</button>
          <span class="muted" style="font-size:13px">You'll get a tracking page following the meals from kitchen to doorstep.</span>
        </form>"""
    else:
        sp = b["sponsorship"]
        link = f'<a class="btn amber" href="/sponsorship/{sp["id"]}">Track this sponsorship →</a>' if sp else ""
        action = f'<p style="margin-top:14px">{T.status_pill("sponsored")} This plan is funded. {link}</p>'

    body = f"""
    <a class="muted" href="/families">← all families</a>
    <h1>{esc(fam['display_name'])}</h1>
    <div class="muted">{esc(fam['city'])} · {fam['adults']} adult(s), {fam['children']} child(ren)
      · {plan['servings']} servings per meal · {T.status_pill(plan['status'])}</div>
    <p class="lead" style="margin-top:10px">{esc(fam['story']) or 'A household in need of a hand this week.'}</p>
    <div>{dietary}</div>
    <div class="card" style="margin-top:18px">
      <h3>{esc(plan['week_label'])} · auto-generated balanced plan</h3>
      {T.meal_lines(meals)}
      <div class="meal-line" style="border-bottom:0;font-size:18px">
        <div><strong>Weekly total</strong></div>
        <div><strong class="stat" style="font-size:22px">${plan['total_cost']:.2f}</strong></div>
      </div>
    </div>
    {action}
    """
    return T.layout(fam["display_name"], body, flash)


def page_donate(flash=None):
    waiting = service.open_plans()
    count = len(waiting)
    body = f"""<h1>Sponsor a meal plan</h1>
    <p class="lead">Two ways to give — both fully traceable.</p>
    <div class="grid cols-2" style="margin-top:18px">
      <div class="card">
        <h3>Pick a family yourself</h3>
        <p class="muted">Browse households, read their story, see their exact meal plan and cost, then sponsor.</p>
        <a class="btn ghost" href="/families">Browse {count} waiting families</a>
      </div>
      <div class="card">
        <h3>Auto-match me (fastest help)</h3>
        <p class="muted">We'll assign your sponsorship to the household that has waited the longest, and
          show you exactly who that turned out to be.</p>
        <form class="stack" method="post" action="/pledge">
          <div class="row">
            <div><label>Your name</label><input name="donor_name" required></div>
            <div><label>Email</label><input name="donor_email" type="email" required></div>
          </div>
          <button class="btn" type="submit">Auto-match &amp; sponsor</button>
        </form>
      </div>
    </div>"""
    return T.layout("Sponsor", body, flash)


def page_register(flash=None):
    body = """<h1>Request weekly meals</h1>
    <p class="lead">Tell us about your household. We'll instantly build a balanced, dietary-aware
    weekly meal plan and list it for a sponsor. Your real name is never shown publicly — pick a display name.</p>
    <form class="stack" method="post" action="/register" style="margin-top:18px">
      <div><label>Public display name (e.g. "The Rivera household")</label>
        <input name="display_name" required placeholder="The Rivera household"></div>
      <div><label>City</label><input name="city" required placeholder="Lisbon"></div>
      <div class="row">
        <div><label>Adults</label><input name="adults" type="number" min="0" value="2" required></div>
        <div><label>Children</label><input name="children" type="number" min="0" value="2" required></div>
      </div>
      <div><label>Dietary needs (optional)</label>
        <select name="dietary">
          <option value="">No restrictions</option>
          <option value="vegetarian">Vegetarian</option>
          <option value="vegan">Vegan</option>
          <option value="halal">Halal</option>
          <option value="gluten-free">Gluten-free</option>
          <option value="vegetarian,halal">Vegetarian + Halal</option>
        </select></div>
      <div><label>Your story (optional, shown to potential sponsors)</label>
        <textarea name="story" placeholder="A sentence about your situation helps donors connect."></textarea></div>
      <button class="btn" type="submit">Generate my meal plan</button>
    </form>"""
    return T.layout("Request meals", body, flash)


def page_sponsorship(sid, flash=None):
    d = service.get_sponsorship(sid)
    if not d:
        return None
    sp, donor, kitchen = d["sponsorship"], d["donor"], d["kitchen"]
    fam = d["plan_bundle"]["family"]
    meals = d["plan_bundle"]["meals"]

    # Timeline: completed events as solid, remaining flow stages as todo.
    done = {e["kind"] for e in d["events"]}
    items = []
    for e in d["events"]:
        items.append(f'<li><strong>{esc(e["kind"].title())}</strong> · '
                     f'<span class="muted">{esc(e["created_at"])}</span><br>{esc(e["detail"])}</li>')
    for stage in service.STATUS_FLOW:
        if stage not in done:
            items.append(f'<li class="todo"><span class="muted">{esc(stage.title())} — pending</span></li>')
    timeline = "".join(items)

    advance_btn = ""
    if sp["status"] != "delivered":
        advance_btn = f"""<form method="post" action="/sponsorship/{sid}/advance" style="margin-top:14px">
          <button class="btn amber" type="submit">Advance fulfilment (kitchen demo) →</button></form>"""

    body = f"""
    <a class="muted" href="/ledger">← ledger</a>
    <h1>Sponsorship #{sp['id']} {T.status_pill(sp['status'])}</h1>
    <p class="lead">{esc(donor['name'])} → <strong>{esc(fam['display_name'])}</strong>
      ({esc(fam['city'])}) · prepared by {esc(kitchen['name']) if kitchen else 'a partner kitchen'}
      · <strong>${sp['amount']:.2f}</strong></p>
    <div class="grid cols-2" style="margin-top:14px">
      <div class="card"><h3>Fulfilment timeline</h3><ul class="timeline">{timeline}</ul>{advance_btn}</div>
      <div class="card"><h3>Exactly what was funded</h3>{T.meal_lines(meals)}
        <div class="meal-line" style="border-bottom:0">
          <div><strong>Total</strong></div><div><strong>${sp['amount']:.2f}</strong></div></div>
      </div>
    </div>"""
    return T.layout(f"Sponsorship #{sid}", body, flash)


def page_ledger(flash=None):
    rows = service.ledger()
    s = service.stats()
    trs = ""
    for r in rows:
        trs += f"""<tr>
          <td class="muted">{esc(r['created_at'])}</td>
          <td>{esc(r['donor_name'])}</td>
          <td><a href="/plan/{r['plan_id']}">{esc(r['family_name'])}</a><br>
            <span class="muted">{esc(r['city'])}</span></td>
          <td>{esc(r['kitchen_name'] or '—')}</td>
          <td>${r['amount']:.2f}</td>
          <td>{T.status_pill(r['status'])} <a class="muted" href="/sponsorship/{r['id']}">track</a></td>
        </tr>"""
    if not trs:
        trs = '<tr><td colspan="6" class="muted">No sponsorships yet — be the first.</td></tr>'
    body = f"""<h1>Public transparency ledger</h1>
    <p class="lead">Every sponsorship ever made on MealBridge. Anyone can audit who gave, to which
    household, through which kitchen, and how far it's progressed. ${s['total_raised']:.2f} traced in total.</p>
    <div class="card" style="margin-top:18px;overflow-x:auto">
      <table><thead><tr><th>When</th><th>Donor</th><th>Family</th><th>Kitchen</th><th>Amount</th><th>Status</th></tr></thead>
      <tbody>{trs}</tbody></table>
    </div>"""
    return T.layout("Ledger", body, flash)


# ====================================================================== http ==

class Handler(BaseHTTPRequestHandler):
    def _send(self, body, code=200, content_type="text/html; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _redirect(self, location):
        self.send_response(303)
        self.send_header("Location", location)
        self.end_headers()

    def _form(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8")
        return {k: v[0] for k, v in urllib.parse.parse_qs(raw).items()}

    def log_message(self, *args):
        pass  # quiet

    # ---- routing -------------------------------------------------------------

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        parts = [p for p in path.split("/") if p]

        if path == "/":
            return self._send(page_home())
        if path == "/families":
            return self._send(page_families())
        if path == "/donate":
            return self._send(page_donate())
        if path == "/register":
            return self._send(page_register())
        if path == "/ledger":
            return self._send(page_ledger())
        if len(parts) == 2 and parts[0] == "plan" and parts[1].isdigit():
            html = page_plan(int(parts[1]))
            return self._send(html) if html else self._send(page_404(), 404)
        if len(parts) == 2 and parts[0] == "sponsorship" and parts[1].isdigit():
            html = page_sponsorship(int(parts[1]))
            return self._send(html) if html else self._send(page_404(), 404)
        return self._send(page_404(), 404)

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        parts = [p for p in path.split("/") if p]
        form = self._form()

        try:
            if path == "/register":
                fid, pid = service.create_family(
                    form.get("display_name", "").strip() or "A household",
                    form.get("city", "").strip() or "Unknown",
                    int(form.get("adults") or 0),
                    int(form.get("children") or 0),
                    form.get("dietary", ""),
                    form.get("story", "").strip(),
                )
                return self._redirect(f"/plan/{pid}")

            if len(parts) == 3 and parts[0] == "plan" and parts[2] == "sponsor":
                sid = service.sponsor_plan(int(parts[1]),
                                           form.get("donor_name", "").strip() or "Anonymous",
                                           form.get("donor_email", "").strip())
                return self._redirect(f"/sponsorship/{sid}")

            if path == "/pledge":
                sid = service.open_pledge(form.get("donor_name", "").strip() or "Anonymous",
                                          form.get("donor_email", "").strip())
                return self._redirect(f"/sponsorship/{sid}")

            if len(parts) == 3 and parts[0] == "sponsorship" and parts[2] == "advance":
                service.advance(int(parts[1]))
                return self._redirect(f"/sponsorship/{parts[1]}")
        except ValueError as e:
            return self._send(T.layout("Oops", f'<h1>Something went wrong</h1>'
                                       f'<div class="notice err">{esc(e)}</div>'
                                       f'<a class="btn ghost" href="/">Back home</a>'), 400)

        return self._send(page_404(), 404)


def page_404():
    return T.layout("Not found", '<h1>404</h1><p class="muted">No such page.</p>'
                                 '<a class="btn ghost" href="/">Home</a>')


def main():
    db.init()
    import seed
    seed.run()
    print(f"MealBridge running → http://localhost:{PORT}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
