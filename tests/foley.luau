-- The sheets of short sounds: every name the game asks for exists, the times are sound, a floor gives the right step.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local Enum = require("@lune/roblox").Enum

local times = luau.load(fs.readFile("src/shared/ClipTimes.luau"))()
for name, clip in times do
	assert(clip[3] > clip[2] and clip[2] >= 0, name)
	for other, b in times do
		assert(name == other or clip[1] ~= b[1] or clip[3] <= b[2] or b[3] <= clip[2], `{name} runs into {other}`)
	end
end
local asked = 0
for _, dir in { "src/client", "src/server" } do
	for _, file in fs.readDir(dir) do
		local text = fs.readFile(dir .. "/" .. file)
		if text:find("Clips", 1, true) then
			for line in text:gmatch("[^\n]+") do
				if line:find("Clips.play(", 1, true) or line:find("Clips.at(", 1, true) or line:find("here(", 1, true) or line:find("OWN_SETTLES = ", 1, true) then
					for name in line:gmatch('"(%w+)"') do
						if name ~= "Fail" and name ~= "Breath" and name ~= "table" and name ~= "pant" and name ~= "Result" then
							assert(times[name], `{file} asks for the sound "{name}"`)
							asked += 1
						end
					end
				end
			end
		end
	end
end
assert(asked > 20, `only {asked} names found`)

local env = setmetatable({ Enum = Enum, script = {}, game = { GetService = function() return setmetatable({}, { __index = function() return function(self) return self end end }) end }, require = function() return {} end }, { __index = _G })
local Foley = luau.load(fs.readFile("src/client/Foley.luau"), { environment = env })()
assert(Foley.surface("Step", Enum.Material.Wood) == "stair")
assert(Foley.surface("Rug", Enum.Material.Fabric) == "rug")
assert(Foley.surface("Floor3", Enum.Material.WoodPlanks) == "wood")
assert(Foley.surface("Floor1", Enum.Material.Marble) == "stone")
for _, s in { "stair", "rug", "wood", "stone" } do
	for i = 1, 4 do
		assert(times[s .. i], s .. i)
	end
end
local _, crouch = Foley.stride(6)
local _, walk = Foley.stride(12)
local _, run = Foley.stride(20)
assert(crouch < walk / 2 and walk < run, "quieter when you go slowly")
print(`ok: {asked} short sounds asked for, all there`)
