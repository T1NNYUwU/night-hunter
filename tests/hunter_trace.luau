local shim = require("../sim/shim")
local HunterBrain = shim.load("HunterBrain")
local HouseGraph = shim.load("HouseGraph")

local graph = HouseGraph.build()
local start = HouseGraph.SPAWN_ROOM
for _, kind in HunterBrain.KINDS do
	local brain = HunterBrain.new(kind, graph, shim.Random.new(5), start, {})
	local obs = { hunterNode = HouseGraph.DEFAULT_LAIR, players = { "a", "b" }, noises = { 3 }, quiet = { [5] = true, [2] = true }, checked = { [4] = true } }
	local target = brain.decide(obs)
	local tr = brain.trace()
	assert(tr.obs.noises[1] == 3 and #tr.obs.noises == 1, kind .. " noises")
	assert(tr.obs.quiet[1] == 2 and tr.obs.quiet[2] == 5, kind .. " quiet sorted")
	assert(tr.obs.checked[1] == 4, kind .. " checked")
	assert(tr.decision.target == target, kind .. " target")
	assert(tr.decision.ms >= 0, kind .. " ms")
	local reasons = { chase = 1, search = 1, sweep = 1, plan = 1, wander = 1, follow = 1 }
	assert(reasons[tr.decision.reason], kind .. " reason " .. tostring(tr.decision.reason))
	if kind == "rule" then
		assert(tr.belief == nil, "rule has no belief")
		assert(tr.decision.reason == "chase", "rule chases")
		assert(tr.decision.sims == nil)
	else
		local b = tr.belief
		assert(#b.top <= 5 and #b.top >= 1, kind .. " top size")
		for i = 2, #b.top do
			assert(b.top[i - 1][2] >= b.top[i][2], kind .. " top sorted")
		end
		assert(b.entropy >= 0, kind .. " entropy")
		assert(tr.decision.sims == nil or kind == "pomcp")
	end
	if kind == "pomcp" then
		assert(tr.decision.sims == 200, "pomcp sims " .. tostring(tr.decision.sims))
		assert(tr.decision.bestQ ~= nil and tr.decision.reason == "plan")
		-- a non-planning tick (walking / listening) follows the last plan: no sims / bestQ
		local obs2 = { hunterNode = HouseGraph.DEFAULT_LAIR, players = { "a", "b" }, noises = {}, quiet = {}, checked = {}, idle = false }
		local target2 = brain.decide(obs2)
		local tr2 = brain.trace()
		assert(target2 == target, "pomcp follow keeps the target")
		assert(tr2.decision.reason == "follow", "pomcp follow reason " .. tostring(tr2.decision.reason))
		assert(tr2.decision.sims == nil and tr2.decision.bestQ == nil, "pomcp follow has no sims / bestQ")
		assert(tr2.belief ~= nil, "pomcp follow still has a belief")
		-- planning again brings sims back
		brain.decide({ hunterNode = HouseGraph.DEFAULT_LAIR, players = { "a", "b" }, noises = {}, quiet = {}, checked = {}, idle = true })
		local tr3 = brain.trace()
		assert(tr3.decision.reason == "plan" and tr3.decision.sims == 200, "pomcp plans again")
	end
end
print("ok: trace")
