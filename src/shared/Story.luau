--!strict
-- The short scenes before the first night and after the last (docs/story.md): what the camera does and what is said.
-- A shot goes from one place to another while it looks from one point to another. Places are measured in the house,
-- { x, height above that floor, z }, on floor `level`. `at` = "hunter" or "painting" finds its place in the game.
-- `door` = "slam": the front door stands open and shuts by itself (doorAngle).
-- Every player sees the same moment: the server says when the scene ends, and at() tells what to show at a time.

export type Shot = { seconds: number, text: string, level: number?, from: { Vector3 }?, to: { Vector3 }?, at: string?, door: string? }

local function V(x: number, y: number, z: number): Vector3
	return Vector3.new(x, y, z)
end

local Story = {}

Story.FADE = 0.5 -- seconds of black at each end of a shot

Story.SCENES = {
	intro = {
		{ seconds = 5.5, level = 0, from = { V(0, 6, 76), V(0, 8, 27) }, to = { V(0, 6.5, 64), V(0, 8, 27) }, text = "เรามาสืบเรื่องบ้านผีสิงบนเขา ที่คนเข้ามาแล้วไม่เคยกลับออกไป" },
		{ seconds = 4.5, level = 0, from = { V(4, 6, 56), V(0, 6, 80) }, to = { V(2, 5.5, 62), V(0, 6, 80) }, door = "slam", text = "แล้วประตูก็ปิดเอง และล็อกเราไว้ข้างใน" },
		{ seconds = 6, at = "painting", text = "บ้านนี้เคยมีเสียงดนตรีทุกคืน จนวันที่เจ้าของบ้านเหลืออยู่คนเดียว" },
		{ seconds = 6, level = 1, from = { V(58, 6, -8), V(0, 5, -8) }, to = { V(44, 6, -8), V(0, 5, -8) }, text = "เขาดับไฟทุกดวง สั่งให้บ้านเงียบ และอยู่ในความมืดจนตามองไม่เห็น" },
		{ seconds = 5.5, at = "hunter", text = "ตอนนี้เขาเหลือแค่หู และได้ยินทุกอย่าง" },
		{ seconds = 4.5, text = "หากุญแจมาไขประตู รอดให้ครบเจ็ดคืน และอย่าส่งเสียง" },
	},
	escaped = {
		{ seconds = 6, level = 0, from = { V(5, 6, 46), V(0, 6, 27) }, to = { V(2, 5.5, 41), V(0, 6, 27) }, text = "ของทั้งสี่ชิ้นกลับมาอยู่ด้วยกันอีกครั้ง" },
		{ seconds = 7, at = "painting", text = "กล่องดนตรีดังขึ้นในโถง และครั้งนี้เขาไม่ได้เดินตามเสียง เขาหยุดฟัง" },
		{ seconds = 6, level = 0, from = { V(0, 6, 58), V(0, 6, 90) }, to = { V(0, 6, 73), V(0, 6, 90) }, text = "กุญแจไขประตูได้ เราเดินออกมาพร้อมเรื่องจริงของบ้านหลังนี้" },
		{ seconds = 4, text = "ในที่สุด บ้านก็ได้พัก" },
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
			local dark = 1 - math.clamp(math.min(t, shot.seconds - t) / Story.FADE, 0, 1)
			return i, math.clamp(t / shot.seconds, 0, 1), if shot.from or shot.at then dark else 1
		end
		t -= shot.seconds
	end
	return #shots, 1, 1
end

-- How far open the front door stands (degrees) in a shot with door = "slam": wide open, then shut in half a second or so.
function Story.doorAngle(along: number): number
	return 100 * (1 - math.clamp((along - 0.35) / 0.12, 0, 1) ^ 2)
end

return Story
