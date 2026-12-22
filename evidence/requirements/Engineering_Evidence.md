# Engineering Validation Evidence

All numbers below were produced by the actual Lab 06 analyzer
(`fetlab.analyze`) on this repository; none are hand-estimated.

## 1. Coverage

All nine required Device–Bias cases run in the Web UI and the core API:
EE01–EE09. Screenshots of every case are in `evidence/screenshots/cases/`
and the requirement-by-requirement status is in
`evidence/requirements/EE01-EE09_Mapping.md` (all PASS).

## 2. Equation consistency (≥3 examples across the three families)

| Case | Device equation substitution | Device ID | Solver IDQ | Difference |
|---|---|---|---|---|
| EE02 JFET Self-Bias | `8·(1−(−2.000000)/(−4))²` | 2.000000 mA | 2.000000 mA | 0.00e+00 |
| EE06 D-MOSFET Divider | `8·(1−0.746794/(−4))²` | 11.266028 mA | 11.266028 mA | 7.11e−15 |
| EE08 E-MOSFET Divider | `0.5·(4.000000−2)²` | 2.000000 mA | 2.000000 mA | 0.00e+00 |

Node voltages for the same cases:

- EE02: `VG=0 V`, `VS=ID·RS=2 V`, `VD=VDD−ID·RD=11 V`,
  `VGS=VG−VS=−2 V`, `VDS=VD−VS=9 V`
- EE06: `VG=3 V`, `VS=2.253206 V`, `VD=9.366986 V`,
  `VGS=0.746794 V`, `VDS=7.113780 V`
- EE08: `VG=5 V`, `VS=1 V`, `VD=11 V`, `VGS=4 V`, `VDS=10 V`

## 3. Graphical Q-point consistency

For each case the plotted Q marker `(VGSQ, IDQ)` / `(VDSQ, IDQ)` was checked
against both lines drawn in the charts:

- Bias line `ID` evaluated at the Q-point VGS equals `IDQ`
  (diff = 0 for EE02, EE03, EE05, EE06, EE08, EE09).
- DC load line `ID = (VDD − VDSQ)/(RD+RS)` equals `IDQ`
  (max diff 1.78e−15 across EE01–EE09).

So the Q marker lies exactly on the intersection in the transfer chart and
on the drain load line in the load-line chart, for all nine cases.

## 4. Sensitivity

See `evidence/requirements/Learning_Questions.md` (Part 2). Examples:
EE02 with RS 0.5→2 kΩ gives IDQ 3.056→1.219 mA; EE07 with VG 2→4 V moves
CUTOFF→SATURATED with IDQ 0→4 mA; EE03 with R2 50→150 kΩ gives
IDQ 3.155→4.946 mA.

## 5. Model limits

Actual outputs:

- E-MOSFET fixed bias with `VG=1 V < VT=2 V` →
  `status=CUTOFF`, `IDQ=0`, `VDSQ=15 V`, region `CUTOFF`.
- JFET self-bias with `VDD=6 V` →
  `status=OUT_OF_SATURATION`, `model_valid=False`, region `TRIODE`,
  `IDQ=1.6943 mA`, `VDSQ=0.9172 V`, with the warning:
  “The saturation-region (Shockley/square-law) candidate gives VDS = 0 V,
  which does not satisfy VDS ≥ VGS − VP. That saturation model is not valid
  here. An ideal long-channel triode/ohmic diagnostic solution is shown
  (region TRIODE); it is NOT certified as a saturation-model Q-point.”
- JFET fixed bias with `VG=+1 V` (forward gate) →
  `ValidationError: N-channel JFET fixed bias requires VG = VGS <= 0 V
  (gate reverse bias)`.

The first case shows a Cutoff result, the second an Operating-Region-not-covered
warning (the model is explicitly not certified), and the third an Input-Invalid
rejection.
