--!strict
-- The short scenes before the first night and after the last (docs/story.md): what the camera does and what is said.
-- A shot goes from one place to another while it looks from one point to another. Places are measured in the house,
-- { x, height above that floor, z }, on floor `level`. `at` = "hunter" or "painting" finds its place in the game.
-- `door` = "slam": the front door stands open and shuts by itself (doorAngle).
-- `outside`: the road, the car and the front of the house (client/DriveSet), a place of its own: the house's front wall is
-- z = 0 and looks along +Z, the drive comes down the Z axis to it. There from/to are measured in that place, or with
-- `ride` from the car (its nose is -Z). `car` = where it goes, { z0, z1, x0, x1 }; `pace` = "brake" or "go".
-- `fog` = { from, to, begins, ends }: 0 clear .. 1 nothing to see, between two parts of the shot. `joins`: no black after it.
-- `lightOut` = when the one lit window goes dark. `text` is shown only where there is no picture, or a picture inside the house.
-- `people` = "ride" (in the car), "house" (they walk to the door) or "car" (they walk back to it).
-- Every player sees the same moment: the server says when the scene ends, and at() tells what to show at a time.

export type Shot = {
	seconds: number, text: string, level: number?, from: { Vector3 }?, to: { Vector3 }?, at: string?, door: string?,
	outside: boolean?, ride: boolean?, car: { number }?, pace: string?, fog: { number }?, joins: boolean?, people: string?,
	lightOut: number?,
}


local function V(x: number, y: number, z: number): Vector3
	return Vector3.new(x, y, z)
end

local Story = {}

Story.FADE = 0.5 -- seconds of black at each end of a shot

Story.SCENES = {
	intro = {
		{ seconds = 6.5, outside = true, ride = true, car = { 960, 690 }, people = "ride", fog = { 0.12, 0.12, 0, 1 },
			from = { V(8, 11, 31), V(0, 3.5, -14) }, to = { V(-3.6, 3, 13.5), V(0.6, 3.6, -18) }, text = "คืนนั้นเราขับรถขึ้นเขา ไปสืบเรื่องบ้านผีสิงที่ไม่มีใครเคยหาเจอ" },
		{ seconds = 5, outside = true, ride = true, car = { 690, 480 }, people = "ride", fog = { 0.12, 1, 0.3, 0.85 }, joins = true,
			from = { V(0, 4.15, 0.3), V(0, 3.7, -14) }, to = { V(0, 4.15, -0.1), V(0, 3.7, -14) }, text = "อยู่ๆ หมอกก็ลงจัด จนมองไม่เห็นถนน" },
		{ seconds = 7, outside = true, ride = true, car = { 300, 62 }, pace = "brake", people = "ride", fog = { 1, 0.25, 0.08, 0.6 },
			from = { V(3, 8, 24), V(0, 6, -20) }, to = { V(5, 6, 20), V(0, 15, -62) }, text = "พอพ้นหมอก คฤหาสน์ทั้งหลังก็อยู่ตรงหน้า" },
		{ seconds = 4, outside = true, car = { 62, 62 }, people = "house", fog = { 0.25, 0.25, 0, 1 }, lightOut = 0.55,
			from = { V(-13, 3, 58), V(-6, 15, 0) }, to = { V(-10, 3.4, 47), V(-4, 11.5, 0) }, text = "ไม่มีใครตอบ แต่ประตูเปิดอยู่" },
		{ seconds = 4.5, level = 0, from = { V(4, 6, 56), V(0, 6, 80) }, to = { V(2, 5.5, 62), V(0, 6, 80) }, door = "slam", text = "แล้วประตูก็ปิดเอง และล็อกเราไว้ข้างใน" },
		{ seconds = 5.5, at = "painting", text = "เจ้าของบ้านสั่งให้บ้านเงียบ และอยู่ในความมืดจนตามองไม่เห็น" },
		{ seconds = 5, at = "hunter", text = "ตอนนี้เขาเหลือแค่หู และได้ยินทุกอย่าง" },
		{ seconds = 4.5, text = "หากุญแจมาไขประตู รอดให้ครบเจ็ดคืน และอย่าส่งเสียง" },
	},
	escaped = {
		{ seconds = 5, level = 0, from = { V(5, 6, 46), V(0, 6, 27) }, to = { V(2, 5.5, 41), V(0, 6, 27) }, text = "ของทั้งสี่ชิ้นกลับมาอยู่ด้วยกันอีกครั้ง" },
		{ seconds = 6.5, at = "painting", text = "กล่องดนตรีดังขึ้นในโถง และครั้งนี้เขาไม่ได้เดินตามเสียง เขาหยุดฟัง" },
		{ seconds = 4.5, level = 0, from = { V(0, 6, 58), V(0, 6, 90) }, to = { V(0, 6, 73), V(0, 6, 90) }, text = "กุญแจไขประตูได้" },
		{ seconds = 5.5, outside = true, car = { 56, 56, 6, 6 }, people = "car", fog = { 0.25, 0.25, 0, 1 },
			from = { V(-7, 4.2, 76), V(3, 8, 20) }, to = { V(-9, 4.5, 72), V(3, 7, 26) }, text = "รถยังจอดรออยู่ที่เดิม" },
		{ seconds = 6.5, outside = true, car = { 56, 215, 6, -3 }, pace = "go", people = "ride", fog = { 0.08, 0.08, 0, 1 }, lightOut = 0.5,
			from = { V(6, 3.2, 176), V(0, 17, 40) }, to = { V(7, 4.2, 180), V(0, 17, 40) }, text = "เราขับออกมาพร้อมเรื่องจริงของบ้านหลังนี้" },
		{ seconds = 6, outside = true, car = { 212, 480, -3, -3 }, people = "ride", fog = { 0.25, 1, 0.3, 0.9 },
			from = { V(3, 6, 196), V(-3, 3, 300) }, to = { V(3, 9, 200), V(-3, 3, 300) }, text = "ในที่สุด บ้านก็ได้พัก" },
	},
	caught = {
		{ seconds = 4.5, level = 1, from = { V(-58, 6, -8), V(0, 5, -8) }, to = { V(-46, 6, -8), V(0, 5, -8) }, text = "บ้านกลับมาเงียบอีกครั้ง" },
		{ seconds = 3.5, level = 0, from = { V(0, 6, 60), V(0, 6, 80) }, to = { V(0, 6, 64), V(0, 6, 80) }, text = "จนมีคนกลุ่มใหม่เข้ามาสืบเรื่องบ้านผีสิง" },
	},
} :: { [string]: { Shot } }

function Story.length(scene: string): number
	local sum = 0
	for _, shot in Story.SCENES[scene] do
		sum += shot.seconds
	end
	return sum
end

-- At second t of a scene: which shot, how far into it (0..1), and how black the screen is (0 clear .. 1 black).
function Story.at(scene: string, t: number): (number, number, number)
	local shots = Story.SCENES[scene]
	t = math.clamp(t, 0, Story.length(scene))
	for i, shot in shots do
		if t < shot.seconds or i == #shots then
			local before, after = if i > 1 and shots[i - 1].joins then math.huge else t, if shot.joins then math.huge else shot.seconds - t
			local dark = 1 - math.clamp(math.min(before, after) / Story.FADE, 0, 1)
			return i, math.clamp(t / shot.seconds, 0, 1), if shot.from or shot.at then dark else 1
		end
		t -= shot.seconds
	end
	return #shots, 1, 1
end

-- Even speed, then to a halt.
local function brake(u: number): number
	local steady = 0.5
	local over = math.max(0, u - steady)
	return (u - over * over / (2 * (1 - steady))) / (steady + (1 - steady) / 2)
end

-- Where the car is in an outside shot: x, z.
function Story.carAt(shot: Shot, along: number): (number, number)
	local car = shot.car :: { number }
	local k = if shot.pace == "brake" then brake(along) elseif shot.pace == "go" then 1 - brake(1 - along) else along
	local x0, x1 = car[3] or 0, car[4] or 0
	return x0 + (x1 - x0) * math.min(1, k * 2), car[1] + (car[2] - car[1]) * k
end

function Story.lampsOn(shot: Shot, along: number): boolean
	local car = shot.car :: { number }
	return car[1] ~= car[2] or (shot.people == "car" and along > 0.88)
end

function Story.fogAt(shot: Shot, along: number): number
	local fog = shot.fog :: { number }
	local k = math.clamp((along - fog[3]) / (fog[4] - fog[3]), 0, 1)
	return fog[1] + (fog[2] - fog[1]) * k * k * (3 - 2 * k)
end

-- How far open the front door stands (degrees) in a shot with door = "slam": wide open, then shut in half a second or so.
function Story.doorAngle(along: number): number
	return 100 * (1 - math.clamp((along - 0.35) / 0.12, 0, 1) ^ 2)
end

return Story
