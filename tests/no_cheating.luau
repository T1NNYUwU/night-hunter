-- The hunter does not cheat: what it decides depends only on what it heard, never on where the players are.
--   1. Every observation the simulator hands a brain holds nothing but the allowed senses.
--   2. Replaying the same observations to a fresh brain in an empty house (no players anywhere) gives the same
--      decision and the same belief on every tick.
--   3. The check itself works: a brain that peeks at the players' real positions fails it.
local shim = require("../sim/shim")
local HunterBrain = shim.load("HunterBrain")
local HouseGraph = shim.load("HouseGraph")
local OpponentModel = shim.load("OpponentModel")
local DefaultModel = shim.load("DefaultModel")
local Rng = shim.load("Rng")
local Sim = shim.load("Sim")

-- `seen` (exact node of a caught player) is only used by the game, through brain.reset.
local ALLOWED = { hunterNode = true, players = true, noises = true, quiet = true, checked = true, idle = true, patrolSpeed = true }
local graph = HouseGraph.build()
local realNew = HunterBrain.new

-- Plays one simulated night and keeps, per tick, a copy of what the brain was told and what it did.
local function record(kind, seed, opts)
	local ticks, args = {}, nil
	HunterBrain.new = function(k, g, rng, start, o)
		args = { kind = k, start = start, opts = o }
		local brain = realNew(k, g, rng, start, o)
		local decide = brain.decide
		brain.decide = function(obs)
			for key in obs do
				assert(ALLOWED[key], `{kind}: the brain was given "{key}"`)
			end
			for _, key in obs.players do
				assert(type(key) == "string", `{kind}: obs.players must be names only`)
			end
			local tick = {
				obs = {
					hunterNode = obs.hunterNode, players = table.clone(obs.players), noises = table.clone(obs.noises),
					quiet = table.clone(obs.quiet), checked = table.clone(obs.checked), idle = obs.idle, patrolSpeed = obs.patrolSpeed,
				},
			}
			tick.target = decide(obs)
			tick.belief = brain.belief and table.clone(brain.belief)
			table.insert(ticks, tick)
			return tick.target
		end
		return brain
	end
	local result = Sim.runEpisode({
		seed = seed, brain = kind, players = 2, policy = "collector", quota = 3, seconds = 60, world = "game",
		hearing = 0.9, model = opts.model, record = true,
	})
	HunterBrain.new = realNew
	return ticks, args, result
end

-- First tick where a fresh brain, told the same things in an empty house, decides or believes something else.
local function firstDifference(ticks, args, seed): number?
	local brain = realNew(args.kind, graph, Rng.new(seed + 7919), args.start, args.opts)
	for i, tick in ticks do
		if brain.decide(tick.obs) ~= tick.target then
			return i
		end
		for node, p in tick.belief or {} do
			if brain.belief[node] ~= p then
				return i
			end
		end
	end
	return nil
end

local CONDITIONS = {
	{ "rule", "rule", {} },
	{ "belief", "belief", {} },
	{ "pomcp", "pomcp", {} },
	{ "pomcp+model", "pomcp", { model = OpponentModel.fromParams(DefaultModel) } },
}
for _, c in CONDITIONS do
	local name, kind, opts = c[1], c[2], c[3]
	local heard, ticks = 0, 0
	for seed = 1, 3 do
		local rows, args = record(kind, seed, opts)
		for _, row in rows do
			heard += #row.obs.noises
		end
		ticks += #rows
		local at = firstDifference(rows, args, seed)
		assert(at == nil, `{name} seed {seed}: decision {at} changed when only the players' positions were taken away`)
	end
	assert(heard > 0, name .. ": heard nothing, so this proved nothing")
	print(`  {name}: {ticks} decisions equal, {heard} sounds heard`)
end

-- Control: send the hunter to where player 1 really is. The replay has no players, so it must be caught out.
local rows, args, result = record("rule", 1, {})
for i, row in rows do
	local real = result.trajectories[1][i]
	if real and real.node > 0 then
		row.target = real.node
	end
end
assert(firstDifference(rows, args, 1) ~= nil, "the check did not notice a brain that peeks")
print("ok: no cheating")
