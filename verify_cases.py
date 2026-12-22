"""Step 7 verification: lab-sheet cases J1-J6 against the real modules.

Run:  python verify_cases.py
Plots are written to a temp directory so the repo stays clean; the J6 cases
show that no plot file is produced when the inputs are rejected.
The process exits with status 1 if any case fails.
"""
import os
import sys
import tempfile

import jfet_selfbias as sb
import jfet_transfer as tf

OUTDIR = tempfile.mkdtemp(prefix="jfet_verify_")
TOL = 1e-9


def run_point(tag, idss_ma, vp_v, vgs_v, expected_ma=None):
    """Input: tag + IDSS/VP/VGS + expected ID (None = expect ERROR).
    Output: bool (True if the case passed); prints one transfer-point result."""
    print(f"{tag}  IDSS={idss_ma} mA, VP={vp_v} V, VGS={vgs_v} V")
    try:
        tf.validate(idss_ma, vp_v)
        id_ma = tf.drain_current(idss_ma, vp_v, vgs_v)
    except ValueError as exc:
        ok = expected_ma is None
        print(f"    observed : ERROR: {exc}")
        print(f"    plot     : not created")
        print(f"    verdict  : {'PASS' if ok else 'FAIL'}")
        return ok
    vgs, ids = tf.transfer_curve(idss_ma, vp_v)
    tf.plot_transfer(vgs, ids, idss_ma, vp_v, os.path.join(OUTDIR, f"{tag}.png"))
    ok = expected_ma is not None and abs(id_ma - expected_ma) < TOL
    print(f"    observed : ID = {id_ma:.4f} mA  (expected {expected_ma:.4f} mA)")
    print(f"    plot     : {tag}.png saved")
    print(f"    verdict  : {'PASS' if ok else 'FAIL'}")
    return ok


def run_qpoint(tag, vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v, expect_sat):
    """Input: tag + circuit params + expected saturation flag.
    Output: bool (True if the case passed); prints one Q-point result."""
    print(f"{tag}  VDD={vdd_v} V, RD={rd_kohm} kOhm, RS={rs_kohm} kOhm, "
          f"IDSS={idss_ma} mA, VP={vp_v} V")
    try:
        q = sb.solve_qpoint(idss_ma, vp_v, vdd_v, rd_kohm, rs_kohm)
    except ValueError as exc:
        ok = expect_sat is None
        print(f"    observed : ERROR: {exc}")
        print(f"    plot     : not created")
        print(f"    verdict  : {'PASS' if ok else 'FAIL'}")
        return ok
    print(f"    observed : IDQ = {q['IDQ']:.4f} mA, VGSQ = {q['VGSQ']:.4f} V, "
          f"VDSQ = {q['VDSQ']:.4f} V")
    print(f"    check    : VDSQ >= VGSQ - VP  ->  {q['VDSQ']:.4f} >= "
          f"{q['VDS_min']:.4f} V")
    print(f"    status   : {'[SATURATED]' if q['saturated'] else '[WARNING: Out of Saturation]'}")
    ok = q['saturated'] == expect_sat
    print(f"    verdict  : {'PASS' if ok else 'FAIL'}")
    return ok


if __name__ == "__main__":
    checks = [
        run_point("J1", 8.0, -4.0, 0.0, expected_ma=8.0),
        run_point("J2", 8.0, -4.0, -4.0, expected_ma=0.0),
        run_point("J3", 8.0, -4.0, -2.0, expected_ma=2.0),
        run_qpoint("J4", 15.0, 2.0, 1.0, 8.0, -4.0, expect_sat=True),
        run_qpoint("J5", 6.0, 2.0, 1.0, 8.0, -4.0, expect_sat=False),
        run_point("J6a", 8.0, 4.0, 0.0, expected_ma=None),     # VP = +4 V
        run_point("J6b", 8.0, -4.0, 1.0, expected_ma=None),    # VGS = +1 V
    ]
    print(f"\nplot output dir: {OUTDIR}")
    print(f"summary: {sum(bool(x) for x in checks)}/{len(checks)} passed")
    sys.exit(0 if all(checks) else 1)
