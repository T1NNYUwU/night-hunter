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

-- Every other room: between its middle, its doors, its stairs and its hiding spots nothing leads through a straight
-- flight or over an opening, and nothing leaves the room.
local graph = HouseGraph.build()
local boxes = {} -- [room] = { x0, z0, x1, z1 }
for _, r in graph.rooms do
	boxes[r.id] = {}
	for _, h in r.holes do
		table.insert(boxes[r.id], h)
	end
end
for _, s in HouseGraph.STAIRS do
	if not s.arc then
		for _, h in graph.rooms[s.high].holes do -- (the opening above a flight has the flight's outline)
			if math.abs((h.x0 + h.x1) / 2 - (s.lx + s.hx) / 2) < 1 then
				table.insert(boxes[s.low], h)
			end
		end
	end
end
local checked = 0
for _, r in graph.rooms do
	if #boxes[r.id] > 0 then
		local at = { r.center }
		for _, p in graph.passages do
			if p.a == r.id then
				table.insert(at, p.pts[1])
			elseif p.b == r.id then
				table.insert(at, p.pts[#p.pts])
			end
		end
		for _, id in graph.roomNodes[r.id] do
			table.insert(at, graph.nodes[id].pos)
		end
		for _, a in at do
			for _, b in at do
				a, b = HouseGraph.offHole(r.id, a), HouseGraph.offHole(r.id, b)
				local from = a
				local path = HouseGraph.detour(r.id, a, b)
				table.insert(path, b)
				for _, q in path do
					for k = 0, 40 do
						local p = from:Lerp(q, k / 40)
						for _, h in boxes[r.id] do
							assert(not (p.X > h.x0 and p.X < h.x1 and p.Z > h.z0 and p.Z < h.z1), `{r.name}: {a} -> {b} goes through the stairs at {p}`)
						end
						assert(p.X > r.x0 and p.X < r.x1 and p.Z > r.z0 and p.Z < r.z1, `{r.name}: {a} -> {b} leaves the room at {p}`)
					end
					from = q
				end
				checked += 1
			end
		end
	end
end
assert(checked > 100, "the rooms with stairs were not checked")

-- Someone on the laundry stairs: up from the foot. Pressed against its side: the floor beside it.
local mid = HouseGraph.offHole(22, Vector3.new(66.5, -14, -35))
assert(mid.Y > -10 and mid.Y < -3, `on the laundry flight, at {mid}`)
assert(#HouseGraph.detour(22, graph.rooms[22].center, mid) > 3, "climbs the laundry flight")
local beside = HouseGraph.offHole(22, Vector3.new(60.8, -14, -35))
assert(beside.Y == -14 and beside.X > 59 and beside.X < 60.8, `beside the flight, at {beside}`)

-- No foot sinks into a step: a flight's points lie on the edges of its steps.
for _, p in graph.passages do
	if p.kind == "stairs" then
		for i = 2, #p.pts - 1 do
			assert(p.pts[i].Y >= math.min(graph.rooms[p.b].floorY, graph.rooms[p.a].floorY + (i - 1)), "a foot sinks into a step")
		end
	end
end
print(`ok hall paths ({checked} ways past the other stairs)`)
