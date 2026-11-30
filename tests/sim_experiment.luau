local fs = require("@lune/fs")
local shim = require("../sim/shim")
local Sim = shim.load("Sim")
local Experiment = require("../sim/experiment")

-- One episode with a log: schema v2 from the sim, one hunter row per decision, player rows per tick.
for _, mapId in { "mansion-25", "mansion-16" } do
	for _, brain in { "random", "oracle", "pomcp" } do
		local r = Sim.runEpisode({ seed = 3, brain = brain, mapId = mapId, players = 2, policy = "hider", seconds = 20, keepLog = true })
		local log = r.log
		assert(log, `{mapId}/{brain}: no log`)
		assert(log.run.schema == 2 and log.run.source == "sim" and log.run.seed == 3, "header")
		assert(log.run.mapId == mapId and log.run.playerHz == 2, "header map/hz")
		assert(#log.hunter > 0 and #log.players > 0, "rows")
		local h = log.hunter[1]
		assert(h.decision and h.decision.target and h.obs, "hunter row shape")
		if brain == "random" then
			assert(h.decision.reason == "wander" and h.belief == nil and h.decision.ms == 0, "random trace")
		elseif brain == "oracle" then
			assert(h.decision.reason == "chase" and h.belief == nil, "oracle trace")
		else
			assert(h.belief and h.belief.entropy >= 0, "pomcp belief")
		end
		local p = log.players[1]
		assert(p.slot == "p1" and p.yaw == 0 and p.light == false and type(p.x) == "number", "player row")
		assert(log.outcome and log.outcome.survivors == 2 - r.caught, "outcome")
	end
end

-- Without keepLog nothing changes for existing callers.
assert(Sim.runEpisode({ seed = 1, brain = "rule", players = 1, seconds = 10 }).log == nil, "log only on request")

-- The smoke grid: 2 brains x 1 bot x 1 map x 3 seeds.
local text = fs.readFile("experiments/smoke.json")
local a = Experiment.run(text)
assert(#a.rows == 6, `expected 6 rows, got {#a.rows}`)
local catches = { random = 0, oracle = 0 }
for _, row in a.rows do
	assert(row.experiment == "smoke" and row.bot == "hider" and row.mapId == "mansion-25", "row fields")
	assert(type(row.gitCommit) == "string" and type(row.dirty) == "boolean", "git fields")
	catches[row.brain] += row.catch
end
assert(catches.oracle >= catches.random, `oracle {catches.oracle} < random {catches.random}`)
assert(a.csv:sub(1, 120):match("^experiment,gitCommit,dirty,brain,bot,mapId,seed,catch,firstCatchT,meanTruthMass,meanEntropy,meanMs,meanSims\n"), "csv header")
assert(#a.logs == 6, "sampleLogs default keeps every smoke log (3 <= 10 per condition)")
for _, log in a.logs do
	assert(log.run.configHash == a.configHash and log.run.gitCommit == a.gitCommit, "log header carries run provenance")
end

local b = Experiment.run(text)
for _, log in a.logs do
	assert(log.run.runId:find("sim-" .. a.gitCommit:sub(1, 7) .. "-", 1, true) == 1 and #log.run.runId <= 64, "runId has the commit and fits 64: " .. log.run.runId)
end
assert(a.csv == b.csv, "rerun gives different CSV bytes")

-- meanSims counts only planning turns.
local row = Experiment.summaryRow({ caught = 0 }, {
	hunter = {
		{ decision = { reason = "plan", sims = 200, ms = 2 }, belief = { entropy = 1 } },
		{ decision = { reason = "plan", sims = 100, ms = 4 } },
		{ decision = { reason = "search", sims = 200, ms = 0 }, belief = { entropy = 3 } },
	},
}, {})
assert(row.meanSims == 150 and row.meanEntropy == 2 and row.meanMs == 2, "summary means")
local lf = text:gsub("\r\n", "\n")
assert(Experiment.run((lf:gsub("\n", "\r\n"))).configHash == a.configHash, "configHash ignores line endings")
assert(Experiment.hash("a") == "e40c292c", "FNV-1a 32")
print(`ok: sim experiment (oracle {catches.oracle} vs random {catches.random} catches)`)

-- Empty lists stay lists in JSON.
local json = Experiment.encode({ hunter = { { obs = { noises = {}, quiet = {}, checked = {} } } }, events = {} })
assert(not json:find(":{}", 1, true), "empty list encoded as object: " .. json)
print("ok: json lists")
