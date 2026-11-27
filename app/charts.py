"""Server-rendered SVG charts for the monitoring dashboard.

Why server-side SVG: the Content-Security-Policy only allows scripts from our
own origin, so no chart CDN is possible, and SVG keeps charts crisp and
accessible (role="img" + <title>, plus the event table as the table view).

Mark specs follow the data-viz guide: thin bars with 4px rounded data ends
anchored to the baseline, a 2px surface gap between stacked segments, a
recessive grid, and a hover tooltip on every mark (data-tip -> app.js).
All label text is escaped with markupsafe.
"""
from datetime import datetime, timedelta, timezone

from markupsafe import Markup, escape

BLOCKED_TYPES = {"LOGIN_FAILED", "ACCOUNT_LOCKED", "LOGIN_BLOCKED_LOCKED", "TAMPERING_DETECTED",
                 "CSRF_REJECTED", "RATE_LIMITED", "ACCESS_DENIED", "PASSWORD_CHANGE_FAILED",
                 "REGISTER_REJECTED"}


def _nice_max(v: int) -> int:
    if v <= 4:
        return 4
    for step in (5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 2500, 5000, 10000):
        if v <= step * 4:
            return step * 4
    return v


def _bar_path(x, y, w, h, r=4, round_top=True):
    """Rectangle whose top corners are rounded (the data end); bottom is square
    so the bar stays anchored to the baseline / segment below."""
    if h <= 0:
        return ""
    r = min(r, w / 2, h) if round_top else 0
    return (f"M{x:.1f},{y + h:.1f} V{y + r:.1f} Q{x:.1f},{y:.1f} {x + r:.1f},{y:.1f} "
            f"H{x + w - r:.1f} Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f} V{y + h:.1f} Z")


def hourly_activity_chart(rows, hours: int = 24) -> Markup:
    """Stacked columns: allowed activity (series 1) vs blocked/failed (series 2)."""
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    buckets = [(now - timedelta(hours=hours - 1 - i)).strftime("%Y-%m-%dT%H") for i in range(hours)]
    allowed = dict.fromkeys(buckets, 0)
    blocked = dict.fromkeys(buckets, 0)
    for r in rows:
        if r["hour"] in allowed:
            if r["event_type"] in BLOCKED_TYPES:
                blocked[r["hour"]] += r["n"]
            else:
                allowed[r["hour"]] += r["n"]

    W, H, L, R, T, B = 760, 250, 44, 8, 12, 30
    pw, ph = W - L - R, H - T - B
    ymax = _nice_max(max((allowed[b] + blocked[b]) for b in buckets) or 1)
    slot = pw / hours
    bw = max(6.0, slot * 0.56)
    gap = 2  # surface gap between stacked segments
    out = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="hc-title">',
           '<title id="hc-title">Security events per hour, last 24 hours: allowed vs blocked</title>']
    for i in range(5):
        v = ymax * i / 4
        y = T + ph - ph * i / 4
        out.append(f'<line class="grid-line" x1="{L}" x2="{W - R}" y1="{y:.1f}" y2="{y:.1f}"/>')
        out.append(f'<text class="tick" x="{L - 8}" y="{y + 4:.1f}" text-anchor="end">{int(v)}</text>')
    out.append(f'<line class="axis-line" x1="{L}" x2="{W - R}" y1="{T + ph}" y2="{T + ph}"/>')
    for i, b in enumerate(buckets):
        x = L + i * slot + (slot - bw) / 2
        a, k = allowed[b], blocked[b]
        ha = ph * a / ymax
        hk = ph * k / ymax
        base = T + ph
        label = f"{b[11:13]}:00 UTC\nAllowed: {a}\nBlocked: {k}"
        out.append(f'<g class="bar-g" data-tip="{escape(label)}">')
        out.append(f'<rect class="hit" x="{L + i * slot:.1f}" y="{T}" width="{slot:.1f}" height="{ph}"/>')
        if a:
            out.append(f'<path class="s1" d="{_bar_path(x, base - ha, bw, ha, round_top=not k)}"/>')
        if k:
            top = base - ha - (gap if a else 0) - hk
            out.append(f'<path class="s2" d="{_bar_path(x, top, bw, hk)}"/>')
        out.append("</g>")
        if i % 3 == 0:
            out.append(f'<text class="tick" x="{L + i * slot + slot / 2:.1f}" y="{H - 10}" text-anchor="middle">{b[11:13]}:00</text>')
    out.append("</svg>")
    return Markup("".join(out))  # nosec B704 - every interpolated string is escape()d or numeric


def event_type_bars(counts, limit: int = 8) -> Markup:
    """Horizontal bars, one per event type, direct value labels at the bar end.
    Colour = same allowed/blocked encoding as the hourly chart."""
    rows = [(c["event_type"], c["n"]) for c in counts][:limit]
    if not rows:
        return Markup('<p class="empty">No events yet.</p>')  # nosec B704 - constant
    W, row_h, L, R = 760, 30, 190, 56
    H = row_h * len(rows) + 8
    vmax = max(n for _, n in rows) or 1
    pw = W - L - R
    out = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="eb-title">',
           '<title id="eb-title">Total security events by type</title>']
    for i, (t, n) in enumerate(rows):
        y = 4 + i * row_h
        bh = 16
        w = max(2.0, pw * n / vmax)
        cls = "s2" if t in BLOCKED_TYPES else "s1"
        r = min(4, w / 2)
        # rounded data end on the right, square at the baseline (left)
        d = (f"M{L},{y:.1f} H{L + w - r:.1f} Q{L + w:.1f},{y:.1f} {L + w:.1f},{y + r:.1f} "
             f"V{y + bh - r:.1f} Q{L + w:.1f},{y + bh:.1f} {L + w - r:.1f},{y + bh:.1f} H{L} Z")
        tip = f"{t}\n{n:,} events"
        out.append(f'<g class="bar-g" data-tip="{escape(tip)}">')
        out.append(f'<rect class="hit" x="0" y="{y - 6:.1f}" width="{W}" height="{row_h}"/>')
        out.append(f'<text class="cat" x="{L - 10}" y="{y + 12.5:.1f}" text-anchor="end">{escape(t)}</text>')
        out.append(f'<path class="{cls}" d="{d}"/>')
        out.append(f'<text class="val" x="{L + w + 8:.1f}" y="{y + 12.5:.1f}">{n:,}</text>')
        out.append("</g>")
    out.append(f'<line class="axis-line" x1="{L}" x2="{L}" y1="0" y2="{H}"/>')
    out.append("</svg>")
    return Markup("".join(out))  # nosec B704 - every interpolated string is escape()d or numeric
