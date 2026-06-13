"""Server-rendered HTML. No template engine -- just small Python functions that
return strings, with a shared layout and a single embedded stylesheet."""

import html


def esc(s):
    return html.escape(str(s), quote=True)


STYLE = """
:root{
  --bg:#0f1413; --panel:#161d1b; --panel2:#1d2624; --ink:#e8efe9;
  --muted:#90a39a; --line:#27322f; --accent:#3ddc84; --accent2:#ffd166;
  --warn:#ff8c69; --radius:14px;
}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1200px 600px at 80% -10%,#15211d,transparent),var(--bg);
  color:var(--ink);font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
header.top{position:sticky;top:0;z-index:5;backdrop-filter:blur(8px);
  background:rgba(15,20,19,.78);border-bottom:1px solid var(--line)}
.bar{max-width:1040px;margin:0 auto;display:flex;align-items:center;gap:22px;padding:14px 20px}
.brand{font-weight:800;font-size:20px;letter-spacing:.3px}
.brand span{color:var(--accent)}
.bar nav{display:flex;gap:18px;margin-left:auto;font-size:15px}
.wrap{max-width:1040px;margin:0 auto;padding:26px 20px 80px}
h1{font-size:30px;margin:.2em 0 .1em}
h2{font-size:21px;margin:1.6em 0 .5em}
.lead{color:var(--muted);max-width:62ch}
.grid{display:grid;gap:16px}
.cols-2{grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}
.cols-3{grid-template-columns:repeat(auto-fit,minmax(170px,1fr))}
.card{background:linear-gradient(180deg,var(--panel),var(--panel2));border:1px solid var(--line);
  border-radius:var(--radius);padding:18px}
.card h3{margin:.1em 0 .3em;font-size:18px}
.stat{font-size:30px;font-weight:800;color:var(--accent)}
.stat.alt{color:var(--accent2)}
.muted{color:var(--muted)}
.tag{display:inline-block;font-size:12px;padding:2px 9px;border-radius:999px;
  background:#22302c;color:var(--accent);border:1px solid var(--line);margin:2px 4px 2px 0}
.tag.warn{background:#2e221c;color:var(--warn)}
.btn{display:inline-block;cursor:pointer;border:0;border-radius:10px;padding:11px 18px;font-weight:700;
  font-size:15px;background:var(--accent);color:#06231a}
.btn:hover{filter:brightness(1.07);text-decoration:none}
.btn.ghost{background:transparent;color:var(--ink);border:1px solid var(--line)}
.btn.amber{background:var(--accent2);color:#3a2c05}
table{width:100%;border-collapse:collapse;font-size:14.5px}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line)}
th{color:var(--muted);font-weight:600;font-size:13px;text-transform:uppercase;letter-spacing:.4px}
form.stack{display:grid;gap:12px;max-width:520px}
label{display:block;font-size:13px;color:var(--muted);margin-bottom:5px}
input,select,textarea{width:100%;background:#0e1413;border:1px solid var(--line);color:var(--ink);
  border-radius:10px;padding:11px 12px;font:inherit}
textarea{min-height:80px;resize:vertical}
.row{display:flex;gap:12px;flex-wrap:wrap}
.row>div{flex:1;min-width:120px}
.timeline{list-style:none;padding:0;margin:0}
.timeline li{position:relative;padding:0 0 16px 26px;border-left:2px solid var(--line)}
.timeline li:last-child{border-left-color:transparent}
.timeline li::before{content:"";position:absolute;left:-7px;top:3px;width:12px;height:12px;border-radius:50%;
  background:var(--accent);box-shadow:0 0 0 3px #0f1413}
.timeline li.todo::before{background:#33403c}
.pill{font-size:12.5px;padding:3px 11px;border-radius:999px;font-weight:700}
.pill.open{background:#3a2c05;color:var(--accent2)}
.pill.sponsored,.pill.delivered{background:#0e3a26;color:var(--accent)}
.pill.cooking{background:#3a2417;color:var(--warn)}
.pill.funded,.pill.pledged{background:#1d2b3a;color:#7fb6ff}
.notice{background:#0e3a26;border:1px solid #1c5c3c;color:#bff5d8;padding:12px 14px;border-radius:10px;margin:0 0 16px}
.notice.err{background:#3a1717;border-color:#5c1c1c;color:#ffc9c9}
.hero{background:linear-gradient(135deg,#13241d,#101715);border:1px solid var(--line);
  border-radius:20px;padding:34px;margin-bottom:26px}
.meal-line{display:flex;justify-content:space-between;gap:12px;padding:8px 0;border-bottom:1px dashed var(--line)}
.day{display:inline-block;width:38px;color:var(--muted);font-weight:700}
footer{max-width:1040px;margin:0 auto;padding:20px;color:var(--muted);font-size:13px;border-top:1px solid var(--line)}
"""


def layout(title, body, flash=None):
    flash_html = ""
    if flash:
        kind, msg = flash
        flash_html = f'<div class="notice {esc(kind)}">{esc(msg)}</div>'
    return f"""<!doctype html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · MealBridge</title><style>{STYLE}</style></head>
<body>
<header class="top"><div class="bar">
  <div class="brand">Meal<span>Bridge</span></div>
  <nav>
    <a href="/">Home</a>
    <a href="/families">Families</a>
    <a href="/donate">Sponsor a meal plan</a>
    <a href="/ledger">Transparency ledger</a>
    <a href="/register">I need help</a>
  </nav>
</div></header>
<div class="wrap">{flash_html}{body}</div>
<footer>MealBridge · every dollar is traceable from donor → kitchen → family. No middlemen, no opacity.</footer>
</body></html>"""


# ----------------------------------------------------------------- pieces ---

def status_pill(status):
    return f'<span class="pill {esc(status)}">{esc(status)}</span>'


def family_card(p):
    """p is an open-plan row (joined family + plan)."""
    dietary = "".join(f'<span class="tag">{esc(t.strip())}</span>'
                      for t in p["dietary"].split(",") if t.strip()) or '<span class="muted">no restrictions</span>'
    story = esc(p["story"]) if p["story"] else "A household in need of a hand this week."
    return f"""<div class="card">
      <h3>{esc(p['display_name'])}</h3>
      <div class="muted">{esc(p['city'])} · {p['adults']} adult(s), {p['children']} child(ren)</div>
      <p class="muted" style="margin:.5em 0">{story}</p>
      <div>{dietary}</div>
      <div style="margin-top:12px;display:flex;align-items:center;justify-content:space-between">
        <div><span class="stat" style="font-size:22px">${p['total_cost']:.2f}</span>
          <span class="muted"> / week · {p['servings']} servings/meal</span></div>
        <a class="btn" href="/plan/{p['id']}">View &amp; sponsor</a>
      </div>
    </div>"""


def meal_lines(meals):
    out = []
    for m in meals:
        out.append(f"""<div class="meal-line">
          <div><span class="day">{esc(m['day'])}</span> {esc(m['meal_name'])}</div>
          <div class="muted">{m['servings']}&times; ${m['cost_per_serv']:.2f} =
            <strong style="color:var(--ink)">${m['cost_per_serv']*m['servings']:.2f}</strong></div>
        </div>""")
    return "".join(out)
