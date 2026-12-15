"""N-Channel JFET self-bias Q-point: VGS = -ID*RS combined with Shockley model.

Units (consistent, no conversion needed):
    IDSS [mA], VP [V], ID [mA], RS [kOhm], RD [kOhm], VDD [V]
    ID[mA] * R[kOhm] = V, so VGS = -ID*RS and VDS = VDD - ID*(RD+RS) work directly.
"""
from jfet_transfer import validate, drain_current

EPS = 1e-9


def validate_circuit(vdd_v, rd_kohm, rs_kohm):
    """Input: VDD [V], RD [kOhm], RS [kOhm]. Output: None. Raises ValueError."""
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
    """
    a = idss_ma * (rs_kohm / vp_v) ** 2
    b = 2.0 * idss_ma * (rs_kohm / vp_v) - 1.0
    c = idss_ma
    disc = b * b - 4.0 * a * c
    if disc < 0:
        raise ValueError("no real operating point (discriminant < 0)")
    for idq in ((-b + disc ** 0.5) / (2 * a), (-b - disc ** 0.5) / (2 * a)):
        vgsq = -idq * rs_kohm
        if vp_v - EPS <= vgsq <= EPS:          # physically valid root only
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
