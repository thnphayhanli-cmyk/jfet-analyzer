# JFET Analyzer — Project Ideas & Scope
**จัดทำโดย:** นายธนภัย หันลี รหัสนักศึกษา B6827526

## Before AI

### 1. แนวคิดเบื้องต้น
- **ผู้ใช้ (Users):** นักศึกษาวิศวกรรมไฟฟ้าที่เรียนวิชา Engineering Electronics
- **ปัญหา (Problem):** การคำนวณจุดทำงาน (Q-point) ของวงจร Self-Bias และวาดกราฟ Transfer Curve ด้วยมือทำได้ช้าและผิดพลาดง่าย
- **Inputs:** พารามิเตอร์ N-channel JFET ได้แก่ $I_{DSS}$ (mA), $V_P$ (V) และค่าอุปกรณ์วงจร $V_{DD}$ (V), $R_D$ (k$\Omega$), $R_S$ (k$\Omega$)
- **Outputs:** กราฟ Transfer Characteristic ($I_D$ vs $V_{GS}$), ค่าจุดทำงาน Q-point ($I_{DQ}, V_{GSQ}, V_{DSQ}$) และข้อความแจ้งเตือนสถานะการทำงาน
- **สิ่งที่ต้องระวังทาง Engineering Electronics:** ค่า $V_P$ ต้องติดลบสำหรับ N-channel, สมการ Shockley ใช้ได้เฉพาะช่วง $V_P \le V_{GS} \le 0$, ต้องตรวจเงื่อนไข Saturation ($V_{DS} \ge V_{GS} - V_P$) และต้องใช้หน่วย mA คู่กับ k$\Omega$ ให้ตรงกัน

### 2. ขอบเขตโครงงาน
- **ชื่อ Project:** N-Channel JFET DC Analyzer
- **Problem Statement:** โปรแกรมนี้สร้างขึ้นเพื่อให้นักศึกษาวิศวกรรมไฟฟ้าใช้คำนวณกราฟ Transfer Characteristic และหาจุดทำงาน Q-point ของวงจร N-channel JFET Self-Bias แบบอัตโนมัติ ช่วยลดความผิดพลาดจากการคำนวณมือและตรวจสอบได้ทันทีว่าวงจรทำงานอยู่ในย่าน Saturation ตามเงื่อนไขของแบบจำลองหรือไม่
- **Minimum Features (ทำวันนี้):**
  1. ตรวจสอบความถูกต้องของค่า Input และหน่วย
  2. คำนวณและพล็อตกราฟ Transfer Curve ($I_D$–$V_{GS}$) พร้อมระบุหน่วยบนแกน
  3. คำนวณ Q-point ($I_{DQ}, V_{GSQ}, V_{DSQ}$) และแจ้งเตือน (Warning) หากไม่เข้าเงื่อนไข Saturation
- **Out-of-Scope:** ไม่ทำ AC Analysis, ไม่รองรับ P-channel JFET หรือ MOSFET, ไม่ทำหน้าเว็บ GUI และไม่ใช้โปรแกรม SPICE
- **เหตุผลที่เลือกขอบเขตนี้:** เพื่อจำกัดขอบเขตให้โฟกัสเฉพาะการวิเคราะห์ DC ตามสมการ Shockley และทำโครงงานให้เสร็จสมบูรณ์พร้อมตรวจสอบความถูกต้องได้จริงภายในเวลาเรียน 3 ชั่วโมง

## AI Review
- **วงจรและสมการที่กำหนด:** ใช้ standard N-channel JFET self-bias โดย Gate ต่อ Ground ผ่านจุดร่วมศูนย์ ไม่มี Gate voltage divider หรือ fixed gate bias; ความสัมพันธ์คือ $V_{GSQ}=-I_{DQ}R_S$ และ $V_{DSQ}=V_{DD}-I_{DQ}(R_D+R_S)$ โดยใช้หน่วย mA, kΩ, และ V ให้สอดคล้องกัน
- **ช่วงกราฟและเงื่อนไขโมเดล:** วาด $I_D$–$V_{GS}$ เฉพาะช่วงโมเดลที่ถูกต้อง $V_P <= V_{GS} <= 0$ V โดยใช้สมการ Shockley; กรณี $V_{DS}=V_{GS}-V_P$ ถือว่าอยู่ใน Saturation ที่ขอบเขต และ $V_{DS}<V_{GS}-V_P$ ให้แจ้งเตือนว่าออกนอกสภาวะ Saturation
- **Validation และขอบเขตจริง:** ค่าที่ทำให้สมการหรือหน่วยไม่สามารถคำนวณได้ควรเป็น Error และหยุดการสร้างกราฟ ขณะ Physical-state issues เช่น Q-point ไม่อยู่ใน Saturation ให้แยกเป็น Warning; ส่วน Gate divider และ P-channel/MOSFET อยู่นอกขอบเขต Lab 5