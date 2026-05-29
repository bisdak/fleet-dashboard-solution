# Fleet Dashboard Challenge

A technical task for candidates applying to SolidGPS.

---

## My Approach

### How I Used AI

I used AI as a collaborative partner throughout the development process. Rather than generating the entire solution at once, I worked iteratively:

1. **Planning** — I asked the AI to analyze the CSV data structure and identify edge cases before writing any code. This revealed 5 intentionally broken records (TRK031–TRK035) that required special handling.

2. **Implementation** — I built the solution piece by piece: CSV parsing first, then HTML generation, then interactivity (sorting, search, pagination). Each feature was validated before moving to the next.

3. **Iterative refinement** — I used AI to review each feature addition, ensuring it maintained the stdlib-only constraint and didn't break existing functionality.

### Colour/Status Logic

I chose a **traffic-light inspired palette** that maps intuitively to fleet status:

| Status | Colour | Rationale |
|--------|--------|-----------|
| Active | Green (#22c55e) | "Go" — vehicle is operating normally |
| Idle | Yellow (#eab308) | "Caution" — on but not moving, may need attention |
| Low Battery | Orange (#f97316) | "Warning" — requires intervention soon |
| Offline | Red (#ef4444) | "Stop" — not communicating, urgent |

This colour scheme leverages universal associations (green=good, red=problem) so a fleet manager can scan the dashboard and immediately assess fleet health without reading labels.

### One Thing I'd Add for a Real Product

**Real-time updates via WebSocket polling.** In production, GPS devices report every few seconds. I'd add a lightweight server (e.g., Flask + Socket.IO) that pushes updates to the browser, so the dashboard refreshes automatically without requiring a page reload. This would give fleet managers true situational awareness rather than a snapshot.

---

## The Task

You have been given `fleet_status.csv` — a real-world snapshot of 30 GPS tracking devices currently in the field across Australia.

**Write a Python script that reads the CSV and produces a single `fleet_dashboard.html`** that a fleet manager could open in any browser with no setup.

---

## Input

`fleet_status.csv` contains the following columns:

| Column | Description |
|--------|-------------|
| `device_id` | Unique tracker ID (e.g. `TRK001`) |
| `name` | Vehicle name |
| `status` | One of: `active`, `idle`, `offline`, `low_battery` |
| `battery_pct` | Battery percentage (0–100) |
| `lat` | Latitude |
| `lon` | Longitude |
| `last_seen` | Timestamp of last GPS ping (`YYYY-MM-DD HH:MM:SS`) |
| `location` | Nearest suburb/city |

---

## Requirements

Your `fleet_dashboard.html` must include:

1. **A map** — each device plotted at its GPS location, colour-coded by status
2. **A device list** — showing status, battery level, and how long ago the device was last seen
3. **A summary** — total count per status (active / idle / offline / low battery)

**Rules:**
- Python standard library only — no `pandas`, `folium`, `requests`, or other third-party packages
- One script → one output file (`fleet_dashboard.html`)
- Must run in under 30 seconds
- The HTML must be self-contained (no external files)

---

## Running the Script

```bash
python3 fleet_dashboard.py
```

This will generate `fleet_dashboard.html` in the current directory. Open it in any browser.

---

## What We're Looking For

We're not testing whether you can code from scratch — we're testing whether you can use AI tools effectively to produce something genuinely useful.

A good submission is one a fleet manager could open on Monday morning and immediately understand.
