# Lab 06 Verification Report

## Project overview

The repository extends the repaired Lab 5 N-channel JFET DC Analyzer into the
Lab 06 **FET Q-Point Analyzer**. The Lab 5 core is preserved (transfer curve,
self-bias Q-point, J1–J6 verification). Lab 6 adds three N-channel FET device
models (JFET, D-MOSFET, E-MOSFET), the four taught bias circuits (Fixed,
Self-Bias, Voltage-Divider, Drain-to-Gate Feedback), the required EE01–EE09
matrix, a stdlib-only Web UI, and automated unittest-based verification.

## Development environment

- OS: Windows (win32)
- Python: 3.12.7
- NumPy: 2.5.2
- Matplotlib: 3.11.1
- Pillow: present (not required by the new code)
- No web framework required (stdlib `http.server`)
- Test runner: stdlib `unittest` (`python -m unittest discover -s tests -v`)

## Implemented features

- `jfet_transfer.py`: Shockley transfer model with strict input validation,
  transfer curve, and plotting (figure is closed after saving).
- `jfet_selfbias.py`: self-bias Q-point solver with stable quadratic root
  selection, saturation check, and report.
- `verify_cases.py`: J1–J6 runner; exits non-zero on failure.
- `fetlab/` package:
  - `models.py`: device models for JFET, D-MOSFET, E-MOSFET; transfer
    characteristic, drain characteristics, operating region, parameter
    validation.
  - `bias.py`: bias circuit models (Fixed, Self-Bias, Voltage-Divider,
    Drain-to-Gate Feedback), physical-root selection, Q-point assembly with
    node voltages, residuals, status, warnings.
  - `visuals.py`: SVG generation for transfer + bias line, DC drain load
    line, drain characteristics with pinch-off boundary, and circuit
    schematic.
  - `validation.py`: finite-real input validation (rejects booleans,
    NaN, inf, wrong types).
- `webapp/server.py` + `webapp/index.html`: stdlib-only Web UI with
  `/`, `/api/schema`, `/api/analyze`, `/api/health`.
- `tests/`: stdlib unittest suite (Lab 5 + Lab 6).

## Device models and equations

- JFET and D-MOSFET (Shockley saturation): `ID = IDSS * (1 - VGS/VP)^2`,
  with `IDSS > 0`, `VP < 0`, cutoff for `VGS <= VP`. The JFET additionally
  requires `VGS <= 0` (gate reverse bias assumption); the D-MOSFET may
  operate at positive VGS.
- E-MOSFT (threshold square-law): `ID = K * (VGS - VT)^2`, with `VT > 0`,
  `K > 0`; cutoff for `VGS <= VT`.
- Ideal long-channel piecewise model for drain characteristics:
  - triode/ohmic region: `VDS < VGS - threshold`,
    - JFET/D-MOSFT: `ID = (2*IDSS/VP^2) * [(VGS-VP)*VDS - VDS^2/2]`
    - E-MOSFT: `ID = K * [2*(VGS-VT)*VDS - VDS^2]`
  - saturation region: `VDS >= VGS - threshold`, ID given by the transfer
    equation.
- Ideal assumptions: `IG ≈ 0`, constant parameters, ideal resistors and
  supplies, DC steady state only, no channel-length modulation, temperature
  independence.

## Circuit configurations

- Fixed Bias: `VGS = VG` (source grounded); required for JFET to have
  `VG <= 0`.
- Self-Bias: `VG ≈ 0`, `VGS = -ID*RS` (JFET and D-MOSFT only).
- Voltage-Divider: `VG = VDD*R2/(R1+R2)`, `VGS = VG - ID*RS`.
- Drain-to-Gate Feedback: gate tied to drain via RG (`IG≈0`), for E-MOSFT
  only; `VG ≈ VD = VDD - ID*RD`.

Node equations used for every result: `VS = ID*RS`, `VD = VDD - ID*RD`,
`VDS = VD - VS`, plus the region condition
`VDS >= VGS - threshold` for saturation certification.

## Operating-region conditions

- Saturation (model valid): `VDS >= VGS - threshold`.
- Cutoff: `VGS <= threshold` (ID=0).
- Triode/ohmic: `VDS < VGS - threshold` (diagnostic, not certified under the
  saturation model; a warning is shown).
- Invalid: e.g., JFET with `VGS > 0`, negative VDS, or input domain errors.

## Testing methodology

- stdlib `unittest` suite: `tests/test_lab05.py` (Lab 5 regression,
  input validation, known roots, saturation flag) and
  `tests/test_lab06.py` (EE01–EE09 reference values, cutoff, out-of-saturation
  behavior, invalid inputs, allowed pair matrix).
- Independent reference values for EE01–EE09 were derived from the spec
  equations (and, where noted, by hand/Decimal).
- Lab 5 runner `verify_cases.py` also executed (J1–J6 all PASS).
- Web UI endpoints tested via HTTP: `/`, `/api/schema`, `/api/health`,
  `/api/analyze`.

## EE01–EE09 verification results

All nine cases PASS (see `evidence/test_results/EE01-EE09_Results.md` and
`evidence/requirements/EE01-EE09_Mapping.md`). Example:

| Case | IDQ | VGSQ | VDSQ | Status |
|---|---|---|---|---|
| EE01 | 2.000000 mA | -2.000000 V | 11.000000 V | SATURATED |
| EE02 | 2.000000 mA | -2.000000 V | 9.000000 V | SATURATED |
| EE03 | 4.127017 mA | -1.127017 V | 6.745967 V | SATURATED |
| EE04 | 12.500000 mA | 1.000000 V | 8.750000 V | SATURATED |
| EE05 | 2.000000 mA | -2.000000 V | 9.000000 V | SATURATED |
| EE06 | 11.266028 mA | 0.746794 V | 7.113780 V | SATURATED |
| EE07 | 4.000000 mA | 4.000000 V | 7.000000 V | SATURATED |
| EE08 | 2.000000 mA | 4.000000 V | 10.000000 V | SATURATED |
| EE09 | 4.000000 mA | 4.000000 V | 4.000000 V | SATURATED |

Cutoff and out-of-saturation behavior was also verified:
- E-MOSFT Fixed with `VG=1 V` (< VT=2 V) → CUTOFF, ID=0.
- D-MOSFT Fixed with `VG=-5 V` (< VP=-4 V) → CUTOFF, ID=0.
- JFET Fixed with `VG=1 V` → rejected (VGS must be <= 0 for N-JFET).
- EE02 with `VDD=6 V` → saturation candidate violates the region; the
  analyzer reports `OUT_OF_SATURATION` with a triode diagnostic and a warning
  (model not certified as saturation).

## Actual test results

- `python -m unittest discover -s tests -v`: **26 tests, all OK**
  (see `evidence/test_results/test_summary.txt`).
- `python verify_cases.py`: **7/7 PASS** (J1–J6 plus the two invalid-input
  cases J6a/J6b).
- Web API smoke tests: `/api/schema` returns the parameter schema; `/api/analyze`
  returns correct EE01 results (IDQ=2, VGSQ=-2, VDSQ=11).

## Screenshot references

Main views (captured from the running Web UI):

- `evidence/screenshots/01_Main_Interface.png` — main interface
- `evidence/screenshots/02_JFET_Results.png` — JFET result (EE01)
- `evidence/screenshots/03_DMOSFET_Results.png` — D-MOSFET result (EE04)
- `evidence/screenshots/04_EMOSFET_Results.png` — E-MOSFET result (EE07)
- `evidence/screenshots/05_Transfer_Characteristics.png` — transfer + bias line with Q (EE02)
- `evidence/screenshots/06_Load_Line.png` — DC drain load line with Q (EE02)
- `evidence/screenshots/07_Operating_Regions.png` — drain characteristics + pinch-off locus + Q (EE02)

Per-case captures of all nine required cases:

- `evidence/screenshots/cases/EE01.png` … `EE09.png`

Charts and schematics for every case (saved directly from the analyzer's SVG output):

- `evidence/screenshots/graphs/EE0x_transfer.svg` — transfer characteristic + bias line with Q
- `evidence/screenshots/graphs/EE0x_loadline.svg` — DC drain load line with Q
- `evidence/screenshots/graphs/EE0x_drain.svg` — drain characteristics, pinch-off locus, load line, Q
- `evidence/screenshots/graphs/EE0x_schematic.svg` — circuit schematic
- (x = 1–9, 36 files total)

## Engineering validation evidence

The five required evidence headings (Coverage, Equation Consistency,
Graphical Q-point, Sensitivity, Model Limits) are collected with actual
numbers in `evidence/requirements/Engineering_Evidence.md`.

## Learning questions and sensitivity

Answers to the five Lab 06 learning questions and measured sensitivity tables
(RS, VG, R2 variations) are in
`evidence/requirements/Learning_Questions.md`. Summary: increasing RS steepens
the bias line and lowers IDQ (EE02: RS 0.5→2 kΩ gives IDQ 3.056→1.219 mA);
raising VG moves the E-MOSFET from CUTOFF to SATURATION (EE07: VG 2→4 V gives
IDQ 0→4 mA); raising R2 raises IDQ in the JFET divider (EE03: R2 50→150 kΩ
gives IDQ 3.155→4.946 mA).

## Known limitations

- The ideal model assumes constant parameters and `IG≈0`; no channel-length
  modulation, temperature dependence, or AC analysis.
- The D-MOSFT positive-VGS support is within the ideal Shockley model; real
  gate-voltage limits are not modeled.
- The e-MOSFT cutoff boundary is `VGS <= VT`.
- Out-of-saturation cases produce a triode/ohmic diagnostic where one exists;
  the saturation model is not certified (status `OUT_OF_SATURATION`).
- No SPICE or AC capability.

## Final compliance assessment

All nine required Device–Bias cases are implemented and numerically verified
against independent reference values. Required graphs (transfer +
bias line, DC drain load line, drain characteristics with operating-region
boundary) and the Web UI are present. Cutoff, invalid input, and
out-of-saturation handling are implemented and tested. The remaining
limitations are documented above.
