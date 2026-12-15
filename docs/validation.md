# Validation Report — N-Channel JFET DC Analyzer

**Project:** N-Channel JFET DC Analyzer (Lab 5)
**Author:** นายธนภัย หันลี — B6827526
**Design reference:** `docs/design.md`
**Modules under test:** `jfet_transfer.py`, `jfet_selfbias.py`
**Runner:** `verify_cases.py`

## 1. Environment and reproduction

```
Python 3.12.11
numpy 2.5.0
matplotlib 3.11.0
```

Reproduce every result in this document with:

```
python verify_cases.py
```

The runner calls the real module functions (`validate`, `drain_current`,
`transfer_curve`, `plot_transfer`, `solve_qpoint`) — no expected values are
hard-coded into the computation path. Plots are written to a temporary
directory so the repository stays clean.

## 2. Result summary — Input → Expected → Observed → Verdict

| Case | Input | Expected | Observed (real terminal) | Verdict |
|---|---|---|---|---|
| **J1** | IDSS=8 mA, VP=−4 V, VGS=0 V | ID = 8.0000 mA (zero bias, AC-01) | ID = 8.0000 mA, plot saved | **PASS** |
| **J2** | IDSS=8 mA, VP=−4 V, VGS=−4 V | ID = 0.0000 mA (cutoff, AC-02) | ID = 0.0000 mA, plot saved | **PASS** |
| **J3** | IDSS=8 mA, VP=−4 V, VGS=−2 V | ID = 2.0000 mA (Shockley) | ID = 2.0000 mA, plot saved | **PASS** |
| **J4** | VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=−4 V | IDQ=2.0000 mA, VGSQ=−2.0000 V, VDSQ=9.0000 V, `[SATURATED]` | IDQ=2.0000 mA, VGSQ=−2.0000 V, VDSQ=9.0000 V, `[SATURATED]` | **PASS** |
| **J5** | VDD=6 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=−4 V | Q-point unchanged, `WARNING` out of saturation | IDQ=2.0000 mA, VGSQ=−2.0000 V, VDSQ=0.0000 V, `[WARNING: Out of Saturation]` | **PASS** |
| **J6a** | IDSS=8 mA, **VP=+4 V** | `ERROR`, no plot | `ERROR: VP must be < 0 V for N-channel (got 4.0)`, no plot | **PASS** |
| **J6b** | IDSS=8 mA, VP=−4 V, **VGS=+1 V** | `ERROR`, no plot | `ERROR: VGS must be <= 0 V (got 1.0)`, no plot | **PASS** |

J6 is split into J6a/J6b because the lab sheet gives two independent invalid
inputs; both must be rejected.

## 3. Raw terminal output

```
J1  IDSS=8.0 mA, VP=-4.0 V, VGS=0.0 V
    observed : ID = 8.0000 mA  (expected 8.0000 mA)
    plot     : J1.png saved
    verdict  : PASS
J2  IDSS=8.0 mA, VP=-4.0 V, VGS=-4.0 V
    observed : ID = 0.0000 mA  (expected 0.0000 mA)
    plot     : J2.png saved
    verdict  : PASS
J3  IDSS=8.0 mA, VP=-4.0 V, VGS=-2.0 V
    observed : ID = 2.0000 mA  (expected 2.0000 mA)
    plot     : J3.png saved
    verdict  : PASS
J4  VDD=15.0 V, RD=2.0 kOhm, RS=1.0 kOhm, IDSS=8.0 mA, VP=-4.0 V
    observed : IDQ = 2.0000 mA, VGSQ = -2.0000 V, VDSQ = 9.0000 V
    check    : VDSQ >= VGSQ - VP  ->  9.0000 >= 2.0000 V
    status   : [SATURATED]
    verdict  : PASS
J5  VDD=6.0 V, RD=2.0 kOhm, RS=1.0 kOhm, IDSS=8.0 mA, VP=-4.0 V
    observed : IDQ = 2.0000 mA, VGSQ = -2.0000 V, VDSQ = 0.0000 V
    check    : VDSQ >= VGSQ - VP  ->  0.0000 >= 2.0000 V
    status   : [WARNING: Out of Saturation]
    verdict  : PASS
J6a  IDSS=8.0 mA, VP=4.0 V, VGS=0.0 V
    observed : ERROR: VP must be < 0 V for N-channel (got 4.0)
    plot     : not created
    verdict  : PASS
J6b  IDSS=8.0 mA, VP=-4.0 V, VGS=1.0 V
    observed : ERROR: VGS must be <= 0 V (got 1.0)
    plot     : not created
    verdict  : PASS

plot output dir: C:\Users\B6827526\AppData\Local\Temp\jfet_verify_xj_q7418
```

The temporary output directory contained exactly three files — `J1.png`,
`J2.png`, `J3.png` — confirming that the rejected J6 inputs produced **no
plot**, as required by AC-05 and NFR-02.

## 4. Manual reference calculation — J3 (Shockley transfer point)

Given `IDSS = 8 mA`, `VP = −4 V`, `VGS = −2 V`. First check the model range:

```
VP <= VGS <= 0   ->   -4 <= -2 <= 0      valid
```

Apply the Shockley equation:

```
ID = IDSS * (1 - VGS/VP)^2
   = 8 mA * (1 - (-2 V)/(-4 V))^2
   = 8 mA * (1 - 0.5)^2
   = 8 mA * (0.5)^2
   = 8 mA * 0.25
   = 2.0000 mA
```

The ratio `VGS/VP` is dimensionless, so the result carries the unit of IDSS
(mA). **Manual result: ID = 2.0000 mA — matches the observed 2.0000 mA.**

## 5. Manual reference calculation — J4 (self-bias Q-point + saturation)

Given `VDD = 15 V`, `RD = 2 kΩ`, `RS = 1 kΩ`, `IDSS = 8 mA`, `VP = −4 V`.
Gate is grounded and `IG ≈ 0`, so the gate current contributes nothing and the
self-bias relation is:

```
VGS = -ID * RS = -ID * 1 kΩ        (mA * kΩ = V, so units stay consistent)
```

### 5.1 Build the quadratic

Substitute the self-bias line into Shockley:

```
ID = 8 * (1 - VGS/(-4))^2
   = 8 * (1 + VGS/4)^2

with VGS = -ID:
ID = 8 * (1 - ID/4)^2
   = 8 * (1 - ID/2 + ID^2/16)
   = 8 - 4*ID + 0.5*ID^2

=> 0.5*ID^2 - 5*ID + 8 = 0
=> ID^2 - 10*ID + 16 = 0
=> (ID - 2)(ID - 8) = 0
=> ID = 2 mA  or  ID = 8 mA
```

### 5.2 Select the physically valid root

The valid operating range is `VP <= VGS <= 0`:

| Candidate | VGS = −ID·RS | Inside VP ≤ VGS ≤ 0 ? | Decision |
|---|---|---|---|
| ID = 8 mA | VGS = −8 V | −8 < −4 → **no**, beyond pinch-off | **reject** |
| ID = 2 mA | VGS = −2 V | −4 ≤ −2 ≤ 0 → **yes** | **accept** |

The `ID = 8 mA` root is mathematically valid but physically impossible: it would
put `VGS` below pinch-off, where the device is cut off and Shockley gives
`ID = 0`, not 8 mA. So:

```
IDQ  = 2.0000 mA
VGSQ = -2.0000 V
```

### 5.3 Drain-source voltage

```
VDSQ = VDD - IDQ*(RD + RS)
     = 15 V - 2 mA * (2 kΩ + 1 kΩ)
     = 15 V - 2 mA * 3 kΩ
     = 15 V - 6 V
     = 9.0000 V
```

### 5.4 Saturation check

```
VGSQ - VP = -2 V - (-4 V) = +2 V        (dimensionless boundary, in volts)

condition: VDSQ >= VGSQ - VP
           9.0000 V >= 2.0000 V         TRUE
```

**Result: `[SATURATED]`, with 7 V of margin.** All three values match the
observed output exactly.

### 5.5 Why J5 gives a WARNING instead of a result

For J5 only `VDD` changes to 6 V, so the bias point (2 mA, −2 V) is unchanged:

```
VDSQ = 6 V - 2 mA * 3 kΩ = 6 V - 6 V = 0.0000 V
condition: 0.0000 V >= 2.0000 V   FALSE
```

`VDSQ` is below the saturation boundary, so the Shockley saturation model is no
longer valid. The program prints `[WARNING: Out of Saturation]` and does **not**
report a success, satisfying FR-04 and NFR-02. This is a physical-state warning,
not an input error — the inputs themselves are legal.

## 6. Unit consistency check (NFR-01)

| Quantity | Unit | Where enforced |
|---|---|---|
| `IDSS`, `IDQ`, `ID` | mA | `validate()`, `drain_current()`, `solve_qpoint()` |
| `VP`, `VGS`, `VGSQ`, `VDD`, `VDSQ` | V | same |
| `RD`, `RS` | kΩ | `validate_circuit()`, `solve_qpoint()` |
| Plot axes | `VGS (V)`, `ID (mA)` | `plot_transfer()` |

Because `1 mA × 1 kΩ = 1 V`, the self-bias and drain-source equations need no
unit conversion. All outputs above are labelled with their units.

## 7. Conclusion

All 7 checks (J1, J2, J3, J4, J5, J6a, J6b) **PASS**. Acceptance criteria
AC-01, AC-02, AC-03, AC-04 and AC-05 of `docs/design.md` are all verified
against real program output.
