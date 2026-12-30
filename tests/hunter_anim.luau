-- The hunter's movements: every one closes (it goes round without a jump), its turns are real turns, and the
-- choice of movement and the moments of the blows are right.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local function load(path, env)
	return luau.load(luau.compile(fs.readFile(path)), { debugName = path, environment = env })()
end
local Moves = load("src/client/HunterMoves.luau", {})
local parent = { WaitForChild = function(_, name) return name end }
local Anim = load("src/client/HunterAnim.luau", { script = { Parent = parent }, require = function() return Moves end, CFrame = roblox.CFrame, Vector3 = roblox.Vector3 })

local names = 0
for name, m in Anim.moves do
	names += 1
	local frames = math.round(m.seconds * m.rate) + 1
	for bone, list in m.bones do
		assert(#list == frames * 3, `{name} {bone}: {#list / 3} frames, not {frames}`)
		for i = 1, #list, 3 do
			assert(list[i] ^ 2 + list[i + 1] ^ 2 + list[i + 2] ^ 2 <= 1.001, `{name} {bone}: not a turn`)
		end
		for i = 1, 3 do
			assert(math.abs(list[i] - list[#list - 3 + i]) < 0.02, `{name} {bone}: jumps when it starts again`)
		end
		assert(Moves.Crawl.bones[bone], `{bone} is not in Crawl, by which the client knows the bones`)
	end
	local x, y, z = Anim.at(m.move, m.rate, 99)
	assert(x and y and z, "past the end holds the last frame")
end
assert(names == 6, `{names} movements`)

assert(Anim.passed(0.5, 0.45, 0.55) and not Anim.passed(0.5, 0.55, 0.6))
assert(Anim.passed(0, 0.97, 0.02) and not Anim.passed(0.5, 0.97, 0.02))
assert(Anim.choose("asleep", 0, false) == "Sleep" and Anim.choose("search", 10, false) == "Crawl")
assert(Anim.choose("search", 0, false) == "Listen" and Anim.choose("charge", 15, false) == "Charge")
assert(Anim.choose("search-closet", 0, false) == "Search" and Anim.choose("charge", 15, true) == "Catch")
print("ok: hunter_anim")
