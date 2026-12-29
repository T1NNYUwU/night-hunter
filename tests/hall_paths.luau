-- The hunter walks round (never through) the walled stairs of the Entrance Hall, and up a flight to whoever stands on it.
local shim = require("../sim/shim")
local HouseGraph = shim.load("HouseGraph")
local Vector3 = shim.Vector3 or require("@lune/roblox").Vector3

-- Inside the walls: under a flight (wall to wall 7.2 wide) or under the landing.
local function solid(p): boolean
	if p.Y > 0.05 then
		return false -- (on the steps)
	end
	local x, z = math.abs(p.X), p.Z
	local landing = (x < 6.6 and z > 12.4 and z <= 20) or (z > 20 and math.sqrt(x * x + (z - 20) ^ 2) < 6.6)
	local straight = z >= 31.5 and z < 40 and math.abs(x - 22.5) < 3.6
	local r = math.sqrt((x - 7) ^ 2 + (z - 31.5) ^ 2)
	local curve = z < 31.5 and x > 7 and r > 11.9 and r < 19.1
	return landing or straight or curve
end

local spots = {
	Vector3.new(0, 0, 10), Vector3.new(0, 0, 2.5), Vector3.new(-22, 0, 2), Vector3.new(22, 0, 2), Vector3.new(-33, 0, 31), Vector3.new(33, 0, 31),
	Vector3.new(0, 0, 30), Vector3.new(9, 0, 30), Vector3.new(-14, 0, 33), Vector3.new(0, 0, 60), Vector3.new(-22.5, 0, 44), Vector3.new(22.5, 0, 44), Vector3.new(0, 0, 90),
}
for _, a in spots do
	for _, b in spots do
		local at, len = a, 0
		local path = HouseGraph.detour(1, a, b)
		table.insert(path, b)
		for _, q in path do
			local d = (q - at).Magnitude
			for k = 0, math.ceil(d * 4) do
				local p = at:Lerp(q, k / math.max(1, math.ceil(d * 4)))
				assert(not solid(p), `{a} -> {b} goes through the stairs at {p}`)
				assert(math.abs(p.X) < 35, `{a} -> {b} goes through a wall at {p}`)
			end
			at, len = q, len + d
		end
		assert(len < (a - b).Magnitude + 75, `{a} -> {b} is {len} long`)
	end
end
assert(#HouseGraph.detour(1, spots[7], spots[10]) == 0, "open floor needs no corner")
assert(#HouseGraph.detour(1, spots[1], spots[7]) > 2, "behind the stairs to the lion: round them")

-- Someone on a step: the walk ends on the flight, climbing from its foot.
local step = Vector3.new(-22.5, 0, 35)
local goal = HouseGraph.offHole(1, step)
assert(goal.Y > 1 and goal.Y < 6, `on the flight, at {goal}`)
local up = HouseGraph.detour(1, spots[1], goal)
assert((up[#up] - goal).Magnitude < 8 and up[1].Y == 0, "climbs to them from the floor")
assert(HouseGraph.offHole(1, spots[7]) == spots[7], "the floor before the lion is floor")
print("ok hall paths")
