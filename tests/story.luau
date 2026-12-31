-- The scenes: every moment has a shot, every camera stands and looks inside the house, and the server's skip rule holds.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local Vector3 = roblox.Vector3
local env = setmetatable({ Vector3 = Vector3, CFrame = roblox.CFrame }, { __index = _G })
local function load(name)
	return luau.load(fs.readFile("src/shared/" .. name .. ".luau"), { environment = env })()
end
local Story, HouseGraph = load("Story"), load("HouseGraph")

for name, shots in Story.SCENES do
	local start = 0
	for i, shot in shots do
		local index, along, dark = Story.at(name, start + shot.seconds / 2)
		assert(index == i and math.abs(along - 0.5) < 1e-6, `{name} shot {i}: got {index} at {along}`)
		assert(dark == (if shot.from or shot.at then 0 else 1), `{name} shot {i}: dark {dark}`)
		assert(select(3, Story.at(name, start)) == (if i > 1 and shots[i - 1].joins then 0 else 1), `{name} shot {i} does not start from black`)
		start += shot.seconds
		if shot.outside then
			local _, z0 = Story.carAt(shot, 0)
			local _, z1 = Story.carAt(shot, 1)
			assert(z0 == shot.car[1] and math.abs(z1 - shot.car[2]) < 1e-6, `{name} shot {i}: the car starts at {z0}, ends at {z1}`)
			local last = z0
			for k = 0, 20 do
				local x, z = Story.carAt(shot, k / 20)
				assert((z - last) * (z1 - z0) >= 0, `{name} shot {i}: the car rolls back`)
				last = z
				assert(z < 141 or z > 159 or math.abs(x) + 3.4 < 6.8, `{name} shot {i}: the car hits the gate at x {x}`)
				assert(z > 30 and z < 1090 and math.abs(x) < 7.6)
				local fog = Story.fogAt(shot, k / 20)
				assert(fog >= 0 and fog <= 1)
				local eye = shot.from[1]:Lerp(shot.to[1], k / 20)
				local ez = eye.Z + (if shot.ride then z else 0)
				assert(eye.Y > 2.5 and (ez < 160 or math.abs(eye.X + (if shot.ride then x else 0)) < 11), `{name} shot {i}: the camera is off the road`)
			end
			if shot.joins then
				assert(Story.fogAt(shot, 1) == 1 and Story.fogAt(shots[i + 1], 0) == 1, "only fog hides a cut")
			end
		elseif shot.from then
			local rooms = {}
			for k, p in { shot.from[1], shot.to[1] } do
				local room = HouseGraph.roomAt(p + Vector3.new(0, shot.level * HouseGraph.LEVEL_HEIGHT, 0))
				assert(room and HouseGraph.ROOMS[room].level == shot.level, `{name} shot {i}: camera {k} is outside the house`)
				table.insert(rooms, room)
			end
			assert(rooms[1] == rooms[2], `{name} shot {i}: the camera goes through a wall`)
		end
	end
	assert(math.abs(start - Story.length(name)) < 1e-6)
	assert(Story.at(name, 1e9) == #shots and Story.at(name, -5) == 1)
end
assert(Story.doorAngle(0) == 100 and Story.doorAngle(0.35) == 100 and Story.doorAngle(0.5) == 0 and Story.doorAngle(1) == 0)
assert(Story.SCENES.intro[5].door == "slam", "the door shuts by itself")
assert(Story.length("caught") == 8, "the caught scene fills the report (REPORT_SECONDS)")
assert(Story.length("intro") <= 45 and Story.length("escaped") <= 45, "a scene is 20-45 seconds")
assert(Story.SCENES.intro[1].outside and Story.SCENES.escaped[#Story.SCENES.escaped].outside, "they come and leave by car")
print("ok: the scenes")
