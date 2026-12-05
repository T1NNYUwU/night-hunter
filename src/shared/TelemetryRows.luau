--!strict
-- The pure parts of the game's research log (schema 2): a server-side player snapshot -> one player
-- row, the run header, events, the outcome and the encoded body. No Roblox services, so it runs
-- under Lune (tests/telemetry_rows.luau); Telemetry.luau (server) feeds it and sends the result.
local HouseGraph = require(script.Parent.HouseGraph)
local RunLog = require(script.Parent.RunLog)

local TelemetryRows = {}

TelemetryRows.MAP_ID = "mansion-25"
TelemetryRows.MAX_BYTES = 1_500_000 -- encoded JSON per night; above this player rows are thinned
TelemetryRows.HIDE_RADIUS = 2.6 -- as HunterService's CLOSET_RADIUS: standing this close to a spot = in it

local SOURCES = { closed = true, public = true } -- "sim" is the simulator's alone
local STANCES = { walk = true, sprint = true, crouch = true }

-- One player row from what the server knows (allocation-free: scalars in, scalars out).
--   localPos       HumanoidRootPart position minus the house origin
--   lookX, lookZ   the root's LookVector
--   hiddenNode     the player's Hidden attribute (spot node, 0/nil = not hidden)
--   stance         the player's Stance attribute (walk / sprint / crouch, set by PlayerKit)
-- Returns x, z, floor (level of the node's room, 0 if unknown), yaw (integer degrees clockwise
-- from +Z seen from above, 0..359), node (0 = not on the graph), state, light.
-- state precedence: down > hidden > sprint / crouch > walk.
function TelemetryRows.playerSample(graph: any, localPos: Vector3, lookX: number, lookZ: number, downed: boolean,
	hiddenNode: any, stance: any, light: boolean): (number, number, number, number, number, string, boolean)
	local hidden = type(hiddenNode) == "number" and hiddenNode > 0 and graph.nodes[hiddenNode] ~= nil
	local node = if hidden then hiddenNode else (HouseGraph.nodeAt(graph, localPos, TelemetryRows.HIDE_RADIUS) or 0)
	local floor = 0
	local n = node > 0 and graph.nodes[node]
	if n then
		local room = graph.rooms[n.room]
		floor = if room and room.level then room.level else 0
	end
	local yaw = math.round(math.deg(math.atan2(lookX, lookZ))) % 360
	local state = if downed then "down"
		elseif hidden then "hidden"
		elseif type(stance) == "string" and STANCES[stance] then stance
		else "walk"
	return localPos.X, localPos.Z, floor, yaw, node, state, light
end

-- The DataSource attribute if it names a game source, else the default.
function TelemetryRows.source(attr: any, default: string): string
	return if type(attr) == "string" and SOURCES[attr] then attr else default
end

-- info: { runId, source, mode, condition, night, players, gitCommit?, startedAt, objective?, goal?, placeVersion?, surveyCode?, items? }
-- (items: tonight's objective pieces when the night starts, { kind, x, z, floor } in house-local studs, for the replay map.)
-- (surveyCode: closed runs only, the same for every night of the run; links a survey answer to the logs.)
-- (truth mass is never part of it: the backend computes that from the log.)
function TelemetryRows.header(info: { [string]: any }): { [string]: any }
	local commit = info.gitCommit
	return {
		runId = string.sub(tostring(info.runId), 1, 64),
		source = info.source,
		mode = info.mode,
		condition = info.condition,
		night = math.floor(info.night),
		mapId = TelemetryRows.MAP_ID,
		players = info.players,
		gitCommit = if type(commit) == "string" and commit ~= "" then commit else "unknown",
		configHash = "",
		startedAt = info.startedAt,
		objective = info.objective,
		goal = info.goal,
		placeVersion = info.placeVersion,
		items = info.items,
		surveyCode = if type(info.surveyCode) == "string" and info.surveyCode ~= "" then info.surveyCode else nil,
		roster = if type(info.roster) == "table" and next(info.roster) then info.roster else nil,
	}
end

-- Old-style event data { node = n, ... } -> node (nil when 0 / missing), extra (nil when empty).
function TelemetryRows.splitEvent(data: { [string]: any }?): (number?, { [string]: any }?)
	if not data then
		return nil, nil
	end
	local node, extra = nil, nil
	for k, v in data do
		if k == "node" then
			node = if type(v) == "number" and v > 0 then v else nil
		else
			extra = extra or {}
			extra[k] = v
		end
	end
	return node, extra
end

-- survivors = players at the start minus the players who went down at least once tonight.
function TelemetryRows.outcome(result: string, duration: number, progress: number, goal: number, players: number, downedPlayers: number): { [string]: any }
	return {
		result = result,
		duration = math.round(duration * 10) / 10,
		progress = progress,
		goal = goal,
		survivors = math.clamp(players - downedPlayers, 0, math.max(players, 0)),
	}
end

-- Closes the log; logMsMax = the most one logging step cost on the server (ms).
function TelemetryRows.finish(log: any, outcome: { [string]: any }, logMsMax: number): { [string]: any }
	local tbl = log:finish(outcome)
	tbl.run.logMsMax = math.round(logMsMax * 1000) / 1000
	return tbl
end

-- Logging cost per frame (run.logMsMax): every logging step done in the same frame (sampler, hunter
-- row + trace, noise / catch_try / other events) adds to that frame's total; maxMs = the largest total.
function TelemetryRows.newCost(): { frame: number, frameMs: number, maxMs: number }
	return { frame = -1, frameMs = 0, maxMs = 0 }
end

function TelemetryRows.addCost(cost: { frame: number, frameMs: number, maxMs: number }, frame: number, ms: number)
	if frame ~= cost.frame then
		cost.frame = frame
		cost.frameMs = 0
	end
	cost.frameMs += ms
	if cost.frameMs > cost.maxMs then
		cost.maxMs = cost.frameMs
	end
end

-- JSON body for one night: thinned (player rows halved per slot) until it fits maxBytes.
function TelemetryRows.encodeNight(tbl: { [string]: any }, encode: (any) -> string, maxBytes: number?): string
	local limit = maxBytes or TelemetryRows.MAX_BYTES
	local body = encode(tbl)
	if #body <= limit then
		return body
	end
	RunLog.thin(tbl, limit, encode)
	return encode(tbl)
end

-- A send error that retrying can never fix (the backend rejected the log itself): drop that night.
function TelemetryRows.isPermanentError(message: string): boolean
	local code = tonumber(string.match(message, "HTTP (%d%d%d)"))
	return code == 400 or code == 413 or code == 422
end

return TelemetryRows
