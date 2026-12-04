-- Solo crate-collecting bot vs the belief hunter on mansion-25, nights 1 and 2, in the simple and the
-- "game" world: the bot side of the human comparison in docs/sim-fidelity-2026-12.md.
--   lune run sim/solo_nights
local shim = require("./shim")
local Sim = shim.load("Sim")
local D = shim.load("Difficulty")
local graph = Sim.MAPS["mansion-25"].build()
for _, night in { 1, 2 } do
	local d = D.night(night)
	for _, w in { false, true } do
		local wins, downs, firsts, nf, durs = 0, 0, 0, 0, 0
		local N = 400
		for seed = 1, N do
			local r = Sim.runEpisode({ graph = graph, seed = seed, brain = "belief", players = 1, policy = "collector", world = w and "game" or nil,
				wakeTicks = 16, lair = "random", patrolSpeed = d.patrolSpeed, chargeSpeed = d.chargeSpeed, hearing = d.hearing, quota = D.goal(night) })
			if r.win then wins += 1 end
			if r.downs > 0 then downs += 1 end
			if r.firstCatch then firsts += r.firstCatch; nf += 1 end
			durs += r.duration
		end
		print(("night %d %-6s win %.0f%%  down %.0f%%  first-down %.0f s  night length %.0f s"):format(night, w and "game" or "simple", 100 * wins / N, 100 * downs / N, firsts / math.max(nf, 1), durs / N))
	end
end
