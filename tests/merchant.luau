-- The day's wall keeps the stairs and side doors shut off; the pedlar's room opens off the near side of it, its way in
-- is clear of the hall's furniture, and the hunter's own graph never hears of it.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local Vector3 = roblox.Vector3
local env = setmetatable({ Vector3 = Vector3, CFrame = roblox.CFrame }, { __index = _G })
local HouseGraph = luau.load(fs.readFile("src/shared/HouseGraph.luau"), { environment = env })()
local Geometry = luau.load(fs.readFile("src/server/HouseGeometry.luau"), { environment = setmetatable({
	Vector3 = Vector3, CFrame = roblox.CFrame, script = { Parent = {} },
	game = { GetService = function()
		return { WaitForChild = function()
			return { WaitForChild = function() end, HouseGraph = {} }
		end }
	end },
	require = function()
		return HouseGraph
	end,
}, { __index = _G }) })()
local wallZ = assert(tonumber(fs.readFile("src/server/Merchant.luau"):match("DAY_WALL_Z = ([%d.]+)")))

local graph = HouseGraph.build()
local hall, shop = graph.rooms[1], Geometry.SHOP
local from, to = Geometry.SHOP_DOOR - Geometry.SHOP_DOOR_WIDTH / 2, Geometry.SHOP_DOOR + Geometry.SHOP_DOOR_WIDTH / 2
assert(from > wallZ + 2 and to < hall.z1 - 2, "the pedlar's archway is not in the front of the hall")
for _, passage in graph.passages do
	if passage.a == 1 or passage.b == 1 then
		local foot = if passage.kind == "stairs" then passage.pts[1] else passage.pos or passage.pts[1]
		assert(foot.Z < wallZ - 3, `a way out of the hall at z {foot.Z} is on the players' side of the wall`)
	end
end
local spawnZ = assert(tonumber(fs.readFile("src/server/HouseBuilder.luau"):match("spawn%.Position = ORIGIN %+ V%(0, 0%.2, (%d+)%)")))
assert(spawnZ > wallZ + 5 and spawnZ < hall.z1, "players appear outside the front of the hall")

-- the room: on the hall's wall, over no other room, one way in, and only in the builders' graph
assert(shop.x0 == hall.x1, "the room does not touch the hall")
for _, r in graph.rooms do
	if r.level == shop.level or r.level == shop.level + 1 then
		assert(r.x1 <= shop.x0 or r.x0 >= shop.x1 or r.z1 <= shop.z0 or r.z0 >= shop.z1, `the pedlar's room runs into {r.name}`)
	end
end
assert(graph.rooms[shop.id] == nil and graph.roomCount == #graph.rooms and HouseGraph.roomAt(shop.center) == nil, "the hunter's graph has the pedlar's room")
local built = Geometry.withShop(graph)
assert(built.roomCount == shop.id and built.rooms[shop.id] == shop and #graph.rooms == shop.id - 1, "withShop changed the graph")
local ways = 0
for _, seg in Geometry.segments(built) do
	if seg.a == shop.id or seg.b == shop.id then
		if seg.doorAt then
			ways += 1
			assert(seg.a == 1 and seg.doorAt == Geometry.SHOP_DOOR and Geometry.isArch(seg), "the way in is not the archway")
			assert(seg.lo < from - 0.5 and seg.hi > to + 0.5, "the archway is wider than its wall")
		end
	end
end
assert(ways == 1, `{ways} ways into the pedlar's room`)

-- furniture
local layout = luau.load(fs.readFile("src/server/FurnitureLayout.luau"), { environment = setmetatable({ Color3 = roblox.Color3, Vector3 = Vector3, CFrame = roblox.CFrame, script = { Parent = {} }, require = function()
	return {}
end }, { __index = _G }) })()
local function lay(room, piece, wall, art)
	layout.rooms[room.id]({
		piece = piece, wall = wall, art = art,
		rug = function() end,
		size = function()
			return Vector3.new(4, 4, 4)
		end,
		dist = function()
			return 35
		end,
	})
end
local function clear(x, along, half)
	local z = hall.center.Z + along
	if x > 20 then
		assert(z + half < from or z - half > to, `something at z {z} stands in the pedlar's archway`)
	end
end
lay(hall, function(kind, x, along)
	clear(x, along, if kind == "sofa" then 3.4 else 1.6)
end, function(_, side, along)
	clear(if side == "E" then 36 else 0, along, 2)
end, function(side, along, width)
	clear(if side == "E" then 36 else 0, along, width / 2)
end)

-- from the archway to the table nothing stands in the way, and the pedlar and his table are there
local seen = {}
lay(shop, function(kind, x, along)
	seen[kind] = { x, along }
	assert(math.abs(x) < 12 and math.abs(along) < 12, `{kind} is outside the room`)
	assert(x > 1 or math.abs(along) > 5, `{kind} stands on the way to the table`)
end, function(kind, side)
	assert(side ~= "W", `{kind} stands by the archway`)
	seen[kind] = true
end, function(side, along, width)
	assert(side ~= "W" or math.abs(along) - width / 2 > Geometry.SHOP_DOOR_WIDTH / 2, "a picture hangs in the archway")
end)
assert(seen.armchair and seen.pedlarTable and seen.pedlarDrapes and seen.armchair[1] > seen.pedlarTable[1], "the pedlar does not sit behind his table")
print("ok: the pedlar's room")

-- how he sits: hands in front of him, thighs level, shins down
local view = luau.load(fs.readFile("src/client/PedlarView.luau"), { environment = setmetatable({ CFrame = roblox.CFrame, script = { Parent = { WaitForChild = function() end } }, require = function()
	return {}
end, game = { GetService = function() end } }, { __index = _G }) })()
local function hand(pose, name)
	local upper, lower = pose[name .. "Shoulder"], pose[name .. "Elbow"]
	local elbow = upper * Vector3.new(0, -1, 0)
	return elbow, elbow + (upper * lower) * Vector3.new(0, -1, 0)
end
local rest = view.pose(0, 1)
for name, side in { Right = 1, Left = -1 } do
	local elbow, at = hand(rest, name)
	assert(at.Z < -0.9 and math.abs(at.Y) < 1.2, `his {name} hand is at {at}`)
	assert(elbow.X * side > 0, `his {name} elbow is inside his body`)
	local knee = rest[name .. "Hip"] * Vector3.new(0, -1, 0)
	local foot = (rest[name .. "Hip"] * rest[name .. "Knee"]) * Vector3.new(0, -1, 0)
	assert(knee.Z < -0.9 and foot.Y < -0.9, `he does not sit: knee {knee}, foot {foot}`)
end
-- a deal: the hand goes up and down twice, he nods twice, and it ends as it began
local ups, nods, last, rising = 0, 0, select(2, hand(rest, "Right")).Y, false
for i = 0, 100 do
	local pose, nod = view.pose(0, i / 100)
	local y = select(2, hand(pose, "Right")).Y
	if rising and y < last - 1e-6 then
		ups += 1
		assert(nod < math.rad(-10), "he does not nod with his hand up")
		nods += 1
	end
	rising, last = y > last + 1e-6, y
end
assert(ups == 2 and nods == 2, `{ups} times up, {nods} nods`)
for _, u in { 0, 1 } do
	local pose, nod = view.pose(0, u)
	assert((select(2, hand(pose, "Right")) - select(2, hand(rest, "Right"))).Magnitude < 1e-3 and math.abs(nod) < 1e-3, "the deal jumps")
end
print("ok: the pedlar sits, nods and moves his hand")
