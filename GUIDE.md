# 📖 MealBridge — User & Editing Guide

This guide is for **using** the website and making **simple changes** (texts, colors,
meals, demo data) without needing to be a programmer. No build tools, no install —
just edit a file, save, and restart.

---

## Part 1 — Running the site

```bash
cd mealbridge
python3 app.py
```

Then open **http://localhost:8000** in your browser.

To stop it: press `Ctrl + C` in the terminal.

> 💡 The first run creates a file called `mealbridge.db` (the database) and fills it
> with demo families. If you ever want a **completely fresh start**, stop the server,
> delete that file, and start again:
> ```bash
> rm mealbridge.db
> python3 app.py
> ```

---

## Part 2 — Using the website

The menu at the top has five pages:

| Page | What it's for |
|------|---------------|
| **Home** | Overview, live totals, and the 3 families waiting longest. |
| **Families** | Every family currently waiting for a sponsor. |
| **Sponsor a meal plan** | The two ways to donate (pick a family, or auto-match). |
| **Transparency ledger** | The public record of every donation ever made. |
| **I need help** | Where a family registers to receive meals. |

### Typical journeys

**I want to donate**
1. Click **Sponsor a meal plan**.
2. Either **Browse families** and open one, or use **Auto-match me** (fills in the
   longest-waiting family for you).
3. Enter your name + email and confirm. You land on a **tracking page** showing the
   exact meals, the kitchen, and a status timeline.

**I'm a family that needs help**
1. Click **I need help**.
2. Fill in a public display name, your city, how many adults/children, and any
   dietary needs.
3. Press **Generate my meal plan** — a full week of meals and the cost appears
   instantly, ready for a sponsor.

**Watching an order progress**
On any sponsorship/tracking page there's an **Advance fulfilment** button. It moves
the order through `funded → cooking → delivered` so you can see how the timeline
works. (In a real deployment, the kitchen would do this from their own screen.)

---

## Part 3 — Changing texts and simple things

All text lives in plain `.py` files. To edit: open the file in any text editor,
find the sentence (use your editor's **Find**, Ctrl+F), change the words **between
the quotes**, save, and **restart the server** to see it.

> ⚠️ **Golden rule:** only change the words. Don't delete the quotation marks `"`,
> the `<h1>` style tags, or the `{...}` pieces — those make the page work.

### 3.1 — The big headline on the Home page

**File:** `app.py` → look for `def page_home`

```python
<h1>Sponsor a family's meals — and see exactly where it goes.</h1>
<p class="lead">MealBridge connects you directly to a real household...</p>
```

Change the text inside `<h1>...</h1>` and `<p ...>...</p>`. For example:

```python
<h1>Give a family a week of dinners.</h1>
```

### 3.2 — The menu links and the footer

**File:** `templates.py` → look for `def layout`

The menu:
```python
<a href="/">Home</a>
<a href="/families">Families</a>
<a href="/donate">Sponsor a meal plan</a>
```
Change the words between `>` and `</a>` (e.g. `Sponsor a meal plan` → `Donate`).
**Don't** change the `href="..."` part — that's the link address.

The footer (bottom of every page):
```python
<footer>MealBridge · every dollar is traceable from donor → kitchen → family...</footer>
```

### 3.3 — The site name / logo

**File:** `templates.py` → in `def layout`:
```python
<div class="brand">Meal<span>Bridge</span></div>
```
The word inside `<span>...</span>` is shown in green. Rename freely, e.g.
`<div class="brand">Food<span>Link</span></div>`.

> If you rename the brand, also update the page titles in the same file:
> `<title>{esc(title)} · MealBridge</title>`.

### 3.4 — Text on the other pages

Same pattern — open `app.py` and find the function for the page:

| Page | Function to search for in `app.py` |
|------|-----------------------------------|
| Home | `def page_home` |
| Families | `def page_families` |
| Sponsor / donate | `def page_donate` |
| Register ("I need help") | `def page_register` |
| Tracking page | `def page_sponsorship` |
| Ledger | `def page_ledger` |

Edit the words inside the `<h1>`, `<p>`, `<h3>` tags the same way.

### 3.5 — The colors / look

**File:** `templates.py` → top of the `STYLE` block:
```python
--accent:#3ddc84;     /* the main green */
--accent2:#ffd166;    /* the gold/amber */
--bg:#0f1413;         /* page background */
```
Replace the `#xxxxxx` codes (any [hex color](https://htmlcolorcodes.com/) works).
For example `--accent:#3ddc84;` → `--accent:#4aa3ff;` makes the highlights blue.

---

## Part 4 — Changing the meals and the cost

**File:** `mealplanner.py` → the `PANTRY` list.

Each meal is one line:
```python
{"name": "Lentil & vegetable stew", "cost": 1.10, "category": "protein",
 "tags": ["vegetarian", "vegan", "halal", "gluten-free"]},
```
- **name** — what the family sees.
- **cost** — price **per serving**, in dollars (this drives the totals).
- **category** — used to keep the week varied. Use one of:
  `protein`, `breakfast`, `veg`, `carb`.
- **tags** — which diets the meal is allowed for. A meal only shows up for a family
  if it has **all** of that family's required tags.

**To add a meal:** copy a line, paste it below, change the values. Keep the comma at
the end. **To remove one:** delete its whole line.

> The serving size for children vs adults is set by `CHILD_SERVING_WEIGHT = 0.6`
> in the same file (a child counts as 0.6 of an adult portion). Raise or lower it
> to change how much families are fed.

The dietary options offered on the registration form live in `app.py` →
`def page_register`, in the `<select name="dietary">` block — add an `<option>` line
there if you add a new diet.

---

## Part 5 — Changing the demo data

**File:** `seed.py`. This only runs when the database is **empty**.

- **Kitchens** — the `KITCHENS` list: `("Bairro Community Kitchen", "Lisbon")`.
- **Families** — the `FAMILIES` list. Each line is
  `(display name, city, adults, children, dietary, story)`.

After editing `seed.py`, delete the database so it re-seeds:
```bash
rm mealbridge.db
python3 app.py
```

> Matching kitchens to families is done **by city** — give a kitchen the same city
> name as a family and that family's meals will be assigned to it.

---

## Quick reference: "I want to change X"

| I want to change… | Open this file | Find this |
|-------------------|----------------|-----------|
| The big home headline | `app.py` | `def page_home` |
| Any page's wording | `app.py` | `def page_<name>` |
| Menu links / footer / site name | `templates.py` | `def layout` |
| Colors | `templates.py` | `STYLE` (top, the `--accent` lines) |
| The meals & prices | `mealplanner.py` | `PANTRY` |
| Portion sizes | `mealplanner.py` | `CHILD_SERVING_WEIGHT` |
| Diet options on the form | `app.py` | `<select name="dietary">` |
| Demo families & kitchens | `seed.py` | `FAMILIES`, `KITCHENS` |

**After any change:** save the file, stop the server (`Ctrl + C`), and run
`python3 app.py` again. If something on the page looks broken, you probably removed
a quote `"` or a tag by accident — undo your last edit and try again.
