"""Ideal DC N-channel FET device models for Lab 06.

Models (long-channel, ideal, DC, room-temperature parameters assumed constant):
  * N-JFET:           Shockley saturation, VP < 0, VGS in (VP, 0]; gate reverse-biased (IG=0)
  * N-D-MOSFET:       Shockley saturation, VP < 0, VGS > VP (positive VGS allowed)
  * N-E-MOSFET:       Threshold square-law, VT > 0, K in mA/V^2; cutoff for VGS <= VT
Ohmic/triode regions use the matching long-channel square-law expressions.
All currents are in mA, voltages in V, resistances in kOhm (1 mA * 1 kOhm = 1 V).
"""
import math

from jfet_transfer import shockley_current
from .validation import ValidationError, real, positive, negative, nonnegative

DEVICE_LABELS = {
    "jfet": "N-Channel JFET",
    "dmosfet": "N-Channel Depletion MOSFET (D-MOSFET)",
    "emosfet": "N-Channel Enhancement MOSFET (E-MOSFET)",
}
DEVICE_SHORT = {"jfet": "JFET", "dmosfet": "D-MOSFET", "emosfet": "E-MOSFET"}

BIAS_LABELS = {
    "fixed": "Fixed Bias",
    "self": "Self-Bias",
    "divider": "Voltage-Divider Bias",
    "feedback": "Drain-to-Gate Feedback Bias",
}

ALLOWED_PAIRS = {
    ("jfet", "fixed"), ("jfet", "self"), ("jfet", "divider"),
    ("dmosfet", "fixed"), ("dmosfet", "self"), ("dmosfet", "divider"),
    ("emosfet", "fixed"), ("emosfet", "divider"), ("emosfet", "feedback"),
}

DEVICE_PARAM_KEYS = {
    "jfet": ("idss_ma", "vp_v"),
    "dmosfet": ("idss_ma", "vp_v"),
    "emosfet": ("vt_v", "k_ma_v2"),
}

# Circuit parameter schema per (device, bias). rg_kohm is optional for gate
# resistor paths that carry zero ideal DC gate current.
CIRCUIT_PARAM_KEYS = {
    ("jfet", "fixed"): ("vdd_v", "rd_kohm", "vg_v"),
    ("jfet", "self"): ("vdd_v", "rd_kohm", "rs_kohm"),
    ("jfet", "divider"): ("vdd_v", "rd_kohm", "rs_kohm", "r1_kohm", "r2_kohm"),
    ("dmosfet", "fixed"): ("vdd_v", "rd_kohm", "vg_v"),
    ("dmosfet", "self"): ("vdd_v", "rd_kohm", "rs_kohm"),
    ("dmosfet", "divider"): ("vdd_v", "rd_kohm", "rs_kohm", "r1_kohm", "r2_kohm"),
    ("emosfet", "fixed"): ("vdd_v", "rd_kohm", "vg_v"),
    ("emosfet", "divider"): ("vdd_v", "rd_kohm", "rs_kohm", "r1_kohm", "r2_kohm"),
    ("emosfet", "feedback"): ("vdd_v", "rd_kohm"),
}

OPTIONAL_KEYS = {
    ("jfet", "fixed"): ("rg_kohm",),
    ("jfet", "self"): ("rg_kohm",),
    ("dmosfet", "fixed"): ("rg_kohm",),
    ("dmosfet", "self"): ("rg_kohm",),
    ("emosfet", "fixed"): ("rg_kohm",),
    ("emosfet", "feedback"): ("rg_kohm",),
}


def validate_device_params(device, params):
    """Validate and return the device parameters [mA, V, mA/V^2] for a family."""
    if device not in DEVICE_LABELS:
        raise ValidationError(f"Unknown FET device type: {device!r}")
    if not isinstance(params, dict):
        raise ValidationError("parameters must be a JSON object")
    if device in ("jfet", "dmosfet"):
        idss = positive("IDSS [mA]", params.get("idss_ma"))
        vp = negative("VP = VGS(off) [V]", params.get("vp_v"))
        return {"idss_ma": idss, "vp_v": vp}
    vt = positive("VT [V]", params.get("vt_v"))
    k = positive("K [mA/V^2]", params.get("k_ma_v2"))
    return {"vt_v": vt, "k_ma_v2": k}


def threshold(device, params):
    """Return VP (depletion devices) or VT (enhancement device) in volts."""
    if device in ("jfet", "dmosfet"):
        return float(params["vp_v"])
    if device == "emosfet":
        return float(params["vt_v"])
    raise ValidationError(f"Unknown FET device type: {device!r}")


def _require_finite(vgs, vds=None):
    real("VGS [V]", vgs)
    if vds is not None:
        real("VDS [V]", vds)


def id_sat(device, params, vgs):
    """Saturation-region transfer current [mA]; cutoff returns 0.

    JFET: the gate must not be forward biased, so VGS > 0 is rejected.
    D-MOSFET: VGS can be negative, zero, or positive while VGS > VP.
    E-MOSFET: cutoff for VGS <= VT; square-law for VGS > VT.
    """
    vgs = real("VGS [V]", vgs)
    if device == "jfet":
        if vgs > 0.0:
            raise ValidationError("N-channel JFET VGS must be <= 0 V (gate reverse bias assumption)")
        if vgs <= params["vp_v"]:
            return 0.0
        return shockley_current(params["idss_ma"], params["vp_v"], vgs)
    if device == "dmosfet":
        if vgs <= params["vp_v"]:
            return 0.0
        return shockley_current(params["idss_ma"], params["vp_v"], vgs)
    if device == "emosfet":
        if vgs <= params["vt_v"]:
            return 0.0
        return params["k_ma_v2"] * (vgs - params["vt_v"]) ** 2
    raise ValidationError(f"Unknown FET device type: {device!r}")


def id_total(device, params, vgs, vds):
    """Drain current [mA] in the physically appropriate region for (VGS, VDS).

    Piecewise long-channel ideal model:
      cutoff      : VGS <= threshold (VP or VT) -> 0
      triode      : VDS < VGS - threshold
         JFET/D-MOSFET : 2*IDSS/VP^2 * [(VGS - VP)*VDS - VDS^2/2]
         E-MOSFET      : K * [2*(VGS - VT)*VDS - VDS^2]
      saturation  : VDS >= VGS - threshold -> id_sat()
    VDS < 0 is outside the physical model and raises ValidationError.
    """
    _require_finite(vgs, vds)
    if device == "jfet" and vgs > 0.0:
        raise ValidationError("N-channel JFET VGS must be <= 0 V (gate reverse bias assumption)")
    if device not in DEVICE_LABELS:
        raise ValidationError(f"Unknown FET device type: {device!r}")
    if vds < 0.0:
        raise ValidationError("VDS [V] must be >= 0 V in the ideal FET model")
    thr = threshold(device, params)
    if vgs <= thr:
        return 0.0
    boundary = vgs - thr
    if vds >= boundary:
        return id_sat(device, params, vgs)
    if device in ("jfet", "dmosfet"):
        idss = params["idss_ma"]
        vp = params["vp_v"]
        return (2.0 * idss / (vp ** 2)) * ((vgs - vp) * vds - 0.5 * vds ** 2)
    k = params["k_ma_v2"]
    vt = params["vt_v"]
    return k * (2.0 * (vgs - vt) * vds - vds ** 2)


def region(device, params, vgs, vds):
    """Classify the operating region: CUTOFF, TRIODE, SATURATION, or INVALID."""
    vgs = real("VGS [V]", vgs)
    vds = real("VDS [V]", vds)
    if device not in DEVICE_LABELS:
        raise ValidationError(f"Unknown FET device type: {device!r}")
    if vds < 0.0:
        return "INVALID"
    if device == "jfet" and vgs > 0.0:
        return "INVALID"
    thr = threshold(device, params)
    if vgs <= thr:
        return "CUTOFF"
    if vds >= vgs - thr:
        return "SATURATION"
    return "TRIODE"


def transfer_range(device, params, q_vgs=None, anchor_vgs=None):
    """Return (VGS_min, VGS_max) for a sensible transfer-characteristic plot."""
    thr = threshold(device, params)
    if device == "jfet":
        return thr, 0.0
    if device == "dmosfet":
        hi = max(1.0, -0.5 * thr, (q_vgs + 1.0) if q_vgs is not None else 1.0)
        if anchor_vgs is not None:
            hi = max(hi, anchor_vgs + 0.15 * max(1.0, hi - thr))
        return thr, hi
    hi = max(4.0, thr + 2.0, (q_vgs + 2.0) if q_vgs is not None else 0.0)
    if anchor_vgs is not None:
        hi = max(hi, anchor_vgs + 0.5)
    return 0.0, hi


def transfer_curve_points(device, params, n=241, vgs_min=None, vgs_max=None):
    """Return [[VGS, ID], ...] for the saturation-transfer characteristic."""
    lo, hi = transfer_range(device, params)
    if vgs_min is not None:
        lo = vgs_min
    if vgs_max is not None:
        hi = vgs_max
    if not (hi > lo):
        hi = lo + 1.0
    pts = []
    for i in range(n):
        vgs = lo + (hi - lo) * i / (n - 1)
        pts.append([vgs, id_sat(device, params, vgs)])
    return pts


def drain_curve_points(device, params, vgs_values, vds_max, n=161):
    """Return output-characteristic curves [[VDS, ID], ...] per VGS value."""
    if not (vds_max > 0):
        vds_max = 1.0
    out = []
    for vgs in vgs_values:
        if device == "jfet" and vgs > 0.0:
            continue
        pts = []
        for i in range(n):
            vds = vds_max * i / (n - 1)
            pts.append([vds, id_total(device, params, vgs, vds)])
        out.append({"vgs": vgs, "points": pts})
    return out
