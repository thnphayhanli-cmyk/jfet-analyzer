# System Design — N-Channel JFET DC Analyzer

## 1. Problem Statement
นักศึกษาวิศวกรรมไฟฟ้าต้องการเครื่องมือคำนวณกราฟ Transfer Characteristic ($I_D$–$V_{GS}$) และหาจุดทำงาน Q-point ของวงจร N-channel JFET Self-Bias แบบอัตโนมัติ เพื่อลดความผิดพลาดจากการคำนวณมือและตรวจสอบความถูกต้องของย่านการทำงาน (Saturation) ตามเงื่อนไขทางฟิสิกส์

## 2. Input / Output Contract
กำหนดให้ใช้ระบบหน่วย **mA, kΩ, V** สอดคล้องกันทั้งระบบ:

* **Inputs:**
  * `IDSS` (mA): กระแสอิ่มตัวเมื่อ $V_{GS} = 0\text{ V}$ (เงื่อนไข: $I_{DSS} > 0$)
  * `VP` (V): แรงดัน Pinch-off (เงื่อนไข: $V_P < 0$ สำหรับ N-channel)
  * `VGS` (V): แรงดัน Gate-Source สำหรับคำนวณจุดบน Transfer Curve (ช่วง valid: $V_P \le V_{GS} \le 0$)
  * `VDD` (V): แรงดันแหล่งจ่ายไฟเลี้ยงวงจร (เงื่อนไข: $V_{DD} > 0$)
  * `RD` (kΩ): ความต้านทานขา Drain (เงื่อนไข: $R_D \ge 0$)
  * `RS` (kΩ): ความต้านทานขา Source (เงื่อนไข: $R_S > 0$ สำหรับวงจร Self-Bias)
* **Outputs:**
  * กราฟ Transfer Curve ($I_D$ หน่วย mA เทียบกับ $V_{GS}$ หน่วย V) ในช่วง $V_P \le V_{GS} \le 0$
  * ค่าจุดทำงาน Q-point: `IDQ` (mA), `VGSQ` (V), `VDSQ` (V)
  * สถานะการทำงาน (`[SATURATED]` หรือ `[WARNING: Out of Saturation]`) และข้อความ `ERROR` หากค่า Input ผิดเงื่อนไข

## 3. Functional Requirements (FR)
* **FR-01 (Input Validation):** ระบบต้องตรวจสอบค่า Input ทั้งหมดก่อนคำนวณ หากพบค่าผิดเงื่อนไขทางฟิสิกส์ (เช่น $V_P \ge 0$, $I_{DSS} \le 0$, $R_S \le 0$) ต้องหยุดการทำงานและแสดง Error Message ทันที
* **FR-02 (Transfer Characteristic):** ระบบต้องคำนวณกระแส $I_D$ จากสมการ Shockley $I_D = I_{DSS}(1 - V_{GS}/V_P)^2$ ในช่วง $V_P \le V_{GS} \le 0$ (โดยให้ $I_D = 0$ เมื่อ $V_{GS} \le V_P$) และพล็อตกราฟ $I_D$–$V_{GS}$ พร้อมระบุหน่วยบนแกน
* **FR-03 (Self-Bias Q-Point Solver):** ระบบต้องแก้สมการจุดตัดระหว่างสมการ Shockley และเส้นโหลด Self-Bias ($V_{GS} = -I_D R_S$) เพื่อหาค่า $I_{DQ}, V_{GSQ}, V_{DSQ}$ โดยเลือกรากที่อยู่ในช่วง $V_P \le V_{GSQ} \le 0$ เท่านั้น
* **FR-04 (Operating Region Check):** ระบบต้องตรวจสอบเงื่อนไข $V_{DSQ} \ge V_{GSQ} - V_P$ หากไม่เป็นจริงต้องแสดงคำเตือน (`WARNING`) ว่าวงจรไม่อยู่ในย่าน Saturation และแบบจำลอง Shockley ไม่ครอบคลุม

## 4. Non-Functional Requirements (NFR)
* **NFR-01 (Unit Consistency):** ผลลัพธ์ตัวเลขและแกนกราฟทุกจุดต้องระบุหน่วยกำกับ (`mA`, `V`, `kΩ`) อย่างชัดเจน และห้ามนำค่าต่างหน่วยมาคำนวณโดยไม่แปลง
* **NFR-02 (Fail-Safe Output):** โปรแกรมต้องไม่แสดงผลลัพธ์ตัวเลขที่ผิดพลาดว่าเป็นค่าสำเร็จ หาก Input ไม่ผ่านการตรวจสอบ (Error ≠ Result)

## 5. Acceptance Criteria (เกณฑ์การตรวจรับ)
* **AC-01 (Zero Bias):** เมื่อป้อน $I_{DSS} = 8\text{ mA}, V_P = -4\text{ V}, V_{GS} = 0\text{ V}$ ต้องได้ $I_D = 8.0\text{ mA}$
* **AC-02 (Cutoff):** เมื่อป้อน $V_{GS} \le V_P$ (เช่น $V_{GS} = -4\text{ V}$ หรือ $-5\text{ V}$) ต้องได้ $I_D = 0\text{ mA}$
* **AC-03 (Valid Self-Bias):** เมื่อป้อน $V_{DD} = 15\text{ V}, R_D = 2\text{ k}\Omega, R_S = 1\text{ k}\Omega, I_{DSS} = 8\text{ mA}, V_P = -4\text{ V}$ โปรแกรมต้องคำนวณค่า $I_{DQ}, V_{GSQ}, V_{DSQ}$ ที่ผ่านเงื่อนไข Saturation ได้ถูกต้อง
* **AC-04 (Low VDD Warning):** เมื่อเปลี่ยน $V_{DD} = 6\text{ V}$ (ใช้ค่าอื่นเหมือน AC-03) โปรแกรมต้องแจ้งเตือน `WARNING` ว่าหลุดย่าน Saturation
* **AC-05 (Invalid Input Rejection):** เมื่อป้อน $V_P = 4\text{ V}$ (ค่าบวก) หรือ $V_{GS} = 1\text{ V}$ โปรแกรมต้องแจ้ง `ERROR` และไม่พล็อตกราฟ

## 6. Out-of-Scope
* ไม่รองรับการวิเคราะห์สัญญาณขนาดเล็ก (AC Analysis), P-channel JFET, MOSFET, วงจร Voltage-Divider Bias, Web UI และโปรแกรมจำลอง SPICE

## 7. Architecture & Data Flow

```mermaid
flowchart LR
    Input[Input]
    Validation[Validation]
    Transfer[Transfer Model]
    Solver[Self-Bias Solver]
    Plot[Plot]
    Warning[Warning]

    Input --> Validation
    Validation --> Transfer
    Validation --> Solver
    Transfer --> Plot
    Solver --> Plot
    Solver --> Warning
```
**Design reviewed and approved by me**
เหตุผล: โครงสร้างแยกส่วนตรวจสอบ Input ออกจากโมดูลคำนวณ Transfer Curve และ Self-Bias Solver อย่างชัดเจน ทำให้ตรวจสอบหน่วยและเงื่อนไขย่าน Saturation ได้ง่าย