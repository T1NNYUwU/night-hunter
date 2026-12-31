-- The day's wall keeps the stairs and side doors shut off; the pedlar's wardrobe stands on its near side, clear of the furniture.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3, CFrame = roblox.CFrame }, { __index = _G })
local HouseGraph = luau.load(fs.readFile("src/shared/HouseGraph.luau"), { environment = env })()
local source = fs.readFile("src/server/Merchant.luau")
local wallZ = assert(tonumber(source:match("DAY_WALL_Z = ([%d.]+)")))
local z = assert(tonumber(source:match("Merchant%.Z = ([%d.]+)")))
local w = assert(tonumber(source:match("Merchant%.SIZE = V%(([%d.]+)")))

local graph = HouseGraph.build()
local hall = graph.rooms[1]
assert(z - w / 2 > wallZ + 0.5, "the wardrobe is behind the wall")
for _, passage in graph.passages do
	if passage.a == 1 or passage.b == 1 then
		local foot = if passage.kind == "stairs" then passage.pts[1] else passage.pos or passage.pts[1]
		assert(foot.Z < wallZ - 3, `a way out of the hall at z {foot.Z} is on the players' side of the wall`)
	end
end
local spawnZ = assert(tonumber(fs.readFile("src/server/HouseBuilder.luau"):match("spawn%.Position = ORIGIN %+ V%(0, 0%.2, (%d+)%)")))
assert(spawnZ > wallZ + 5 and spawnZ < hall.z1, "players appear outside the front of the hall")

local layout = luau.load(fs.readFile("src/server/FurnitureLayout.luau"), { environment = setmetatable({ Color3 = roblox.Color3, Vector3 = roblox.Vector3, CFrame = roblox.CFrame, script = { Parent = {} }, require = function()
	return {}
end }, { __index = _G }) })()
local function clear(x, along, half)
	if x > 20 then
		assert(math.abs(hall.center.Z + along - z) > w / 2 + half, `something at z {hall.center.Z + along} stands in the wardrobe`)
	end
end
layout.rooms[1]({
	piece = function(kind, x, along)
		clear(x, along, 1.5)
	end,
	rug = function() end,
	size = function()
		return roblox.Vector3.new(4, 4, 4)
	end,
	dist = function()
		return 35
	end,
	wall = function(_, side, along)
		clear(if side == "E" then 36 else 0, along, 2)
	end,
	art = function(side, along, width)
		clear(if side == "E" then 36 else 0, along, width / 2)
	end,
})
print("ok: the pedlar's wardrobe")
