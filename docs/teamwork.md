# ทำงานเป็นทีม (อ่านอันนี้ก่อนเริ่ม)

## ภาพรวมใน 1 นาที

```
 VS Code ──(Rojo)──▶ Roblox Studio          โค้ด: ทุกคนเขียนในเครื่องตัวเอง
    │                                          Rojo ส่งโค้ดเข้า Studio ทันทีที่กด save
   Git ◀──▶ GitHub                           GitHub: ที่รวมโค้ดของทุกคน

 Roblox Studio ◀──(Team Create)──▶ เพื่อน    แมพ: แต่งบ้านด้วยกันใน experience เดียว
```

ของในเกมอยู่ 2 ที่ ต้องรู้ว่าอะไรอยู่ที่ไหน:

| อะไร | อยู่ที่ไหน | แชร์ยังไง |
|---|---|---|
| โค้ดทั้งหมด (`src/`): ปีศาจ AI, กลางคืน, ประตู, ซ่อนตู้ | GitHub | git |
| **UI** (หน้าแรก, HUD, ร้านค้า) | GitHub (`src/client`) | git |
| **แสง** (ความมืด, หมอก, โคมทุกดวง, ไฟฉาย) | GitHub ([lighting.md](lighting.md)) | git |
| ตัวบ้าน (ผนัง พื้น บันได ประตู) | GitHub (สร้างจากโค้ด) | git |
| **เฟอร์นิเจอร์ที่จัดวาง + โมเดลใน AssetLibrary** | ใน experience บน Roblox | Team Create |
| ค่าตั้ง place: `Lighting.Technology = Future`, `StreamingEnabled = false` | ใน experience บน Roblox | Team Create |

**ใช้ experience เดียวกันทั้งทีม** อย่าแยกคนละ experience ไม่งั้นเฟอร์นิเจอร์กับโมเดลจะคนละชุด รวมกันไม่ได้

## ติดตั้งครั้งแรก (ทุกคน ครั้งเดียว)

1. ติดตั้ง Git, VS Code และ Rokit:
   ```bash
   winget install Git.Git
   ```
   ```bash
   winget install Microsoft.VisualStudioCode
   ```
   ```bash
   winget install Rojo.Rokit
   ```
2. ปิด terminal แล้วเปิดใหม่ จากนั้นให้ Rokit ตั้งค่าตัวเอง:
   ```bash
   rokit self-install
   ```
3. ดึงโปรเจกต์ (ให้เจ้าของ repo เพิ่มชื่อเป็น Collaborator ก่อน: GitHub → Settings → Collaborators):
   ```bash
   git clone https://github.com/T1NNYUwU/night-hunter.git
   ```
4. **restart เครื่องหนึ่งครั้ง** (ให้ทุกโปรแกรมหา Rokit เจอ) แล้วเข้าโฟลเดอร์ `night-hunter` รัน:
   ```bash
   rokit install
   ```
   ```bash
   rojo plugin install
   ```
   คำสั่งแรกติดตั้ง Rojo เวอร์ชันที่ทีมใช้ (ล็อกไว้ใน `rokit.toml`) คำสั่งที่สองลง plugin ใน Studio ให้ตรงกัน
5. ตรวจ: `rojo --version` ต้องได้ `Rojo 7.7.0`
6. ใน VS Code ลงส่วนเสริม **Luau Language Server** และ **Rojo**
7. เปิด Studio → เปิด experience **7 Nights Hunter** ที่ถูกเชิญไว้ (Team Create)

> อย่ากดปุ่ม "Install Rojo now" ของส่วนเสริม Rojo ใน VS Code ใช้ตัวของ Rokit เท่านั้น เวอร์ชันจะได้ตรงกันทั้งทีม

## เขียนโค้ด (ทำทุกครั้ง)

1. **ดึงของล่าสุดก่อนเริ่มเสมอ**
   ```bash
   git checkout main
   ```
   ```bash
   git pull
   ```
2. **แยก branch ของงานตัวเอง** (ตั้งชื่อตามงาน)
   ```bash
   git checkout -b hunter-sound
   ```
3. **ทดสอบในสำเนาของตัวเอง ไม่ใช่ใน experience กลาง**
   - ใน Studio: File → Save to File As → `test.rbxl` (เก็บนอกโฟลเดอร์โปรเจกต์ หรือในโปรเจกต์ก็ได้ git ไม่เอาไฟล์ `.rbxl`)
   - เปิดไฟล์ `test.rbxl` นั้น แล้วใน terminal ของโฟลเดอร์ `night-hunter`:
     ```bash
     rojo serve
     ```
     (หรือดับเบิลคลิก `start-rojo.bat`) แล้วใน Studio กด Rojo → **Connect**
   - แก้โค้ดใน VS Code กด save แล้ว Studio อัปเดตทันที กด Play ทดสอบได้เลย
4. **ส่งงาน**
   ```bash
   git add -A
   ```
   ```bash
   git commit -m "feat: hunter hears footsteps on stairs"
   ```
   ```bash
   git push -u origin hunter-sound
   ```
   แล้วเปิด **Pull Request** บน GitHub ให้เพื่อนอีกคนดู กด merge เข้า `main` เมื่อโอเค

### กฎ 3 ข้อ ที่กันงานทับกัน
1. **ห้ามแก้สคริปต์ใน Studio** แก้ใน VS Code เท่านั้น ไม่งั้น Rojo ทับทิ้งตอนซิงก์ครั้งต่อไป
2. **ห้ามต่อ Rojo เข้า experience กลางพร้อมกันสองคน** โค้ดคนละ branch จะผลัดกันทับไปมา
3. **ห้าม commit คีย์ลับ** (`.env`, API key, ลิงก์ฐานข้อมูล) และไฟล์แมพ `.rbxl` (กันไว้ใน `.gitignore` แล้ว)

## อัปเดตโค้ดเข้า experience กลาง

หลัง merge เข้า `main` แล้ว **ให้คนเดียว**ทำ:
1. `git checkout main` แล้ว `git pull`
2. เปิด experience กลางใน Studio → `rojo serve` → Connect
3. รอซิงก์เสร็จ → Disconnect → กด Ctrl+S

ตกลงกันในกลุ่มแชทก่อนว่าใครเป็นคนทำรอบนี้

## แต่งบ้านและเฟอร์นิเจอร์ (Team Create)

- **แบ่งห้องหรือชั้นกันทำ** อย่าแก้ห้องเดียวกันพร้อมกัน
- กด Ctrl+S บ่อยๆ ถ้าพัง ย้อนได้จาก Version History (Creator Hub → experience → Version History)
- ให้คนเดียวเป็นคนกด **Publish**

โครงสร้างใน `Workspace.NightHunterHouse`:
```
NightHunterHouse
├─ Shell        ผนัง พื้น บันได ประตู หน้าต่าง   ← สร้างจากโค้ด อย่าแก้ด้วยมือ
├─ Furniture    เฟอร์นิเจอร์ทุกชิ้น แยกตามห้อง      ← แก้ได้เต็มที่
└─ Belief*, NightHunterSpawn   ตัวช่วยของเกม
```
- ย้าย หมุน ลบ เพิ่มเฟอร์นิเจอร์ได้ตามสบาย ทุกชิ้นมี Attribute `Kind` (ชนิด) และ `Room` (ห้อง)
- **ที่ซ่อน** (`Hiding wardrobe`, `Hiding table`) ผูกกับจุดในกราฟของปีศาจ ถ้าย้ายข้ามห้อง ต้องแก้ `HIDES` ใน `src/shared/HouseGraph.luau` ด้วย ห้ามลบ Attribute `Node` และชิ้นลูก `PromptPart`, `Inside`, `Eye`
- โมเดลจาก Creator Store **ต้องลบสคริปต์ข้างในและตรวจก่อนทุกครั้ง** (ดู [assets.md](assets.md))

### สร้างตัวบ้านใหม่จากโค้ด (เมื่อผังบ้านเปลี่ยน)
Command Bar (View → Command Bar) ใน Edit mode:
```lua
local rs = game.ReplicatedStorage.NightHunter
local copy = rs:Clone() rs.Parent = nil copy.Parent = game.ReplicatedStorage
local graph = require(copy.HouseGraph).build()
local HB = require(game.ServerScriptService.NightHunter:Clone().HouseBuilder)
HB.build(graph)  -- สร้างผนัง ประตู ใหม่ เฟอร์นิเจอร์ที่จัดไว้ไม่ถูกแตะ
copy:Destroy() rs.Parent = game.ReplicatedStorage
```
**ห้ามใส่** `{ furniture = "reseed" }` ถ้าไม่ได้ตกลงกันก่อน: ล้างเฟอร์นิเจอร์ที่ทุกคนจัดไว้กลับเป็นค่าเริ่มต้นทั้งหมด

## ปุ่มลัดตอนทดสอบ (เฉพาะใน Studio)

- **P** โหมดสงบ: ปีศาจหลับ ไม่มีเสียง คืนไม่จบ ไว้เดินดูแมพ
- **G** ปาของล่อ · **M** เปลี่ยนสมองปีศาจ · **B** โชว์ว่าปีศาจคิดว่าผู้เล่นอยู่ไหน

## ทำไมไม่ใช้ Wally

Wally คือตัวจัดการแพ็กเกจโค้ดสำเร็จรูปของคนอื่น (เช่น ProfileStore สำหรับเซฟข้อมูล, React สำหรับ UI) เกมเราเขียนเองทั้งหมดยังไม่ได้ใช้แพ็กเกจ จึงยังไม่ต้องลง ถ้าวันหนึ่งต้องใช้ ค่อยเพิ่มด้วย `rokit add UpliftGames/wally`
