"""SVG visualization layer for Lab 06 (independent of the numerical solvers).

build_visuals(device, bias, params, circuit, result) returns:
  * plots: three SVG charts (Transfer + Bias line, DC Load line, Drain regions)
  * schematic_svg: a circuit schematic matching the selected device and bias

All charts use the actual computed Q-point and circuit parameters; no fabricated
data is ever substituted.  Rendering is pure string/SVG generation so the Web
UI and tests do not need a plotting backend.
"""
import html
import math

from .models import threshold, id_sat, id_total, transfer_range

# ----------------------------------------------------------------------------
# Formatting / scales
# ----------------------------------------------------------------------------

_CHART_W = 680
_CHART_H = 430


def _fmt(x, digits=4):
    if x is None:
        return "—"
    try:
        x = float(x)
    except (TypeError, ValueError):
        return str(x)
    if not math.isfinite(x):
        return str(x)
    if x == 0.0:
        return "0"
    ax = abs(x)
    if ax >= 1e5 or ax < 1e-3:
        return f"{x:.{digits}g}"
    s = f"{x:.{digits}g}"
    return s


def _nice_ticks(lo, hi, target=7):
    span = hi - lo
    if span <= 0 or not math.isfinite(span):
        return [lo, hi]
    raw = span / target
    mag = 10.0 ** math.floor(math.log10(raw))
    step = mag * 10.0
    for m in (1.0, 2.0, 2.5, 5.0, 10.0):
        if span / (m * mag) <= target + 2:
            step = m * mag
            break
    start = math.ceil((lo - 1e-12 * max(1.0, abs(lo))) / step) * step
    ticks = []
    t = start
    limit = hi + 1e-9 * max(1.0, abs(hi))
    guard = 0
    while t <= limit and guard < 100:
        ticks.append(0.0 if abs(t) < 1e-12 else t)
        t += step
        guard += 1
    if len(ticks) < 2:
        ticks = [lo, hi]
    return ticks


def _clip_segment(x0, y0, x1, y1, xmin, xmax, ymin, ymax):
    """Liang-Barsky clip of a segment to an axis-aligned rectangle."""
    dx = x1 - x0
    dy = y1 - y0
    p = [-dx, dx, -dy, dy]
    q = [x0 - xmin, xmax - x0, y0 - ymin, ymax - y0]
    u1, u2 = 0.0, 1.0
    for pi, qi in zip(p, q):
        if pi == 0.0:
            if qi < 0.0:
                return None
        else:
            r = qi / pi
            if pi < 0.0:
                if r > u2:
                    return None
                if r > u1:
                    u1 = r
            else:
                if r < u1:
                    return None
                if r < u2:
                    u2 = r
    return (x0 + u1 * dx, y0 + u1 * dy, x0 + u2 * dx, y0 + u2 * dy)


def _esc(text):
    return html.escape(str(text), quote=True)


# ----------------------------------------------------------------------------
# Generic SVG line chart
# ----------------------------------------------------------------------------

def _line_chart(key, title, xlabel, ylabel, series, markers, xlim, ylim,
                x_ticks=None, y_ticks=None):
    W, H = _CHART_W, _CHART_H
    left, right, bottom = 72, 24, 58
    title_y = 25
    legend_x = left + 4
    legend_start_y = 45
    legend_row_h = 17
    max_legend_w = W - left - right - 8
    # Wrap legend entries into rows.
    rows = [[]]
    row_w = 0.0
    for s in series:
        if s["name"].startswith("_"):
            continue
        w = 24 + 6.6 * len(s["name"]) + 14
        if rows[-1] and row_w + w > max_legend_w:
            rows.append([])
            row_w = 0.0
        rows[-1].append(s)
        row_w += w
    nrows = len(rows)
    top = 58 + (nrows - 1) * legend_row_h
    pw = W - left - right
    ph = H - top - bottom
    if y_ticks is None:
        y_ticks = _nice_ticks(ylim[0], ylim[1])
    if x_ticks is None:
        x_ticks = _nice_ticks(xlim[0], xlim[1])

    def sx(x):
        return left + (x - xlim[0]) / (xlim[1] - xlim[0]) * pw

    def sy(y):
        return top + ph - (y - ylim[0]) / (ylim[1] - ylim[0]) * ph

    out = []
    out.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'role="img" aria-label="{_esc(title)}" data-chart="{key}" '
        f'font-family="Segoe UI, Arial, sans-serif">'
    )
    out.append(f'<rect x="0" y="0" width="{W}" height="{H}" rx="10" fill="#ffffff"/>')
    out.append(f'<text x="{W / 2:.1f}" y="{title_y}" text-anchor="middle" '
               f'font-size="16" font-weight="700" fill="#0f172a">{_esc(title)}</text>')

    # Legend
    for ri, row in enumerate(rows):
        ly = legend_start_y + ri * legend_row_h
        lx = legend_x
        for s in row:
            out.append(f'<line x1="{lx:.1f}" y1="{ly - 4:.1f}" x2="{lx + 20:.1f}" y2="{ly - 4:.1f}" '
                       f'stroke="{s["color"]}" stroke-width="{s.get("width", 2.2)}" '
                       f'stroke-dasharray="{s.get("dash", "")}" stroke-linecap="round"/>')
            if s.get("marker"):
                out.append(f'<circle cx="{lx + 10:.1f}" cy="{ly - 4:.1f}" r="4" fill="{s["color"]}" stroke="#ffffff" stroke-width="1.2"/>')
            out.append(f'<text x="{lx + 25:.1f}" y="{ly:.1f}" font-size="11.5" fill="#334155">{_esc(s["name"])}</text>')
            lx += 24 + 6.6 * len(s["name"]) + 14

    # Plot background and grid
    out.append(f'<rect x="{left}" y="{top}" width="{pw}" height="{ph}" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>')
    for t in y_ticks:
        if ylim[0] - 1e-12 <= t <= ylim[1] + 1e-12:
            y = sy(t)
            out.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + pw}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
            out.append(f'<line x1="{left - 4}" y1="{y:.1f}" x2="{left}" y2="{y:.1f}" stroke="#334155" stroke-width="1.2"/>')
            out.append(f'<text x="{left - 8}" y="{y + 4:.1f}" text-anchor="end" font-size="11" fill="#334155">{_esc(_fmt(t))}</text>')
    for t in x_ticks:
        if xlim[0] - 1e-12 <= t <= xlim[1] + 1e-12:
            x = sx(t)
            out.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + ph}" stroke="#e2e8f0" stroke-width="1"/>')
            out.append(f'<line x1="{x:.1f}" y1="{top + ph}" x2="{x:.1f}" y2="{top + ph + 4}" stroke="#334155" stroke-width="1.2"/>')
            out.append(f'<text x="{x:.1f}" y="{top + ph + 18}" text-anchor="middle" font-size="11" fill="#334155">{_esc(_fmt(t))}</text>')
    out.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + ph}" stroke="#334155" stroke-width="1.5"/>')
    out.append(f'<line x1="{left}" y1="{top + ph}" x2="{left + pw}" y2="{top + ph}" stroke="#334155" stroke-width="1.5"/>')
    out.append(f'<text x="{left + pw / 2:.1f}" y="{H - 16}" text-anchor="middle" font-size="13" font-weight="600" fill="#0f172a">{_esc(xlabel)}</text>')
    out.append(f'<text x="18" y="{top + ph / 2:.1f}" text-anchor="middle" font-size="13" font-weight="600" fill="#0f172a" '
               f'transform="rotate(-90 18 {top + ph / 2:.1f})">{_esc(ylabel)}</text>')

    # Series
    for s in series:
        pts = s["points"]
        if not pts:
            continue
        coords = " ".join(f"{sx(x):.2f},{sy(y):.2f}" for x, y in pts)
        dash = f' stroke-dasharray="{s["dash"]}"' if s.get("dash") else ""
        out.append(f'<polyline fill="none" stroke="{s["color"]}" stroke-width="{s.get("width", 2.2)}" '
                   f'stroke-linejoin="round" stroke-linecap="round"{dash} points="{coords}"/>')

    # Markers
    for m in markers:
        x, y = m["x"], m["y"]
        if not (xlim[0] <= x <= xlim[1] and ylim[0] <= y <= ylim[1]):
            continue
        px, py = sx(x), sy(y)
        out.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="6" fill="{m.get("color", "#dc2626")}" stroke="#ffffff" stroke-width="2"/>')
        if m.get("label"):
            anchor = "end" if px > left + pw * 0.68 else "start"
            tx = px - 10 if anchor == "end" else px + 10
            ty = py - 10
            if ty < top + 16:
                ty = py + 20
            out.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anchor}" font-size="12" font-weight="700" '
                       f'fill="#b91c1c" stroke="#ffffff" stroke-width="3.5" paint-order="stroke">{_esc(m["label"])}</text>')
    out.append("</svg>")
    return "".join(out)


# ----------------------------------------------------------------------------
# Transfer characteristic + bias line
# ----------------------------------------------------------------------------

def _bias_line_funcs(bias, c):
    """Return (is_vertical, x_or_slope) helpers for the VGS-ID bias line."""
    if bias == "fixed":
        return True, c["vg_v"]
    if bias == "self":
        rs = c["rs_kohm"]
        return False, lambda vgs: -vgs / rs
    if bias == "divider":
        if c["rs_kohm"] == 0.0:
            return True, c["vg_v"]
        rs, vg = c["rs_kohm"], c["vg_v"]
        return False, lambda vgs: (vg - vgs) / rs
    rd, vdd = c["rd_kohm"], c["vdd_v"]
    return False, lambda vgs: (vdd - vgs) / rd


def _bias_line_name(bias, c):
    if bias == "fixed":
        return f"Bias line: VGS = VG = {_fmt(c['vg_v'])} V"
    if bias == "self":
        return f"Bias line: VGS = -ID*RS  (RS = {_fmt(c['rs_kohm'])} kOhm)"
    if bias == "divider":
        if c["rs_kohm"] == 0.0:
            return f"Bias line: VGS = VG = {_fmt(c['vg_v'])} V  (RS = 0)"
        return f"Bias line: VGS = VG - ID*RS  (VG = {_fmt(c['vg_v'])} V, RS = {_fmt(c['rs_kohm'])} kOhm)"
    return f"Bias line: VGS = VD = VDD - ID*RD  (RD = {_fmt(c['rd_kohm'])} kOhm)"


def _transfer_plot(device, bias, p, c, result):
    thr = threshold(device, p)
    vgsq = result["vgsq_v"]
    idq = result["idq_ma"]
    vg_target = c["vg_v"] if bias != "feedback" else None
    lo, hi = transfer_range(device, p, q_vgs=vgsq, anchor_vgs=vg_target)

    # Extend range for cutoff points that sit outside the normal transfer range.
    if vgsq < lo:
        lo = vgsq - 0.05 * max(1.0, abs(vgsq), abs(hi - lo) or 1.0)
    if vgsq > hi:
        hi = vgsq + 0.05 * max(1.0, abs(vgsq), abs(hi - lo) or 1.0)
    if vg_target is not None and device != "jfet":
        if vg_target < lo:
            lo = vg_target - 0.05 * max(1.0, abs(hi - lo) or 1.0)
        if vg_target > hi:
            hi = vg_target + 0.05 * max(1.0, abs(hi - lo) or 1.0)
    if hi <= lo:
        hi = lo + 1.0

    n = 241
    curve = []
    for i in range(n):
        v = lo + (hi - lo) * i / (n - 1)
        curve.append((v, id_sat(device, p, v)))

    ymax = max(max((y for _, y in curve), default=0.0), idq, 1e-3) * 1.12
    vertical, target = _bias_line_funcs(bias, c)
    bias_pts = []
    if vertical:
        if lo <= target <= hi:
            bias_pts = [(target, 0.0), (target, ymax)]
    else:
        y_lo, y_hi = target(lo), target(hi)
        clipped = _clip_segment(lo, y_lo, hi, y_hi, lo, hi, 0.0, ymax)
        if clipped is not None:
            bias_pts = [(clipped[0], clipped[1]), (clipped[2], clipped[3])]

    device_label = {"jfet": "JFET Shockley", "dmosfet": "D-MOSFET Shockley",
                    "emosfet": "E-MOSFET square-law"}[device]
    series = [
        {"name": f"Device transfer ({device_label})", "color": "#1d4ed8", "width": 2.8, "points": curve},
        {"name": _bias_line_name(bias, c), "color": "#d97706", "width": 2.6, "points": bias_pts},
    ]
    markers = [{"x": vgsq, "y": idq, "label": f"Q ({_fmt(vgsq)} V, {_fmt(idq)} mA)", "color": "#dc2626"}]
    title = (f"Transfer Characteristic & Bias Line — {result['device_short']} / "
             f"{result['bias_label']}")
    return _line_chart("transfer", title, "VGS (V)", "ID (mA)", series, markers,
                       (lo, hi), (0.0, ymax))


# ----------------------------------------------------------------------------
# DC Drain load line
# ----------------------------------------------------------------------------

def _load_line_plot(device, bias, p, c, result):
    vdd, rd, rs = c["vdd_v"], c["rd_kohm"], c["rs_kohm"]
    vdsq, idq = result["vdsq_v"], result["idq_ma"]
    rtot = rd + rs
    xmax = max(vdd * 1.04, vdsq * 1.08, 1e-3)
    if rtot > 0:
        ishort = vdd / rtot
        ymax = max(ishort, idq, 1e-3) * 1.14
        line = [(vdd, 0.0), (0.0, ishort)]
        line_name = f"DC load line: ID = (VDD - VDS)/(RD + RS) = ({_fmt(vdd)} - VDS)/{_fmt(rtot)}"
    else:
        ymax = max(idq, 1e-3) * 1.2
        line = [(vdd, 0.0), (vdd, ymax)]
        line_name = "DC load line: VDS = VDD (RD + RS = 0)"
    series = [{"name": line_name, "color": "#15803d", "width": 2.8, "points": line}]
    markers = [{"x": vdsq, "y": idq, "label": f"Q ({_fmt(vdsq)} V, {_fmt(idq)} mA)", "color": "#dc2626"}]
    title = (f"DC Drain Load Line — {result['device_short']} / {result['bias_label']}")
    return _line_chart("loadline", title, "VDS (V)", "ID (mA)", series, markers,
                       (0.0, xmax), (0.0, ymax))


# ----------------------------------------------------------------------------
# Drain (output) characteristics + operating-region boundary + Q
# ----------------------------------------------------------------------------

def _drain_vgs_candidates(device, p, result, lo_t, hi_t):
    thr = threshold(device, p)
    vgsq = result["vgsq_v"]
    cands = []
    if device == "jfet":
        cands = [0.0, 0.25 * thr, 0.5 * thr, 0.75 * thr, 0.95 * thr]
        cands.append(vgsq if thr < vgsq <= 0.0 else thr)
    else:
        span = hi_t - thr
        if span <= 0:
            span = 1.0
        if device == "dmosfet":
            cands = [thr + span * f for f in (0.2, 0.4, 0.6, 0.8, 1.0)]
        else:
            cands = [thr, thr + span * 0.25, thr + span * 0.5, thr + span * 0.75, hi_t]
        cands.append(vgsq if vgsq > thr else thr)
    # Filter invalid JFET positive VGS and de-duplicate.
    out = []
    for v in cands:
        if device == "jfet" and v > 0.0:
            continue
        if not any(abs(v - u) < 1e-9 for u in out):
            out.append(v)
    # Put the Q-point's VGS last so its curve is drawn on top.
    qv = vgsq if (device != "jfet" or vgsq <= 0.0) and vgsq > thr else thr
    out = [v for v in out if abs(v - qv) >= 1e-9] + [qv]
    return out


def _drain_plot(device, bias, p, c, result):
    vdd, rd, rs = c["vdd_v"], c["rd_kohm"], c["rs_kohm"]
    thr = threshold(device, p)
    vdsq, idq, vgsq = result["vdsq_v"], result["idq_ma"], result["vgsq_v"]
    xmax = max(vdd * 1.05, vdsq * 1.1, 1.0)
    lo_t, hi_t = transfer_range(device, p, q_vgs=vgsq,
                                anchor_vgs=c["vg_v"] if bias != "feedback" else None)
    vgs_values = _drain_vgs_candidates(device, p, result, lo_t, hi_t)

    curves = []
    ymax = max(idq, 1e-3)
    n = 161
    for vgs in vgs_values:
        pts = []
        for i in range(n):
            vds = xmax * i / (n - 1)
            try:
                cur = id_total(device, p, vgs, vds)
            except Exception:
                cur = 0.0
            pts.append((vds, cur))
            if math.isfinite(cur):
                ymax = max(ymax, cur)
        curves.append((vgs, pts))

    # Pinch-off locus VDS = VGS - threshold, ID = saturation current.
    max_vgs_for_boundary = max(vgs_values) if vgs_values else thr
    boundary = []
    if max_vgs_for_boundary > thr:
        for i in range(1, 121):
            v = thr + (max_vgs_for_boundary - thr) * i / 120.0
            vds_b = v - thr
            if vds_b > xmax:
                break
            boundary.append((vds_b, id_sat(device, p, v)))

    ymax *= 1.14
    # Individual gray curves (Q curve highlighted and drawn last); the legend
    # entry is a draw-less legend, _curve_names are hidden from the legend.
    series = [{"name": "Drain characteristics ID(VDS), VGS stepped", "color": "#64748b", "width": 1.6,
               "points": []}]
    for vgs, pts in curves[:-1]:
        series.append({"name": "_curve", "color": "#94a3b8", "width": 1.4, "points": pts})
    if curves:
        series.append({"name": "_qcurve", "color": "#1d4ed8", "width": 2.6, "points": curves[-1][1]})
    series.append({"name": "Pinch-off locus: VDS = VGS - VP/VT", "color": "#7c3aed", "width": 2.0,
                   "dash": "6 4", "points": boundary})
    rtot = rd + rs
    if rtot > 0:
        load = [(vdd, 0.0), (0.0, min(vdd / rtot, ymax * 1.5))]
        series.append({"name": "DC load line", "color": "#15803d", "width": 2.2, "dash": "2 3", "points": load})
    markers = [{"x": vdsq, "y": idq, "label": f"Q ({_fmt(vdsq)} V, {_fmt(idq)} mA) — {result['region']}",
                "color": "#dc2626"}]
    title = f"Drain Characteristics & Operating Regions — {result['device_short']} / {result['bias_label']}"
    return _line_chart("drain", title, "VDS (V)", "ID (mA)", series, markers,
                       (0.0, xmax), (0.0, ymax))


# ----------------------------------------------------------------------------
# Schematic SVG
# ----------------------------------------------------------------------------

def _resistor_v(x, y1, y2, label, label_side="right", color="#334155"):
    """Vertical resistor between y1 and y2 at x; zig-zag plus label."""
    n = 8
    h = (y2 - y1) / n
    pts = [f"{x:.1f},{y1:.1f}"]
    for i in range(n):
        yy = y1 + h * (i + 0.5)
        xx = x + (9 if i % 2 == 0 else -9)
        pts.append(f"{xx:.1f},{yy:.1f}")
    pts.append(f"{x:.1f},{y2:.1f}")
    out = (f'<polyline points="{" ".join(pts)}" fill="none" stroke="{color}" '
           f'stroke-width="2" stroke-linejoin="round"/>')
    lx = x + 15 if label_side == "right" else x - 15
    anchor = "start" if label_side == "right" else "end"
    out += (f'<text x="{lx:.1f}" y="{(y1 + y2) / 2 + 4:.1f}" text-anchor="{anchor}" '
            f'font-size="12.5" fill="#0f172a">{_esc(label)}</text>')
    return out


def _ground(x, y, color="#334155"):
    return (f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y + 8}" stroke="{color}" stroke-width="2"/>'
            f'<line x1="{x - 13}" y1="{y + 8}" x2="{x + 13}" y2="{y + 8}" stroke="{color}" stroke-width="2.4"/>'
            f'<line x1="{x - 8}" y1="{y + 14}" x2="{x + 8}" y2="{y + 14}" stroke="{color}" stroke-width="2"/>'
            f'<line x1="{x - 4}" y1="{y + 20}" x2="{x + 4}" y2="{y + 20}" stroke="{color}" stroke-width="2"/>')


def _wire(points, color="#1e293b", width=2.0):
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"/>'


def _dot(x, y, color="#1e293b"):
    return f'<circle cx="{x}" cy="{y}" r="3.2" fill="{color}"/>'


def _source_v(x, yc, label, value, polarity=0):
    """Circle DC source with optional +/- polarity (top/bottom)."""
    out = [f'<circle cx="{x:.1f}" cy="{yc:.1f}" r="15" fill="#ffffff" stroke="#1e293b" stroke-width="2"/>']
    if polarity > 0:
        out.append(f'<text x="{x:.1f}" y="{yc - 2:.1f}" text-anchor="middle" font-size="13" font-weight="700" fill="#1e293b">+</text>')
        out.append(f'<text x="{x:.1f}" y="{yc + 12:.1f}" text-anchor="middle" font-size="13" font-weight="700" fill="#1e293b">-</text>')
    elif polarity < 0:
        out.append(f'<text x="{x:.1f}" y="{yc - 2:.1f}" text-anchor="middle" font-size="13" font-weight="700" fill="#1e293b">-</text>')
        out.append(f'<text x="{x:.1f}" y="{yc + 12:.1f}" text-anchor="middle" font-size="13" font-weight="700" fill="#1e293b">+</text>')
    out.append(f'<text x="{x + 22:.1f}" y="{yc - 2:.1f}" font-size="12.5" fill="#0f172a">{_esc(label)}</text>')
    out.append(f'<text x="{x + 22:.1f}" y="{yc + 14:.1f}" font-size="12.5" fill="#475569">{_esc(value)}</text>')
    return "".join(out)


def _device_symbol(device):
    """Draw the FET symbol with its gate pin at (220,178), drain (260,140), source (260,212)."""
    out = []
    # Leads (drawn first)
    out.append(_wire([(260, 140), (260, 150)]))
    out.append(_wire([(260, 200), (260, 212)]))
    out.append(_wire([(220, 178), (236, 178)]))
    if device == "jfet":
        # Continuous channel line and inward gate arrow (N-channel JFET).
        out.append(f'<line x1="260" y1="150" x2="260" y2="200" stroke="#0f172a" stroke-width="3.4" stroke-linecap="round"/>')
        out.append(_wire([(236, 178), (250, 178)]))
        out.append(f'<polygon points="262,178 249,171 249,185" fill="#0f172a"/>')
    elif device == "dmosfet":
        # Continuous channel (normally on) + insulated gate plate + body arrow inward.
        out.append(f'<line x1="260" y1="150" x2="260" y2="200" stroke="#0f172a" stroke-width="3.4" stroke-linecap="round"/>')
        out.append(f'<line x1="245" y1="155" x2="245" y2="201" stroke="#0f172a" stroke-width="2.4" stroke-linecap="round"/>')
        out.append(_wire([(236, 178), (245, 178)]))
        out.append(_wire([(260, 184), (282, 184), (282, 212), (260, 212)]))
        out.append(f'<polygon points="261,184 274,177 274,191" fill="#0f172a"/>')
        out.append(_dot(260, 212))
    else:
        # Broken channel (three segments, normally off) + insulated gate + body arrow inward.
        for y1, y2 in ((150, 160), (168, 188), (196, 200)):
            out.append(f'<line x1="260" y1="{y1}" x2="260" y2="{y2}" stroke="#0f172a" stroke-width="3.4" stroke-linecap="round"/>')
        out.append(f'<line x1="245" y1="155" x2="245" y2="201" stroke="#0f172a" stroke-width="2.4" stroke-linecap="round"/>')
        out.append(_wire([(236, 178), (245, 178)]))
        out.append(_wire([(260, 184), (282, 184), (282, 212), (260, 212)]))
        out.append(f'<polygon points="261,184 274,177 274,191" fill="#0f172a"/>')
        out.append(_dot(260, 212))
    return "".join(out)


def _schematic(device, bias, p, c, result):
    W, H = 600, 380
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
           f'aria-label="Circuit schematic — {_esc(result["device_label"])}, {_esc(result["bias_label"])}" '
           f'data-schematic="{device}-{bias}" font-family="Segoe UI, Arial, sans-serif">']
    out.append(f'<rect x="0" y="0" width="{W}" height="{H}" rx="10" fill="#ffffff"/>')
    out.append(f'<text x="20" y="24" font-size="15" font-weight="700" fill="#0f172a">'
               f'{_esc(result["device_label"])} — {_esc(result["bias_label"])}</text>')

    # VDD rail and RD
    out.append(_wire([(400, 45), (260, 45)]))
    out.append(f'<circle cx="400" cy="45" r="5" fill="#ffffff" stroke="#1e293b" stroke-width="2"/>')
    out.append(f'<text x="400" y="31" text-anchor="middle" font-size="12.5" font-weight="600" fill="#0f172a">'
               f'VDD = {_esc(_fmt(c["vdd_v"]))} V</text>')
    out.append(_resistor_v(260, 53, 93, f'RD = {_fmt(c["rd_kohm"])} kOhm', "right"))
    out.append(_wire([(260, 45), (260, 53)]))
    out.append(_wire([(260, 93), (260, 140)]))

    # Device symbol
    out.append(_device_symbol(device))

    # Bias-specific wiring
    if bias == "fixed":
        out.append(_wire([(260, 212), (260, 262)]))
        out.append(_ground(260, 262))
        out.append(_wire([(220, 178), (140, 178), (140, 224)]))
        vg = c["vg_v"]
        pol = 1 if vg > 0 else (-1 if vg < 0 else 0)
        out.append(_source_v(140, 239, "VG (gate to ground)", f"{_fmt(vg)} V", pol))
        out.append(_wire([(140, 254), (140, 286)]))
        out.append(_ground(140, 286))
    elif bias == "feedback":
        out.append(_wire([(260, 212), (260, 262)]))
        out.append(_ground(260, 262))
        out.append(_wire([(220, 178), (145, 178)]))
        # RG between gate node and drain node
        out.append(_wire([(145, 178), (145, 165)]))
        out.append(_resistor_v(145, 123, 165, f'RG = {_fmt(c["rg_kohm"])} kOhm', "left"))
        out.append(_wire([(145, 123), (145, 108), (260, 108)]))
        out.append(_dot(260, 108))
        out.append(f'<text x="176" y="128" font-size="11.5" fill="#475569">IG ≈ 0 → VG = VD</text>')
    elif bias == "self":
        out.append(_wire([(260, 212), (260, 224)]))
        out.append(_resistor_v(260, 224, 262, f'RS = {_fmt(c["rs_kohm"])} kOhm', "right"))
        out.append(_wire([(260, 262), (260, 282)]))
        out.append(_ground(260, 282))
        out.append(_wire([(220, 178), (140, 178), (140, 190)]))
        out.append(_resistor_v(140, 190, 232, f'RG = {_fmt(c["rg_kohm"])} kOhm', "left"))
        out.append(_wire([(140, 232), (140, 270)]))
        out.append(_ground(140, 270))
        out.append(f'<text x="154" y="164" font-size="11.5" fill="#475569">IG ≈ 0 → VG = 0 V</text>')
    else:  # divider
        # R1 from VDD rail down to gate node; R2 from gate node to ground.
        out.append(_wire([(260, 45), (145, 45)]))
        out.append(_dot(145, 45))
        out.append(_wire([(145, 45), (145, 58)]))
        out.append(_resistor_v(145, 58, 100, f'R1 = {_fmt(c["r1_kohm"])} kOhm', "left"))
        out.append(_wire([(145, 100), (145, 178)]))
        out.append(_dot(145, 178))
        out.append(_wire([(220, 178), (145, 178)]))
        out.append(_wire([(145, 178), (145, 196)]))
        out.append(_resistor_v(145, 196, 238, f'R2 = {_fmt(c["r2_kohm"])} kOhm', "left"))
        out.append(_wire([(145, 238), (145, 286)]))
        out.append(_ground(145, 286))
        # Source path
        out.append(_wire([(260, 212), (260, 224)]))
        if c["rs_kohm"] > 0:
            out.append(_resistor_v(260, 224, 262, f'RS = {_fmt(c["rs_kohm"])} kOhm', "right"))
            out.append(_wire([(260, 262), (260, 282)]))
            out.append(_ground(260, 282))
        else:
            out.append(_wire([(260, 224), (260, 262)]))
            out.append(_ground(260, 262))

    # Pin labels and node voltages (measured to ground)
    out.append(f'<text x="268" y="136" font-size="12" font-weight="700" fill="#1e293b">D</text>')
    out.append(f'<text x="268" y="228" font-size="12" font-weight="700" fill="#1e293b">S</text>')
    out.append(f'<text x="208" y="170" font-size="12" font-weight="700" fill="#1e293b">G</text>')
    node_x = 316
    out.append(f'<text x="{node_x}" y="128" font-size="12" fill="#0f172a">VD = {_esc(_fmt(result["vd_v"]))} V</text>')
    out.append(f'<text x="{node_x}" y="152" font-size="12" fill="#0f172a">VG = {_esc(_fmt(result["vg_v"]))} V</text>')
    out.append(f'<text x="{node_x}" y="176" font-size="12" fill="#0f172a">VS = {_esc(_fmt(result["vs_v"]))} V</text>')
    out.append(f'<text x="{node_x}" y="200" font-size="12" fill="#0f172a">VDS = {_esc(_fmt(result["vdsq_v"]))} V</text>')
    out.append(f'<text x="{node_x}" y="224" font-size="12" fill="#0f172a">VGS = {_esc(_fmt(result["vgsq_v"]))} V</text>')
    out.append(f'<text x="{node_x}" y="248" font-size="12" fill="#0f172a">ID = {_esc(_fmt(result["idq_ma"]))} mA</text>')
    out.append(f'<text x="{node_x}" y="276" font-size="11.5" fill="#64748b">Node voltages are measured</text>')
    out.append(f'<text x="{node_x}" y="292" font-size="11.5" fill="#64748b">relative to ground (0 V).</text>')

    # Symbol legend / caption
    if device == "jfet":
        sym = "Symbol: N-channel JFET — continuous channel, gate arrow points inward."
    elif device == "dmosfet":
        sym = "Symbol: N-channel D-MOSFET — continuous channel (normally on), insulated gate, body tied to source."
    else:
        sym = "Symbol: N-channel E-MOSFET — broken channel (normally off), insulated gate, body tied to source."
    out.append(f'<text x="20" y="340" font-size="11.8" fill="#475569">{_esc(sym)}</text>')
    out.append(f'<text x="20" y="360" font-size="11.8" fill="#475569">'
               f'Bias relation: {_esc(result["bias_relation"])}</text>')
    out.append("</svg>")
    return "".join(out)


# ----------------------------------------------------------------------------
# Public API
# ----------------------------------------------------------------------------

def build_visuals(device, bias, params, circuit, result):
    """Return dict(plots=[three dicts], schematic_svg=str).

    Each plot dict: {"key": "transfer"|"loadline"|"drain", "title": str, "svg": str}.
    """
    p = params
    c = circuit
    transfer = _transfer_plot(device, bias, p, c, result)
    loadline = _load_line_plot(device, bias, p, c, result)
    drain = _drain_plot(device, bias, p, c, result)
    return {
        "plots": [
            {"key": "transfer", "title": f"Transfer Characteristic & Bias Line — {result['device_short']} / {result['bias_label']}", "svg": transfer},
            {"key": "loadline", "title": f"DC Drain Load Line — {result['device_short']} / {result['bias_label']}", "svg": loadline},
            {"key": "drain", "title": f"Drain Characteristics & Operating Regions — {result['device_short']} / {result['bias_label']}", "svg": drain},
        ],
        "schematic_svg": _schematic(device, bias, p, c, result),
    }
