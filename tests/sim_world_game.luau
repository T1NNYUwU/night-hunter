-- Sim world "game": real walking distances, revive, bots hear the hunter by distance.
local shim = require("../sim/shim")
local Sim = shim.load("Sim")

local function run(seed, policy, brain)
	return Sim.runEpisode({ seed = seed, brain = brain or "pomcp", players = 2, policy = policy, world = "game", wakeTicks = 16, keepLog = true })
end

-- deterministic
local a, b = run(3, "hider"), run(3, "hider")
assert(a.caught == b.caught and a.downs == b.downs and a.revives == b.revives and a.firstCatch == b.firstCatch, "same seed, same night")

-- every room hop now has a real length: neighbours in the mansion are 0..~100 studs apart, not one 36
local graph = Sim.MAPS["mansion-25"].build()
Sim.runEpisode({ graph = graph, seed = 1, brain = "rule", world = "game" })
local lens = {}
for _, row in graph.travel do
	for _, len in row do
		table.insert(lens, len)
	end
end
table.sort(lens)
assert(#lens >= 60 and lens[1] > 5 and lens[#lens] < 200, `travel lengths {lens[1]}..{lens[#lens]}`)

-- the night finds everybody in the spawn room, unless they had an open house by day (daySeconds, as in earlier nights)
local home, away = 0, 0
for seed = 1, 40 do
	for _, day in { false, 30 } do
		local first = Sim.runEpisode({ seed = seed, brain = "rule", players = 2, policy = "collector", quota = 3, world = "game", keepLog = true, daySeconds = day or nil }).log.players
		if not day then
			home += if first[1].node == 1 then 1 else 0
		elseif first[1].node ~= 1 then
			away += 1
		end
	end
end
assert(home == 40 and away >= 30, `spawn room at nightfall: {home}/40 without a day, {40 - away}/40 with one`)

-- revive happens, downs can exceed distinct players caught, and a night ends only when both are down
local revives, extraDowns = 0, 0
for seed = 1, 40 do
	local r = run(seed, "collector", "rule")
	assert(r.caught <= r.players and r.downs >= r.caught, "counts")
	revives += r.revives
	extraDowns += r.downs - r.caught
	if r.allCaught then
		assert(r.log.outcome.result == "Fail", "all down = Fail")
	end
end
assert(revives > 0, "no bot ever revived a teammate")
print(`ok: sim world game (median hop {math.round(lens[#lens // 2])} studs, {revives} revives, {extraDowns} repeat downs in 40 nights)`)
