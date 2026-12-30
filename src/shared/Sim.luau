--!nonstrict
-- Headless nights: the BLIND hunter vs scripted player bots on the house graph. No Instances,
-- so hundreds of nights run in seconds. Uses the same HunterBrain and Acoustics modules as
-- the game, so the experiments describe the game players actually play.
--
--   print(require(game.ReplicatedStorage.NightHunter:Clone().Sim).report({ episodes = 100 }))
--
-- opts.world = "game": the game's own rules where the default world simplifies them (see Sim.runEpisode).
-- opts.keepLog: also return `log`, the night as a schema-2 research log (RunLog), the same shape
-- the game writes, so bot nights and human nights go through one analysis.

local Acoustics = require(script.Parent.Acoustics)
local HouseGraph = require(script.Parent.HouseGraph)
local HunterBrain = require(script.Parent.HunterBrain)
local Mansion16 = require(script.Parent.Mansion16)
local RunLog = require(script.Parent.RunLog)
local Rng = require(script.Parent.Rng)

local DT = 0.5
local CLOSET_TICKS = 1
local LISTEN_TICKS = 2 -- the hunter stops to listen when it reaches a room
local SEARCH_TICKS = 2 -- ...and takes a second to open a closet
local CATCH_BUMP = 0.3 -- walked into a room with someone in it (blind, so it may miss)
local CATCH_CHARGE = 0.8 -- rushed at a sound made in this very room
local DAY_SECONDS = 30 -- NightCycle's day (world "game")
local BREATH_TICKS = Acoustics.BREATH.hold / DT -- a hidden bot holds its breath this long when the hunter is in its room
local REVIVE_TICKS = 6 -- world "game": 3 s holding the revive prompt (NightCycle REVIVE_SECONDS)
-- World "game": how far a bot hears the hunter walk. Its footsteps (HunterService: InverseTapered roll-off,
-- 16 to 130 studs) are at a quarter of full volume at 64 studs; it is seen when in the same room.
local BOT_HEAR_STUDS = 64

local Sim = {}

-- Hunter settings when runEpisode's opts leave them out (sim/experiment.luau records the values used).
Sim.DEFAULTS = { hearing = 1, patrolSpeed = 12, chargeSpeed = 18, wakeTicks = 0 }

-- Maps selectable by opts.mapId. roomSize = typical distance between neighbouring rooms (travel time).
Sim.MAPS = {
	["mansion-25"] = { module = HouseGraph }, -- the current 3-level mansion
	["mansion-16"] = { module = Mansion16 }, -- the old 16-room grid house
}
for _, map in Sim.MAPS do
	map.spawn, map.lair, map.roomSize = map.module.SPAWN_ROOM, map.module.DEFAULT_LAIR, map.module.ROOM_SIZE
	function map.build()
		local graph = map.module.build()
		graph.roomSize = map.roomSize
		return graph
	end
end

local function roomTicks(graph, speed: number): number
	return math.max(1, math.round((graph.roomSize or HouseGraph.ROOM_SIZE) / speed / DT))
end

local function newMover(node: number)
	return { node = node, nextNode = nil, timer = 0 }
end

local function stepMover(m): boolean
	if m.nextNode then
		m.timer -= 1
		if m.timer <= 0 then
			m.node = m.nextNode
			m.nextNode = nil
			return true -- arrived this tick
		end
	end
	return false
end

-- World "game": the walking distance (studs) between neighbouring rooms along the real door or staircase
-- (room centre -> the passage's points -> room centre), cached on the graph. nil for graphs without
-- passages (mansion-16 is a uniform grid, where roomSize already is the distance).
local function travelLengths(graph)
	if graph.travel ~= nil or not graph.passages then
		return graph.travel
	end
	local out = {}
	for _, p in graph.passages do
		local pts = p.pts
		local function walk(room: number, a: Vector3, b: Vector3): number -- (round what stands in the room's way)
			local len, at = 0, a
			for _, corner in HouseGraph.detour(room, a, b) do
				len += (corner - at).Magnitude
				at = corner
			end
			return len + (b - at).Magnitude
		end
		local len = walk(p.a, graph.nodes[p.a].pos, pts[1]) + walk(p.b, pts[#pts], graph.nodes[p.b].pos)
		for i = 2, #pts do
			len += (pts[i] - pts[i - 1]).Magnitude
		end
		out[p.a] = out[p.a] or {}
		out[p.b] = out[p.b] or {}
		out[p.a][p.b] = math.min(out[p.a][p.b] or math.huge, len) -- the hall has two staircases: the shorter
		out[p.b][p.a] = out[p.a][p.b]
	end
	graph.travel = out
	return out
end

-- travel: travelLengths(graph) in world "game", else nil (every room hop takes roomSize / speed).
local function moveToward(graph, m, goal: number, speed: number, travel)
	if m.nextNode or m.node == goal then
		return
	end
	local nextNode = HouseGraph.nextStep(graph, m.node, goal)
	local closetHop = graph.nodes[m.node].kind == "hide" or graph.nodes[nextNode].kind == "hide"
	local len = not closetHop and travel and travel[m.node] and travel[m.node][nextNode]
	m.nextNode = nextNode
	m.timer = if closetHop then CLOSET_TICKS
		elseif len then math.max(1, math.round(len / speed / DT))
		else roomTicks(graph, speed)
end

-- World "game": a teammate who is down, nearest first (nil if none).
local function downedMate(graph, players, p)
	local best, bestDist = nil, math.huge
	for _, q in players do
		if q ~= p and q.caught and graph.dist[p.node][q.node] < bestDist then
			best, bestDist = q, graph.dist[p.node][q.node]
		end
	end
	return best
end

local function roomsWithin(graph, room: number, maxDist: number, minDist: number?)
	local out = {}
	for r = 1, graph.roomCount do
		local d = graph.dist[room][r]
		if d <= maxDist and d >= (minDist or 0) then
			table.insert(out, r)
		end
	end
	return out
end

local function closetIn(graph, room: number): number?
	for _, id in graph.roomNodes[room] do
		if graph.nodes[id].kind == "hide" then
			return id
		end
	end
	return nil
end

local function closetNear(graph, rng, room: number): number?
	local options = {}
	for _, r in roomsWithin(graph, room, 1) do
		for _, id in graph.roomNodes[r] do
			if graph.nodes[id].kind == "hide" then
				table.insert(options, id)
			end
		end
	end
	return if #options > 0 then options[rng:NextInteger(1, #options)] else nil
end

-- The neighbouring room farthest from the hunter (never the hunter's own room).
local function escapeRoom(graph, rng, node: number, hunterRoom: number): number?
	local best, bestScore = nil, -1
	for _, v in graph.neighbors[node] do
		if graph.nodes[v].kind == "room" and v ~= hunterRoom then
			local score = graph.dist[hunterRoom][v] + rng:NextNumber() * 0.1
			if score > bestScore then
				best, bestScore = v, score
			end
		end
	end
	return best
end

-- world.seen (world "game"): rooms the team has been in; crates elsewhere are not known yet.
local function nearestCrateRoom(graph, world, room: number): number?
	local best, bestDist = nil, math.huge
	for _, r in world.crates do
		if (not world.seen or world.seen[r]) and graph.dist[room][r] < bestDist then
			best, bestDist = r, graph.dist[room][r]
		end
	end
	return best
end

-- World "game": the nearest room the team has not been in yet (crates have no marker: players search).
local function unseenRoom(graph, world, room: number): number?
	local best, bestDist = nil, math.huge
	for r = 1, graph.roomCount do
		if not world.seen[r] and graph.dist[room][r] < bestDist then
			best, bestDist = r, graph.dist[room][r]
		end
	end
	return best
end

local function takeCrate(world, room: number)
	for i, r in world.crates do
		if r == room then
			table.remove(world.crates, i)
			world.collected += 1
			return
		end
	end
end

-- Player bots. They hear the hunter's footsteps one room away. Policies:
--   wanderer  walks around, sprints away when the hunter is close (loud, careless)
--   hider     heads for closets and hides; crouches when the hunter is close
--   decoy     like hider, and throws decoy noises away from itself
--   collector plays the real game: fetch crates; crouch or hide when the hunter is close
-- World "game": a bot notices the hunter in its own room, or walking within BOT_HEAR_STUDS (not one room
-- away regardless of distance), and goes to revive a teammate who is down when the hunter is not close.
local function actPlayer(graph, rng, p, hunter, now: number, sounds, world)
	local myNode = graph.nodes[p.node]
	local hiding = myNode.kind == "hide"
	local hunterRoom = graph.nodes[hunter.node].room
	local sameRoom = hunterRoom == myNode.room
	if world.seen then
		world.seen[myNode.room] = true -- (the team shares what it has seen: co-op players talk)
	end
	local near = if world.game
		then sameRoom or (hunter.nextNode ~= nil and (graph.nodes[hunter.node].pos - myNode.pos).Magnitude <= BOT_HEAR_STUDS)
		else graph.dist[hunterRoom][myNode.room] <= 1

	if p.policy == "decoy" and now >= p.decoyReady and graph.dist[hunterRoom][myNode.room] <= 2 then
		local best, bestScore = nil, -1
		for _, r in roomsWithin(graph, myNode.room, 3, 2) do
			local score = graph.dist[myNode.room][r] * 2 - graph.dist[hunterRoom][r] + rng:NextNumber() * 0.1
			if score > bestScore then
				best, bestScore = r, score
			end
		end
		if best then
			table.insert(sounds, { room = best, loudness = Acoustics.LOUDNESS.decoy })
			p.decoyReady = now + 8
		end
	end

	if p.reviving then
		p.reviving.ticks -= 1
		if p.reviving.ticks <= 0 then
			local mate = p.reviving.who
			p.reviving = nil
			if mate.caught then
				mate.caught, mate.breath, mate.hideUntil, mate.goal = false, 1, 0, nil
				mate.reviving, mate.collecting = nil, nil
				world.revives += 1
				if world.log then
					world.log:event(now, "revive", mate.key, mate.node)
				end
			end
		end
		return
	end

	if p.collecting then
		p.collecting -= 1
		if p.collecting <= 0 then
			p.collecting = nil
			takeCrate(world, myNode.room)
			table.insert(sounds, { room = myNode.room, loudness = Acoustics.LOUDNESS.crate })
		end
		return
	end

	-- Hidden with the hunter in the room: hold the breath; out of air = gasp, then breathe.
	if hiding then
		if sameRoom and p.breath > 0 then
			p.breath -= 1 / BREATH_TICKS
			if p.breath <= 0 then
				p.breath = 0
				table.insert(sounds, { room = myNode.room, node = p.node, loudness = Acoustics.LOUDNESS.gasp })
			end
		else
			if sameRoom then
				table.insert(sounds, { room = myNode.room, loudness = Acoustics.LOUDNESS.breath })
			end
			p.breath = math.min(1, p.breath + DT / Acoustics.BREATH.recover)
		end
	end

	if not p.nextNode then
		p.stance = "walk"
		if hiding then
			if p.hideUntil == 0 then
				p.hideUntil = now + (if p.policy == "collector" then rng:NextNumber(4, 8) else rng:NextNumber(10, 30))
			end
			if now >= p.hideUntil and not near then
				p.hideUntil = 0
				local rooms = roomsWithin(graph, myNode.room, 2)
				p.goal = rooms[rng:NextInteger(1, #rooms)]
				p.stance = "crouch"
			else
				p.goal = p.node
			end
		elseif sameRoom then
			p.stance = "sprint"
			p.goal = escapeRoom(graph, rng, p.node, hunterRoom) or p.node
		elseif not near and world.game and downedMate(graph, world.players, p) then
			local mate = downedMate(graph, world.players, p)
			if p.node == mate.node then
				p.reviving = { who = mate, ticks = REVIVE_TICKS }
				table.insert(sounds, { room = myNode.room, loudness = Acoustics.LOUDNESS.revive })
				return
			end
			p.goal = mate.node
		elseif near then
			if p.policy == "wanderer" then
				p.stance = "sprint"
				p.goal = escapeRoom(graph, rng, p.node, hunterRoom) or p.node
			else
				p.stance = "crouch"
				p.goal = closetIn(graph, myNode.room) or p.goal or p.node
			end
		elseif p.policy == "collector" then
			local crateRoom = if world.day then nil else nearestCrateRoom(graph, world, myNode.room) -- (by day it only looks round)
			if crateRoom == p.node then
				p.collecting = 2 -- 1 s to pry it open
				return
			end
			p.goal = crateRoom or (world.seen and unseenRoom(graph, world, myNode.room)) or p.node
		elseif not p.goal or p.goal == p.node then
			local closet = if p.policy ~= "wanderer" and rng:NextNumber() < 0.6 then closetNear(graph, rng, myNode.room) else nil
			p.goal = closet or rng:NextInteger(1, graph.roomCount)
		end
		moveToward(graph, p, p.goal, Acoustics.SPEED[p.stance], world.travel)
	end

	if p.nextNode and graph.nodes[p.nextNode].kind == "room" then
		local loud = if hiding then Acoustics.LOUDNESS.unhide else Acoustics.LOUDNESS[p.stance]
		table.insert(sounds, { room = myNode.room, node = if hiding then p.node else nil, loudness = loud })
	elseif p.nextNode and graph.nodes[p.nextNode].kind == "hide" and not p.entering then
		-- Getting into a spot: as loud as the stance it was entered at (and it gives the spot away).
		p.entering = true
		table.insert(sounds, { room = myNode.room, node = p.nextNode, loudness = Acoustics.LOUDNESS[Acoustics.hideEntry(p.stance)] })
	end
	if not p.nextNode then
		p.entering = false
	end
end

local function sortedKeys(set)
	local out = {}
	if set then
		for k in set do
			table.insert(out, k)
		end
		table.sort(out)
	end
	return out
end

-- Baselines for the experiments (simulator only), with the brain interface Sim uses:
--   random: the information-free floor. Steps to a uniformly random neighbouring ROOM (never a
--           hiding spot), and ignores every sound (brain.deaf: no charge or search reflex), so it
--           never opens a closet; it catches only by walking into a room where a player stands.
--   oracle: walks to the true node of the nearest uncaught player (the ceiling: it cheats)
local function newBaseline(kind: string, graph, rng, players)
	local brain = { kind = kind, lastMs = 0, planMs = 0, deaf = kind == "random" }
	function brain.reset() end
	function brain.observe() end
	function brain.decide(obs)
		brain.lastObs = obs
		local here = obs.hunterNode
		local target = here
		if kind == "random" then
			local options = {}
			for _, v in graph.neighbors[here] do
				if graph.nodes[v].kind == "room" and v ~= here then
					table.insert(options, v)
				end
			end
			if #options > 0 then
				target = options[rng:NextInteger(1, #options)]
			end
		else
			local best = math.huge
			for _, p in players do
				if not p.caught and graph.dist[here][p.node] < best then
					target, best = p.node, graph.dist[here][p.node]
				end
			end
		end
		brain.lastTarget = target
		return target
	end
	function brain.trace()
		local obs = brain.lastObs or { noises = {} }
		return {
			obs = { noises = table.clone(obs.noises), quiet = sortedKeys(obs.quiet), checked = sortedKeys(obs.checked) },
			decision = { target = brain.lastTarget, reason = if kind == "random" then "wander" else "chase", ms = 0 },
		}
	end
	return brain
end

-- opts.world: nil = the simplified world the published experiments used; "game" = closer to the game:
--   room hops take the real walking distance (doors, stairs) / speed (travelLengths),
--   a caught player is down (pulled out of a hiding spot), not out: a teammate can revive them (3 s),
--     and the night is lost only when everyone is down at once,
--   bots notice the hunter as players do: in their room, or hearing it walk within BOT_HEAR_STUDS,
--   collector bots know a crate only once the team has been in its room (no markers: they search the
--     nearest unseen room),
--   the 30 s day before the night is played too (opts.daySeconds; 0 = everyone starts in the spawn room),
--   the hunter does not know where the team starts, and hears nothing while asleep (wakeTicks),
--   result.caught = players downed at least once, result.downs = every down, result.revives.
function Sim.runEpisode(opts)
	assert(opts.world == nil or opts.world == "game", "Sim: unknown world " .. tostring(opts.world))
	local mapId = opts.mapId or "mansion-25"
	local map = assert(Sim.MAPS[mapId], "Sim: unknown mapId " .. tostring(mapId))
	local graph = opts.graph or map.build()
	local SPAWN_ROOM, HUNTER_START = map.spawn, map.lair
	local rng = Rng.new(opts.seed)
	local hearing = opts.hearing or Sim.DEFAULTS.hearing
	local patrolSpeed = opts.patrolSpeed or Sim.DEFAULTS.patrolSpeed
	local chargeSpeed = opts.chargeSpeed or Sim.DEFAULTS.chargeSpeed
	local wakeTicks = opts.wakeTicks or Sim.DEFAULTS.wakeTicks

	-- Lair: a fixed room, or "random" = any room at least 2 rooms from the spawn (as in the game).
	local lair = opts.lair or HUNTER_START
	if lair == "random" then
		local options = {}
		for r = 1, graph.roomCount do
			if graph.dist[SPAWN_ROOM][r] >= 2 then
				table.insert(options, r)
			end
		end
		lair = options[rng:NextInteger(1, #options)]
	end
	local hunter = newMover(lair)
	hunter.dwell = 0
	hunter.charging = false

	local players = {}
	for i = 1, opts.players or 1 do
		local p = newMover(SPAWN_ROOM)
		p.key = "p" .. i
		p.policy = opts.policy or "hider"
		p.stance = "walk"
		p.hideUntil = 0
		p.decoyReady = 0
		p.breath = 1
		p.entering = false
		p.caught = false
		table.insert(players, p)
	end

	local brainRng = Rng.new(opts.seed + 7919)
	local brain = if opts.brain == "random" or opts.brain == "oracle"
		then newBaseline(opts.brain, graph, brainRng, players)
		else HunterBrain.new(opts.brain, graph, brainRng, if opts.world == "game" then nil else SPAWN_ROOM, { model = opts.model, planner = opts.planner })

	local log = nil
	if opts.keepLog then
		local header = {
			runId = ("sim-%s-%s-%s-%d"):format(mapId, tostring(opts.brain), opts.policy or "hider", opts.seed),
			source = "sim",
			mode = "sim",
			condition = opts.brain,
			mapId = mapId,
			players = #players,
			bot = opts.policy or "hider",
			seed = opts.seed,
			lairNode = lair, -- the room the hunter started in (opts.lair "random" draws it per seed)
			startedAt = 0, -- no wall clock: a sim log is a pure function of its inputs
		}
		for k, v in opts.header or {} do
			header[k] = v
		end
		log = RunLog.new(header)
	end
	local function floorOf(node): number
		local room = graph.rooms and graph.rooms[node.room]
		return if room and room.level then room.level else 0
	end

	local result = { caught = 0, downs = 0, players = #players, firstCatch = nil, allCaught = nil, win = nil }
	local game = opts.world == "game"
	local world = { crates = {}, collected = 0, game = game, travel = game and travelLengths(graph) or nil, players = players, log = log, revives = 0,
		seen = if game then { [SPAWN_ROOM] = true } else nil }
	if opts.quota then
		for _ = 1, opts.quota + 2 do
			table.insert(world.crates, rng:NextInteger(2, graph.roomCount))
		end
		result.win = false
	end

	local truthSum, truthCount, msSum, ticks = 0, 0, 0, 0
	-- opts.record: keep every player's node per tick (and where the hunter was) for fitting
	-- an OpponentModel. node 0 = caught.
	local trajectories = nil
	if opts.record then
		trajectories = {}
		for i = 1, #players do
			trajectories[i] = {}
		end
	end
	-- The day before: everybody walks off from the spawn and looks round while the hunter sleeps in its lair. Nothing is
	-- heard, collected or logged; what the team has seen and where it stands is what the night begins with.
	world.day = true
	for tick = 1 - math.floor((opts.daySeconds or if game then DAY_SECONDS else 0) / DT), 0 do
		for _, p in players do
			actPlayer(graph, rng, p, hunter, tick * DT, {}, world)
			stepMover(p)
		end
	end
	world.day = false
	local maxTicks = math.floor((opts.seconds or 180) / DT)
	local elapsed = 0

	for tick = 1, maxTicks do
		local now = tick * DT
		local sounds = {}
		for _, p in players do
			if not p.caught then
				actPlayer(graph, rng, p, hunter, now, sounds, world)
				stepMover(p)
			end
		end

		local awake = tick > wakeTicks
		local checked = {}
		if awake then
			if hunter.dwell > 0 then
				hunter.dwell -= 1
				if hunter.dwell == 0 and graph.nodes[hunter.node].kind == "hide" then
					checked[hunter.node] = true -- closet opened
				end
			elseif stepMover(hunter) then
				hunter.dwell = if graph.nodes[hunter.node].kind == "hide" then SEARCH_TICKS elseif hunter.charging then 1 else LISTEN_TICKS
			end
		end

		-- Catches: an opened closet always; bumping into someone in the room sometimes.
		for _, p in players do
			if not p.caught then
				local chance = 0
				if checked[p.node] then
					chance = 1
				elseif p.node == hunter.node and graph.nodes[p.node].kind == "room" and not hunter.nextNode then
					chance = if hunter.charging then CATCH_CHARGE else CATCH_BUMP
				end
				if chance > 0 and rng:NextNumber() < chance then
					p.caught = true
					result.downs += 1
					if not p.everDown then
						p.everDown = true
						result.caught += 1
					end
					if game then -- down where it stands: pulled out of a hiding spot, mid-step stopped
						p.node = graph.nodes[p.node].room
						p.nextNode, p.reviving, p.collecting = nil, nil, nil
					end
					result.firstCatch = result.firstCatch or now
					if log then
						log:event(now, "catch", p.key, p.node)
					end
				end
			end
		end
		elapsed = now
		if log then
			-- One row per player per sim tick (the sim has no motion between ticks): the node's position.
			for _, p in players do
				local node = graph.nodes[p.node]
				local state = if p.caught then "down" elseif node.kind == "hide" then "hidden" else p.stance
				log:player(now, p.key, node.pos.X, node.pos.Z, floorOf(node), 0, p.node, state, false)
			end
		end
		if opts.quota and world.collected >= opts.quota then
			result.win = true
			result.winTime = now
			break
		end
		local down = 0
		for _, p in players do
			if p.caught then
				down += 1
			end
		end
		if down == #players then
			result.allCaught = now
			break
		end

		-- Hearing.
		local hunterRoom = graph.nodes[hunter.node].room
		local obs = {
			hunterNode = hunter.node,
			players = {},
			noises = {},
			quiet = {},
			checked = checked,
			idle = awake and hunter.dwell <= 0 and not hunter.nextNode,
			patrolSpeed = patrolSpeed,
		}
		for _, p in players do
			if not p.caught then
				table.insert(obs.players, p.key)
			end
		end
		local closest, closestHops = nil, math.huge
		local heardHere = false
		if game and not awake then
			sounds = {} -- asleep: it hears nothing, and nothing is kept for later
		end
		for _, sound in sounds do
			local hops = graph.dist[hunterRoom][sound.room]
			if rng:NextNumber() < Acoustics.hearChance(sound.loudness, hops, hearing) then
				-- From the same room, a hiding sound gives away the exact spot (as in the game).
				local where = if hops == 0 and sound.node then sound.node else sound.room
				table.insert(obs.noises, where)
				heardHere = heardHere or hops == 0
				if hops < closestHops then
					closest, closestHops = where, hops
				end
			end
		end
		if not heardHere and not hunter.nextNode then
			obs.quiet[hunterRoom] = true
		end

		local target = brain.decide(obs) -- it keeps listening while asleep
		if log then
			log:hunter(now, hunter.node, brain.trace())
		end
		if awake and hunter.dwell <= 0 then
			if closest and closestHops <= 1 and not brain.deaf then
				-- Reflex: a sound right here or next door → rush at it.
				hunter.charging = true
				hunter.dwell = 0
				moveToward(graph, hunter, closest, chargeSpeed, world.travel)
			elseif not hunter.nextNode then
				hunter.charging = false
				-- Search reflex (as in the game): open a spot here it is sure enough about.
				local spot = if brain.deaf then nil else HunterBrain.suspiciousSpot(brain, graph, hunterRoom)
				moveToward(graph, hunter, spot or target, patrolSpeed, world.travel)
			end
		end
		msSum += brain.lastMs
		ticks += 1
		if trajectories then
			for i, p in players do
				table.insert(trajectories[i], { node = if p.caught then 0 else p.node, hunterRoom = graph.nodes[hunter.node].room })
			end
		end

		if brain.filters then
			for _, p in players do
				local filter = not p.caught and brain.filters[p.key]
				if filter then
					local hits = 0
					for _, node in filter.particles do
						if node == p.node then
							hits += 1
						end
					end
					truthSum += hits / filter.n
					truthCount += 1
				end
			end
		end
	end

	result.duration = elapsed -- seconds the night lasted (a quota win or everyone caught ends it early)
	result.beliefTruth = if truthCount > 0 then truthSum / truthCount else nil
	result.brainMs = if ticks > 0 then msSum / ticks else 0
	result.planMs = brain.planMs
	result.trajectories = trajectories
	result.revives = world.revives
	if log then
		result.log = log:finish({
			-- Win = the quota of crates was collected; Fail = everyone caught, or time ran out with a
			-- quota unmet (as in the game); Survived = no quota and someone lasted the night.
			result = if result.win then "Win" elseif result.allCaught or opts.quota then "Fail" else "Survived",
			duration = elapsed,
			progress = world.collected,
			goal = opts.quota or 0,
			survivors = #players - result.caught,
		})
		-- The sim moves in 0.5 s ticks and writes one player row per tick, so its real rate is 2 Hz
		-- (the game samples players at 5 Hz).
		result.log.run.playerHz = 2
	end
	return result
end

local function mean(list)
	if #list == 0 then
		return nil
	end
	local s = 0
	for _, v in list do
		s += v
	end
	return s / #list
end

local function ci95(list)
	local m = mean(list)
	if not m or #list < 2 then
		return 0
	end
	local s = 0
	for _, v in list do
		s += (v - m) ^ 2
	end
	return 1.96 * math.sqrt(s / (#list - 1)) / math.sqrt(#list)
end

-- Same seeds for every brain, so differences come from the brain, not luck.
function Sim.compare(opts)
	local graph = HouseGraph.build()
	local rows = {}
	local episodes = opts.episodes or 100
	for _, policy in opts.policies or { "wanderer", "hider", "decoy", "collector" } do
		for _, spec in opts.brains or { "rule", "belief" } do
			if type(spec) == "string" then
				spec = { label = spec, kind = spec }
			end
			local caught, total, survived, wins, firsts, truths, ms = 0, 0, 0, 0, {}, {}, {}
			for seed = (opts.firstSeed or 1), (opts.firstSeed or 1) + episodes - 1 do
				if opts.yield and seed % 10 == 0 then
					task.wait() -- long runs: let Studio breathe
				end
				local r = Sim.runEpisode({
					graph = graph,
					seed = seed,
					brain = spec.kind,
					model = spec.model,
					planner = spec.planner,
					policy = policy,
					players = opts.players or 2,
					seconds = opts.seconds or 180,
					lair = opts.lair,
					hearing = opts.hearing,
					patrolSpeed = opts.patrolSpeed,
					chargeSpeed = opts.chargeSpeed,
					wakeTicks = opts.wakeTicks,
					quota = opts.quota or (if policy == "collector" then 3 else nil),
				})
				caught += r.caught
				total += r.players
				if r.caught == 0 then
					survived += 1
				end
				if r.win then
					wins += 1
				end
				table.insert(firsts, r.firstCatch or (opts.seconds or 180))
				if r.beliefTruth then
					table.insert(truths, r.beliefTruth)
				end
				table.insert(ms, r.brainMs)
			end
			table.insert(rows, {
				policy = policy,
				brain = spec.label,
				caught = caught,
				total = total,
				wins = wins,
				episodes = episodes,
				catchRate = caught / total,
				survival = survived / episodes,
				winRate = wins / episodes,
				firstCatch = mean(firsts),
				firstCatchCi = ci95(firsts),
				beliefTruth = mean(truths),
				brainMs = mean(ms),
			})
		end
	end
	return rows
end

function Sim.report(opts)
	opts = opts or {}
	local rows = Sim.compare(opts)
	local lines = {
		("players=%d  seconds=%d  episodes=%d per row (a night with no catch counts as the full night)"):format(
			opts.players or 2,
			opts.seconds or 180,
			opts.episodes or 100
		),
		"policy     brain          catch%   team-survived   win%    first-catch(s)    belief-on-truth   ms/decision",
	}
	for _, r in rows do
		table.insert(
			lines,
			("%-10s %-14s %5.1f%%   %5.1f%%          %5.1f%%  %6.1f ± %-5.1f      %-15s   %.3f"):format(
				r.policy,
				r.brain,
				r.catchRate * 100,
				r.survival * 100,
				r.winRate * 100,
				r.firstCatch,
				r.firstCatchCi,
				if r.beliefTruth then ("%.1f%%"):format(r.beliefTruth * 100) else "-",
				r.brainMs
			)
		)
	end
	return table.concat(lines, "\n")
end

return Sim
