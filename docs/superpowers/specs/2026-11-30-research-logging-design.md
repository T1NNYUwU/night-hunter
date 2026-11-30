# Research logging, simulator and report: design (2026-11-30)

สถานะ: ผ่านการคุยทีละส่วนกับทีมแล้ว (brainstorming 4 ส่วน) รอทีมตรวจไฟล์นี้ก่อนเขียน plan

## เป้าหมาย

ให้โครงงาน "การออกแบบการแก้ปัญหาด้วย AI ภายใต้สถานการณ์ข้อมูลไม่สมบูรณ์" มีข้อมูลครบทั้ง 3 อย่างที่ทีมต้องการ:

1. **เห็นทุกครั้งที่ผีคิด**: ได้ข้อมูลอะไร เชื่ออะไร ตัดสินใจอะไร เพราะอะไร
2. **เห็นผู้เล่นละเอียดพอจะเล่นซ้ำได้**: ละเอียดกว่าห้องที่อยู่ทุก 0.5 วินาที
3. **เปรียบเทียบได้**: ผีแต่ละแบบ, บอท (ตัวจำลอง) กับคนจริง, ผ่านหน้าเว็บและหน้ารายงานสถิติ

## ภาพรวม

```
เกม Roblox (คนจริง)  ──log v2 (gzip, 1 ก้อน/คืน)──▶                       ┌─ หน้ารายการคืน
                                                    backend + Postgres ──┼─ หน้าเล่นซ้ำ
ตัวจำลองบน Lune (บอท) ──สรุปทุกคืน + log ตัวอย่าง──▶                       ├─ หน้าเปรียบเทียบ
                                                                         └─ หน้ารายงาน (สถิติลงเล่ม)
```

หลักสำคัญ: **เกมกับตัวจำลองใช้โค้ดสมองผีชุดเดียวกัน และเขียน log รูปแบบเดียวกัน** การวิเคราะห์และหน้าเว็บชุดเดียวใช้ได้ทั้งสองฝั่ง

## ส่วนที่ 1: รูปแบบ log (schema v2)

1 คืน = 1 log มี 5 ส่วน

| ส่วน | ความถี่ | เนื้อหา |
|---|---|---|
| `run` (หัว) | ครั้งเดียว | `runId, source (closed / public / sim), mode, condition, night, mapId, players, gitCommit, configHash, seed?, startedAt, schema = 2` |
| `hunter[]` | ทุก tick ที่ผีคิด (0.5 วิ) | `t, node, obs {noises, quiet, checked}, belief {top: [[node, p] × 5], entropy}, decision {target, reason: chase / search / sweep / plan / wander, sims?, bestQ?, ms}` |
| `players[]` | ทุก 0.1 วิ | `t, slot, x, z, floor, yaw, node, state (walk / sprint / crouch / hidden / down), light` |
| `events[]` | ทันทีที่เกิด | `t, kind (noise / hide / unhide / item / down / revive / objective / escape / search / catch_try / catch), who, node, extra` |
| `outcome` | ครั้งเดียว | `result, duration, progress, goal, survivors` |

- พิกัดเป็นค่าสัมพัทธ์กับจุดเริ่มของบ้าน ปัด 1 ตำแหน่งทศนิยม ส่วนมุมปัดเป็นองศาจำนวนเต็ม (ลดขนาด)
- ขนาดประมาณ 400 KB ต่อคืน (4 ผู้เล่น, 180 วิ) บีบอัด gzip แล้วราว 60 KB
- **`truthMass`** (ความน่าจะเป็นที่ผีให้กับ node ที่ผู้เล่นอยู่จริง) **ไม่ได้มาจากเกม** backend คำนวณหลังจบคืน ผีไม่เคยรู้ตำแหน่งจริงระหว่างเล่น ซึ่งคงหลัก "ผีไม่โกง" ไว้
- log v1 (27 คืนที่มีอยู่) ยังรับและแสดงได้ แต่ไม่มีส่วน `hunter` และ `players` ละเอียด

## ส่วนที่ 2: ตัวจำลองบน Lune

- รัน `src/shared/*.luau` ชุดเดิมด้วย [Lune](https://github.com/lune-org/lune) จาก command line ไม่ต้องเปิด Studio
- ส่วนที่ต้องแก้ให้รันได้ทั้งสองที่:
  - `require(script.Parent.X)`: งานแรกคือทดลองว่า require แบบ path ใช้ได้ทั้งใน Roblox และ Lune หรือไม่ ถ้าไม่ได้ ใช้ darklua แปลงตอน build ฝั่ง Lune
  - `Vector3` ใช้จาก `@lune/roblox` และ `Random` ถ้า Lune ไม่มี ให้เขียน PRNG ที่ผลซ้ำได้จาก seed
- **ผลต้องซ้ำได้**: ในตัวจำลอง POMCP ใช้จำนวนรอบคงที่ (200) ไม่ใช้งบเวลา 4 ms เพราะงบเวลาทำให้ผลขึ้นกับความเร็วเครื่อง ส่วนในเกมยังใช้งบ 4 ms และ log บันทึก `sims` ที่ใช้จริง
- **Baseline 2 ตัว (เฉพาะตัวจำลอง)**: `random` (เดินสุ่ม = พื้น) และ `oracle` (รู้ตำแหน่งจริง = เพดาน) รายงานผลเป็น "% ของทางจาก random ถึง oracle" และช่องว่างระหว่าง oracle กับผีของเรา = "ราคาของข้อมูลไม่สมบูรณ์"
- **ชุดการทดลองเป็นไฟล์**: `experiments/main.json` = สมอง 6 แบบ × บอท 4 แบบ × แผนที่ 2 แบบ × 200 คืน (ประมาณ 9,600 คืน) seed 1..200 เหมือนกันทุกสมอง
- ผลลัพธ์: แถวสรุปทุกคืน (catch, firstCatchT, meanTruthMass, meanEntropy, meanMs, meanSims) และ log v2 เต็ม 10 คืนต่อเงื่อนไข ส่งเข้า `POST /v1/sim` (admin key) หรือเขียนไฟล์
- ทุกการรันบันทึก `gitCommit` และ `configHash` ถ้ามีไฟล์ที่ยังไม่ได้ commit จะติดป้าย `dirty: true`
- ตรวจความตรงกัน: test ว่า seed เดียวกันใน Studio และ Lune ให้ log `hunter[]` เหมือนกันทุก tick

## ส่วนที่ 3: backend, หน้าเว็บ และรายงาน

**ตาราง** (SQLAlchemy, Postgres บน Render; SQLite ตอนทดสอบ)
- `nights` (มีอยู่แล้ว) เพิ่มคอลัมน์ `schema, source, map_id, git_commit, mean_truth_mass`
- `night_logs`: `night_id, gz (bytes)` 1 แถวต่อคืน แยกจาก `nights` เพื่อให้ query รายการเร็ว
- `sim_results`: แถวสรุปตัวจำลอง `experiment, git_commit, dirty, brain, bot, map_id, seed, catch, first_catch_t, mean_truth_mass, mean_entropy, mean_ms, mean_sims`

**Endpoint ใหม่**
- `POST /v1/nights` รับทั้ง v1 และ v2 (v2 ส่งแบบ gzip)
- `POST /v1/sim` (admin): รับแถวสรุป + log ตัวอย่าง
- `GET /v1/runs?source=&condition=&night=`: รายการคืน
- `GET /v1/runs/{id}/log`: log เต็ม (JSON)
- `GET /v1/report`: ผลสถิติ (JSON) + `GET /v1/report/figures/{name}.png`
- `GET /v1/export/{table}.csv`

**หน้าเว็บ** (HTML + JavaScript ธรรมดา เสิร์ฟจาก FastAPI ไม่ใช้ framework)
1. รายการคืน: ตารางพร้อมตัวกรอง
2. เล่นซ้ำ: แผนผังบ้านจากด้านบน (วาดจากพิกัดใน `house_graph.json`) แยกชั้น, จุดผู้เล่นและผี, heatmap ความเชื่อของผี, แผงข้อความ "ได้ยิน / คิด / ตัดสินใจ", แถบเวลาพร้อมธงเหตุการณ์
3. เปรียบเทียบ: เลือก 2 กลุ่ม เห็นอัตราจับพร้อม CI, กราฟเวลารอด, กราฟ truthMass ตามเวลา, ตำแหน่งบนไม้บรรทัด random ↔ oracle
4. รายงาน: โค้ดสถิติอยู่ใน `backend/app/analysis.py` ที่เดียว คำนวณสดทุกครั้งที่เปิด
   - ตัวจำลอง: McNemar แบบจับคู่ (seed เดียวกัน) + Wilson CI
   - คนจริง: logistic mixed-effects (ผู้เล่นเป็น random effect) และ Kaplan–Meier + log-rank
   - sim-to-real: เทียบอันดับและขนาดผลของแต่ละสมองระหว่างบอทกับคนจริง
   - ปุ่มดาวน์โหลด PNG และ CSV

**สิทธิ์การเข้าถึง**: หน้าดูข้อมูลเปิดสำหรับทุกคนที่มีลิงก์ (ข้อมูลไม่มีชื่อหรือ id ผู้เล่น) ส่วนการเขียนข้อมูลต้องใช้ key

## ส่วนที่ 4: ฝั่งเกม

- **บันทึกความคิดของผี**: `HunterBrain` เพิ่ม `brain.trace()` คืนค่า obs / belief top-5 / entropy / decision / sims / ms ของ tick ล่าสุด ใช้ตัวเดียวกันทั้งเกมและตัวจำลอง
- **ผู้เล่น 10 Hz**: เซิร์ฟเวอร์อ่าน `HumanoidRootPart` บน Heartbeat ทุก 0.1 วิ (ไม่รับค่าจาก client)
- **เหตุการณ์**: ใช้ `telemetry.event(...)` ที่มีอยู่แล้วใน NightCycle และ HideService เพิ่ม `noise` (พร้อมความดัง) และ `catch_try`
- **ส่งไม่หาย**: gzip (`HttpService:PostAsync(url, json, ApplicationJson, Enum.HttpCompression.Gzip, headers)` ซึ่ง Roblox บีบอัดและใส่ `Content-Encoding: gzip` ให้; backend คลายเอง), ถ้า JSON เกิน 1.5 MB ลดความถี่ผู้เล่นเหลือ 0.2 วิ และตั้ง `run.playerHz = 5` (ง่ายกว่าแบ่งก้อน), flush ใน `game:BindToClose`, คิวลองใหม่ตามเดิม
- **สองโหมด**:
  - `closed` (private server, ตั้ง attribute): โหมดทดลองแบบ blind, หน้าขอความยินยอมก่อนเล่น (ไม่ยอมรับ = เล่นได้แต่ไม่บันทึก), รหัสแบบสอบถาม 6 ตัวตอนจบรอบ
  - `public` (ค่าเริ่มต้น): story mode, ข้อความแจ้งสั้น ๆ ว่าเก็บข้อมูลการเล่นแบบไม่ระบุตัวตน
- **ประสิทธิภาพ**: การบันทึกทั้งหมดต้องไม่เกิน 0.5 ms ต่อ tick บนเซิร์ฟเวอร์ (วัดและบันทึกใน log)

## การทดสอบ

- Luau: test ว่า `trace()` ครบทุก field, ตัวเก็บ log สร้าง schema v2 ถูกต้อง, ตัวจำลองซ้ำได้จาก seed, Studio กับ Lune ตรงกัน
- Python: test ของ endpoint ใหม่, การรับ v1 และ v2, การคำนวณ truthMass, ฟังก์ชันสถิติเทียบกับค่าที่คำนวณมือ, golden test เดิมยังผ่าน
- ทดสอบจริง: playtest 1 คืนใน Studio แล้วเปิดดูในหน้าเล่นซ้ำได้

## นอกขอบเขต / ไว้ทำทีหลัง

- **Notebook ในเว็บ**: ไม่เปิด Jupyter บนเซิร์ฟเวอร์ (อันตรายและแรมไม่พอ) ทางเลือกที่จดไว้: แปลง notebook เป็น HTML นิ่งแล้วอัปโหลด ถ้าหน้ารายงานไม่พอ ส่วน notebook ในเครื่องยังใช้ได้โดย import `analysis.py`
- Object storage (S3 / R2): ใช้เมื่อข้อมูลเกิน 1 GB เท่านั้น
- บอทเลียนแบบคนจริง (งานระดับลึก)
- รันตัวจำลองขนานหลายเครื่อง
