-- Runs a grid of simulator nights from an experiment file and writes one summary row per night
-- plus sample schema-2 logs.
--
--   lune run sim/experiment experiments/<name>.json [--post URL]
--
-- Experiment file: { "name", "brains": [...], "bots": [...], "maps": [...], "seeds": [first, last],
--   "sampleLogs": n (default 10), "players": n (default 2), "seconds": n (default: that night's, else 180),
--   "lair": "random" | node id (default: the map's lair), "wakeTicks": n, "patrolSpeed": studs/s,
--   "hearing": multiplier (defaults: Sim.DEFAULTS) }
-- "world": "game" = Sim's world closer to the game (real walking distances, revive, bots hear the hunter by
--   distance; see Sim.runEpisode). "night": n = that night's hunter speeds and hearing and the collector's
--   crate quota from src/shared/Difficulty.luau (explicit patrolSpeed / hearing still win).
-- "random" lair = any room at least 2 rooms from the spawn, drawn from the episode's seeded Rng, so
-- every brain meets the same lair on the same seed. The settings used go into every log header.
-- Brains: rule | belief | pomcp | random | oracle, and "<kind>+model" / "+fit" / "+heldout" = <kind> with
-- an opponent model (see parseBrain). Every brain in a condition gets the same seeds (paired comparison).
-- POMCP runs its fixed 200 simulations per plan (no time budget), so results do not depend on the machine.
--
-- Writes out/<name>/summary.csv and out/<name>/logs.jsonl (sampleLogs nights per brain x bot x map).
-- --post URL sends { rows, logs } to URL/v1/sim in batches of <= 1.5 MB JSON, with X-Api-Key from env NIGHTHUNTER_ADMIN_KEY.
-- Also a module: tests call Experiment.run(jsonText) directly.
local fs = require("@lune/fs")
local net = require("@lune/net")
local process = require("@lune/process")
local serde = require("@lune/serde")
local stdio = require("@lune/stdio")
local shim = require("./shim")

local Sim = shim.load("Sim")
local OpponentModel = shim.load("OpponentModel")
local DefaultModel = shim.load("DefaultModel")
local Difficulty = shim.load("Difficulty")

local Experiment = {}

local MAX_POST_BYTES = 1500000 -- JSON bytes per request (the server limits the body to 2 MB)

Experiment.FIELDS = {
	"experiment", "gitCommit", "dirty", "brain", "bot", "mapId", "seed", "players",
	"catch", "firstCatchT", "duration", "meanTruthMass", "meanEntropy", "meanMs", "meanSims", "downs", "win",
}

-- FNV-1a (32 bit) of the text, as 8 hex digits. Multiply split in two so no double loses bits.
function Experiment.hash(text: string): string
	local h = 2166136261
	for i = 1, #text do
		h = bit32.bxor(h, string.byte(text, i))
		h = (bit32.lshift(h, 24) + h * 403) % 4294967296 -- h * 16777619 mod 2^32
	end
	return ("%08x"):format(h)
end

local function gitInfo(): (string, boolean)
	local head = process.exec("git", { "rev-parse", "HEAD" })
	local status = process.exec("git", { "status", "--porcelain" })
	local commit = if head.ok then (head.stdout:gsub("%s+$", "")) else "unknown"
	return commit, not status.ok or status.stdout:match("%S") ~= nil
end

local function mean(sum: number, n: number): number?
	return if n > 0 then sum / n else nil
end

-- Truth mass of one log, the SAME estimator as the backend's logs.truth_mass: for each hunter row
-- with a belief, the sum of p over belief.top nodes where a living player is (per slot, the player
-- row with the latest t <= hunter t + 0.05, state ~= "down"); the mean over those rows. nil when no
-- hunter row has a belief (rule, random, oracle). Only the top-5 nodes are logged, so it is a lower
-- bound of the full belief's mass.
local function lastAtOrBefore(rows, limit: number)
	local lo, hi, found = 1, #rows, nil
	while lo <= hi do
		local mid = (lo + hi) // 2
		if rows[mid].t <= limit then
			found, lo = rows[mid], mid + 1
		else
			hi = mid - 1
		end
	end
	return found
end

function Experiment.truthMass(log): number?
	local bySlot, slots = {}, {}
	for _, p in log.players or {} do
		if not bySlot[p.slot] then
			bySlot[p.slot] = {}
			table.insert(slots, p.slot)
		end
		table.insert(bySlot[p.slot], p)
	end
	for _, slot in slots do
		table.sort(bySlot[slot], function(a, b)
			return a.t < b.t
		end)
	end
	local sum, n = 0, 0
	for _, h in log.hunter or {} do
		if h.belief then
			local alive = {}
			for _, slot in slots do
				local row = lastAtOrBefore(bySlot[slot], h.t + 0.05)
				if row and row.state ~= "down" then
					alive[row.node] = true
				end
			end
			local mass = 0
			for _, entry in h.belief.top or {} do
				if alive[entry[1]] then
					mass += entry[2]
				end
			end
			sum += mass
			n += 1
		end
	end
	return if n > 0 then sum / n else nil
end

-- The summary of one night. players = bots in the night; catch = bots caught (Sim's result.caught);
-- firstCatchT in seconds (nil if nobody was caught); duration = seconds the night lasted (shorter
-- than the night when a quota win or everyone caught ends it); meanTruthMass = Experiment.truthMass
-- of the night's log (the backend's estimator); meanEntropy in nats. meanSims counts only planning
-- turns (decision.reason == "plan"; "follow" turns keep the last plan and have no sims).
function Experiment.summaryRow(result, log, base)
	local entropy, nEntropy, ms, nMs, sims, nSims = 0, 0, 0, 0, 0, 0
	for _, row in log.hunter do
		if row.belief then
			entropy += row.belief.entropy
			nEntropy += 1
		end
		ms += row.decision.ms or 0
		nMs += 1
		if row.decision.reason == "plan" and row.decision.sims then
			sims += row.decision.sims
			nSims += 1
		end
	end
	return {
		experiment = base.experiment,
		gitCommit = base.gitCommit,
		dirty = base.dirty,
		brain = base.brain,
		bot = base.bot,
		mapId = base.mapId,
		seed = base.seed,
		players = result.players,
		catch = result.caught,
		downs = result.downs, -- every down (world "game" revives, so a player can go down twice)
		win = if result.win == nil then nil else (if result.win then 1 else 0), -- quota nights only: 1 = crates collected
		firstCatchT = result.firstCatch,
		duration = result.duration,
		meanTruthMass = Experiment.truthMass(log),
		meanEntropy = mean(entropy, nEntropy),
		meanMs = mean(ms, nMs),
		meanSims = mean(sims, nSims),
	}
end

local function cell(v): string
	if v == nil then
		return ""
	elseif type(v) == "number" then
		if v == math.floor(v) and math.abs(v) < 1e15 then
			return ("%d"):format(v)
		end
		return ("%.6g"):format(v)
	end
	local s = tostring(v)
	if s:find('[,"\n]') then
		s = '"' .. s:gsub('"', '""') .. '"'
	end
	return s
end

function Experiment.csv(rows): string
	local lines = { table.concat(Experiment.FIELDS, ",") }
	for _, row in rows do
		local cells = {}
		for i, k in Experiment.FIELDS do
			cells[i] = cell(row[k])
		end
		table.insert(lines, table.concat(cells, ","))
	end
	return table.concat(lines, "\n") .. "\n"
end

-- JSON for a log or a POST body. Lune encodes an empty table as {}; the schema's lists are written
-- as [] so readers always see the same type (the game's HttpService does the same).
local ARRAY_KEYS = { "noises", "quiet", "checked", "top", "hunter", "players", "events", "rows", "logs" }
function Experiment.encode(value): string
	local json = serde.encode("json", value)
	for _, k in ARRAY_KEYS do
		json = json:gsub('"' .. k .. '":{}', '"' .. k .. '":[]')
	end
	return json
end

-- Splits rows and logs into POST bodies of at most maxBytes of JSON each (rows first, then logs, in
-- order). A single item larger than maxBytes goes alone. Returns a list of { rows, logs, bytes } where
-- bytes is the exact length of Experiment.encode({ rows = rows, logs = logs }) except for oversized items.
local MAX_ROWS, MAX_LOGS = 2000, 200 -- per request; the server accepts up to 5000 rows and 500 logs
local ENVELOPE = #'{"rows":[],"logs":[]}'
function Experiment.batches(rows, logs, maxBytes: number)
	local out = {}
	local cur = { rows = {}, logs = {}, bytes = ENVELOPE }
	local function flush()
		if #cur.rows + #cur.logs > 0 then
			table.insert(out, cur)
		end
		cur = { rows = {}, logs = {}, bytes = ENVELOPE }
	end
	local function add(list, item)
		local size = #Experiment.encode(item) + 1 -- plus the comma
		local cap = if list == "rows" then MAX_ROWS else MAX_LOGS
		if cur.bytes + size > maxBytes or #cur[list] >= cap then
			flush()
		end
		table.insert(cur[list], item)
		cur.bytes += size
	end
	for _, row in rows do
		add("rows", row)
	end
	for _, log in logs do
		add("logs", log)
	end
	flush()
	return out
end

-- Opponent models fitted inside the experiment, the same way as DefaultModel: trajectories of bot
-- players against the rule hunter, seeds FIT_SEEDS (disjoint from any test seeds below 5001).
local FIT_SEEDS = { 5001, 5040 }
local ALL_BOTS = { "hider", "collector", "decoy", "wanderer" }

local function fitModel(graph, mapId: string, bots: { string }, settings, config)
	local trajectories = {}
	for _, bot in bots do
		for seed = FIT_SEEDS[1], FIT_SEEDS[2] do
			local r = Sim.runEpisode({
				graph = graph, mapId = mapId, seed = seed, brain = "rule", policy = bot, record = true,
				players = config.players or 2, seconds = settings.seconds,
				quota = if bot == "collector" then settings.quota else nil,
				lair = settings.lair, wakeTicks = settings.wakeTicks, patrolSpeed = settings.patrolSpeed, hearing = settings.hearing,
				chargeSpeed = settings.chargeSpeed, world = settings.world, daySeconds = settings.daySeconds,
			})
			for _, traj in r.trajectories do
				table.insert(trajectories, traj)
			end
		end
	end
	return OpponentModel.fit(graph, trajectories, mapId .. ":" .. table.concat(bots, ","))
end

-- "<kind>+model"   = the shipped DefaultModel (fitted on all four bots, mansion-16, 2026-10-08)
-- "<kind>+fit"     = fitted here on this map from all four bots (in-distribution reference)
-- "<kind>+heldout" = fitted here on this map from the OTHER three bots: the bot under test is unseen
local function parseBrain(label: string, bot: string, ctx)
	local kind, suffix = label:match("^(%w+)%+(%w+)$")
	if suffix == "model" then
		return kind, OpponentModel.fromParams(DefaultModel)
	elseif suffix == "fit" or suffix == "heldout" then
		local bots = {}
		for _, b in ALL_BOTS do
			if suffix == "fit" or b ~= bot then
				table.insert(bots, b)
			end
		end
		local key = ctx.mapId .. "|" .. table.concat(bots, ",")
		ctx.cache[key] = ctx.cache[key] or fitModel(ctx.graph, ctx.mapId, bots, ctx.settings, ctx.config)
		return kind, ctx.cache[key]
	end
	assert(not label:find("+", 1, true), "experiment: unknown brain " .. label)
	return label, nil
end

-- Hunter settings of an experiment file (Sim.DEFAULTS where it leaves one out).
function Experiment.settings(config)
	local lair = config.lair
	assert(lair == nil or lair == "random" or (type(lair) == "number" and lair == math.floor(lair)),
		"experiment: lair must be \"random\" or a node id")
	assert(config.world == nil or config.world == "game", "experiment: world must be \"game\" or left out")
	assert(config.night == nil or (type(config.night) == "number" and config.night >= 1 and config.night == math.floor(config.night)),
		"experiment: night must be an integer >= 1")
	for _, k in { "wakeTicks", "patrolSpeed", "hearing", "daySeconds" } do
		assert(config[k] == nil or (type(config[k]) == "number" and config[k] >= 0), "experiment: " .. k .. " must be a number >= 0")
	end
	local night = config.night and Difficulty.night(config.night) or {}
	return {
		lair = lair, -- nil = the map's default lair
		wakeTicks = config.wakeTicks or Sim.DEFAULTS.wakeTicks,
		patrolSpeed = config.patrolSpeed or night.patrolSpeed or Sim.DEFAULTS.patrolSpeed,
		chargeSpeed = night.chargeSpeed or Sim.DEFAULTS.chargeSpeed,
		hearing = config.hearing or night.hearing or Sim.DEFAULTS.hearing,
		quota = config.night and Difficulty.goal(config.night) or 3,
		world = config.world,
		daySeconds = config.daySeconds, -- nil = 0: by day everybody waits in the front of the hall. 30 = earlier nights, when the whole house was open
		night = config.night,
		seconds = config.seconds or night.seconds or 180,
	}
end

-- Runs every condition of the experiment (JSON text). Returns { name, configHash, gitCommit, dirty,
-- settings, rows, logs, csv }. opts.progress(message) is called once per condition.
function Experiment.run(text: string, opts: { progress: ((string) -> ())? }?)
	local config = serde.decode("json", text)
	assert(type(config.name) == "string", "experiment: name")
	assert(type(config.seeds) == "table" and #config.seeds == 2, "experiment: seeds = [first, last]")
	local settings = Experiment.settings(config)
	local gitCommit, dirty = gitInfo()
	local configHash = Experiment.hash((text:gsub("\r\n", "\n"))) -- same hash on CRLF and LF checkouts
	local sampleLogs = config.sampleLogs or 10
	local rows, logs, cache = {}, {}, {}
	assert(config.seeds[2] < FIT_SEEDS[1], "experiment: test seeds must stay below the model-fitting seeds (5001)")

	for _, mapId in config.maps do
		local map = assert(Sim.MAPS[mapId], "experiment: unknown map " .. tostring(mapId))
		local graph = map.build()
		local ctx = { graph = graph, mapId = mapId, settings = settings, config = config, cache = cache }
		for _, bot in config.bots do
			for _, label in config.brains do
				local kind, model = parseBrain(label, bot, ctx)
				local t0 = os.clock()
				local kept = 0
				for seed = config.seeds[1], config.seeds[2] do
					local base = { experiment = config.name, gitCommit = gitCommit, dirty = dirty, brain = label, bot = bot, mapId = mapId, seed = seed }
					local r = Sim.runEpisode({
						graph = graph,
						mapId = mapId,
						seed = seed,
						brain = kind,
						model = model,
						policy = bot,
						players = config.players or 2,
						seconds = settings.seconds,
						quota = if bot == "collector" then settings.quota else nil, -- 3 as Sim.compare, or the night's goal
						chargeSpeed = settings.chargeSpeed,
						world = settings.world,
						daySeconds = settings.daySeconds,
						lair = settings.lair,
						wakeTicks = settings.wakeTicks,
						patrolSpeed = settings.patrolSpeed,
						hearing = settings.hearing,
						keepLog = true,
						header = {
							runId = ("sim-%s-%s-%s-%s-%d"):format(gitCommit:sub(1, 7), mapId, label, bot, seed),
							condition = label,
							night = settings.night or 1, -- the backend requires an integer run.night
							world = settings.world or "simple",
							experiment = config.name,
							gitCommit = gitCommit,
							dirty = dirty,
							configHash = configHash,
							daySeconds = settings.daySeconds or 0,
							lair = settings.lair or "default",
							wakeTicks = settings.wakeTicks,
							patrolSpeed = settings.patrolSpeed,
							hearing = settings.hearing,
						},
					})
					table.insert(rows, Experiment.summaryRow(r, r.log, base))
					if kept < sampleLogs then
						kept += 1
						table.insert(logs, r.log)
					end
				end
				if opts and opts.progress then
					opts.progress(("%s %s %s: %d nights in %.1f s"):format(mapId, bot, label, config.seeds[2] - config.seeds[1] + 1, os.clock() - t0))
				end
			end
		end
	end
	return {
		name = config.name, configHash = configHash, gitCommit = gitCommit, dirty = dirty, settings = settings,
		rows = rows, logs = logs, csv = Experiment.csv(rows),
	}
end

local function main(args: { string })
	local path = args[1]
	local postUrl = nil
	for i = 2, #args do
		if args[i] == "--post" then
			postUrl = args[i + 1]
			if not postUrl then
				stdio.ewrite("--post needs a URL\n")
				process.exit(2)
			end
		end
	end

	local out = Experiment.run(fs.readFile(path), {
		progress = function(message)
			print(message)
		end,
	})
	local dir = "out/" .. out.name
	fs.writeDir(dir)
	fs.writeFile(dir .. "/summary.csv", out.csv)
	local lines = {}
	for _, log in out.logs do
		table.insert(lines, Experiment.encode(log))
	end
	fs.writeFile(dir .. "/logs.jsonl", table.concat(lines, "\n") .. "\n")
	print(("wrote %s/summary.csv (%d rows) and %s/logs.jsonl (%d logs); commit %s%s, config %s"):format(
		dir, #out.rows, dir, #out.logs, out.gitCommit:sub(1, 7), if out.dirty then " (dirty)" else "", out.configHash))
	local s = out.settings
	print(("settings: world=%s night=%s lair=%s wakeTicks=%s patrolSpeed=%s chargeSpeed=%s hearing=%s quota=%s"):format(
		tostring(s.world or "simple"), tostring(s.night or "-"), tostring(s.lair or "default"), tostring(s.wakeTicks),
		tostring(s.patrolSpeed), tostring(s.chargeSpeed), tostring(s.hearing), tostring(s.quota)))

	if postUrl then
		local key = process.env.NIGHTHUNTER_ADMIN_KEY
		if not key or key == "" then
			stdio.ewrite("--post: set NIGHTHUNTER_ADMIN_KEY\n")
			process.exit(1)
		end
		local url = postUrl:gsub("/+$", "") .. "/v1/sim"
		local batches = Experiment.batches(out.rows, out.logs, MAX_POST_BYTES)
		for i, batch in batches do
			local sent, res = pcall(net.request, {
				url = url,
				method = "POST",
				headers = { ["Content-Type"] = "application/json", ["X-Api-Key"] = key },
				body = Experiment.encode({ rows = batch.rows, logs = batch.logs }),
			})
			if not sent then
				stdio.ewrite(("POST failed (batch %d/%d): %s\n"):format(i, #batches, tostring(res)))
				process.exit(1)
			elseif not res.ok then
				stdio.ewrite(("POST failed (batch %d/%d): HTTP %d %s\n%s\n"):format(i, #batches, res.statusCode, res.statusMessage, res.body))
				process.exit(1)
			end
			print(("batch %d/%d: %d rows, %d logs, ~%d bytes -> HTTP %d %s"):format(i, #batches, #batch.rows, #batch.logs, batch.bytes, res.statusCode, res.body))
		end
		print(("posted %d rows and %d logs to %s in %d requests"):format(#out.rows, #out.logs, url, #batches))
	end
end

-- Run as a script when given an experiment file; otherwise it is being required as a module.
if process.args[1] and process.args[1]:match("%.json$") then
	main(process.args)
end

return Experiment
