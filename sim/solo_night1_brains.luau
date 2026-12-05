-- One crate-collecting bot alone (like the solo closed-playtest players) vs each hunter brain,
-- night 1, mansion-25, "game" world, 400 seeds: the bot column of the human-vs-bot night-1 table.
--   lune run sim/solo_night1_brains
local shim = require("./shim")
local Sim = shim.load("Sim")
local D = shim.load("Difficulty")
local OpponentModel = shim.load("OpponentModel")
local DefaultModel = shim.load("DefaultModel")
local graph = Sim.MAPS["mansion-25"].build()
local d = D.night(1)
local N = 400
for _, brain in { "rule", "belief", "pomcp", "pomcp+model" } do
	local kind, model = brain, nil
	if brain == "pomcp+model" then
		kind, model = "pomcp", OpponentModel.fromParams(DefaultModel) -- as sim/experiment.luau does
	end
	local wins = 0
	for seed = 1, N do
		local r = Sim.runEpisode({ graph = graph, seed = seed, brain = kind, model = model, players = 1, policy = "collector", world = "game",
			wakeTicks = 16, lair = "random", patrolSpeed = d.patrolSpeed, chargeSpeed = d.chargeSpeed, hearing = d.hearing, quota = D.goal(1) })
		if r.win then wins += 1 end
	end
	print(("%-12s win %d/%d = %.1f%%"):format(brain, wins, N, 100 * wins / N))
end
