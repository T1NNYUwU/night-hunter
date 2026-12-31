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
	assert(row.players == 2 and row.catch <= row.players, "players in the row")
	assert(type(row.duration) == "number" and row.duration > 0 and row.duration <= 180, "duration in the row")
	assert(row.firstCatchT == nil or row.firstCatchT <= row.duration, "first catch within the night")
	catches[row.brain] += row.catch
end
assert(catches.oracle >= catches.random, `oracle {catches.oracle} < random {catches.random}`)
assert(a.csv:sub(1, 200):match("^experiment,gitCommit,dirty,brain,bot,mapId,seed,players,catch,firstCatchT,duration,meanTruthMass,meanEntropy,meanMs,meanSims,downs,win\n"), "csv header")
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

-- The truth-mass estimator matches the backend's (backend/tests/test_logs.py: hand-computed 0.25).
local function handLog(playerNodes)
	return {
		hunter = {
			{ t = 0.0, node = 1, belief = { top = { { 5, 0.5 }, { 6, 0.5 } }, entropy = 1 }, decision = {} },
			{ t = 1.0, node = 2, belief = { top = { { 5, 0.5 }, { 6, 0.5 } }, entropy = 1 }, decision = {} },
		},
		players = {
			{ t = 0.0, slot = "p1", node = playerNodes[1], state = "walk" },
			{ t = 1.0, slot = "p1", node = playerNodes[2], state = "walk" },
		},
	}
end
assert(math.abs(Experiment.truthMass(handLog({ 5, 7 })) - 0.25) < 1e-12, "truth mass hand value 0.25")
assert(math.abs(Experiment.truthMass(handLog({ 7, 5 })) - 0.25) < 1e-12, "latest row at or before t")
local late = handLog({ 7, 5 })
late.players[2].t = 1.2 -- after hunter t + 0.05: must not count
assert(Experiment.truthMass(late) == 0, "row after t not used")
local downed = handLog({ 5, 7 })
downed.players[1].state = "down"
assert(Experiment.truthMass(downed) == 0, "downed player not counted")
local none = handLog({ 5, 7 })
none.hunter[1].belief, none.hunter[2].belief = nil, nil
assert(Experiment.truthMass(none) == nil, "no belief -> nil")
-- and a real pomcp night's summary uses it
local pr = Sim.runEpisode({ seed = 4, brain = "pomcp", mapId = "mansion-16", players = 2, policy = "hider", seconds = 30, keepLog = true })
local prow = Experiment.summaryRow(pr, pr.log, {})
assert(prow.meanTruthMass == Experiment.truthMass(pr.log) and prow.meanTruthMass ~= nil, "summary uses the log estimator")
print("ok: truth mass estimator")

-- The random baseline is information-free: only room nodes, never a closet opened, deaf to sounds.
for _, mapId in { "mansion-16", "mansion-25" } do
	local graph = Sim.MAPS[mapId].build()
	for seed = 1, 30 do
		local r = Sim.runEpisode({ graph = graph, seed = seed, brain = "random", mapId = mapId, players = 2, policy = "hider", seconds = 120, keepLog = true })
		for i, h in r.log.hunter do
			assert(graph.nodes[h.node].kind == "room", `{mapId} seed {seed} row {i}: random hunter on a hiding spot`)
			assert(graph.nodes[h.decision.target].kind == "room", `{mapId} seed {seed} row {i}: random targets a hiding spot`)
			assert(h.decision.reason == "wander", "random reason")
		end
		for _, e in r.log.events do
			if e.kind == "catch" then
				assert(graph.nodes[e.node].kind == "room", `{mapId} seed {seed}: random caught someone in a closet`)
			end
		end
	end
end
print("ok: random baseline floor")

for night, goal in { 3, 4, 3, 5, 4, 6 } do -- crates on nights 1, 2, 4, 6; fuse boxes on 3, 5
	assert(shim.load("Difficulty").goal(night) == goal, "goal of night " .. night)
end
assert(shim.load("Difficulty").goal(7) == nil, "the last night has no count")
-- A night lasts as long as in the game; only the last one is longer, and "seconds" still wins.
assert(Experiment.settings({ night = 6 }).seconds == 180 and Experiment.settings({ night = 7 }).seconds == 240, "night length")
assert(Experiment.settings({ night = 7, seconds = 60 }).seconds == 60 and Experiment.settings({}).seconds == 180, "seconds override")

-- Experiment settings: passed to Sim, recorded in the header; a random lair is paired across brains.
local cfg = '{"name":"lairtest","brains":["rule","random"],"bots":["hider"],"maps":["mansion-16"],"seeds":[1,4],'
	.. '"lair":"random","wakeTicks":16,"patrolSpeed":13,"hearing":0.9,"seconds":20}'
local e = Experiment.run(cfg)
assert(e.settings.lair == "random" and e.settings.wakeTicks == 16 and e.settings.patrolSpeed == 13 and e.settings.hearing == 0.9, "settings")
local lairs = {}
for _, log in e.logs do
	local run = log.run
	assert(run.lair == "random" and run.wakeTicks == 16 and run.patrolSpeed == 13 and run.hearing == 0.9, "settings in header")
	local key = run.seed
	if lairs[key] then
		assert(lairs[key] == run.lairNode, `seed {key}: lair differs between brains`)
	else
		lairs[key] = run.lairNode
	end
end
local distinct, nDistinct = {}, 0
for _, node in lairs do
	if not distinct[node] then
		distinct[node] = true
		nDistinct += 1
	end
end
assert(nDistinct >= 2, "random lair should vary across seeds")
local d = Experiment.run('{"name":"deftest","brains":["rule"],"bots":["hider"],"maps":["mansion-16"],"seeds":[1,1],"seconds":10}')
assert(d.settings.lair == nil and d.settings.wakeTicks == Sim.DEFAULTS.wakeTicks and d.settings.patrolSpeed == Sim.DEFAULTS.patrolSpeed, "defaults")
assert(d.logs[1].run.lair == "default" and d.logs[1].run.lairNode == Sim.MAPS["mansion-16"].lair, "default lair recorded")
assert(not pcall(Experiment.run, '{"name":"bad","brains":["rule"],"bots":["hider"],"maps":["mansion-16"],"seeds":[1,1],"lair":"somewhere"}'), "bad lair rejected")
print("ok: experiment settings")

-- Held-out opponent model: fitted without the bot under test; "+fit" uses all four bots.
do
	local cfg = '{"name":"ho","brains":["pomcp+fit","pomcp+heldout"],"bots":["hider","decoy"],"maps":["mansion-25"],"seeds":[1,2],"sampleLogs":0,"seconds":30}'
	local t0 = os.clock()
	local r = Experiment.run(cfg)
	assert(#r.rows == 8 and #r.logs == 0, `heldout grid: {#r.rows} rows`)
	local okSeeds = pcall(Experiment.run, '{"name":"x","brains":["rule"],"bots":["hider"],"maps":["mansion-25"],"seeds":[5000,5001]}')
	assert(not okSeeds, "test seeds overlapping the fitting seeds must be refused")
	print(("heldout grid ok in %.1f s"):format(os.clock() - t0))
end
