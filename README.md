# 🍲 MealBridge

A transparent platform that **connects donors directly with low-income families**
and **automates the preparation of their meals** — built to kill the opacity of
traditional "donate to a fund" charity.

The idea: you don't give to a black box. You sponsor a *named* household, you see
the *exact* meal plan and the *per-meal cost*, a *local kitchen* prepares it, and
you track it all the way to delivery. Every dollar is auditable on a public ledger.

## How it works

1. **A family registers** (household size + dietary needs). MealBridge instantly
   **auto-generates a balanced 7-day meal plan** from a low-cost recipe pantry,
   sized to the household and filtered to their dietary restrictions, with the
   exact cost computed (`mealplanner.py`).
2. **A donor sponsors** — either by picking a family they connect with, or via
   **auto-match**, which assigns them the family that has waited the longest.
3. The sponsorship is **auto-assigned to a local kitchen** (same city when
   possible) and walks a tracked fulfilment flow:
   `pledged → funded → cooking → delivered`.
4. **Everything is transparent.** A public ledger lists every sponsorship — donor,
   family, kitchen, amount, status. Each sponsorship has its own append-only
   timeline rebuilt from an immutable `events` table.

## Run it

No dependencies — Python 3 standard library only (no Node, no pip install).

```bash
python3 app.py
# then open http://localhost:8000
```

or `./run.sh`. On first launch it creates `mealbridge.db` (SQLite) and seeds demo
families, kitchens, and a couple of in-progress sponsorships so the app looks
alive. Delete `mealbridge.db` to start fresh.

## Try this flow

- Home → **Sponsor a meal plan** → **Auto-match me** → watch it reveal the exact
  family and meals you funded.
- On a sponsorship page, hit **Advance fulfilment** to simulate the kitchen
  moving it from funded → cooking → delivered.
- Open **I need help** to register a new family and see a meal plan generated live.
- Open the **Transparency ledger** to audit every donation.

## Files

| File             | Role                                                        |
|------------------|-------------------------------------------------------------|
| `app.py`         | Stdlib HTTP server + routing + page views                   |
| `service.py`     | Business logic (families, sponsorships, auto-match, ledger) |
| `mealplanner.py` | Automated, dietary-aware meal-plan generation               |
| `db.py`          | SQLite schema + append-only event log                       |
| `templates.py`   | Server-rendered HTML + styling                              |
| `seed.py`        | Idempotent demo data                                        |

## Where this would go next

- Real payments (Stripe) replacing the simulated `funded` step.
- Kitchen + delivery accounts that advance status from their own dashboards.
- Photo / receipt upload at delivery for end-to-end proof.
- Recurring weekly sponsorships and SMS updates to families.
- Identity verification for families and kitchens.
