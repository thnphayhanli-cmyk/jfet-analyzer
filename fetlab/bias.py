"""Circuit bias models, physical-root selection and Q-point analysis for Lab 06.

Conventions: ID in mA, voltages in V, resistances in kOhm (1 mA * 1 kOhm = 1 V).
Supported (device, bias) pairs follow the Lab 06 EE01-EE09 matrix. The saturation
solution is found first from the device transfer equation and bias relation. It
is certified only when the calculated VDS satisfies the saturation boundary.
If the saturation candidate falls outside its valid region, an ideal long-channel
triode/ohmic diagnostic root is solved and explicitly reported as NOT certified
under the saturation model (ER-02).
"""
import math

from jfet_transfer import shockley_current
from jfet_selfbias import solve_self_bias
from .validation import ValidationError, real, positive, nonnegative
from .models import (
    DEVICE_LABELS, DEVICE_SHORT, BIAS_LABELS, ALLOWED_PAIRS,
    DEVICE_PARAM_KEYS, CIRCUIT_PARAM_KEYS, OPTIONAL_KEYS,
    validate_device_params, threshold, id_sat, id_total, region,
)

EPS = 1e-9

ASSUMPTIONS = [
    "Ideal long-channel DC square-law model; no channel-length modulation.",
    "Ideal gate current IG = 0, so RG and R1/R2 set voltages without DC gate drop.",
    "IDSS, VP, VT and K are constant; temperature and device tolerances are not modeled.",
    "Ideal resistors and ideal DC voltage sources; DC steady state only.",
    "N-channel enhancement MOSFET: VT > 0; K is in mA/V^2 with ID = K*(VGS - VT)^2.",
    "Depletion MOSFET and JFET: IDSS > 0 and VP = VGS(off) < 0; JFET requires VGS <= 0,",
    "whereas D-MOSFET positive VGS is permitted by the ideal Shockley model.",
]


def _rg(params, default=1000.0):
    if "rg_kohm" in params:
        return positive("RG [kOhm]", params["rg_kohm"])
    return float(default)


def _validate_circuit(device, bias, params):
    c = {
        "vdd_v": positive("VDD [V]", params.get("vdd_v")),
        "rd_kohm": nonnegative("RD [kOhm]", params.get("rd_kohm")),
    }
    if bias == "fixed":
        c["vg_v"] = real("VG [V]", params.get("vg_v"))
        c["rs_kohm"] = 0.0
        c["rg_kohm"] = _rg(params)
    elif bias == "self":
        c["rs_kohm"] = positive("RS [kOhm]", params.get("rs_kohm"))
        c["vg_v"] = 0.0
        c["rg_kohm"] = _rg(params)
    elif bias == "divider":
        r1 = positive("R1 [kOhm]", params.get("r1_kohm"))
        r2 = positive("R2 [kOhm]", params.get("r2_kohm"))
        c["r1_kohm"] = r1
        c["r2_kohm"] = r2
        c["rs_kohm"] = nonnegative("RS [kOhm]", params.get("rs_kohm"))
        c["vg_v"] = c["vdd_v"] * r2 / (r1 + r2)
        c["rg_kohm"] = None
    elif bias == "feedback":
        if device != "emosfet":
            raise ValidationError("Drain-to-Gate Feedback bias is supported only for N-channel E-MOSFET")
        c["rd_kohm"] = positive("RD [kOhm]", params.get("rd_kohm"))
        c["rs_kohm"] = 0.0
        c["rg_kohm"] = _rg(params)
        c["vg_v"] = None
    else:
        raise ValidationError(f"Unknown bias method: {bias!r}")
    return c


def _quadratic_roots(A, B, C):
    """Stable real roots of A*x^2 + B*x + C = 0 (returns [] if no real roots)."""
    if A == 0.0:
        return [] if B == 0.0 else [-C / B]
    disc = B * B - 4.0 * A * C
    if disc < 0.0:
        # Guard tiny negative round-off at a tangent.
        if disc > -1e-12 * max(1.0, abs(B * B), abs(4.0 * A * C)):
            disc = 0.0
        else:
            return []
    if disc == 0.0:
        return [-B / (2.0 * A)]
    s = math.sqrt(disc)
    q = -0.5 * (B + math.copysign(s, B))
    if q == 0.0:
        return [(-B + s) / (2.0 * A), (-B - s) / (2.0 * A)]
    return [q / A, C / q]


def _bisect_root(f, lo, hi, iterations=220):
    """Bracketed bisection on [lo, hi], assuming f(lo) <= 0 <= f(hi)."""
    flo = f(lo)
    fhi = f(hi)
    if flo > 0.0 or fhi < 0.0:
        return None
    a, b, fa = lo, hi, flo
    for _ in range(iterations):
        mid = 0.5 * (a + b)
        fm = f(mid)
        if fm == 0.0:
            return mid
        if fm > 0.0:
            b = mid
        else:
            a, fa = mid, fm
        if b - a <= 1e-14 * max(1.0, abs(mid)):
            break
    return 0.5 * (a + b)


def _piecewise_root(device, p, bias, c):
    """Solve the full ideal piecewise (cutoff/triode/saturation) DC point.

    Returns dict(idq, region_name) or None. Used only as a diagnostic when the
    saturation-region candidate violates VDS >= VGS - threshold.
    """
    vdd = c["vdd_v"]
    rd = c["rd_kohm"]
    rs = c["rs_kohm"]
    vg = c["vg_v"] if bias != "feedback" else 0.0

    if bias == "fixed":
        if rd == 0.0:
            vds = vdd
            vgs = vg
            if device == "jfet" and vgs > 0.0:
                return None
            return {"idq": id_total(device, p, vgs, vds), "region": region(device, p, vgs, vds)}
        id_hi = vdd / rd
        def f(i):
            return i - id_total(device, p, vg, vdd - i * rd)
        root = _bisect_root(f, 0.0, id_hi)
        if root is None:
            return None
        return {"idq": root, "region": region(device, p, vg, vdd - root * rd)}

    if bias in ("self", "divider"):
        rtot = rd + rs
        if rs == 0.0:  # divider with RS = 0 behaves as fixed VG
            if device == "jfet" and vg > 0.0:
                return None
            if rd == 0.0:
                return {"idq": id_total(device, p, vg, vdd), "region": region(device, p, vg, vdd)}
            id_hi = vdd / rd
            def f(i):
                return i - id_total(device, p, vg, vdd - i * rd)
            root = _bisect_root(f, 0.0, id_hi)
            if root is None:
                return None
            return {"idq": root, "region": region(device, p, vg, vdd - root * rd)}
        if rtot <= 0.0:
            return None
        id_hi = vdd / rtot
        id_lo = 0.0
        if device == "jfet" and vg > 0.0:
            id_lo = vg / rs  # VGS = vg - id*rs <= 0 requires id >= vg/rs
            if id_lo > id_hi:
                return None
        def f(i):
            vgs = vg - i * rs
            vds = vdd - i * rtot
            return i - id_total(device, p, vgs, vds)
        root = _bisect_root(f, id_lo, id_hi)
        if root is None:
            return None
        vgs = vg - root * rs
        vds = vdd - root * rtot
        return {"idq": root, "region": region(device, p, vgs, vds)}

    if bias == "feedback":
        if rd <= 0.0:
            return None
        id_hi = vdd / rd
        def f(i):
            v = vdd - i * rd
            return i - id_total(device, p, v, v)
        root = _bisect_root(f, 0.0, id_hi)
        if root is None:
            return None
        v = vdd - root * rd
        return {"idq": root, "region": region(device, p, v, v)}
    return None


def _equation_text(device, p):
    if device in ("jfet", "dmosfet"):
        return (f"Shockley: ID = IDSS·(1 − VGS/VP)²  with IDSS = {p['idss_ma']:g} mA, "
                f"VP = {p['vp_v']:g} V; cutoff for VGS ≤ VP")
    return (f"Threshold square-law: ID = K·(VGS − VT)²  with VT = {p['vt_v']:g} V, "
            f"K = {p['k_ma_v2']:g} mA/V²; cutoff for VGS ≤ VT")


def _bias_text(bias, c):
    if bias == "fixed":
        return f"Fixed Bias (source grounded): VGS = VG = {c['vg_v']:g} V"
    if bias == "self":
        return "Self-Bias (gate referenced to ground via RG, IG ≈ 0): VGS = −ID·RS"
    if bias == "divider":
        return (f"Voltage-Divider Bias: VG = VDD·R2/(R1+R2) = {c['vg_v']:.6g} V; "
                f"VGS = VG − ID·RS")
    return "Drain-to-Gate Feedback (IG ≈ 0 through RG, source grounded): VG ≈ VD, VGS = VD = VDD − ID·RD"


def _build_result(device, bias, p, c, idq, region_name, status, certified,
                  warning=None, shockley_candidate=None, notes=None):
    """Assemble a complete, internally consistent result record."""
    idq = float(idq)
    if abs(idq) < 1e-15:
        idq = 0.0
    vdd = c["vdd_v"]
    rd = c["rd_kohm"]
    rs = c["rs_kohm"]
    vs = idq * rs
    vd = vdd - idq * rd
    if bias == "fixed" or bias == "divider":
        vg_target = c["vg_v"]
    elif bias == "self":
        vg_target = 0.0
    else:  # feedback: gate tied to drain
        vg_target = vd
    vg = vg_target
    vgsq = vg - vs
    vdsq = vd - vs
    thr = threshold(device, p)
    vds_min = vgsq - thr
    margin = vdsq - vds_min
    # Residuals against the piecewise device model and the circuit node equations.
    try:
        i_model = id_total(device, p, vgsq, vdsq) if vdsq >= 0 else None
    except ValidationError:
        i_model = None
    transfer_residual = None if i_model is None else idq - i_model
    bias_residual = vgsq - (vg - vs)
    kvl_residual = vdsq - (vd - vs)
    max_residual = max(abs(x) for x in (bias_residual, kvl_residual) if x is not None)
    if transfer_residual is not None:
        max_residual = max(max_residual, abs(transfer_residual))

    notes = list(notes or [])
    if device == "dmosfet" and vgsq > 0.0:
        notes.append("D-MOSFET is operating with VGS > 0 (enhancement side) within the ideal Shockley model; "
                     "practical gate-voltage limits are not modeled.")
    if device == "jfet":
        notes.append("N-channel JFET gate is assumed reverse-biased (VGS ≤ 0, IG ≈ 0).")
    if device == "emosfet":
        notes.append("N-channel E-MOSFET requires VGS > VT to conduct; K uses the Lab 06 convention ID = K(VGS − VT)².")
    if bias in ("self", "fixed", "feedback") and c.get("rg_kohm") is not None:
        notes.append(f"RG = {c['rg_kohm']:g} kΩ is in the gate path; with ideal IG = 0 it carries no DC drop and does not change the Q-point.")

    if status == "SATURATED":
        status_label = "SATURATED — model valid"
    elif status == "CUTOFF":
        status_label = "CUTOFF — ID = 0"
    else:
        status_label = "OUT OF SATURATION — not certified under the saturation model"

    explanation = [
        f"Device: {DEVICE_LABELS[device]}",
        f"Bias: {BIAS_LABELS[bias]}",
        _equation_text(device, p),
        _bias_text(bias, c),
        f"Node equations: VS = ID·RS = {vs:.6g} V; VD = VDD − ID·RD = {vd:.6g} V; VDS = VD − VS = {vdsq:.6g} V; VG = {vg:.6g} V.",
        f"Region check: VDS = {vdsq:.6g} V, VGS − {'VP' if device != 'emosfet' else 'VT'} = {vds_min:.6g} V → {region_name}.",
    ]
    if warning:
        explanation.append(f"Warning: {warning}")

    return {
        "device_id": device,
        "device_label": DEVICE_LABELS[device],
        "device_short": DEVICE_SHORT[device],
        "bias_id": bias,
        "bias_label": BIAS_LABELS[bias],
        "params": {
            "device": dict(p),
            "circuit": {k: v for k, v in c.items() if k != "rg_kohm" or v is not None},
        },
        "idq_ma": idq,
        "vgsq_v": vgsq,
        "vdsq_v": vdsq,
        "vg_v": vg,
        "vs_v": vs,
        "vd_v": vd,
        "threshold_v": thr,
        "threshold_name": "VP" if device in ("jfet", "dmosfet") else "VT",
        "vds_min_v": vds_min,
        "saturation_margin_v": margin,
        "region": region_name,
        "status": status,
        "status_label": status_label,
        "model_valid": bool(certified),
        "certified": bool(certified),
        "saturation_model_valid": status == "SATURATED",
        "warning": warning,
        "notes": notes,
        "equation": _equation_text(device, p),
        "bias_relation": _bias_text(bias, c),
        "explanation": explanation,
        "residuals": {
            "transfer_ma": transfer_residual,
            "bias_v": bias_residual,
            "kvl_v": kvl_residual,
            "max_abs": max_residual,
        },
        "shockley_candidate": shockley_candidate,
        "visuals_data": {
            "vdd_v": vdd,
            "rd_kohm": rd,
            "rs_kohm": rs,
            "vg_target_v": vg_target,
            "rg_kohm": c.get("rg_kohm"),
            "vgsq_v": vgsq,
            "idq_ma": idq,
            "vdsq_v": vdsq,
        },
        "assumptions": ASSUMPTIONS,
    }


def _cutoff(device, bias, p, c):
    return _build_result(device, bias, p, c, 0.0, "CUTOFF", "CUTOFF", True,
                         notes=["The gate-source voltage is at or below the cutoff threshold, so the device is off (ID = 0)."])


def _saturation_or_fallback(device, bias, p, c, id_saturation, status_if_valid="SATURATED"):
    """Evaluate a saturation candidate; fall back to ideal triode diagnostic if invalid."""
    vdd = c["vdd_v"]
    rd = c["rd_kohm"]
    rs = c["rs_kohm"]
    thr = threshold(device, p)
    vg = c["vg_v"] if bias != "feedback" else None
    if bias == "feedback":
        vgs_c = vdd - id_saturation * rd
        vds_c = vgs_c
    else:
        vgs_c = vg - id_saturation * rs
        vds_c = vdd - id_saturation * (rd + rs)
    if vds_c >= 0.0 and region(device, p, vgs_c, vds_c) == "SATURATION":
        return _build_result(device, bias, p, c, id_saturation, "SATURATION", "SATURATED", True)

    # Candidate violates the saturation-region boundary (or VDS < 0).
    cand = {
        "idq_ma": id_saturation,
        "vgsq_v": vgs_c,
        "vdsq_v": vds_c,
        "vds_min_v": vgs_c - thr,
        "region": region(device, p, vgs_c, vds_c) if vds_c >= 0 else "INVALID",
        "saturated": False,
    }
    piece = _piecewise_root(device, p, bias, c)
    boundary_name = "VGS − VP" if device in ("jfet", "dmosfet") else "VGS − VT"
    if piece is not None:
        idq = piece["idq"]
        region_name = piece["region"]
        warning = (f"The saturation-region (Shockley/square-law) candidate gives VDS = {vds_c:.6g} V, "
                   f"which does not satisfy VDS ≥ {boundary_name}. That saturation model is not valid here. "
                   f"An ideal long-channel triode/ohmic diagnostic solution is shown (region {region_name}); "
                   "it is NOT certified as a saturation-model Q-point.")
        extra = {"source": "triode_diagnostic"} if region_name == "TRIODE" else {"source": "piecewise_diagnostic"}
        res = _build_result(device, bias, p, c, idq, region_name, "OUT_OF_SATURATION", False,
                            warning=warning, shockley_candidate=cand,
                            notes=["The displayed diagnostic operating point uses the ideal triode/ohmic model, not the saturation model."])
        res["diagnostic_source"] = extra["source"]
        return res
    warning = (f"The saturation-region candidate gives VDS = {vds_c:.6g} V, which violates VDS ≥ {boundary_name}; "
               "no consistent ideal triode/ohmic operating point was found in the valid VDS ≥ 0 range.")
    return _build_result(device, bias, p, c, id_saturation, cand["region"] if cand["region"] != "INVALID" else "INVALID",
                         "OUT_OF_SATURATION", False, warning=warning, shockley_candidate=cand)


def _solve_fixed(device, bias, p, c):
    vg = c["vg_v"]
    thr = threshold(device, p)
    vdd = c["vdd_v"]
    rd = c["rd_kohm"]
    if device == "jfet" and vg > 0.0:
        raise ValidationError("N-channel JFET fixed bias requires VG = VGS <= 0 V (gate reverse bias)")
    if vg <= thr:
        return _cutoff(device, bias, p, c)
    id_sat_val = id_sat(device, p, vg)
    return _saturation_or_fallback(device, bias, p, c, id_sat_val)


def _solve_self_or_divider(device, bias, p, c):
    vg = c["vg_v"]
    thr = threshold(device, p)
    vdd = c["vdd_v"]
    rd = c["rd_kohm"]
    rs = c["rs_kohm"]

    # Cutoff check at ID = 0: VGS = VG, VS = 0, VD = VDD.
    if vg <= thr:
        return _cutoff(device, bias, p, c)
    if device == "jfet" and bias == "self":
        # Reuse the repaired Lab 05 JFET self-bias solver for the saturation root.
        id_c, vgs_c = solve_self_bias(p["idss_ma"], p["vp_v"], rs)
        if abs((vg - id_c * rs) - vgs_c) > 1e-9:
            raise ValidationError("internal inconsistency in JFET self-bias solution")
        return _saturation_or_fallback(device, bias, p, c, id_c)

    if rs == 0.0:
        # Divider with RS = 0: VGS = VG (fixed-like), source grounded.
        if device == "jfet" and vg > 0.0:
            raise ValidationError("N-channel JFET divider bias with RS = 0 requires VG = VGS <= 0 V")
        if vg <= thr:
            return _cutoff(device, bias, p, c)
        return _saturation_or_fallback(device, bias, p, c, id_sat(device, p, vg))

    # Saturation-region quadratic in ID.
    if device in ("jfet", "dmosfet"):
        idss = p["idss_ma"]
        vp = p["vp_v"]
        d = vp - vg
        A = idss * (rs / vp) ** 2
        B = 2.0 * idss * rs * d / (vp * vp) - 1.0
        C = idss * (d / vp) ** 2
    else:
        vt = p["vt_v"]
        k = p["k_ma_v2"]
        d = vg - vt
        A = k * rs * rs
        B = -2.0 * k * d * rs - 1.0
        C = k * d * d
    roots = _quadratic_roots(A, B, C)
    valid = []
    for root in roots:
        if not math.isfinite(root) or root <= 0.0:
            continue
        vgs = vg - root * rs
        if device == "jfet":
            ok = (p["vp_v"] + EPS < vgs <= EPS)
        elif device == "dmosfet":
            ok = vgs > p["vp_v"] + EPS
        else:
            ok = vgs > p["vt_v"] + EPS
        if ok:
            valid.append(root)
    if valid:
        id_c = min(valid)
        vgs_c = vg - id_c * rs
        vds_c = vdd - id_c * (rd + rs)
        if vds_c >= 0.0 and region(device, p, vgs_c, vds_c) == "SATURATION":
            return _build_result(device, bias, p, c, id_c, "SATURATION", "SATURATED", True)
        return _saturation_or_fallback(device, bias, p, c, id_c)

    # No saturation root in the valid domain: try the full piecewise model.
    piece = _piecewise_root(device, p, bias, c)
    if piece is not None:
        region_name = piece["region"]
        warning = ("No saturation-region root in the valid device domain; "
                   "an ideal triode/ohmic diagnostic solution is shown and is not certified under the saturation model.")
        res = _build_result(device, bias, p, c, piece["idq"], region_name, "OUT_OF_SATURATION", False,
                            warning=warning,
                            notes=["The displayed diagnostic operating point uses the ideal triode/ohmic model."])
        res["diagnostic_source"] = "triode_diagnostic"
        return res
    raise ValidationError("No physical operating point exists for these parameters in the valid device domain")


def _solve_feedback(device, p, c):
    vt = p["vt_v"]
    k = p["k_ma_v2"]
    vdd = c["vdd_v"]
    rd = c["rd_kohm"]
    if vdd <= vt:
        return _cutoff(device, "feedback", p, c)
    A = k * rd * rd
    B = -2.0 * k * rd * (vdd - vt) - 1.0
    C = k * (vdd - vt) ** 2
    roots = _quadratic_roots(A, B, C)
    valid = []
    for root in roots:
        if not math.isfinite(root) or root <= 0.0:
            continue
        vgs = vdd - root * rd
        if vgs > vt + EPS:
            valid.append(root)
    if valid:
        id_c = min(valid)
        return _saturation_or_fallback(device, "feedback", p, c, id_c)
    piece = _piecewise_root(device, p, "feedback", c)
    if piece is not None:
        return _build_result(device, "feedback", p, c, piece["idq"], piece["region"], "OUT_OF_SATURATION", False,
                             warning="No saturation-region feedback root; ideal triode diagnostic shown, not certified.")
    raise ValidationError("No physical feedback-bias operating point exists for these parameters")


def analyze(device, bias, params):
    """Validate inputs and return the complete Lab 06 result dictionary.

    Raises ValidationError(ValueError) for unsupported combinations, missing or
    non-finite parameters, or physically impossible bias conditions.
    """
    if device not in DEVICE_LABELS:
        raise ValidationError(f"Unknown FET device type: {device!r}. Supported: jfet, dmosfet, emosfet")
    if bias not in BIAS_LABELS:
        raise ValidationError(f"Unknown bias method: {bias!r}. Supported: fixed, self, divider, feedback")
    if (device, bias) not in ALLOWED_PAIRS:
        supported = ", ".join(sorted(f"{d}/{b}" for d, b in ALLOWED_PAIRS))
        raise ValidationError(f"Unsupported device/bias combination: {device}/{bias}. Supported combinations: {supported}")
    if not isinstance(params, dict):
        raise ValidationError("parameters must be a JSON object")

    allowed = (set(DEVICE_PARAM_KEYS[device]) | set(CIRCUIT_PARAM_KEYS[(device, bias)])
               | set(OPTIONAL_KEYS.get((device, bias), ())))
    extra = sorted(set(params) - allowed)
    if extra:
        raise ValidationError("Unused parameter(s) for this device/bias: " + ", ".join(extra))

    p = validate_device_params(device, params)
    c = _validate_circuit(device, bias, params)

    if bias == "fixed":
        result = _solve_fixed(device, bias, p, c)
    elif bias in ("self", "divider"):
        result = _solve_self_or_divider(device, bias, p, c)
    else:
        result = _solve_feedback(device, p, c)

    if device == "jfet" and result["vgsq_v"] > 1e-9:
        raise ValidationError("N-channel JFET result violates VGS <= 0 V; gate reverse bias is required")
    # Attach visual/schematic data from the separate visualization layer.
    from .visuals import build_visuals
    visuals = build_visuals(device, bias, p, c, result)
    result["visuals"] = visuals["plots"]
    result["schematic_svg"] = visuals["schematic_svg"]
    # Internal-only keys need not be exposed twice.
    result.pop("visuals_data", None)
    return result
