"""N-Channel JFET self-bias Q-point: VGS = -ID*RS combined with Shockley model.

Units (consistent, no conversion needed):
    IDSS [mA], VP [V], ID [mA], RS [kOhm], RD [kOhm], VDD [V]
    ID[mA] * R[kOhm] = V, so VGS = -ID*RS and VDS = VDD - ID*(RD+RS) work directly.
"""
import math

from jfet_transfer import validate, drain_current, shockley_current, _require_finite_real

EPS = 1e-9


def validate_circuit(vdd_v, rd_kohm, rs_kohm):
    """Input: VDD [V], RD [kOhm], RS [kOhm]. Output: None. Raises ValueError."""
    _require_finite_real("VDD", vdd_v)
    _require_finite_real("RD", rd_kohm)
    _require_finite_real("RS", rs_kohm)
    if vdd_v <= 0:
        raise ValueError(f"VDD must be > 0 V (got {vdd_v})")
    if rd_kohm < 0:
        raise ValueError(f"RD must be >= 0 kOhm (got {rd_kohm})")
    if rs_kohm <= 0:
        raise ValueError(f"RS must be > 0 kOhm for self-bias (got {rs_kohm})")


def solve_self_bias(idss_ma, vp_v, rs_kohm):
    """Input: IDSS [mA], VP [V], RS [kOhm]. Output: (IDQ [mA], VGSQ [V]).

    Substituting VGS = -ID*RS into ID = IDSS*(1 - VGS/VP)^2 gives the quadratic
        a*ID^2 + b*ID + c = 0,  a = IDSS*(RS/VP)^2, b = 2*IDSS*(RS/VP) - 1, c = IDSS
    Only the root with VP <= VGS <= 0 is returned (FR-03).
    The smaller root is evaluated with the cancellation-free form 2c/(-b+sqrt(D));
    for valid parameters b is negative, so the denominator is a sum of
    positive magnitudes. The discriminant is evaluated as 1 - 4*IDSS*RS/VP,
    which equals b^2 - 4ac for valid parameters but avoids subtracting two
    nearly equal large terms when RS is very large.
    """
    validate(idss_ma, vp_v)
    rs_kohm = _require_finite_real("RS", rs_kohm)
    if rs_kohm <= 0:
        raise ValueError(f"RS must be > 0 kOhm for self-bias (got {rs_kohm})")
    idss = float(idss_ma)
    vp = float(vp_v)
    rs = float(rs_kohm)
    a = idss * (rs / vp) ** 2
    b = 2.0 * idss * (rs / vp) - 1.0
    c = idss
    disc = 1.0 - 4.0 * idss * rs / vp
    if disc < 0:
        raise ValueError("no real operating point (discriminant < 0)")
    root_disc = math.sqrt(disc)
    roots = (2.0 * c / (-b + root_disc), (-b + root_disc) / (2.0 * a))
    for idq in roots:
        vgsq = -idq * rs
        if vp - EPS <= vgsq <= EPS and idq >= -EPS:
            residual = abs(idq - shockley_current(idss, vp, vgsq))
            if residual > 1e-7 * max(1.0, idss):
                continue
            return idq, vgsq
    raise ValueError("no root inside VP <= VGS <= 0")


def solve_qpoint(idss_ma, vp_v, vdd_v, rd_kohm, rs_kohm):
    """Input: IDSS [mA], VP [V], VDD [V], RD [kOhm], RS [kOhm].
    Output: dict with IDQ [mA], VGSQ [V], VDSQ [V], VDS_min [V], saturated [bool].
    """
    validate(idss_ma, vp_v)
    validate_circuit(vdd_v, rd_kohm, rs_kohm)
    idq, vgsq = solve_self_bias(idss_ma, vp_v, rs_kohm)
    vdsq = vdd_v - idq * (rd_kohm + rs_kohm)    # mA * kOhm = V
    vds_min = vgsq - vp_v                       # saturation boundary
    return {
        "IDQ": idq,
        "VGSQ": vgsq,
        "VDSQ": vdsq,
        "VDS_min": vds_min,
        "saturated": vdsq >= vds_min - EPS,
    }


def report(q, idss_ma, vp_v, vdd_v, rd_kohm, rs_kohm):
    """Input: qpoint dict + circuit params. Output: None (prints a report)."""
    print(f"Circuit : VDD={vdd_v} V, RD={rd_kohm} kOhm, RS={rs_kohm} kOhm")
    print(f"Device  : IDSS={idss_ma} mA, VP={vp_v} V")
    print(f"IDQ     = {q['IDQ']:.4f} mA")
    print(f"VGSQ    = {q['VGSQ']:.4f} V")
    print(f"VDSQ    = {q['VDSQ']:.4f} V")
    print(f"Check   : VDSQ >= VGSQ - VP  ->  "
          f"{q['VDSQ']:.4f} >= {q['VDS_min']:.4f} V")
    if q["saturated"]:
        print("[SATURATED]")
    else:
        print("[WARNING: Out of Saturation] VDSQ is below VGSQ - VP; the "
              "Shockley saturation model does not apply to this bias point.")


if __name__ == "__main__":
    IDSS, VP = 8.0, -4.0
    for vdd in (15.0, 6.0):                     # AC-03, AC-04
        q = solve_qpoint(IDSS, VP, vdd, 2.0, 1.0)
        report(q, IDSS, VP, vdd, 2.0, 1.0)
        print(f"Cross-check: Shockley ID(VGSQ) = "
              f"{drain_current(IDSS, VP, q['VGSQ']):.4f} mA, "
              f"load line -VGSQ/RS = {-q['VGSQ'] / 1.0:.4f} mA")
        print()
