"""SQLite data layer for MealBridge.

A single-file database that stores families, their auto-generated meal plans,
donors, and sponsorships. Every mutation that moves money or food is recorded
as an immutable event so the public ledger is always reconstructable.
"""

import os
import sqlite3
import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "mealbridge.db")


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


SCHEMA = """
CREATE TABLE IF NOT EXISTS families (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    -- A public, non-identifying handle shown to donors (e.g. "The Okafor household").
    display_name  TEXT NOT NULL,
    city          TEXT NOT NULL,
    adults        INTEGER NOT NULL,
    children      INTEGER NOT NULL,
    -- Comma-separated dietary tags the plan must respect, e.g. "vegetarian,halal".
    dietary       TEXT NOT NULL DEFAULT '',
    story         TEXT NOT NULL DEFAULT '',
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meal_plans (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    family_id     INTEGER NOT NULL REFERENCES families(id),
    week_label    TEXT NOT NULL,
    total_cost    REAL NOT NULL,
    servings      INTEGER NOT NULL,
    -- 'open' = needs a sponsor, 'sponsored' = fully funded.
    status        TEXT NOT NULL DEFAULT 'open',
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS plan_meals (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    plan_id       INTEGER NOT NULL REFERENCES meal_plans(id),
    day           TEXT NOT NULL,
    meal_name     TEXT NOT NULL,
    cost_per_serv REAL NOT NULL,
    servings      INTEGER NOT NULL,
    tags          TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS donors (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    email         TEXT NOT NULL,
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS kitchens (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    city          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sponsorships (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    donor_id      INTEGER NOT NULL REFERENCES donors(id),
    plan_id       INTEGER NOT NULL REFERENCES meal_plans(id),
    kitchen_id    INTEGER REFERENCES kitchens(id),
    amount        REAL NOT NULL,
    -- pledged -> funded -> cooking -> delivered
    status        TEXT NOT NULL DEFAULT 'pledged',
    created_at    TEXT NOT NULL
);

-- Append-only audit trail. Nothing here is ever updated or deleted; the public
-- ledger and every status timeline are rebuilt from these rows.
CREATE TABLE IF NOT EXISTS events (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    sponsorship_id INTEGER REFERENCES sponsorships(id),
    kind          TEXT NOT NULL,
    detail        TEXT NOT NULL DEFAULT '',
    created_at    TEXT NOT NULL
);
"""


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def init():
    conn = connect()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()


def log_event(conn, sponsorship_id, kind, detail=""):
    conn.execute(
        "INSERT INTO events (sponsorship_id, kind, detail, created_at) VALUES (?,?,?,?)",
        (sponsorship_id, kind, detail, now()),
    )
