--!nonstrict
-- Plays HunterMoves on the skinned hunter by turning its Bones on this client: no Animation asset is needed.
-- The old rig on Motor6D joints has no Bones: new() gives nil for it, and the client swings its joints as before.

local Moves = require(script.Parent:WaitForChild("HunterMoves"))

local FADE = 0.16 -- seconds from one movement into the next
local CATCH_HOLD = 1.2
-- What the movement was made for, in studs a second: the round goes faster or slower with the real speed.
local MADE_FOR = { Crawl = 10, Charge = 15 }
-- When something heavy lands, as a part of the round, and how hard.
local BLOWS = {
	Crawl = { { 0, 0.8 }, { 0.5, 1 } },
	Charge = { { 0, 1 }, { 0.47, 0.6 } },
	Catch = { { 0.44, 1.3 } },
}

local HunterAnim = {}

local function numbers(text: string)
	local out = {}
	for n in text:gmatch("%S+") do
		table.insert(out, tonumber(n) / 1000)
	end
	return out
end

local moves = {}
for name, move in Moves do
	local bones = {}
	for bone, text in move.bones do
		bones[bone] = numbers(text)
	end
	moves[name] = { seconds = move.seconds, rate = move.rate, move = numbers(move.move), bones = bones }
end
HunterAnim.moves = moves

-- Three numbers of a list of frames at `t` seconds.
function HunterAnim.at(list, rate: number, t: number): (number, number, number)
	local last = #list / 3 - 1
	local f = math.clamp(t * rate, 0, last)
	local i = math.min(math.floor(f), last - 1)
	local k, a = f - i, i * 3
	return list[a + 1] + (list[a + 4] - list[a + 1]) * k,
		list[a + 2] + (list[a + 5] - list[a + 2]) * k,
		list[a + 3] + (list[a + 6] - list[a + 3]) * k
end

-- Did the round pass `at` on its way from `before` to `now` (parts of a round; now < before: it started again)?
function HunterAnim.passed(at: number, before: number, now: number): boolean
	if now >= before then
		return at > before and at <= now
	end
	return at > before or at <= now
end

function HunterAnim.choose(mode: string?, speed: number, catching: boolean): string
	if catching then
		return "Catch"
	elseif mode == "asleep" or mode == nil then
		return "Sleep"
	elseif mode == "search-closet" then
		return "Search"
	elseif speed < 1 then
		return "Listen"
	end
	return if mode == "charge" then "Charge" else "Crawl"
end

local function turnOf(x: number, y: number, z: number): CFrame
	return CFrame.new(0, 0, 0, x, y, z, math.sqrt(math.max(0, 1 - x * x - y * y - z * z)))
end

-- onBlow(strength): a hand or the whole body comes down, now.
function HunterAnim.new(model: Model, onBlow: (number) -> ())
	local bones = {}
	for _, d in model:GetDescendants() do
		if d:IsA("Bone") and moves.Crawl.bones[d.Name] then
			-- the turns are in the model's axes: `rest` is how this bone stands in them
			local rest, up = d.CFrame.Rotation, d.Parent
			while up and up:IsA("Bone") do
				rest = up.CFrame.Rotation * rest
				up = up.Parent
			end
			if up and up:IsA("BasePart") then
				rest = model:GetPivot().Rotation:Inverse() * up.CFrame.Rotation * rest
			end
			table.insert(bones, { bone = d, rest = rest, back = rest:Inverse(), from = CFrame.new() })
		end
	end
	if #bones == 0 then
		return nil
	end

	local name, t, fade, catchUntil = "Sleep", 0, 1, 0
	local anim = {}

	function anim.catch()
		catchUntil = os.clock() + CATCH_HOLD
	end

	function anim.update(dt: number, mode: string?, speed: number)
		local want = HunterAnim.choose(mode, speed, os.clock() < catchUntil)
		if want ~= name then
			for _, b in bones do
				b.from = b.bone.Transform
			end
			name, t, fade = want, 0, 0
		end
		local move = moves[name]
		local before = t / move.seconds
		t += dt * (if MADE_FOR[name] then math.clamp(speed / MADE_FOR[name], 0.5, 1.6) else 1)
		if name ~= "Catch" then
			t %= move.seconds
		end
		for _, blow in BLOWS[name] or {} do
			if HunterAnim.passed(blow[1], before, t / move.seconds) then
				onBlow(blow[2])
			end
		end
		fade = math.min(1, fade + dt / FADE)
		for _, b in bones do
			local list = move.bones[b.bone.Name]
			local turn = if list then turnOf(HunterAnim.at(list, move.rate, t)) else CFrame.new()
			if b.bone.Name == "Pelvis" then
				turn += Vector3.new(HunterAnim.at(move.move, move.rate, t))
			end
			local goal = b.back * turn * b.rest
			b.bone.Transform = if fade < 1 then b.from:Lerp(goal, fade) else goal
		end
	end

	return anim
end

return HunterAnim
