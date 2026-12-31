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
		assert(select(3, Story.at(name, start)) == 1, `{name} shot {i} does not start from black`)
		start += shot.seconds
		if shot.from then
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
assert(Story.SCENES.intro[2].door == "slam", "the door shuts by itself")
assert(Story.length("caught") == 8, "the caught scene fills the report (REPORT_SECONDS)")
assert(Story.length("intro") <= 40 and Story.length("escaped") <= 40, "a scene is 20-40 seconds")
print("ok: the scenes")
