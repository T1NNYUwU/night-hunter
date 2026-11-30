-- The POMCP travel estimate uses the room size of the graph it plans on (Sim stamps graph.roomSize);
-- a graph without one (the game's) keeps HouseGraph.ROOM_SIZE.
local shim = require("../sim/shim")
local Sim = shim.load("Sim")
local HunterBrain = shim.load("HunterBrain")
local HouseGraph = shim.load("HouseGraph")
local Pomcp = shim.load("Pomcp") -- the same cached table HunterBrain uses

local seen
local new = Pomcp.new
Pomcp.new = function(...)
	local planner = new(...)
	local plan = planner.plan
	planner.plan = function(node, filters, belief, model, ctx)
		seen = ctx.roomTicks
		return plan(node, filters, belief, model, ctx)
	end
	return planner
end

local function ticksFor(graph, lair)
	seen = nil
	local brain = HunterBrain.new("pomcp", graph, shim.Random.new(1), 1, {})
	brain.decide({ hunterNode = lair, players = { "a" }, noises = {}, quiet = {}, checked = {}, patrolSpeed = 12 })
	return seen
end

local m16, m25 = Sim.MAPS["mansion-16"], Sim.MAPS["mansion-25"]
assert(ticksFor(m16.build(), m16.lair) == 4, "mansion-16: 24 studs / 12 / 0.5 = 4 ticks, got " .. tostring(seen))
assert(ticksFor(m25.build(), m25.lair) == 6, "mansion-25: 36 studs = 6 ticks, got " .. tostring(seen))
assert(ticksFor(HouseGraph.build(), HouseGraph.DEFAULT_LAIR) == 6, "game graph (no roomSize): 6 ticks, got " .. tostring(seen))
Pomcp.new = new
print("ok: planner room size")
