#!/usr/bin/env python3
"""Fleet Dashboard Generator - Reads fleet_status.csv and produces fleet_dashboard.html"""

import csv
import html
import json
from datetime import datetime, timezone

CSV_FILE = "fleet_status.csv"
OUTPUT_FILE = "fleet_dashboard.html"

STATUS_COLORS = {
    "active": "#22c55e",
    "idle": "#eab308",
    "low_battery": "#f97316",
    "offline": "#ef4444",
}

REFERENCE_TIME = datetime(2026, 4, 24, 9, 0, 0, tzinfo=timezone.utc)


def parse_datetime(dt_str):
    """Parse datetime string, return None if invalid."""
    if not dt_str or not dt_str.strip():
        return None
    try:
        return datetime.strptime(dt_str.strip(), "%Y-%m-%d %H:%M:%S").replace(
            tzinfo=timezone.utc
        )
    except ValueError:
        return None


def relative_time(dt):
    """Convert datetime to relative time string like '2h ago'."""
    if dt is None:
        return "unknown"
    diff = REFERENCE_TIME - dt
    if diff.total_seconds() < 0:
        return "in the future"
    seconds = int(diff.total_seconds())
    if seconds < 60:
        return f"{seconds}s ago"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes}m ago"
    hours = minutes // 60
    if hours < 24:
        return f"{hours}h ago"
    days = hours // 24
    return f"{days}d ago"


def load_and_validate(csv_path):
    """Load CSV and validate each row. Returns list of valid device dicts."""
    devices = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            device = validate_row(row)
            if device:
                devices.append(device)
    return devices


def validate_row(row):
    """Validate a single CSV row. Returns cleaned dict or None if invalid."""
    device_id = row.get("device_id", "").strip()
    if not device_id:
        return None

    name = row.get("name", "").strip() or "Unknown"

    status = row.get("status", "").strip().lower()
    if status not in STATUS_COLORS:
        status = "offline"

    try:
        battery = int(float(row.get("battery_pct", "0").strip()))
        battery = max(0, min(100, battery))
    except (ValueError, TypeError):
        battery = 0

    try:
        lat = float(row.get("lat", "0").strip())
        lon = float(row.get("lon", "0").strip())
    except (ValueError, TypeError):
        return None

    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
        return None

    last_seen = parse_datetime(row.get("last_seen", ""))
    location = row.get("location", "").strip() or "Unknown"

    return {
        "device_id": device_id,
        "name": name,
        "status": status,
        "battery_pct": battery,
        "lat": lat,
        "lon": lon,
        "last_seen": last_seen,
        "location": location,
        "time_ago": relative_time(last_seen),
    }


def build_summary(devices):
    """Count devices by status."""
    counts = {s: 0 for s in STATUS_COLORS}
    for d in devices:
        counts[d["status"]] = counts[d["status"]] + 1
    return counts


def generate_html(devices, summary):
    """Generate the complete self-contained HTML dashboard."""
    markers_js = json.dumps(
        [
            {
                "lat": d["lat"],
                "lon": d["lon"],
                "id": d["device_id"],
                "name": d["name"],
                "status": d["status"],
                "battery": d["battery_pct"],
                "location": d["location"],
                "time_ago": d["time_ago"],
                "color": STATUS_COLORS[d["status"]],
            }
            for d in devices
        ]
    )

    summary_cards = ""
    for status, color in STATUS_COLORS.items():
        label = status.replace("_", " ").title()
        count = summary[status]
        summary_cards += f"""
            <div class="summary-card" style="border-left: 4px solid {color}">
                <div class="summary-count">{count}</div>
                <div class="summary-label">{label}</div>
            </div>"""

    device_rows = ""
    for d in devices:
        color = STATUS_COLORS[d["status"]]
        battery_color = "#ef4444" if d["battery_pct"] <= 10 else "#eab308" if d["battery_pct"] <= 30 else "#22c55e"
        last_seen_ts = int(d["last_seen"].timestamp()) if d["last_seen"] else 0
        device_rows += f"""
            <tr data-id="{d['device_id']}" data-name="{d['name'].lower()}" data-status="{d['status']}" data-battery="{d['battery_pct']}" data-location="{d['location'].lower()}" data-seen="{last_seen_ts}">
                <td><strong>{html.escape(d['device_id'])}</strong></td>
                <td>{html.escape(d['name'])}</td>
                <td><span class="status-badge" style="background: {color}">{d['status'].replace('_', ' ').title()}</span></td>
                <td>
                    <div class="battery-bar">
                        <div class="battery-fill" style="width: {d['battery_pct']}%; background: {battery_color}"></div>
                    </div>
                    <span class="battery-text">{d['battery_pct']}%</span>
                </td>
                <td>{html.escape(d['location'])}</td>
                <td>{d['time_ago']}</td>
            </tr>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Fleet Dashboard</title>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0f172a; color: #e2e8f0; }}
        .header {{ background: #1e293b; padding: 1.5rem 2rem; border-bottom: 1px solid #334155; }}
        .header h1 {{ font-size: 1.5rem; font-weight: 600; }}
        .header p {{ color: #94a3b8; margin-top: 0.25rem; font-size: 0.875rem; }}
        .container {{ max-width: 1400px; margin: 0 auto; padding: 1.5rem; }}
        .summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1rem; margin-bottom: 1.5rem; }}
        .summary-card {{ background: #1e293b; padding: 1rem 1.25rem; border-radius: 0.5rem; }}
        .summary-count {{ font-size: 2rem; font-weight: 700; }}
        .summary-label {{ font-size: 0.8rem; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.05em; margin-top: 0.25rem; }}
        #map {{ height: 450px; border-radius: 0.5rem; margin-bottom: 1.5rem; border: 1px solid #334155; }}
        .table-container {{ background: #1e293b; border-radius: 0.5rem; overflow: hidden; border: 1px solid #334155; }}
        .table-header {{ padding: 1rem 1.25rem; border-bottom: 1px solid #334155; font-weight: 600; display: flex; justify-content: space-between; align-items: center; }}
        .search-box {{ background: #0f172a; border: 1px solid #334155; border-radius: 0.375rem; padding: 0.5rem 0.75rem; color: #e2e8f0; font-size: 0.875rem; width: 220px; outline: none; }}
        .search-box:focus {{ border-color: #3b82f6; }}
        .search-box::placeholder {{ color: #64748b; }}
        .pagination {{ display: flex; align-items: center; gap: 0.5rem; margin-top: 1rem; justify-content: center; }}
        .pagination button {{ background: #1e293b; border: 1px solid #334155; color: #e2e8f0; padding: 0.5rem 0.75rem; border-radius: 0.375rem; cursor: pointer; font-size: 0.875rem; }}
        .pagination button:hover:not(:disabled) {{ background: #334155; }}
        .pagination button:disabled {{ opacity: 0.4; cursor: not-allowed; }}
        .pagination span {{ color: #94a3b8; font-size: 0.875rem; }}
        .pagination select {{ background: #0f172a; border: 1px solid #334155; color: #e2e8f0; padding: 0.5rem; border-radius: 0.375rem; font-size: 0.875rem; outline: none; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th {{ text-align: left; padding: 0.75rem 1.25rem; background: #0f172a; color: #94a3b8; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600; cursor: pointer; user-select: none; position: relative; }}
        th:hover {{ color: #e2e8f0; }}
        th::after {{ content: ' ⇅'; font-size: 0.65rem; opacity: 0.4; }}
        th.sort-asc::after {{ content: ' ▲'; opacity: 1; }}
        th.sort-desc::after {{ content: ' ▼'; opacity: 1; }}
        td {{ padding: 0.75rem 1.25rem; border-top: 1px solid #1e293b; font-size: 0.875rem; }}
        tr:hover {{ background: #1e293b; }}
        .status-badge {{ padding: 0.25rem 0.5rem; border-radius: 0.25rem; font-size: 0.75rem; font-weight: 500; color: white; }}
        .battery-bar {{ width: 60px; height: 8px; background: #334155; border-radius: 4px; display: inline-block; vertical-align: middle; margin-right: 0.5rem; }}
        .battery-fill {{ height: 100%; border-radius: 4px; }}
        .battery-text {{ font-size: 0.8rem; color: #94a3b8; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Fleet Status Dashboard</h1>
        <p>SolidGPS Fleet Overview &mdash; {len(devices)} devices tracked</p>
    </div>
    <div class="container">
        <div class="summary">{summary_cards}
        </div>
        <div id="map"></div>
        <div class="table-container">
            <div class="table-header">
                <span>Device List</span>
                <div style="display: flex; gap: 0.5rem; align-items: center;">
                    <select id="pageSize">
                        <option value="10">10 per page</option>
                        <option value="20">20 per page</option>
                        <option value="50">50 per page</option>
                        <option value="100">100 per page</option>
                    </select>
                    <input type="text" class="search-box" id="searchInput" placeholder="Search devices...">
                </div>
            </div>
            <table>
                <thead>
                    <tr>
                        <th>Device ID</th>
                        <th>Name</th>
                        <th>Status</th>
                        <th>Battery</th>
                        <th>Location</th>
                        <th>Last Seen</th>
                    </tr>
                </thead>
                <tbody>{device_rows}
                </tbody>
            </table>
            <div class="pagination" id="pagination">
                <button id="prevPage" disabled>&laquo; Previous</button>
                <span id="pageInfo">Page 1 of 1</span>
                <button id="nextPage" disabled>Next &raquo;</button>
            </div>
        </div>
    </div>
    <script>
        const devices = {markers_js};
        const map = L.map('map', {{ zoomControl: true }}).setView([-30, 134], 4);
        L.tileLayer('https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}{{r}}.png', {{
            attribution: '&copy; OpenStreetMap contributors &copy; CARTO',
            maxZoom: 19
        }}).addTo(map);
        devices.forEach(d => {{
            const marker = L.circleMarker([d.lat, d.lon], {{
                radius: 8,
                fillColor: d.color,
                color: '#fff',
                weight: 2,
                opacity: 1,
                fillOpacity: 0.9
            }}).addTo(map);
            marker.bindPopup(
                `<strong>${{d.id}}</strong><br>${{d.name}}<br>` +
                `<span style="color:${{d.color}}">${{d.status.replace('_', ' ').toUpperCase()}}</span><br>` +
                `Battery: ${{d.battery}}%<br>` +
                `${{d.location}}<br>` +
                `Last seen: ${{d.time_ago}}`
            );
        }});

        const sortKeys = ['id', 'name', 'status', 'battery', 'location', 'seen'];
        let currentSort = {{ col: null, asc: true }};

        document.querySelectorAll('th').forEach((th, i) => {{
            th.addEventListener('click', () => {{
                const key = sortKeys[i];
                const asc = currentSort.col === key ? !currentSort.asc : true;
                currentSort = {{ col: key, asc }};

                document.querySelectorAll('th').forEach(h => h.classList.remove('sort-asc', 'sort-desc'));
                th.classList.add(asc ? 'sort-asc' : 'sort-desc');

                const tbody = document.querySelector('tbody');
                const rows = Array.from(tbody.querySelectorAll('tr'));
                rows.sort((a, b) => {{
                    let va = a.dataset[key];
                    let vb = b.dataset[key];
                    if (key === 'battery' || key === 'seen') {{
                        va = parseFloat(va);
                        vb = parseFloat(vb);
                        return asc ? va - vb : vb - va;
                    }}
                    va = va.toLowerCase();
                    vb = vb.toLowerCase();
                    return asc ? va.localeCompare(vb) : vb.localeCompare(va);
                }});
                rows.forEach(r => tbody.appendChild(r));
                currentPage = 1;
                filterAndRender();
            }});
        }});

        document.getElementById('searchInput').addEventListener('input', function() {{
            currentPage = 1;
            filterAndRender();
        }});

        let currentPage = 1;

        function getPageSize() {{
            return parseInt(document.getElementById('pageSize').value);
        }}

        function getVisibleRows() {{
            const query = document.getElementById('searchInput').value.toLowerCase();
            return Array.from(document.querySelectorAll('tbody tr')).filter(row => {{
                return row.textContent.toLowerCase().includes(query);
            }});
        }}

        function filterAndRender() {{
            const visible = getVisibleRows();
            const size = getPageSize();
            const totalPages = Math.max(1, Math.ceil(visible.length / size));
            if (currentPage > totalPages) currentPage = totalPages;
            const start = (currentPage - 1) * size;
            document.querySelectorAll('tbody tr').forEach(row => row.style.display = 'none');
            visible.slice(start, start + size).forEach(row => row.style.display = '');
            document.getElementById('pageInfo').textContent = `Page ${{currentPage}} of ${{totalPages}}`;
            document.getElementById('prevPage').disabled = currentPage <= 1;
            document.getElementById('nextPage').disabled = currentPage >= totalPages;
        }}

        document.getElementById('prevPage').addEventListener('click', () => {{ currentPage--; filterAndRender(); }});
        document.getElementById('nextPage').addEventListener('click', () => {{ currentPage++; filterAndRender(); }});
        document.getElementById('pageSize').addEventListener('change', () => {{ currentPage = 1; filterAndRender(); }});
        filterAndRender();
    </script>
</body>
</html>"""


def main():
    devices = load_and_validate(CSV_FILE)
    summary = build_summary(devices)
    html_content = generate_html(devices, summary)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"Dashboard generated: {OUTPUT_FILE}")
    print(f"Devices: {len(devices)}")
    for status, count in summary.items():
        print(f"  {status}: {count}")


if __name__ == "__main__":
    main()
