-- The lobby's doors: who is in a party, when it leaves, and that the carpets lie where the room has floor.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local Vector3 = require("@lune/roblox").Vector3
local env = setmetatable({ Vector3 = Vector3 }, { __index = _G })
local Party = luau.load(fs.readFile("src/shared/Party.luau"), { environment = env })()

-- one person: leaves after the wait, once
local p = Party.new()
assert(not Party.update(p, {}, 0) and p.leavesAt == nil)
assert(not Party.update(p, { "a" }, 10) and p.leavesAt == 10 + Party.WAIT)
assert(not Party.update(p, { "a" }, 10 + Party.WAIT - 0.1))
assert(Party.update(p, { "a" }, 10 + Party.WAIT) and p.away)
assert(not Party.update(p, { "a", "b" }, 99) and #p.members == 1, "nobody joins a party that has left")
Party.release(p)
assert(not p.away and #p.members == 0 and p.leavesAt == nil)

-- walking off: out of the party; the last one off stops the clock
Party.update(p, { "a", "b" }, 0)
Party.update(p, { "b" }, 5)
assert(#p.members == 1 and p.members[1] == "b" and p.leavesAt == Party.WAIT)
Party.update(p, {}, 6)
assert(p.leavesAt == nil)

-- a late newcomer gets a moment; a full party goes soon; a fifth waits for a place
Party.update(p, { "a" }, 100)
Party.update(p, { "a", "b" }, 100 + Party.WAIT - 1)
assert(p.leavesAt == 100 + Party.WAIT - 1 + Party.SOON)
Party.release(p)
Party.update(p, { "a", "b", "c" }, 0)
Party.update(p, { "e", "a", "b", "c", "d" }, 1)
assert(#p.members == Party.MAX and p.leavesAt == 1 + Party.SOON and table.find(p.members, "a") and not table.find(p.members, "d"))
Party.update(p, { "e", "b", "c", "d" }, 2)
assert(table.find(p.members, "d") and p.leavesAt == 2 + Party.SOON)

-- the carpets: inside the room, apart from each other, clear of where people arrive
for i, x in Party.DOORS do
	assert(math.abs(x) + Party.CARPET.halfX <= Party.ROOM.x)
	assert(Party.doorAt(Vector3.new(x, 3, -15)) == i)
	assert(i == 1 or x - Party.DOORS[i - 1] > Party.CARPET.halfX * 2)
end
assert(Party.CARPET.z0 >= -Party.ROOM.z and Party.doorAt(Vector3.new(4, 3, 12)) == nil and Party.doorAt(Vector3.new(0, 3, -15)) == nil)

-- teleport data is not to be trusted
assert(Party.sizeFrom(nil) == nil and Party.sizeFrom("x") == nil and Party.sizeFrom({ party = "4" }) == nil and Party.sizeFrom({ party = 0 / 0 }) == nil)
assert(Party.sizeFrom({ party = 3 }) == 3 and Party.sizeFrom({ party = 1e9 }) == Party.MAX and Party.sizeFrom({ party = -5 }) == 1)
print("ok: the lobby's parties")
