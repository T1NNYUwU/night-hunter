# ผลการทดลองบนบ้าน 25 ห้อง (2026-12)

> สรุปสั้น: รันทดลองหลักครบ 9,600 คืน (6 สมอง × 4 บอท × 2 แผนที่ × 200 seed) บนโค้ดที่ commit แล้ว (`dirty = false`)
> ผลหลัก: **pomcp และ pomcp+model ดีกว่า rule อย่างมีนัยสำคัญกับบอท hider และ decoy ทั้งสองแผนที่ และกับ collector บนบ้าน 25 ห้อง**
> ส่วน belief ไม่ต่างจาก rule อย่างมีนัยสำคัญที่ใดเลย ทั้งหมดมาจากบอท ยังไม่มีข้อมูลคนจริง

## 1. การตั้งค่า

| รายการ | ค่า |
|---|---|
| experiment / commit | `main` @ `aefb07c790b92e848c19958a5d7e58c2aeb6a3ce` (`dirty = false` ทั้ง 9,600 แถว) |
| วันที่รัน | 2026-12-01 (~19 นาที รวมอัปโหลดเข้า backend local) |
| แผนที่ | `mansion-16` (บ้านเดิม 16 ห้อง), `mansion-25` (บ้านใหม่ 25 ห้อง) |
| บอท | hider, collector, decoy, wanderer |
| สมองปีศาจ | rule, belief, pomcp, pomcp+model และ baseline ของตัวจำลอง: random (พื้น), oracle (เพดาน) |
| seed | 1..200 (ชุดเดียวกันทุกสมอง จึงจับคู่ได้) |
| POMCP | 200 simulations ต่อการวางแผน (`mean_sims` = 200 ทุกแถว) |
| ผู้เล่นต่อคืน | 2 (บอท) |
| ที่มาของตัวเลข | `GET /v1/report?experiment=main&commit=aefb07c` (JSON). mean entropy ไม่อยู่ใน report จึงเฉลี่ยจากคอลัมน์ `mean_entropy` ของตาราง `sim_results` โดยตรง |

`catch_rate` = ผู้เล่นที่ถูกจับ / ผู้เล่นทั้งหมด (ยิ่งสูง ปีศาจยิ่งเก่ง) ·
`gap_closed` = (catch ของสมอง − random) / (oracle − random) ·
McNemar ใช้หน่วย "คืน" (จับได้อย่างน้อย 1 คนหรือไม่) จับคู่ตาม seed กับ rule:
**n10** = คืนที่สมองนี้จับได้แต่ rule จับไม่ได้, **n01** = ตรงข้าม; ถ้าคู่ที่ไม่ตรงกันน้อยกว่า 25 ใช้ exact binomial ไม่งั้น chi-square (continuity correction)

## 2. ผลต่อแผนที่

### mansion-16

**catch_rate % [95% CI]** (200 คืน × 2 ผู้เล่น = 400 ผู้เล่นต่อช่อง)

| บอท | rule | belief | pomcp | pomcp+model | random | oracle |
|---|---|---|---|---|---|---|
| hider | 42.0 [37.3, 46.9] | 51.7 [46.9, 56.6] | 80.2 [76.1, 83.9] | 94.0 [91.2, 95.9] | 63.5 [58.7, 68.1] | 100.0 [99.0, 100.0] |
| collector | 6.8 [4.7, 9.6] | 3.8 [2.3, 6.1] | 6.5 [4.5, 9.4] | 10.0 [7.4, 13.3] | 14.2 [11.2, 18.0] | 53.2 [48.4, 58.1] |
| decoy | 40.5 [35.8, 45.4] | 42.5 [37.7, 47.4] | 72.8 [68.2, 76.9] | 84.5 [80.6, 87.7] | 58.5 [53.6, 63.2] | 100.0 [99.0, 100.0] |
| wanderer | 98.0 [96.1, 99.0] | 99.2 [97.8, 99.7] | 98.5 [96.8, 99.3] | 96.8 [94.5, 98.1] | 90.8 [87.5, 93.2] | 100.0 [99.0, 100.0] |

**gap_closed** (% ของทางจาก random ถึง oracle; ติดลบ = แย่กว่า random)

| บอท | belief | pomcp | pomcp+model |
|---|---|---|---|
| hider | -32% | 46% | 84% |
| collector | -27% | -20% | -11% |
| decoy | -39% | 34% | 63% |
| wanderer | 92% | 84% | 65% |

**McNemar เทียบ rule** (จับคู่ตาม seed ระดับคืน: จับได้อย่างน้อย 1 คนหรือไม่)

| บอท | สมอง | n10 | n01 | p | test | p < 0.05 |
|---|---|---|---|---|---|---|
| hider | belief | 51 | 36 | 0.133 | chi2 | - |
| hider | pomcp | 63 | 3 | 3.8e-13 | chi2 | **ใช่** |
| hider | pomcp+model | 69 | 1 | 1.2e-15 | chi2 | **ใช่** |
| collector | belief | 7 | 15 | 0.134 | exact | - |
| collector | pomcp | 14 | 15 | 1.000 | chi2 | - |
| collector | pomcp+model | 22 | 15 | 0.324 | chi2 | - |
| decoy | belief | 51 | 48 | 0.841 | chi2 | - |
| decoy | pomcp | 64 | 10 | 7.2e-10 | chi2 | **ใช่** |
| decoy | pomcp+model | 68 | 1 | 1.9e-15 | chi2 | **ใช่** |
| wanderer | belief | 0 | 0 | 1.000 | exact | - |
| wanderer | pomcp | 0 | 0 | 1.000 | exact | - |
| wanderer | pomcp+model | 0 | 1 | 1.000 | exact | - |

### mansion-25

**catch_rate % [95% CI]** (200 คืน × 2 ผู้เล่น = 400 ผู้เล่นต่อช่อง)

| บอท | rule | belief | pomcp | pomcp+model | random | oracle |
|---|---|---|---|---|---|---|
| hider | 64.2 [59.4, 68.8] | 57.5 [52.6, 62.3] | 82.8 [78.7, 86.1] | 90.5 [87.2, 93.0] | 54.8 [49.9, 59.6] | 100.0 [99.0, 100.0] |
| collector | 29.8 [25.5, 34.4] | 21.5 [17.8, 25.8] | 45.2 [40.4, 50.1] | 51.2 [46.4, 56.1] | 17.5 [14.1, 21.5] | 61.5 [56.6, 66.1] |
| decoy | 52.2 [47.4, 57.1] | 50.5 [45.6, 55.4] | 77.2 [72.9, 81.1] | 84.8 [80.9, 87.9] | 58.8 [53.9, 63.5] | 100.0 [99.0, 100.0] |
| wanderer | 97.8 [95.8, 98.8] | 98.5 [96.8, 99.3] | 97.8 [95.8, 98.8] | 94.8 [92.1, 96.5] | 85.0 [81.2, 88.2] | 100.0 [99.0, 100.0] |

**gap_closed** (% ของทางจาก random ถึง oracle; ติดลบ = แย่กว่า random)

| บอท | belief | pomcp | pomcp+model |
|---|---|---|---|
| hider | 6% | 62% | 79% |
| collector | 9% | 63% | 77% |
| decoy | -20% | 45% | 63% |
| wanderer | 90% | 85% | 65% |

**McNemar เทียบ rule** (จับคู่ตาม seed ระดับคืน: จับได้อย่างน้อย 1 คนหรือไม่)

| บอท | สมอง | n10 | n01 | p | test | p < 0.05 |
|---|---|---|---|---|---|---|
| hider | belief | 20 | 29 | 0.253 | chi2 | - |
| hider | pomcp | 24 | 2 | 3.8e-05 | chi2 | **ใช่** |
| hider | pomcp+model | 26 | 2 | 1.4e-05 | chi2 | **ใช่** |
| collector | belief | 24 | 39 | 0.078 | chi2 | - |
| collector | pomcp | 51 | 22 | 0.001 | chi2 | **ใช่** |
| collector | pomcp+model | 59 | 21 | 3.5e-05 | chi2 | **ใช่** |
| decoy | belief | 37 | 34 | 0.812 | chi2 | - |
| decoy | pomcp | 44 | 4 | 1.8e-08 | chi2 | **ใช่** |
| decoy | pomcp+model | 44 | 2 | 1.5e-09 | chi2 | **ใช่** |
| wanderer | belief | 0 | 0 | 1.000 | exact | - |
| wanderer | pomcp | 0 | 0 | 1.000 | exact | - |
| wanderer | pomcp+model | 0 | 0 | 1.000 | exact | - |

หมายเหตุ: wanderer ทุกสมองเกือบเต็ม 100% (เพดานของบอทชนิดนี้) จึงไม่มีอะไรให้เปรียบเทียบ (n10, n01 เป็น 0 หรือ 1)
และ gap_closed ของ wanderer ไม่ควรตีความ เพราะ random เองก็จับได้ 85-91% แล้ว

## 3. Truth mass, entropy และ survival

| สมอง | mean truth mass | mean entropy |
|---|---|---|
| belief | 0.0634 | 3.402 |
| pomcp | 0.0663 | 3.389 |
| pomcp+model | 0.0820 | 3.228 |

truth mass = ความเชื่อที่ให้กับโหนดจริงของผู้เล่น (ยิ่งสูงยิ่งดี), entropy ยิ่งต่ำยิ่งมั่นใจ, เฉลี่ยบนทุกคืน/บอท/แผนที่ของสมองนั้น
(rule/random/oracle ไม่มี particle filter จึงไม่มีค่า) opponent model ทำให้ความเชื่อคมขึ้นเล็กน้อย

Survival (Kaplan-Meier ตามสมอง ดู `survival.png`): log-rank p ของเงื่อนไขในตัวจำลองทั้งหมดในรายงาน = 0.0
(float underflow จึงอ่านเป็น p < 0.001) · `logrank_p_human` = null (ยังไม่มีคนเล่น)

ค่า catch เฉลี่ยรวมทุกแผนที่/บอท (`sim_to_real`, ฝั่ง sim): rule 0.539, belief 0.532, random 0.554, pomcp 0.701, pomcp+model 0.758, oracle 0.893

## 4. รูป

- `catch.png` catch rate พร้อม CI: ![catch](results-2026-12/catch.png)
- `survival.png` Kaplan-Meier: ![survival](results-2026-12/survival.png)
- `truthmass.png` truth mass ต่อสมอง: ![truthmass](results-2026-12/truthmass.png)
- `ladder.png` gap_closed เฉลี่ยต่อสมอง: ![ladder](results-2026-12/ladder.png)

## 5. เทียบกับ M4 (16 ห้องเดิม) ดูทิศทางเท่านั้น

ตัวเลขใน [m4-research.md](m4-research.md) มาจากตัวจำลองรุ่นก่อน (100 คืน/แถว) จึงเทียบค่าตรง ๆ ไม่ได้ สิ่งที่เปลี่ยน:

1. เพิ่มบ้านใหม่ 25 ห้อง (`mansion-25`); `mansion-16` คงไว้เป็นจุดเทียบ
2. RNG ใหม่ และแก้การผสม seed (`aefb07c`: avalanche-mix ให้ seed เรียงกันไม่สัมพันธ์กัน)
3. แก้ขนาดห้องที่ planner ใช้บน mansion-16 (room-size fix)
4. 200 seed ต่อช่อง (เดิม 100) และใช้ McNemar แบบจับคู่แทน z-test

ทิศทางที่ **ยังเหมือนเดิม**: pomcp ดีกว่า belief และ rule กับ hider และ decoy (mansion-16: hider 80.2% vs 42.0% / 51.7%, decoy 72.8% vs 40.5% / 42.5%);
pomcp+model ดีที่สุดเมื่อเทียบกับ rule, belief, pomcp (hider 94.0%, decoy 84.5%); wanderer ชนเพดานทุกสมอง; belief ไม่ชนะ rule อย่างมีนัยสำคัญ

ทิศทางที่ **ต่างจากเดิม**: collector บน mansion-16 เดิม pomcp+model ได้ 31.5% ตอนนี้ได้เพียง 10.0% และไม่ต่างจาก rule (p = 0.32);
แต่บน mansion-25 collector ให้ผลชัด (rule 29.8% → pomcp 45.2% → pomcp+model 51.2%, ทั้งคู่ p < 0.01)
นอกจากนี้ random จับ collector บน mansion-16 ได้ 14.2% สูงกว่า rule/belief/pomcp (6.8/3.8/6.5%) และ random ชนะ rule กับ hider บน mansion-16 (63.5% vs 42.0%)
ทำให้ gap_closed ติดลบ: random ไม่ได้เป็นพื้นต่ำสุดเสมอไป ควรอธิบายตรง ๆ ในเล่ม (ยังไม่ได้สืบสาเหตุ)

## 6. ข้อจำกัด

1. **บอทเท่านั้น** ยังไม่มีข้อมูลคนจริง (`human_nights = 0`, `sim_to_real.human` เป็น null ทุกสมอง) ห้ามสรุปเป็นผลกับผู้เล่นจริง
2. **ยังไม่ได้จับ Studio parity fixture** จึงยังไม่ยืนยันว่า Studio ให้ผลเท่า Lune กับการรันชุดนี้
3. ความเป็นอิสระภายในคืน (`meta.notes`): `catch_rate` นับผู้เล่นในคืนเดียวกันเป็นอิสระต่อกัน ทั้งที่เจอปีศาจตัวเดียวกัน
   CI ของ catch_rate จึงแคบกว่าความจริงเล็กน้อย; McNemar ระดับคืนไม่มีปัญหานี้
4. ผลของ sim เป็น experiment@commit เดียว (`main@aefb07c`) และ seed จับคู่ได้เฉพาะภายในชุดนี้
5. random/oracle เป็นตัวอ้างอิงของตัวจำลอง ไม่ใช่สมองที่ปล่อยจริง และ gap_closed ไม่มีความหมายเมื่อ random ใกล้ oracle (wanderer)
6. ข้อจำกัดเดิมจาก M4 ยังอยู่: observation ของ POMCP ย่อเหลือ 2 ค่า, opponent model ไม่ปรับตัวระหว่างเล่น
