# N-Channel JFET DC Analyzer

A small Python tool for Engineering Electronics (Lab 5) that plots the
**transfer characteristic** of an N-channel JFET and solves the **self-bias
Q-point**, including a check that the circuit really is in the saturation region.

**Author:** นายธนภัย หันลี — B6827526

## Overview

The analyzer implements the Shockley square-law model

```
ID = IDSS * (1 - VGS/VP)^2        for VP <= VGS <= 0
ID = 0                            for VGS <= VP   (cutoff)
```

and combines it with the self-bias line of a grounded-gate circuit
(`IG ≈ 0`, so `VGS = -ID·RS`) to find the operating point:

```
IDQ, VGSQ = physically valid root of the two equations
VDSQ      = VDD - IDQ*(RD + RS)
saturation: VDSQ >= VGSQ - VP
```

Invalid or unphysical inputs (`VP >= 0`, `IDSS <= 0`, `VDD <= 0`, `RS <= 0`,
`RD < 0`, `VGS > 0`) are rejected with an `ERROR` and **no plot is produced**.
A legal circuit whose Q-point falls outside saturation produces a **`WARNING`**,
never a false success.

## File structure

```
jfet-analyzer/
├── docs/
│   ├── ideas.md            project ideas, scope, AI review
│   ├── design.md           approved system design (FR/NFR/acceptance criteria)
│   └── validation.md       Step 7 report: J1–J6 results + manual calculations
├── jfet_transfer.py        transfer curve model + plot  (validate, drain_current,
│                           transfer_curve, plot_transfer)
├── jfet_selfbias.py        self-bias Q-point solver     (validate_circuit,
│                           solve_self_bias, solve_qpoint, report)
├── verify_cases.py         runs lab cases J1–J6 and prints PASS/FAIL
├── jfet_transfer.png       generated transfer-curve plot
└── README.md               this file
```

## Requirements and installation

Python 3.9+ with NumPy and Matplotlib:

```
python -m pip install numpy matplotlib
```

Verified with Python 3.12.11, numpy 2.5.0, matplotlib 3.11.0.

## Running

All commands are run from the repository root:

| Command | What it does |
|---|---|
| `python jfet_transfer.py` | plots ID (mA) vs VGS (V) for IDSS = 8 mA, VP = −4 V and saves `jfet_transfer.png` |
| `python jfet_selfbias.py` | solves the self-bias Q-point for VDD = 15 V (saturated) and VDD = 6 V (warning) |
| `python verify_cases.py` | runs lab cases J1–J6 and prints PASS/FAIL for each |

`jfet_transfer.py` saves the figure instead of opening a window, so it finishes
cleanly in a terminal. Add `plt.show()` if you prefer an interactive plot.

## Sample input and output

### Transfer curve — `python jfet_transfer.py`

Inputs are set in the `__main__` block (`IDSS, VP = 8.0, -4.0`).

```
IDSS = 8.0 mA, VP = -4.0 V
VGS =  -4.00 V  ->  ID =  0.000 mA
VGS =  -3.60 V  ->  ID =  0.080 mA
VGS =  -3.20 V  ->  ID =  0.320 mA
VGS =  -2.80 V  ->  ID =  0.720 mA
VGS =  -2.40 V  ->  ID =  1.280 mA
VGS =  -2.00 V  ->  ID =  2.000 mA
VGS =  -1.60 V  ->  ID =  2.880 mA
VGS =  -1.20 V  ->  ID =  3.920 mA
VGS =  -0.80 V  ->  ID =  5.120 mA
VGS =  -0.40 V  ->  ID =  6.480 mA
VGS =   0.00 V  ->  ID =  8.000 mA
saved: jfet_transfer.png
```

### Self-bias Q-point — `python jfet_selfbias.py`

Inputs: `VDD = 15 V`, `RD = 2 kΩ`, `RS = 1 kΩ`, `IDSS = 8 mA`, `VP = −4 V`.

```
Circuit : VDD=15.0 V, RD=2.0 kOhm, RS=1.0 kOhm
Device  : IDSS=8.0 mA, VP=-4.0 V
IDQ     = 2.0000 mA
VGSQ    = -2.0000 V
VDSQ    = 9.0000 V
Check   : VDSQ >= VGSQ - VP  ->  9.0000 >= 2.0000 V
[SATURATED]
```

With `VDD = 6 V` the same circuit cannot stay in saturation:

```
IDQ     = 2.0000 mA
VGSQ    = -2.0000 V
VDSQ    = 0.0000 V
Check   : VDSQ >= VGSQ - VP  ->  0.0000 >= 2.0000 V
[WARNING: Out of Saturation] VDSQ is below VGSQ - VP; the Shockley
saturation model does not apply to this bias point.
```

### Invalid input

```
>>> from jfet_selfbias import solve_qpoint
>>> solve_qpoint(8.0, 4.0, 15.0, 2.0, 1.0)
ValueError: VP must be < 0 V for N-channel (got 4.0)
```

## Using the modules directly

```python
from jfet_transfer import drain_current, transfer_curve, plot_transfer
from jfet_selfbias import solve_qpoint

drain_current(8.0, -4.0, -2.0)          # -> 2.0   [mA]
vgs, ids = transfer_curve(8.0, -4.0)    # -> arrays in V and mA
q = solve_qpoint(8.0, -4.0, 15.0, 2.0, 1.0)
q["IDQ"], q["VGSQ"], q["VDSQ"], q["saturated"]
# -> (2.0, -2.0, 9.0, True)
```

| Function | Inputs | Outputs |
|---|---|---|
| `validate(idss_ma, vp_v)` | IDSS [mA], VP [V] | `None`; raises `ValueError` if `IDSS <= 0` or `VP >= 0` |
| `drain_current(idss_ma, vp_v, vgs_v)` | IDSS [mA], VP [V], VGS [V] | ID [mA]; `0.0` in cutoff; raises if `VGS > 0` |
| `transfer_curve(idss_ma, vp_v, n=101)` | IDSS [mA], VP [V], point count | `(vgs [V][], id_ma [mA][])` from VP to 0 |
| `plot_transfer(vgs, id_ma, idss_ma, vp_v, out_png)` | curve arrays, params, filename | writes PNG, returns path |
| `validate_circuit(vdd_v, rd_kohm, rs_kohm)` | VDD [V], RD [kΩ], RS [kΩ] | `None`; raises `ValueError` on bad values |
| `solve_self_bias(idss_ma, vp_v, rs_kohm)` | IDSS [mA], VP [V], RS [kΩ] | `(IDQ [mA], VGSQ [V])`, valid root only |
| `solve_qpoint(...)` | all five parameters | dict `IDQ`, `VGSQ`, `VDSQ`, `VDS_min`, `saturated` |
| `report(q, ...)` | Q-point dict + params | `None`; prints the formatted report |

## Units

The whole project uses **mA, kΩ, V**, which is self-consistent because
`1 mA × 1 kΩ = 1 V`. No unit conversion is required anywhere:

- `VGS = -ID·RS` → mA × kΩ = V
- `VDS = VDD - ID·(RD+RS)` → V − mA·kΩ = V
- `VGS - VP` → V − V = V

Every function documents its units, and plot axes are labelled `VGS (V)` and
`ID (mA)`.

## Validation

See [`docs/validation.md`](docs/validation.md) for the full Step 7 report:
input → expected → observed → PASS/FAIL for all lab cases J1–J6, plus
step-by-step manual calculations for J3 (Shockley) and J4 (root selection and
saturation check). All cases pass.

## Out of scope

No AC/small-signal analysis, no P-channel JFET, no MOSFET, no voltage-divider
bias, no SPICE, and no web/GUI application — this is a command-line DC analyzer
only.
