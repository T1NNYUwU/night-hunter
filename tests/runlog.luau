local json = require("@lune/serde")
local shim = require("../sim/shim")
local RunLog = shim.load("RunLog")

local function encode(v)
	return json.encode("json", v)
end

local function build()
	local log = RunLog.new({
		runId = "r1", source = "sim", mode = "solo", condition = "pomcp", night = 1, mapId = "house",
		players = 2, gitCommit = "abc", configHash = "h", seed = 7, startedAt = 0,
	})
	local trace = {
		obs = { noises = { 3 }, quiet = { 2 }, checked = { 4 } },
		belief = { top = { { 5, 0.6 }, { 6, 0.4 } }, entropy = 0.9 },
		decision = { target = 5, reason = "plan", sims = 200, bestQ = 1.5, ms = 2 },
	}
	log:hunter(0, 1, trace)
	log:hunter(0.5, 5, trace, 12.34, -3.06)
	for i = 0, 19 do
		log:player(i * 0.1, if i % 2 == 0 then "p1" else "p2", 12.34 + i, -5.678, 1, 90.6 + i, 3, "alive", i % 2 == 0)
	end
	log:event(1.2, "door", "p1", 3, { open = true })
	return log
end

local t = build():finish({ survived = true })
for _, k in { "run", "hunter", "players", "events", "outcome" } do
	assert(t[k] ~= nil, "missing " .. k)
end
assert(t.run.schema == 2 and t.run.playerHz == 10 and t.run.runId == "r1" and t.run.seed == 7)
assert(#t.hunter == 2 and #t.players == 20 and #t.events == 1)
assert(t.hunter[1].node == 1 and t.hunter[1].obs.noises[1] == 3 and t.hunter[1].belief.entropy == 0.9)
assert(t.hunter[1].decision.reason == "plan")
assert(t.hunter[1].x == nil and t.hunter[2].x == 12.3 and t.hunter[2].z == -3.1)
local p = t.players[1]
assert(p.x == 12.3 and p.z == -5.7 and p.yaw == 91 and p.floor == 1 and p.node == 3 and p.slot == "p1" and p.light == true)
assert(p.yaw == math.floor(p.yaw))
assert(t.events[1].kind == "door" and t.events[1].extra.open == true and t.events[1].who == "p1")
assert(t.outcome.survived == true)
do local l = build(); l:finish({}); assert(not pcall(function() l:finish({}) end), "finish twice must error") end

-- thin: one halving
local full = #encode(t)
RunLog.thin(t, full - 10, encode)
assert(t.run.playerHz == 5, "playerHz " .. tostring(t.run.playerHz))
assert(#t.players == 10, "rows " .. #t.players)
assert(t.players[1].slot == "p1" and t.players[2].slot == "p2", "keeps first per slot")
assert(#encode(t) <= full - 10)

-- thin: terminates when rows cannot shrink
local t2 = build():finish({})
RunLog.thin(t2, 1, encode)
assert(#t2.players == 2, "min rows " .. #t2.players)
assert(t2.run.playerHz < 10)
print("ok: runlog")
