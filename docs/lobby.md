# Lobby (2026-12-31)

ที่รวมกลุ่มก่อนเข้าคฤหาสน์: ห้องพักรถม้าตีนเขา มีเตาผิง วิทยุ และประตูสี่บาน
ยืนบนพรมหน้าประตูเดียวกัน 1 ถึง 4 คน ครบเวลาแล้วไปคฤหาสน์ของกลุ่มตัวเอง ไม่ปนกับกลุ่มอื่น

| เรื่อง | ค่า | อยู่ที่ |
|---|---|---|
| คนต่อกลุ่ม | 1 ถึง 4 | `src/shared/Party.luau` |
| เวลารอ | 20 วินาทีจากคนแรก | `Party.WAIT` |
| ครบ 4 คน หรือมีคนเพิ่งเข้ามา | อย่างน้อยหรือเหลือ 5 วินาที | `Party.SOON` |
| คฤหาสน์รอคนที่โหลดช้า | 25 วินาที | `PARTY_WAIT` ใน `src/server/NightCycle.luau` |

- วิทยุ: กด E ปิดหรือเปิดเพลง มีผลเฉพาะคนที่กด (`src/lobby/client/Lobby.client.luau`)
- มาจาก lobby แล้วไม่เห็นหน้าแรกของคฤหาสน์ เริ่มฉากเปิดเรื่องพร้อมกันทั้งกลุ่ม
- จบรอบ (หนีได้ หรือแพ้คืนไหนก็ตาม) กลับ lobby เองทั้งกลุ่ม ไม่มีการเริ่มคืนที่ 1 ใหม่ในคฤหาสน์ ถ้าไม่ได้มาจาก lobby จะกลับหน้าแรก
- ถ้าส่งไม่สำเร็จ ลองใหม่เองสูงสุด 4 ครั้ง แล้วขึ้นข้อความบอกผู้เล่น
- การขอความยินยอมเก็บข้อมูลยังถามในคฤหาสน์เหมือนเดิม lobby ไม่เก็บข้อมูลวิจัย
- ถ้าไม่ตั้งค่าอะไร คฤหาสน์ทำงานเหมือนเดิมทุกอย่าง (ไม่มี lobby)

## ตั้งค่าครั้งแรก (ทำใน Studio)

1. ใน experience เดียวกัน สร้าง place ใหม่ชื่อ Lobby (Creator Hub หรือ Asset Manager > Places)
2. เปิด place Lobby ลบ Baseplate กับ SpawnLocation เดิม
3. ก๊อปโฟลเดอร์ `AssetLibrary` ใน ServerStorage ของคฤหาสน์มาใส่ ServerStorage ของ Lobby (ไม่มีก็ได้ จะใช้ชิ้นส่วนธรรมดาแทน)
4. ในโฟลเดอร์ `night-hunter` รัน `rojo serve lobby.project.json --port 34873` แล้วต่อ Rojo จาก place Lobby ที่พอร์ต 34873
5. ServerStorage ของ Lobby: เพิ่ม attribute `MansionPlaceId` (number) = place id ของคฤหาสน์
6. ServerStorage ของคฤหาสน์: เพิ่ม attribute `LobbyPlaceId` (number) = place id ของ Lobby
7. Publish ทั้งสอง place แล้วตั้ง Lobby เป็น start place ใน Creator Hub

ลองวาร์ปใน Studio ได้ด้วยโหมด Test หรือ Team Test ([เอกสาร Roblox](https://create.roblox.com/docs/projects/teleport))
