# EE01–EE09 Results

All nine required cases from the Lab 06 specification were executed through the
Lab 06 analyzer (`fetlab.analyze`) and compared with independent reference
values (derived from the spec equations and bias relations). Tolerances used
for the comparison are 1e-4 for currents and voltages (absolute).

## EE01 — JFET Fixed Bias

- Inputs: `IDSS=8 mA`, `VP=-4 V`, `VDD=15 V`, `RD=2 kΩ`, `VG=-2 V`
- Expected: `IDQ=2.000000 mA`, `VGSQ=-2.000000 V`, `VDSQ=11.000000 V`
- Actual: `IDQ=2.0 mA`, `VGSQ=-2.0 V`, `VDSQ=11.0 V`
- Node voltages: `VG=-2 V`, `VS=0 V`, `VD=11 V`
- Status: `SATURATED`, region `SATURATION`
- Result: **PASS**

## EE02 — JFET Self-Bias

- Inputs: `IDSS=8 mA`, `VP=-4 V`, `VDD=15 V`, `RD=2 kΩ`, `RS=1 kΩ`
- Expected: `IDQ=2.000000 mA`, `VGSQ=-2.000000 V`, `VDSQ=9.000000 V`
- Actual: `IDQ=2.0 mA`, `VGSQ=-2.0 V`, `VDSQ=9.0 V`
- Node voltages: `VG=0 V`, `VS=2 V`, `VD=11 V`
- Status: `SATURATED`, region `SATURATION`
- Result: **PASS**

## EE03 — JFET Voltage-Divider Bias

- Inputs: `IDSS=8 mA`, `VP=-4 V`, `VDD=15 V`, `RD=1 kΩ`, `RS=1 kΩ`, `R1=400 kΩ`, `R2=100 kΩ`
- Expected: `IDQ=4.127017 mA`, `VGSQ=-1.127017 V`, `VDSQ=6.745967 V`
- Actual: `IDQ=4.127016653792583 mA`, `VGSQ=-1.127016653792583 V`, `VDSQ=6.745966692414833 V`
- Node voltages: `VG=3 V`, `VS=4.127016653792583 V`, `VD=10.872983346207416 V`
- Status: `SATURATED`, region `SATURATION`
- Result: **PASS**

## EE04 — D-MOSFET Fixed Bias

- Inputs: `IDSS=8 mA`, `VP=-4 V`, `VDD=15 V`, `RD=0.5 kΩ`, `VG=1 V`
- Expected: `IDQ=12.500000 mA`, `VGSQ=1.000000 V`, `VDSQ=8.750000 V`
- Actual: `IDQ=12.5 mA`, `VGSQ=1.0 V`, `VDSQ=8.75 V`
- Node voltages: `VG=1 V`, `VS=0 V`, `VD=8.75 V`
- Status: `SATURATED`, region `SATURATION`
- Result: **PASS**

## EE05 — D-MOSFET Self-Bias

- Inputs: same component values as EE02 (`IDSS=8 mA`, `VP=-4 V`, `VDD=15 V`, `RD=2 kΩ`, `RS=1 kΩ`)
- Expected: `IDQ=2.000000 mA`, `VGSQ=-2.000000 V`, `VDSQ=9.000000 V`
- Actual: `IDQ=2.0 mA`, `VGSQ=-2.0 V`, `VDSQ=9.0 V`
- Node voltages: `VG=0 V`, `VS=2 V`, `VD=11 V`
- Status: `SATURATED`, region `SATURATION`
- Result: **PASS**

## EE06 — D-MOSFET Voltage-Divider Bias

- Inputs: `IDSS=8 mA`, `VP=-4 V`, `VDD=15 V`, `RD=0.5 kΩ`, `RS=0.2 kΩ`, `R1=400 kΩ`, `R2=100 kΩ`
- Expected: `IDQ=11.266028 mA`, `VGSQ=0.746794 V`, `VDSQ=7.113780 V`
- Actual: `IDQ=11.266028275955177 mA`, `VGSQ=0.7467943448089644 V`, `VDSQ=7.113780206831375 V`
- Node voltages: `VG=3 V`, `VS=2.2532056551910356 V`, `VD=9.36698586202241 V`
- Status: `SATURATED`, region `SATURATION`
- Result: **PASS**

## EE07 — E-MOSFET Fixed Bias

- Inputs: `VT=2 V`, `K=1 mA/V^2`, `VDD=15 V`, `RD=2 kΩ`, `VG=4 V`
- Expected: `IDQ=4.000000 mA`, `VGSQ=4.000000 V`, `VDSQ=7.000000 V`
- Actual: `IDQ=4.0 mA`, `VGSQ=4.0 V`, `VDSQ=7.0 V`
- Node voltages: `VG=4 V`, `VS=0 V`, `VD=7.0 V`
- Status: `SATURATED`, region `SATURATION`
- Result: **PASS**

## EE08 — E-MOSFET Voltage-Divider Bias

- Inputs: `VT=2 V`, `K=0.5 mA/V^2`, `VDD=15 V`, `RD=2 kΩ`, `RS=0.5 kΩ`, `R1=200 kΩ`, `R2=100 kΩ`
- Expected: `IDQ=2.000000 mA`, `VGSQ=4.000000 V`, `VDSQ=10.000000 V`
- Actual: `IDQ=2.0 mA`, `VGSQ=4.0 V`, `VDSQ=10.0 V`
- Node voltages: `VG=5 V`, `VS=1.0 V`, `VD=11.0 V`
- Status: `SATURATED`, region `SATURATION`
- Result: **PASS**

## EE09 — E-MOSFET Drain-to-Gate Feedback

- Inputs: `VT=2 V`, `K=1 mA/V^2`, `VDD=12 V`, `RD=2 kΩ`
- Expected: `IDQ=4.000000 mA`, `VGSQ=4.000000 V`, `VDSQ=4.000000 V`
- Actual: `IDQ=4.0 mA`, `VGSQ=4.0 V`, `VDSQ=4.0 V`
- Node voltages: `VG=4.0 V`, `VS=0 V`, `VD=4.0 V`
- Status: `SATURATED`, region `SATURATION`
- Result: **PASS**

All nine cases are **PASS**.
