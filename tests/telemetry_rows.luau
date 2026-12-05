-- The pure parts of the game's schema-2 telemetry (server-side snapshot -> rows, header, outcome, encoding).
local json = require("@lune/serde")
local roblox = require("@lune/roblox")
local shim = require("../sim/shim")
local TelemetryRows = shim.load("TelemetryRows")
local HouseGraph = shim.load("HouseGraph")
local RunLog = shim.load("RunLog")
local Vector3 = roblox.Vector3

local graph = HouseGraph.build()

local function near(a, b, eps)
	return math.abs(a - b) <= (eps or 1e-6)
end

-- a room on each level, and a hiding spot
local byLevel, hide = {}, nil
for _, r in graph.rooms do
	byLevel[r.level] = byLevel[r.level] or r
end
for id, n in graph.nodes do
	if n.kind == "hide" and graph.rooms[n.room].level == 1 then
		hide = id
		break
	end
end
assert(byLevel[1] and byLevel[-1] and hide, "fixture: rooms on levels 1 and -1, a hiding spot upstairs")

---------------------------------------------------------------- playerSample

do -- upstairs room centre, facing +X, walking, light on
	local r = byLevel[1]
	local pos = Vector3.new(r.center.X + 0.04, r.floorY + 3, r.center.Z - 0.04)
	local x, z, floor, yaw, node, state, light = TelemetryRows.playerSample(graph, pos, 1, 0, false, 0, "walk", true)
	assert(near(x, r.center.X + 0.04) and near(z, r.center.Z - 0.04), "x/z are the house-local position")
	assert(floor == 1, "floor = level of the node's room, got " .. tostring(floor))
	assert(node == r.id, "node = the room, got " .. tostring(node))
	assert(yaw == 90, "facing +X = 90 degrees, got " .. tostring(yaw))
	assert(state == "walk" and light == true)
end

do -- yaw convention: degrees clockwise from +Z, in [0, 360)
	local r = byLevel[0]
	local pos = Vector3.new(r.center.X, r.floorY + 3, r.center.Z)
	local function yawOf(lx, lz)
		local _, _, _, yaw = TelemetryRows.playerSample(graph, pos, lx, lz, false, 0, "walk", false)
		return yaw
	end
	assert(yawOf(0, 1) == 0, "+Z = 0")
	assert(yawOf(0, -1) == 180, "-Z = 180")
	assert(yawOf(-1, 0) == 270, "-X = 270, got " .. tostring(yawOf(-1, 0)))
	assert(yawOf(-0.0001, 1) == 0, "just left of +Z rounds to 0, never 360")
	local y = yawOf(math.sin(math.rad(33.6)), math.cos(math.rad(33.6)))
	assert(y == 34 and y == math.floor(y), "integer degrees, got " .. tostring(y))
end

do -- basement, sprinting
	local r = byLevel[-1]
	local _, _, floor, _, node, state = TelemetryRows.playerSample(graph, Vector3.new(r.center.X, r.floorY + 3, r.center.Z), 0, 1, false, 0, "sprint", false)
	assert(floor == -1 and node == r.id and state == "sprint")
	local _, _, _, _, _, crouch = TelemetryRows.playerSample(graph, Vector3.new(r.center.X, r.floorY + 3, r.center.Z), 0, 1, false, nil, "crouch", false)
	assert(crouch == "crouch")
	local _, _, _, _, _, unknown = TelemetryRows.playerSample(graph, Vector3.new(r.center.X, r.floorY + 3, r.center.Z), 0, 1, false, nil, nil, false)
	assert(unknown == "walk", "no known stance = walk")
	local _, _, _, _, _, bogus = TelemetryRows.playerSample(graph, Vector3.new(r.center.X, r.floorY + 3, r.center.Z), 0, 1, false, nil, "fly", false)
	assert(bogus == "walk", "unknown stance = walk")
end

do -- hidden: the spot from the Hidden attribute wins over the position; down beats everything
	local r = byLevel[0]
	local pos = Vector3.new(r.center.X, r.floorY + 3, r.center.Z) -- (the root may sit anywhere inside the spot)
	local _, _, floor, _, node, state = TelemetryRows.playerSample(graph, pos, 0, 1, false, hide, "sprint", false)
	assert(node == hide and state == "hidden", "hidden in spot " .. hide .. ", got " .. tostring(node) .. " " .. tostring(state))
	assert(floor == 1, "floor follows the spot's room")
	local _, _, _, _, _, down = TelemetryRows.playerSample(graph, pos, 0, 1, true, hide, "sprint", true)
	assert(down == "down", "downed beats hidden")
	local _, _, _, _, _, down2 = TelemetryRows.playerSample(graph, pos, 0, 1, true, 0, "crouch", false)
	assert(down2 == "down", "downed beats stance")
end

do -- standing on a hiding spot's position (not hidden): nodeAt finds the spot
	local n = graph.nodes[hide]
	local rm = graph.rooms[n.room]
	local _, _, _, _, node, state = TelemetryRows.playerSample(graph, Vector3.new(n.pos.X, rm.floorY + 3, n.pos.Z), 0, 1, false, 0, "walk", false)
	assert(node == hide and state == "walk")
end

do -- outside the house: node 0, floor 0
	local _, _, floor, _, node = TelemetryRows.playerSample(graph, Vector3.new(5000, 3, 5000), 0, 1, false, 0, "walk", false)
	assert(node == 0 and floor == 0, "unknown position = node 0, floor 0")
end

---------------------------------------------------------------- header / source

assert(TelemetryRows.source("closed", "public") == "closed")
assert(TelemetryRows.source("public", "closed") == "public")
assert(TelemetryRows.source("sim", "public") == "public", "the game never claims to be the simulator")
assert(TelemetryRows.source(nil, "public") == "public" and TelemetryRows.source(3, "public") == "public")

do
	local h = TelemetryRows.header({
		runId = "0123456789ABCDEF-0123456789ABCDEF", source = "public", mode = "story", condition = "pomcp+model",
		night = 3, players = 2, gitCommit = nil, startedAt = 1700000000, objective = "power", goal = 4,
	})
	assert(h.runId == "0123456789ABCDEF-0123456789ABCDEF" and h.source == "public" and h.mode == "story")
	assert(h.condition == "pomcp+model" and h.night == 3 and h.players == 2)
	assert(h.mapId == "mansion-25", "mapId")
	assert(h.gitCommit == "unknown", "no GitCommit attribute = unknown")
	assert(h.configHash == "", "the game has no config hash")
	assert(h.startedAt == 1700000000 and h.objective == "power" and h.goal == 4)
	assert(h.truthMass == nil and h.meanTruthMass == nil, "the game never sends truth mass")
	assert(TelemetryRows.header({ runId = "r", source = "closed", mode = "experiment", condition = "rule", night = 1, players = 1, gitCommit = "", startedAt = 0 }).gitCommit == "unknown", "empty GitCommit = unknown")
	assert(TelemetryRows.header({ runId = "r", source = "closed", mode = "experiment", condition = "rule", night = 1, players = 1, gitCommit = "abc1234", startedAt = 0 }).gitCommit == "abc1234")
	local long = TelemetryRows.header({ runId = string.rep("x", 80), source = "public", mode = "story", condition = "rule", night = 1, players = 1, startedAt = 0 })
	assert(#long.runId == 64, "runId is capped at 64 chars")
	local f = TelemetryRows.header({ runId = "r", source = "public", mode = "story", condition = "rule", night = 2.4, players = 1, startedAt = 0 })
	assert(f.night == 2, "night is an integer")
	assert(f.roster == nil, "no roster when none given")
	assert(TelemetryRows.header({ runId = "r", source = "closed", mode = "experiment", condition = "rule", night = 1, players = 1, startedAt = 0, roster = {} }).roster == nil, "empty roster is dropped")
	local ro = TelemetryRows.header({ runId = "r", source = "closed", mode = "experiment", condition = "rule", night = 1, players = 1, startedAt = 0, roster = { p1 = { pid = "abc", prior = 2 } } }).roster
	assert(ro and ro.p1.pid == "abc" and ro.p1.prior == 2, "roster passes through")
end

---------------------------------------------------------------- events

do
	local node, extra = TelemetryRows.splitEvent({ node = 7, sound = "hideSlam" })
	assert(node == 7 and extra.sound == "hideSlam" and extra.node == nil, "node moves out of extra")
	local n2, e2 = TelemetryRows.splitEvent({ node = 0 })
	assert(n2 == nil and e2 == nil, "node 0 = unknown; empty extra = nil")
	local n3, e3 = TelemetryRows.splitEvent(nil)
	assert(n3 == nil and e3 == nil)
	local n4, e4 = TelemetryRows.splitEvent({ progress = 2, room = 5 })
	assert(n4 == nil and e4.progress == 2 and e4.room == 5)
end

---------------------------------------------------------------- outcome / finish / encode

do
	local o = TelemetryRows.outcome("Win", 93.456, 4, 4, 3, 1)
	assert(o.result == "Win" and o.duration == 93.5 and o.progress == 4 and o.goal == 4 and o.survivors == 2)
	assert(TelemetryRows.outcome("Fail", 180, 0, 5, 2, 3).survivors == 0, "survivors never below 0 (late joiners)")
	local a = TelemetryRows.outcome("aborted", 12, 1, 3, 2, 0)
	assert(a.result == "aborted" and a.survivors == 2)
end

local function newLog()
	return RunLog.new(TelemetryRows.header({ runId = "run-1", source = "public", mode = "story", condition = "pomcp", night = 1, players = 2, startedAt = 5 }))
end

do
	local log = newLog()
	log:hunter(0.5, 24, { obs = { noises = {}, quiet = {}, checked = {} }, decision = { target = 3, reason = "plan", ms = 1.2 } })
	log:player(0.1, "p1", 1, 2, 0, 90, 1, "walk", false)
	local tbl = TelemetryRows.finish(log, TelemetryRows.outcome("aborted", 1, 0, 3, 2, 0), 0.123456)
	assert(tbl.run.schema == 2 and tbl.run.playerHz == 5 and tbl.run.runId == "run-1")
	assert(tbl.run.logMsMax == 0.123, "logMsMax rounded to 3 decimals, got " .. tostring(tbl.run.logMsMax))
	assert(tbl.outcome.result == "aborted" and #tbl.hunter == 1 and #tbl.players == 1)
end

do -- encodeNight: under the limit -> one encode, untouched; over -> thinned until it fits
	local function encode(v)
		return json.encode("json", v)
	end
	local small = TelemetryRows.finish(newLog(), TelemetryRows.outcome("Win", 1, 1, 1, 1, 0), 0)
	local calls = 0
	local body = TelemetryRows.encodeNight(small, function(v)
		calls += 1
		return encode(v)
	end)
	assert(calls == 1 and json.decode("json", body).run.playerHz == 5, "small night: one encode")
	assert(TelemetryRows.MAX_BYTES == 1_500_000)

	local log = newLog()
	for i = 1, 400 do
		log:player(i * 0.1, "p1", i, i, 0, 0, 1, "walk", false)
		log:player(i * 0.1, "p2", -i, i, 1, 180, 12, "crouch", true)
	end
	local big = TelemetryRows.finish(log, TelemetryRows.outcome("Fail", 40, 0, 3, 2, 2), 0.2)
	local full = #encode(big)
	local thinned = TelemetryRows.encodeNight(big, encode, math.floor(full / 3))
	local decoded = json.decode("json", thinned)
	assert(#thinned <= math.floor(full / 3), "fits the limit")
	assert(decoded.run.playerHz < 5 and #decoded.players < 800, "rows halved and playerHz lowered")
end

---------------------------------------------------------------- send errors

assert(TelemetryRows.isPermanentError("HTTP 422 (Unprocessable Entity)") == true, "422 never succeeds")
assert(TelemetryRows.isPermanentError("HTTP 400 (Bad Request)") == true)
assert(TelemetryRows.isPermanentError("HTTP 413 (Payload Too Large)") == true)
assert(TelemetryRows.isPermanentError("HTTP 401 (Unauthorized)") == false, "wrong key: keep, fix the key, retry")
assert(TelemetryRows.isPermanentError("HTTP 503 (Service Unavailable)") == false)
assert(TelemetryRows.isPermanentError("HttpError: Timedout") == false)
assert(TelemetryRows.isPermanentError("Http requests are not enabled") == false)

---------------------------------------------------------------- logging cost per frame

do -- costs in one frame add up; a new frame starts a new total; the largest frame total is kept
	local c = TelemetryRows.newCost()
	assert(c.maxMs == 0)
	TelemetryRows.addCost(c, 1, 0.1) -- hunter row
	TelemetryRows.addCost(c, 1, 0.05) -- a noise event
	TelemetryRows.addCost(c, 1, 0.05) -- another
	assert(near(c.maxMs, 0.2), "one frame sums its steps, got " .. c.maxMs)
	TelemetryRows.addCost(c, 2, 0.15) -- sampler alone next frame
	assert(near(c.maxMs, 0.2) and near(c.frameMs, 0.15), "new frame resets the running total, max kept")
	TelemetryRows.addCost(c, 2, 0.1)
	assert(near(c.maxMs, 0.25), "the current frame counts as soon as it passes the max")
	TelemetryRows.addCost(c, 7, 0.01)
	assert(near(c.maxMs, 0.25) and near(c.frameMs, 0.01))
end

print("telemetry_rows: ok")
