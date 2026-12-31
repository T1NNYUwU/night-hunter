--!nonstrict
-- The run: title screen → up to 7 nights → escape.
--   Waiting  nobody has pressed PLAY yet (title screen)
--   Day      prepare and shop; the hunter sleeps in its lair (visible); objectives appear
--   Night    the hunter hunts; complete tonight's objective; caught players go down until revived
--   Report   result of the night, then the next Day (or back to night 1, or the title after escaping)
-- Objectives by night: supplies (collect crates), power (fix fuse boxes), escape (night 7:
-- find the relics hidden in the mansion, set them on the four stands before the lion in the hall, take
-- the key from its open mouth, unlock the front door and walk out into the dark).
-- Lose a night = time runs out or everyone is down → back to night 1.
-- Which hunter brain hunts each night comes from Config (story: smarter every night;
-- experiment: one random condition per run, for the playtest). Every night is recorded by
-- Telemetry as a schema-2 research log (hunter decisions, players at 5 Hz, events) and sent
-- to the backend.
-- All state is published as Attributes on Workspace.NightHunterState for the HUD.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Lighting = game:GetService("Lighting")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("NightHunter")
local HouseGraph = require(Shared:WaitForChild("HouseGraph"))
local Difficulty = require(Shared:WaitForChild("Difficulty"))
local Story = require(Shared:WaitForChild("Story"))
local Party = require(Shared:WaitForChild("Party"))
local Items = require(Shared:WaitForChild("Items"))
local Sounds = require(Shared:WaitForChild("Sounds"))
local Clips = require(Shared:WaitForChild("Clips"))
local OpponentModel = require(Shared:WaitForChild("OpponentModel"))
local DefaultModel = require(Shared:WaitForChild("DefaultModel"))
local Config = require(script.Parent.Config)
local Telemetry = require(script.Parent.Telemetry)
local HouseDecor = require(script.Parent.HouseDecor)
local HouseGeometry = require(script.Parent.HouseGeometry)
local HouseKit = require(script.Parent.HouseKit)
local HunterService = require(script.Parent.HunterService)
local PlayerKit = require(script.Parent.PlayerKit)
local Economy = require(script.Parent.Economy)
local Progress = require(script.Parent.Progress)
local HideService = require(script.Parent.HideService)
local Travel = require(script.Parent.Travel)

local DAY_SECONDS = 30
local REPORT_SECONDS = 8
local LAST_NIGHT = 7
local REVIVE_SECONDS = 3
local WAKE_SECONDS = 8 -- the hunter stays asleep for the first seconds of the night
local PARTY_WAIT = 25 -- the longest a party from the lobby waits for its last member to load
local AWAY_SECONDS = 90 -- nobody moved, hid or did anything this long: a lost night goes back to the title

local SCHEDULE = Difficulty.SCHEDULE
local RELICS = { "กล่องดนตรี", "ล็อกเก็ตเงิน", "ตุ๊กตากระเบื้อง", "รูปถ่ายเก่า" } -- the relics of night 7

-- Difficulty per night (hunter speeds, hearing, objective size): src/shared/Difficulty.luau, shared with Sim.
local PATROL_SPEED = Difficulty.PATROL_SPEED
local CHARGE_SPEED = Difficulty.CHARGE_SPEED
local HEARING = Difficulty.HEARING
local NIGHT_SECONDS = Difficulty.NIGHT_SECONDS

-- The house is lit a little by day (to plan and shop), and dim at night: a room can be read from its door, its corners cannot. Ambient is the fill light: cold
-- blue-grey against the warm lamps, and never zero, so floor, wall and doorway stay apart even in the dark.
local MOODS = {
	day = { Ambient = Color3.fromRGB(64, 69, 82), OutdoorAmbient = Color3.fromRGB(62, 67, 82), Brightness = 0.25 },
	night = { Ambient = Color3.fromRGB(36, 40, 52), OutdoorAmbient = Color3.fromRGB(32, 36, 50), Brightness = 0.08 },
}
local function setMood(name: string, seconds: number)
	if seconds <= 0 then
		for k, v in MOODS[name] do
			Lighting[k] = v
		end
	else
		TweenService:Create(Lighting, TweenInfo.new(seconds), MOODS[name]):Play()
	end
end

local NightCycle = {}

local function prompt(parent: Instance, action: string, object: string, hold: number): ProximityPrompt
	local p = Instance.new("ProximityPrompt")
	p.ActionText = action
	p.ObjectText = object
	p.HoldDuration = hold
	p.MaxActivationDistance = 8
	p.RequiresLineOfSight = false
	p.Parent = parent
	return p
end

function NightCycle.start(house)
	local graph = house.graph
	local origin = house.origin
	local rng = Random.new()
	local downed = {} -- [Player] = ProximityPrompt
	local endNight -- forward declaration
	local lastDownAt: number? = nil -- when nobody was left standing

	local phase = "Waiting"
	local night = 1
	local phaseEndsAt = 0
	local objective = "supplies"
	local progress, goal = 0, 0
	local keyTaken = false
	local stage = "relics" -- night 7: "relics" (find them, place them) -> "key" (take it) -> "door" (unlock it) -> "out" (walk through)
	local relicsPlaced = 0
	local result = ""
	local downsThisNight = 0
	local lair = HouseGraph.DEFAULT_LAIR
	local wakeAt = 0
	local lastActive = 0 -- server time someone last walked, hid or did something (AWAY_SECONDS)

	local stateFolder = Workspace:FindFirstChild("NightHunterState") or Instance.new("Folder")
	stateFolder.Name = "NightHunterState"
	stateFolder.Parent = Workspace
	local telemetry = Telemetry.start(stateFolder, {
		graph = graph,
		origin = origin,
		progress = function()
			return progress
		end,
	})
	local telemetryWarned = {}
	local function telemetryWarn(site: string, err)
		if not telemetryWarned[site] then
			telemetryWarned[site] = true
			warn(("[NightHunter] Telemetry hook %s failed (game unaffected): %s"):format(site, tostring(err)))
		end
	end
	local hide = nil -- HideService, started below (the hunter needs it to search spots)
	local hunter = HunterService.start(house, {
		isHidden = function(player)
			return hide ~= nil and hide.isHidden(player)
		end,
		searchSpot = function(node)
			return if hide then hide.search(node) else {}
		end,
		isDowned = function(player)
			return downed[player] ~= nil
		end,
		onCaught = function(player)
			NightCycle._down(player)
		end,
		-- Telemetry hooks are pcall-guarded: a logging error must never stop the hunter.
		onTick = function(node, trace, localPos)
			local ok, err = pcall(telemetry.hunterTick, node, trace, localPos)
			if not ok then
				telemetryWarn("onTick", err)
			end
		end,
		onEvent = function(kind, player, data)
			local ok, err = pcall(telemetry.event, kind, player, data)
			if not ok then
				telemetryWarn("onEvent", err)
			end
		end,
	})
	local state = hunter.state

	-- The opponent model: the one shipped with the game, replaced by the backend's latest fit
	-- from real players when a backend is configured.
	hunter.setModel(OpponentModel.fromParams(DefaultModel))
	task.spawn(function()
		-- A free Render server sleeps when idle and needs up to a minute to wake: retry a few times.
		for _ = 1, 3 do
			if not telemetry.isConfigured() then
				return
			end
			local remote = OpponentModel.fromParams(telemetry.fetchModelParams())
			if remote then
				hunter.setModel(remote)
				print(("[NightHunter] Opponent model %s loaded from the backend (%d steps)"):format(remote.version, remote.samples))
				return
			end
			task.wait(40)
		end
	end)

	local function hunterMode(): string
		local mode = ServerStorage:GetAttribute("HunterMode")
		return if mode == "experiment" or mode == "story" then mode else Config.hunterMode
	end
	local runCondition = nil -- experiment mode: { label, brain, model } for the whole run
	local condition = "" -- label of tonight's hunter, e.g. "pomcp+model"

	local kit = PlayerKit.start({
		onClick = function(player)
			local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
			local room = root and HouseGraph.roomAt(root.Position - origin)
			if room then
				hunter.emitSound(room, root.Position, "click", nil, player)
			end
		end,
	})

	local econ = Economy.start({
		house = house,
		hunter = hunter,
		onItemUsed = function(player, itemId)
			lastActive = Workspace:GetServerTimeNow()
			telemetry.event("item", player, { item = itemId })
		end,
		phase = function()
			return phase
		end,
		isDowned = function(player)
			return downed[player] ~= nil
		end,
	})
	Progress.start()
	hide = HideService.start({
		house = house,
		hunter = hunter,
		kit = kit,
		telemetry = telemetry,
		phase = function()
			return phase
		end,
		isDowned = function(player)
			return downed[player] ~= nil
		end,
	})

	local readyRemote = Instance.new("RemoteEvent")
	readyRemote.Name = "Ready"
	readyRemote.Parent = ReplicatedStorage:WaitForChild("NightHunterRemotes")

	-- Tonight's lair: any room (not a corridor) at least 2 rooms from the spawn, never the same room twice in a row.
	local lairOptions = {}
	for room = 1, graph.roomCount do
		if graph.dist[HouseGraph.SPAWN_ROOM][room] >= 2 and graph.rooms[room].kind ~= "passage" then
			table.insert(lairOptions, room)
		end
	end
	local function pickLair()
		local choice
		repeat
			choice = lairOptions[rng:NextInteger(1, #lairOptions)]
		until choice ~= lair or #lairOptions == 1
		return choice
	end

	local objectiveFolder = Instance.new("Folder")
	objectiveFolder.Name = "Objectives"
	objectiveFolder.Parent = house.root
	local frontDoor = house.root:FindFirstChild("FrontDoor", true) -- a Model holding the Models LeafL and LeafR (pivot = hinge)
	local leafHome = {} -- [leaf] = where it stands when shut
	for _, name in { "LeafL", "LeafR" } do
		local leaf = frontDoor and frontDoor:FindFirstChild(name)
		if leaf then
			leafHome[leaf] = leaf:GetPivot()
		end
	end
	local lionGate = house.root:FindFirstChild("LionGate", true)
	local jaw = lionGate and lionGate:FindFirstChild("Jaw")
	local jawHome = if jaw then jaw:GetPivot() else nil

	local brokenFuses = {} -- [room] = true while its fuse box is broken

	local function objectiveText(): string
		if objective == "supplies" then
			return ("เก็บลังเสบียง  %d / %d"):format(progress, goal)
		elseif objective == "power" then
			local rooms = {}
			for room in brokenFuses do
				table.insert(rooms, HouseDecor.THEMES[room].name)
			end
			table.sort(rooms)
			local where = if #rooms > 0 then "\nได้ยินเสียงไฟช็อตที่: " .. table.concat(rooms, ", ") else ""
			return ("ซ่อมกล่องไฟ  %d / %d%s"):format(progress, goal, where)
		elseif stage == "out" then
			return "ประตูหน้าเปิดแล้ว เดินออกไปเลย"
		elseif stage == "door" then
			return "ได้กุญแจแล้ว ไปไขประตูหน้าในโถง"
		elseif stage == "key" then
			return "สิงโตอ้าปากแล้ว หยิบกุญแจจากลิ้นของมัน"
		end
		return ("หาของเก่าในคฤหาสน์ แล้ววางบนแท่นหน้าสิงโตในโถง  %d / %d"):format(relicsPlaced, #RELICS)
	end

	local function pushState()
		state:SetAttribute("Phase", phase)
		state:SetAttribute("Night", night)
		state:SetAttribute("LastNight", LAST_NIGHT)
		state:SetAttribute("PhaseEndsAt", phaseEndsAt)
		state:SetAttribute("Objective", objective)
		state:SetAttribute("Progress", progress)
		state:SetAttribute("Goal", goal)
		state:SetAttribute("ObjectiveText", objectiveText())
		state:SetAttribute("Result", result)
		state:SetAttribute("DownsThisNight", downsThisNight)
		state:SetAttribute("LairRoom", HouseDecor.THEMES[lair].name)
		state:SetAttribute("WakeAt", wakeAt)
	end

	---------------------------------------------------------------- downs and revives

	local function revive(player: Player)
		local p = downed[player]
		if not p then
			return
		end
		downed[player] = nil
		p:Destroy()
			player:SetAttribute("Downed", false) -- PlayerKit restores movement
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
		local node = root and HouseGraph.nodeAt(graph, root.Position - origin, 2.6)
		telemetry.event("revive", player, { node = node or 0 })
		if node then
			hunter.playerRevived(player, node) -- it knows where its victim fell
			hunter.emitSound(graph.nodes[node].room, root.Position, "revive", nil, player)
		end
		pushState()
	end

	function NightCycle._down(player: Player)
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
		if downed[player] or phase ~= "Night" or not root then
			return
		end
		if hide then
			hide.release(player) -- normally already pulled out by the search that found them
		end
		downsThisNight += 1
		telemetry.event("down", player, { node = HouseGraph.nodeAt(graph, root.Position - origin, 2.6) or 0 })
		player:SetAttribute("Downed", true) -- PlayerKit freezes movement and switches the light off
		local p = prompt(root, "ช่วยเพื่อน", player.DisplayName, REVIVE_SECONDS)
		p.Triggered:Connect(function(by: Player)
			if by ~= player and not downed[by] then
				revive(player)
			end
		end)
		downed[player] = p
		pushState()
	end

	---------------------------------------------------------------- objectives

	local function advance(player: Player, coins: number, room: number, position: Vector3)
		progress += 1
		lastActive = Workspace:GetServerTimeNow()
		econ.addCoins(player, coins)
		hunter.emitSound(room, position, "crate", nil, player) -- every objective is loud work
		local at = position - origin
		telemetry.event("objective", player, { node = room, progress = progress, x = math.round(at.X * 10) / 10, z = math.round(at.Z * 10) / 10 })
		pushState()
		if progress >= goal then
			endNight("Win")
		end
	end

	local function randomRoom(minDistFromSpawn: number): number
		local options = {}
		for room = 1, graph.roomCount do
			if graph.dist[HouseGraph.SPAWN_ROOM][room] >= minDistFromSpawn then
				table.insert(options, room)
			end
		end
		return options[rng:NextInteger(1, #options)]
	end

	-- A spot on the floor of `room` clear of its stairwell: a world position at floor height + lift.
	local function floorPoint(room: number, lift: number): Vector3
		local r = graph.rooms[room]
		local sx = math.clamp(math.min(r.center.X - r.x0, r.x1 - r.center.X) - 4, 1, if #r.holes > 0 then 4 else 12)
		local sz = math.clamp(math.min(r.center.Z - r.z0, r.z1 - r.center.Z) - 3, 0.5, if #r.holes > 0 then 4 else 12)
		return origin + Vector3.new(r.center.X + rng:NextNumber(-sx, sx), r.floorY + lift, r.center.Z + rng:NextNumber(-sz, sz))
	end

	-- Puts the sculpted model NH_<name> (AssetLibrary) in the place of a plain part, which stays as the invisible thing
	-- you bump into and press E on. `offset`: from the part's middle to the model's origin. Without the library the part shows.
	local function dress(part: Part, name: string, offset: CFrame): Model?
		local template = HouseKit.libraryModel("NH_" .. name)
		if not template then
			return nil
		end
		local art = template:Clone()
		art.Name = "Art"
		art:PivotTo(part.CFrame * offset)
		art.Parent = part
		part.Transparency = 1
		return art
	end

	local function spawnCrates(count: number)
		for _ = 1, count do
			local room = randomRoom(1)
			local crate = Instance.new("Part")
			crate.Name = "Crate"
			crate.Anchored = true
			crate.Size = Vector3.new(2.6, 1.9, 1.7)
			crate.CFrame = CFrame.new(floorPoint(room, 0.95)) * CFrame.Angles(0, rng:NextNumber(0, 2 * math.pi), 0)
			crate.Color = Color3.fromRGB(170, 125, 60)
			crate.Material = Enum.Material.WoodPlanks
			dress(crate, "Crate", CFrame.new(0, -0.95, 0))
			local p = prompt(crate, "เก็บ", "ลังเสบียง", 0.6)
			p.Triggered:Connect(function(by: Player)
				if phase ~= "Night" or downed[by] or not crate.Parent then
					return
				end
				crate:Destroy()
				Clips.at(crate.Position, "crate", 0.8)
				advance(by, Items.REWARD.crate, room, crate.Position)
			end)
			crate.Parent = objectiveFolder
		end
	end

	-- Somewhere on a doorless wall of `room` that a player can actually stand in front of: off the middle
	-- of the wall (outer walls have a window there) and not above a stairwell. Returns the wall and the
	-- house-local position, or nil if the room has no such place. The third result is false when furniture
	-- hides every place tried: a box behind a bookcase is only for a room that has nothing better.
	local function fuseSpot(room: number)
		local r = graph.rooms[room]
		local options = HouseGeometry.freeWalls(house.segments, room)
		local inHouse = OverlapParams.new()
		inHouse.FilterType = Enum.RaycastFilterType.Include
		inHouse.FilterDescendantsInstances = { house.root }
		local spareWall, sparePos
		for _ = 1, 40 do
			local wall = options[rng:NextInteger(1, math.max(1, #options))]
			if not wall then
				return nil
			end
			local mid = (wall.lo + wall.hi) / 2
			local along = if rng:NextNumber() < 0.5 then rng:NextNumber(wall.lo + 3, mid - 4) else rng:NextNumber(mid + 4, wall.hi - 3)
			local face = wall.line + (if wall.axisX then wall.normal.Z else wall.normal.X) * 0.8
			local localPos = if wall.axisX then Vector3.new(along, wall.floorY + 3.6, face) else Vector3.new(face, wall.floorY + 3.6, along)
			local standX = localPos.X + wall.normal.X * 2
			local standZ = localPos.Z + wall.normal.Z * 2
			local reachable = true
			for _, hole in r.holes do
				if standX > hole.x0 - 1 and standX < hole.x1 + 1 and standZ > hole.z0 - 1 and standZ < hole.z1 + 1 then
					reachable = false
				end
			end
			if reachable then
				local point = origin + localPos
				local front = CFrame.lookAt(point, point + wall.normal) * CFrame.new(0, 0, -1.6)
				if #Workspace:GetPartBoundsInBox(front, Vector3.new(3, 3.4, 2.4), inHouse) == 0 then
					return wall, localPos, true
				end
				spareWall, sparePos = wall, localPos
			end
		end
		return spareWall, sparePos, false
	end

	-- A fuse box on a wall without a door, in `count` different rooms.
	local function spawnFuses(count: number)
		local candidates, hidden = {}, {}
		for room = 1, graph.roomCount do
			if room ~= HouseGraph.SPAWN_ROOM then
				local wall, localPos, clear = fuseSpot(room)
				if wall then
					table.insert(if clear then candidates else hidden, { room = room, wall = wall, localPos = localPos })
				end
			end
		end
		local chosen = {}
		for _, list in { candidates, hidden } do
			while #chosen < count and #list > 0 do
				table.insert(chosen, table.remove(list, rng:NextInteger(1, #list)))
			end
		end
		goal = #chosen
		for _, spot in chosen do
			local room, wall, localPos = spot.room, spot.wall, spot.localPos
			local wallPoint = origin + localPos
			local box = Instance.new("Part")
			box.Name = "FuseBox"
			box.Anchored = true
			box.Size = Vector3.new(1.8, 2.4, 0.6)
			box.CFrame = CFrame.lookAt(wallPoint, wallPoint + wall.normal) -- face into the room
			box.Color = Color3.fromRGB(70, 74, 80)
			box.Material = Enum.Material.DiamondPlate
			local art = dress(box, "FuseBox", CFrame.new(0, 0, 0.15)) -- (its back sinks into the wall)
			local lamp = Instance.new("Part")
			lamp.Name = "Lamp"
			lamp.Anchored = true
			lamp.CanCollide = false
			lamp.Size = Vector3.new(0.55, 0.55, 0.3)
			lamp.CFrame = box.CFrame * CFrame.new(0, 0.75, -0.4)
			local bulb = art and art:FindFirstChild("LampGlowRed", true)
			if bulb then -- the red lamp on top of the model
				lamp.Size = bulb.Size
				lamp.CFrame = bulb.CFrame
				bulb:Destroy()
			end
			lamp.Color = Color3.fromRGB(255, 40, 40)
			lamp.Material = Enum.Material.Neon
			lamp.Parent = box
			local glow = Instance.new("PointLight")
			glow.Color = lamp.Color
			glow.Range = 20
			glow.Brightness = 3
			glow.Parent = lamp
			-- the short circuit: a shower of sparks and two bolts that jump over the box whenever it arcs (see `spit` below)
			local core = Instance.new("Attachment")
			core.Position = Vector3.new(0, 0, -0.45)
			core.Parent = box
			local sparks = Instance.new("ParticleEmitter")
			sparks.Color = ColorSequence.new(Color3.fromRGB(190, 225, 255), Color3.fromRGB(255, 190, 110))
			sparks.LightEmission = 1
			sparks.LightInfluence = 0
			sparks.Size = NumberSequence.new(0.14, 0)
			sparks.Lifetime = NumberRange.new(0.3, 0.8)
			sparks.Speed = NumberRange.new(5, 11)
			sparks.SpreadAngle = Vector2.new(55, 55)
			sparks.Acceleration = Vector3.new(0, -28, 0)
			sparks.EmissionDirection = Enum.NormalId.Front
			sparks.Rate = 5
			sparks.Parent = box
			local flash = Instance.new("PointLight")
			flash.Color = Color3.fromRGB(150, 200, 255)
			flash.Range = 24
			flash.Brightness = 0
			flash.Parent = core
			local bolts = {}
			for i = 1, 2 do
				local from, to = Instance.new("Attachment"), Instance.new("Attachment")
				from.Parent, to.Parent = box, box
				local bolt = Instance.new("Beam")
				bolt.Attachment0, bolt.Attachment1 = from, to
				bolt.Color = ColorSequence.new(Color3.fromRGB(200, 230, 255))
				bolt.LightEmission = 1
				bolt.LightInfluence = 0
				bolt.Brightness = 4
				bolt.FaceCamera = true
				bolt.Segments = 12
				bolt.Width0, bolt.Width1 = 0.1, 0.05
				bolt.Transparency = NumberSequence.new(0)
				bolt.Enabled = false
				bolt.Parent = box
				bolts[i] = bolt
			end
			-- Only players hear these: the hunter reacts to emitSound, never to a Sound instance.
			local function sound(id: string, volume: number, reach: number): Sound
				local s = Instance.new("Sound")
				s.SoundId = id
				s.Volume = volume
				s.RollOffMode = Enum.RollOffMode.InverseTapered
				s.RollOffMinDistance = 5
				s.RollOffMaxDistance = reach
				s.Parent = box
				return s
			end
			-- quiet, and only for whoever is near: it leads the last steps, the objective text names the room
			local hum = sound(Sounds.fuseHum, 0.35, 32)
			hum.Looped = true
			local arc = sound(Sounds.fuseArc, 0.55, 40)
			local click = sound(Sounds.fuseFixed, 1, 50)
			local fixed = false
			local function calm()
				flash.Brightness = 0
				for _, bolt in bolts do
					bolt.Enabled = false
				end
			end
			local function spit()
				arc.PlaybackSpeed = rng:NextNumber(0.9, 1.15)
				arc:Play()
				sparks:Emit(24)
				for _ = 1, 6 do
					if fixed or not box.Parent then
						break
					end
					flash.Brightness = rng:NextNumber(2, 6)
					for _, bolt in bolts do
						bolt.Enabled = rng:NextNumber() < 0.75
						bolt.Attachment0.Position = Vector3.new(rng:NextNumber(-0.8, 0.8), rng:NextNumber(-1, 1), -0.4)
						bolt.Attachment1.Position = Vector3.new(rng:NextNumber(-1.3, 1.3), rng:NextNumber(-1.6, 1.6), rng:NextNumber(-1.1, -0.2))
						bolt.CurveSize0, bolt.CurveSize1 = rng:NextNumber(-1.2, 1.2), rng:NextNumber(-1.2, 1.2)
					end
					task.wait(0.06)
				end
				calm()
			end
			local p = prompt(box, "ซ่อม", "กล่องไฟ", 2.5)
			p.Triggered:Connect(function(by: Player)
				if phase ~= "Night" or downed[by] or fixed then
					return
				end
				fixed = true
				p.Enabled = false
				brokenFuses[room] = nil
				sparks.Enabled = false
				calm()
				hum:Stop()
				arc:Stop()
				click:Play()
				lamp.Color = Color3.fromRGB(60, 255, 120)
				glow.Color = lamp.Color
				glow.Range, glow.Brightness = 8, 1
				advance(by, Items.REWARD.fuse, room, box.Position)
			end)
			brokenFuses[room] = true
			box.Parent = objectiveFolder
			hum:Play()
			task.spawn(function() -- the alarm lamp blinks, and the box spits every second or three
				local on, nextArc = true, os.clock() + rng:NextNumber(0.5, 2)
				while box.Parent and not fixed do
					on = not on
					glow.Brightness = if on then 3 else 0.4
					if os.clock() >= nextArc then
						spit()
						nextArc = os.clock() + rng:NextNumber(1.2, 3.5)
					end
					task.wait(0.5)
				end
			end)
		end
	end

	---------------------------------------------------------------- the finale (night 7)
	-- Relics are hidden around the mansion. Set on the four stands before the lion in the hall they open its jaw; the
	-- key on its tongue unlocks the front door, and whoever walks out into the dark ends the game.

	local RELIC_COLORS = { Color3.fromRGB(255, 170, 90), Color3.fromRGB(190, 210, 255), Color3.fromRGB(255, 200, 220), Color3.fromRGB(210, 190, 140) }
	local JAW_OPEN = 38 -- degrees
	local doorPrompt: ProximityPrompt? = nil
	local carried: { [Player]: { number } } = {} -- which relics (index in RELICS) each player holds

	local function setSocket(index: number, filled: boolean)
		local socket = lionGate and lionGate:FindFirstChild("Socket" .. index)
		local l = socket and socket:FindFirstChildOfClass("PointLight")
		if l then -- an empty stand smoulders
			l.Color = if filled then Color3.fromRGB(255, 196, 96) else Color3.fromRGB(255, 90, 50)
			l.Brightness = if filled then 1.2 else 0.5
		end
	end

	local function gateLight(brightness: number)
		local l = lionGate and lionGate:FindFirstChild("GateLight", true)
		if l then
			l.Brightness = brightness
		end
	end

	-- Opens the lion's lower jaw (or shuts it at once between runs).
	local jawSwing: Tween? = nil
	local function setJaw(open: boolean)
		if not jaw or not jawHome then
			return
		end
		if jawSwing then
			jawSwing:Cancel()
			jawSwing = nil
		end
		if not open then
			jaw:PivotTo(jawHome)
			return
		end
		local swing = Instance.new("NumberValue")
		swing.Changed:Connect(function(angle)
			jaw:PivotTo(jawHome * CFrame.Angles(math.rad(-angle), 0, 0))
		end)
		local tween = TweenService:Create(swing, TweenInfo.new(2.2, Enum.EasingStyle.Quad), { Value = JAW_OPEN })
		tween:Play()
		jawSwing = tween
		local groan = Instance.new("Sound")
		groan.SoundId = Sounds.door
		groan.Volume = 2
		groan.PlaybackSpeed = 0.6
		groan.RollOffMaxDistance = 120
		groan.Parent = jaw:FindFirstChild("KeySpot")
		groan:Play()
		game:GetService("Debris"):AddItem(groan, 8)
	end

	-- A relic as it lies in the house and stands on its pedestal, turned `yaw` degrees. `position` is the middle of its foot.
	local RELIC_ART = { "MusicBox", "SilverLocket", "PorcelainDoll", "OldPhotograph" } -- (in the order of RELICS)
	local function relicPart(index: number, position: Vector3, yaw: number): Part
		local relic = Instance.new("Part")
		relic.Name = "Relic"
		relic.Anchored = true
		relic.CanCollide = false
		relic.Size = Vector3.new(1.1, 1.1, 1.1)
		relic.CFrame = CFrame.new(position + Vector3.new(0, 0.55, 0)) * CFrame.Angles(0, math.rad(yaw), 0)
		relic.Color = RELIC_COLORS[index]
		relic.Material = Enum.Material.Neon
		dress(relic, RELIC_ART[index], CFrame.new(0, -0.55, 0))
		local glow = Instance.new("PointLight")
		glow.Color = relic.Color
		glow.Range = 9
		glow.Brightness = 0.8
		glow.Parent = relic
		if RELIC_ART[index] == "MusicBox" and Sounds.musicBox then -- it plays by itself: followed by ear, it is found
			local tune = Instance.new("Sound")
			tune.SoundId = Sounds.musicBox
			tune.Looped = true
			tune.Playing = true
			tune.Volume = 0.45
			tune.RollOffMode = Enum.RollOffMode.InverseTapered
			tune.RollOffMinDistance = 6
			tune.RollOffMaxDistance = 55
			tune.Parent = relic
		end
		return relic
	end

	-- Both leaves swing outward, away from the hall.
	local function openFrontDoor()
		local swing = Instance.new("NumberValue")
		swing.Changed:Connect(function(angle)
			for leaf, home in leafHome do
				leaf:PivotTo(home * CFrame.Angles(0, math.rad(if leaf.Name == "LeafL" then -angle else angle), 0))
			end
		end)
		local tween = TweenService:Create(swing, TweenInfo.new(1.6, Enum.EasingStyle.Quad), { Value = 100 })
		tween.Completed:Once(function()
			swing:Destroy()
		end)
		tween:Play()
	end

	-- The door can be unlocked once someone holds the key (the prompt is created then, not just enabled).
	local function showDoorPrompt()
		local anchor = frontDoor and frontDoor:FindFirstChild("DoorPrompt")
		if not anchor or doorPrompt then
			return
		end
		doorPrompt = prompt(anchor, "ไขกุญแจ", "ประตูหน้า", 1.5)
		doorPrompt.MaxActivationDistance = 12
		doorPrompt.Triggered:Connect(function(by: Player)
			if phase == "Night" and stage == "door" and not downed[by] and by:GetAttribute("HasKey") then
				stage = "out"
				by:SetAttribute("HasKey", false) -- (it stays in the lock)
				doorPrompt.Enabled = false
				openFrontDoor()
				pushState()
			end
		end)
	end

	-- The first one to walk out into the dark behind the open door ends the game for everyone.
	local exit = house.root:FindFirstChild("ExitTrigger", true)
	if exit then
		exit.Touched:Connect(function(hit)
			local by = hit.Parent and Players:GetPlayerFromCharacter(hit.Parent)
			if by and phase == "Night" and stage == "out" and not downed[by] then
				telemetry.event("escape", by)
				progress = goal
				endNight("Win")
			end
		end)
	end

	local function hideDoorPrompt()
		if doorPrompt then
			doorPrompt:Destroy()
			doorPrompt = nil
		end
	end

	local function spawnKey()
		local spot = jaw and jaw:FindFirstChild("KeySpot")
		if not spot then
			return
		end
		local key = Instance.new("Part")
		key.Name = "Key"
		key.Anchored = true
		key.CanCollide = false
		key.Size = Vector3.new(0.28, 0.12, 0.9)
		key.CFrame = jawHome * CFrame.Angles(math.rad(-JAW_OPEN), 0, 0) * jaw:GetPivot():ToObjectSpace(spot.CFrame)
		key.Color = Color3.fromRGB(255, 200, 80)
		key.Material = Enum.Material.Neon
		dress(key, "Key", CFrame.new())
		local glow = Instance.new("PointLight")
		glow.Color = key.Color
		glow.Range = 10
		glow.Brightness = 1.2
		glow.Parent = key
		local p = prompt(key, "หยิบกุญแจ", "กุญแจทองเหลืองเก่า", 1)
		p.Triggered:Connect(function(by: Player)
			if phase ~= "Night" or downed[by] or keyTaken then
				return
			end
			keyTaken = true
			stage = "door"
			key:Destroy()
			by:SetAttribute("HasKey", true)
			showDoorPrompt()
			advance(by, Items.REWARD.key, HouseGraph.SPAWN_ROOM, key.Position)
		end)
		key.Parent = objectiveFolder
	end

	-- Hides these relics in distinct rooms, away from the hall.
	local function spawnRelics(indices: { number })
		local candidates = {}
		for room = 1, graph.roomCount do
			if graph.dist[HouseGraph.SPAWN_ROOM][room] >= 2 then
				table.insert(candidates, room)
			end
		end
		for _, index in indices do
			local room = table.remove(candidates, rng:NextInteger(1, #candidates))
			local relic = relicPart(index, floorPoint(room, 0), rng:NextNumber(0, 360))
			local p = prompt(relic, "หยิบ", RELICS[index], 0.8)
			p.Triggered:Connect(function(by: Player)
				if phase ~= "Night" or downed[by] or not relic.Parent then
					return
				end
				relic:Destroy()
				carried[by] = carried[by] or {}
				table.insert(carried[by], index)
				by:SetAttribute("Relics", #carried[by])
			end)
			relic.Parent = objectiveFolder
		end
	end

	local function setupFinale()
		spawnRelics({ 1, 2, 3, 4 })
		for i = 1, HouseDecor.SOCKETS do
			local socket = lionGate and lionGate:FindFirstChild("Socket" .. i)
			if socket then
				local p = prompt(socket, "วางของเก่า", "แท่นว่าง", 0.8)
				p.Triggered:Connect(function(by: Player)
					local held = carried[by]
					if phase ~= "Night" or downed[by] or stage ~= "relics" or not p.Enabled or not held or #held == 0 then
						return
					end
					p.Enabled = false
					local index = table.remove(held, 1)
					by:SetAttribute("Relics", #held)
					relicPart(index, socket.Position + Vector3.new(0, 0.06, 0), 180).Parent = objectiveFolder
					Clips.at(socket.Position, "relicPlace", 0.9, 80)
					setSocket(i, true)
					relicsPlaced += 1
					gateLight(0.9 + relicsPlaced * 0.3)
					if relicsPlaced >= #RELICS then
						stage = "key"
						setJaw(true)
						task.delay(1.6, function() -- (as the jaw comes down)
							if stage == "key" and phase == "Night" then
								spawnKey()
							end
						end)
					end
					advance(by, Items.REWARD.relic, HouseGraph.SPAWN_ROOM, socket.Position)
				end)
			end
		end
	end

	local function clearObjectives()
		objectiveFolder:ClearAllChildren()
		table.clear(brokenFuses)
		hideDoorPrompt()
		for leaf, home in leafHome do
			leaf:PivotTo(home) -- shut again
		end
		for i = 1, HouseDecor.SOCKETS do
			setSocket(i, false)
			local p = lionGate and lionGate:FindFirstChild("Socket" .. i) and lionGate["Socket" .. i]:FindFirstChildOfClass("ProximityPrompt")
			if p then
				p:Destroy()
			end
		end
		setJaw(false)
		gateLight(0.9)
		table.clear(carried)
		keyTaken = false
		stage, relicsPlaced = "relics", 0
		for _, player in Players:GetPlayers() do
			player:SetAttribute("HasKey", false)
			player:SetAttribute("Relics", 0)
		end
	end

	local function prepareObjective()
		clearObjectives()
		objective = SCHEDULE[math.min(night, #SCHEDULE)]
		progress = 0
		if objective == "supplies" then
			goal = Difficulty.goal(night) :: number
			spawnCrates(goal + 2) -- a couple of spares, so one crate in a bad room is skippable
		elseif objective == "power" then
			goal = Difficulty.goal(night) :: number
			spawnFuses(goal)
		else
			goal = #RELICS + 2 -- every relic on its stand, the key, the door
			setupFinale()
		end
	end

	---------------------------------------------------------------- phases

	local function sendEveryoneToSpawn()
		for index, player in Players:GetPlayers() do
			local character = player.Character
			if character then
				local offset = Vector3.new(((index - 1) % 3 - 1) * 2.5, 4, 0)
				character:PivotTo(CFrame.new(house.spawn.Position + offset))
			end
		end
	end

	local function beginDay()
		setMood("day", 2)
		phase = "Day"
		phaseEndsAt = Workspace:GetServerTimeNow() + DAY_SECONDS
		result = ""
		downsThisNight = 0
		wakeAt = 0
		for player in downed do
			revive(player)
		end
		hunter.setActive(false)
		if hide then
			hide.releaseAll()
		end
		kit.recharge()
		lair = pickLair()
		hunter.setLair(lair) -- asleep in its nest all day: players can see where it will wake
		prepareObjective()
		sendEveryoneToSpawn()
		pushState()
	end

	local function startRun()
		night = 1
		lastActive = Workspace:GetServerTimeNow()
		econ.resetRun()
		telemetry.beginRun()
		runCondition = nil
		if hunterMode() == "experiment" then
			runCondition = Config.CONDITIONS[rng:NextInteger(1, #Config.CONDITIONS)]
		end
		beginDay()
	end

	-- Tonight's brain: from the story schedule, or the run's experiment condition.
	local function chooseBrain()
		local kind, withModel
		if runCondition then
			kind, withModel = runCondition.brain, runCondition.model
		else
			local entry = Config.BRAIN_BY_NIGHT[math.min(night, #Config.BRAIN_BY_NIGHT)]
			kind, withModel = entry[1], entry[2]
		end
		hunter.setBrain(kind, withModel)
		condition = kind .. (if withModel and kind ~= "rule" then "+model" else "")
		state:SetAttribute("Condition", condition)
	end

	-- The scenes before the first night and after the last (Story.luau). Everybody watches the same moment; it ends
	-- early once all who pressed PLAY have asked to skip it.
	local watching, skipped = {}, {} -- [Player] = true
	local afterScene: (() -> ())? = nil

	-- A party sent here from the lobby (docs/lobby.md) starts together: the first to arrive waits for the others,
	-- PARTY_WAIT seconds at most. Without a lobby the first PLAY starts the game, as before.
	local partySize = 1
	local fromLobby = false
	local startBy: number? = nil

	local function arrived(): number
		local count = 0
		for player in watching do
			count += if player.Parent then 1 else 0
		end
		state:SetAttribute("PartyHere", count)
		return count
	end

	local function countSkips(): boolean
		local need, have = 0, 0
		for _, player in Players:GetPlayers() do
			if watching[player] then
				need += 1
				have += if skipped[player] then 1 else 0
			end
		end
		state:SetAttribute("SceneNeed", need)
		state:SetAttribute("SceneSkips", have)
		return need > 0 and have >= need
	end

	local function playScene(name: string, after: () -> ())
		phase = "Story"
		phaseEndsAt = Workspace:GetServerTimeNow() + Story.length(name)
		afterScene = after
		table.clear(skipped)
		countSkips()
		state:SetAttribute("Scene", name)
		pushState()
	end

	local function toTitle()
		table.clear(watching)
		startBy = nil
		partySize = 1
		state:SetAttribute("PartySize", nil)
		afterScene = nil
		if phase == "Night" then
			telemetry.abortNight() -- everyone left mid-night
		end
		setMood("day", 2)
		phase = "Waiting"
		phaseEndsAt = 0
		for player in downed do
			revive(player)
		end
		hunter.setActive(false)
		if hide then
			hide.releaseAll()
		end
		clearObjectives()
		sendEveryoneToSpawn()
		pushState()
	end

	-- Tonight's objective pieces (crates, fuse boxes, key, relics, door) for the night log's replay map.
	local function objectiveItems()
		local items = {}
		for _, item in objectiveFolder:GetChildren() do
			local at = (if item:IsA("BasePart") then item.Position elseif item:IsA("Model") then item:GetPivot().Position else nil)
			if at then
				at -= origin
				local room = HouseGraph.roomAt(at)
				table.insert(items, {
					kind = item.Name, x = math.round(at.X * 10) / 10, z = math.round(at.Z * 10) / 10,
					floor = if room then graph.rooms[room].level else 0,
				})
			end
		end
		return items
	end

	local function beginNight()
		setMood("night", 4)
		phase = "Night"
		local n = math.min(night, #PATROL_SPEED)
		phaseEndsAt = Workspace:GetServerTimeNow() + NIGHT_SECONDS[n]
		wakeAt = Workspace:GetServerTimeNow() + WAKE_SECONDS
		hunter.setSpeeds(PATROL_SPEED[n], CHARGE_SPEED[n])
		hunter.setHearing(HEARING[n])
		chooseBrain()
		hunter.newNight()
		telemetry.beginNight({
			night = night,
			objective = objective,
			goal = goal,
			condition = condition,
			hunterMode = if runCondition then "experiment" else "story",
			items = objectiveItems(),
		})
		pushState()
	end

	function endNight(outcome: string)
		if phase ~= "Night" then
			return
		end
		phase = "Report"
		phaseEndsAt = Workspace:GetServerTimeNow() + REPORT_SECONDS
		wakeAt = 0
		result = if outcome == "Win" and night >= LAST_NIGHT then "Complete" else outcome
		hunter.setActive(false)
		if outcome == "Win" then
			for _, player in Players:GetPlayers() do
				econ.addCoins(player, Items.REWARD.nightSurvived)
			end
		end
		if result ~= "Win" then
			Progress.recordRun(night, result == "Complete") -- the run is over
		end
		telemetry.endNight({
			outcome = result,
			progress = progress,
			downs = downsThisNight,
			hunter = hunter.stats(),
		})
		pushState()
	end

	-- The run is over: back to the lobby if they came from one, and to the title here if not (or if Roblox refuses).
	local function goHome()
		toTitle()
		local lobby = ServerStorage:GetAttribute("LobbyPlaceId")
		if fromLobby and type(lobby) == "number" and lobby > 0 then
			task.spawn(Travel.send, lobby, Players:GetPlayers())
		end
	end

	RunService.Heartbeat:Connect(function()
		if #Players:GetPlayers() == 0 then
			if phase ~= "Waiting" then
				toTitle()
			end
			return
		end
		local now = Workspace:GetServerTimeNow()
		if phase == "Day" or phase == "Night" then
			for _, player in Players:GetPlayers() do
				local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
				local v = root and root.AssemblyLinearVelocity
				if (v and Vector3.new(v.X, 0, v.Z).Magnitude > 1) or (hide and hide.isHidden(player)) then
					lastActive = now -- (a teleport to the spawn has no velocity, so it never counts)
				end
			end
		end
		if phase == "Waiting" then
			if startBy and (arrived() >= partySize or now >= startBy) then
				startBy = nil
				playScene("intro", startRun)
			end
		elseif phase == "Story" then
			if countSkips() or now >= phaseEndsAt then
				local after = afterScene
				afterScene = nil
				if after then
					after()
				end
			end
		elseif phase == "Day" and now >= phaseEndsAt then
			beginNight()
		elseif phase == "Night" then
			if state:GetAttribute("Peace") == true then
				-- Peace mode (editing / testing): the hunter stays asleep and the night never runs out.
				wakeAt = 0
				phaseEndsAt = math.max(phaseEndsAt, now + 30)
			elseif wakeAt > 0 and now >= wakeAt then
				wakeAt = 0
				hunter.setActive(true)
				pushState()
			end
			if now >= phaseEndsAt then
				endNight("Fail")
				return
			end
			local standing, present = 0, 0
			for _, player in Players:GetPlayers() do
				if player.Character then
					present += 1
					if not downed[player] then
						standing += 1
					end
				end
			end
			if present > 0 and standing == 0 then
				lastDownAt = lastDownAt or now
				if now - lastDownAt >= 1.2 then -- (the last one caught sees its face before the hunter is put away)
					endNight("Fail")
				end
			else
				lastDownAt = nil
			end
		elseif phase == "Report" and now >= phaseEndsAt then
			if result == "Win" then
				night += 1
				beginDay()
			elseif result == "Complete" then
				playScene("escaped", goHome)
			elseif now - lastActive >= AWAY_SECONDS then
				goHome() -- nobody is playing (AFK): wait for PLAY instead of starting night after night
			else
				startRun() -- the hunter won: straight back to night 1
			end
		end
	end)

	readyRemote.OnServerEvent:Connect(function(player)
		watching[player] = true
		if phase == "Waiting" then
			startBy = startBy or Workspace:GetServerTimeNow() + PARTY_WAIT
		end
	end)
	local skipRemote = Instance.new("RemoteEvent")
	skipRemote.Name = "SkipScene"
	skipRemote.Parent = readyRemote.Parent
	skipRemote.OnServerEvent:Connect(function(player)
		if phase == "Story" then
			skipped[player] = true
		end
	end)

	-- PEACE MODE: no hunter, no scary music, the night never ends. For building and testing the map.
	-- On for a whole session: set the ServerStorage attribute PeaceMode = true (in Edit mode, it is saved
	-- in the place; remember to turn it off before publishing). Toggle while playing in Studio: press P.
	-- (Only honoured in Studio: a live server can never start in peace mode by accident.)
	state:SetAttribute("Peace", RunService:IsStudio() and ServerStorage:GetAttribute("PeaceMode") == true)
	state:GetAttributeChangedSignal("Peace"):Connect(function()
		if state:GetAttribute("Peace") == true then
			hunter.setActive(false)
		elseif phase == "Night" then
			wakeAt = Workspace:GetServerTimeNow() + 4 -- it wakes up again, with a short warning
		end
		pushState()
	end)
	if RunService:IsStudio() then
		local peaceRemote = Instance.new("RemoteEvent")
		peaceRemote.Name = "TogglePeace"
		peaceRemote.Parent = ReplicatedStorage:WaitForChild("NightHunterRemotes")
		peaceRemote.OnServerEvent:Connect(function()
			state:SetAttribute("Peace", state:GetAttribute("Peace") ~= true)
		end)
	end

	-- Studio only (for testing): set DebugJumpToNight = n on NightHunterState to start that
	-- night's day, or change DebugSkipPhase to end the current Day / Report right away.
	if RunService:IsStudio() then
		-- DebugHideSlam = node: the hunter hears someone slam into that hiding spot.
		state:GetAttributeChangedSignal("DebugHideSlam"):Connect(function()
			local node = state:GetAttribute("DebugHideSlam")
			if type(node) == "number" and graph.nodes[node] and graph.nodes[node].kind == "hide" then
				hunter.emitSound(graph.nodes[node].room, origin + graph.nodes[node].pos, "hideSlam", node)
			end
		end)
		-- DebugDumpTelemetry: copy the newest queued night log (JSON, schema 2) to DebugTelemetryJson.
		state:GetAttributeChangedSignal("DebugDumpTelemetry"):Connect(function()
			pcall(state.SetAttribute, state, "DebugTelemetryJson", telemetry.queue[#telemetry.queue] or "") -- (a long night may exceed the attribute size)
		end)
		state:GetAttributeChangedSignal("DebugSkipPhase"):Connect(function()
			if phase == "Day" or phase == "Report" or phase == "Story" then
				phaseEndsAt = Workspace:GetServerTimeNow()
			end
		end)
		state:GetAttributeChangedSignal("DebugJumpToNight"):Connect(function()
			local n = state:GetAttribute("DebugJumpToNight")
			if type(n) == "number" and n >= 1 and n <= LAST_NIGHT then
				night = n
				hunter.setActive(false)
				beginDay()
			end
		end)
	end

	local function onPlayer(player: Player)
		local size = Party.sizeFrom(player:GetJoinData().TeleportData)
		if size then
			partySize, fromLobby = size, true
			state:SetAttribute("PartySize", size)
		end
		player:SetAttribute("Downed", false)
		player:SetAttribute("HasKey", false)
		player:SetAttribute("Relics", 0)
		player.CharacterAdded:Connect(function()
			if downed[player] then
				downed[player] = nil -- a fresh character is never down
				player:SetAttribute("Downed", false)
				pushState()
			end
		end)
	end
	Players.PlayerAdded:Connect(onPlayer)
	for _, player in Players:GetPlayers() do
		onPlayer(player)
	end
	Players.PlayerRemoving:Connect(function(player)
		local p = downed[player]
		downed[player] = nil
		if p then
			p:Destroy()
		end
		if objective == "escape" and phase == "Night" then
			if carried[player] then
				spawnRelics(carried[player]) -- the relics they carried go back into the house
			end
			if player:GetAttribute("HasKey") and stage == "door" then
				-- The key leaves with them: it is back in the lion's mouth.
				keyTaken = false
				stage = "key"
				progress = #RELICS
				hideDoorPrompt()
				spawnKey()
			end
			pushState()
		end
		carried[player] = nil
		watching[player], skipped[player] = nil, nil
	end)

	setMood("day", 0)
	pushState()
end

return NightCycle
