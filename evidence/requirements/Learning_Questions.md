# Learning Questions and Sensitivity Evidence

## Part 1 — Answers to the five Lab 06 learning questions

**1. What engineering result does the intersection of the Transfer
Characteristic and the Bias Line give?**

It gives the quiescent operating point (Q-point) `(VGSQ, IDQ)` of the FET:
the single pair of gate-source voltage and drain current that satisfies both
the device equation (`ID = IDSS(1-VGS/VP)^2` or `ID = K(VGS-VT)^2`) and the
circuit's bias relation (`VGS = VG`, `VGS = -ID*RS`, `VGS = VG - ID*RS`, or
`VGS = VDD - ID*RD`) at the same time. The drain-source voltage then follows
from the node equations, so the Q-point fully determines the DC bias state
of the amplifier and whether it is in saturation.

**2. Why must the E-MOSFET account for VT and gate-bias circuitry
differently from the JFET?**

The E-MOSFET is an enhancement device: it is off until `VGS > VT` (VT > 0),
so the gate must be driven to a positive voltage relative to the source.
Its transfer law is the threshold square-law `ID = K(VGS-VT)^2`, not the
Shockley law. A JFET is a depletion device with `VP < 0`: it conducts at
`VGS = 0` and needs the gate reverse-biased (`VGS <= 0`) to control current.
Consequently a JFET fixed bias needs a negative gate supply, while an
E-MOSFET needs `VG > VT`; and a grounded-gate E-MOSFET with only a source
resistor cannot be turned on, which is why E-MOSFET self-bias is not one of
the required cases.

**3. How does changing RS affect the Bias Line and Q?**

For self-bias and voltage-divider circuits the bias line is
`VGS = VG - ID*RS`, i.e. slope `-1/RS` in the (VGS, ID) plane. Increasing RS
makes the line steeper (lower current for the same VGS), so its intersection
with the device curve moves toward more negative VGS and lower ID; decreasing
RS does the opposite. It also increases the DC drop `VS = ID*RS` and reduces
VDS. Measured with EE02 (`IDSS=8 mA`, `VP=-4 V`, `VDD=15 V`, `RD=2 kΩ`):

| RS (kΩ) | IDQ (mA) | VGSQ (V) | VDSQ (V) | Status |
|---|---|---|---|---|
| 0.5 | 3.0557 | -1.5279 | 7.3607 | SATURATED |
| 1.0 | 2.0000 | -2.0000 | 9.0000 | SATURATED |
| 1.5 | 1.5086 | -2.2630 | 9.7197 | SATURATED |
| 2.0 | 1.2192 | -2.4384 | 10.1231 | SATURATED |

IDQ decreases and VGSQ becomes more negative as RS increases, as expected.

**4. How do Feedback Bias and Self-Bias differ in determining VGS?**

Self-bias senses the drain current at the source (`VGS = -ID*RS`); the gate is
referenced to ground through RG and the feedback resistor is in the source
path. Drain-to-gate feedback senses the drain voltage instead: the gate is
connected to the drain through RG, and with `IG ≈ 0` there is no drop in RG,
so `VG ≈ VD = VDD - ID*RD` and `VGS = VD` for a grounded source. Self-bias
gives a negative VGS for a JFET/D-MOSFET, while drain feedback sets VGS equal
to the drain voltage, which suits the E-MOSFET because it automatically
raises VGS above VT when the device conducts.

**5. Why might a Q-point from one equation not be a usable physical
Q-point?**

Because a single equation (e.g. the Shockley or square-law transfer curve)
has more than one mathematical root, and some roots fall outside the device's
valid domain: `VGS` below `VP` (device cut off), `VGS <= VT` for the
E-MOSFET, negative drain current, or a drain-source voltage that violates
`VDS >= VGS - threshold` (the device is not in saturation, or VDS < 0 is
physically impossible). The correct procedure is to select the root that lies
inside the valid range, compute VDS from the circuit, and only then certify
the point. Example: EE03's quadratic has roots `ID = 4.127 mA` (valid) and
`ID = 11.873 mA` (VGS = -8.873 V, below VP, rejected); EE09's has 4 mA
(valid) and 6.25 mA (VGS = -0.5 V < VT, rejected).

## Part 2 — Additional sensitivity evidence

EE07 (E-MOSFET fixed bias, `VT=2 V`, `K=1 mA/V^2`, `VDD=15 V`, `RD=2 kΩ`),
varying the gate voltage:

| VG (V) | IDQ (mA) | VGSQ (V) | VDSQ (V) | Status |
|---|---|---|---|---|
| 1.0 | 0.0000 | 1.0000 | 15.0000 | CUTOFF |
| 2.0 | 0.0000 | 2.0000 | 15.0000 | CUTOFF |
| 3.0 | 1.0000 | 3.0000 | 13.0000 | SATURATED |
| 4.0 | 4.0000 | 4.0000 | 7.0000 | SATURATED |

The device stays in cutoff until `VG > VT`, then ID grows with
`(VG - VT)^2` while VDS falls along `VDD - ID*RD`.

EE03 (JFET voltage divider, `R1=400 kΩ`), varying R2:

| R2 (kΩ) | VG (V) | IDQ (mA) | VGSQ (V) | Status |
|---|---|---|---|---|
| 50 | 1.6667 | 3.1548 | -1.4881 | SATURATED |
| 100 | 3.0000 | 4.1270 | -1.1270 | SATURATED |
| 150 | 4.0909 | 4.9458 | -0.8549 | SATURATED |

Increasing R2 raises VG, which raises IDQ and moves VGSQ toward 0.

All values were produced by the actual Lab 06 analyzer (`fetlab.analyze`),
not estimated by hand.
