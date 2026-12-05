--!nonstrict
-- Telemetry: one research log per night (schema 2, built with the shared RunLog), sent to the
-- backend as one gzipped POST when the night ends (HttpService has a per-server request limit, so
-- never one request per event). Human nights get exactly the shape simulator nights get, so the
-- backend, the replay page and the statistics treat them the same.
--
-- A night log holds:
--   run       header: run id, source (closed / public, ServerStorage attribute DataSource), hunter
--             mode, condition, night, map, players, git commit (attribute GitCommit), logMsMax
--   hunter    every brain decision (0.5 s while awake): the hunter's node, house-local x/z + brain.trace() (what it
--             heard, what it believes, what it chose and why)
--   players   every 0.2 s, read on the SERVER from each HumanoidRootPart: house-local x/z, floor,
--             yaw, graph node, state (walk / sprint / crouch / hidden / down), flashlight
--   events    noise, catch_try, hide, unhide, item, down, revive, objective, escape, search, gasp
--   outcome   result (Win / Fail / Complete / aborted), duration, progress, goal, survivors
-- The hunter never reads any of this while hunting (it only hears), so it still does not cheat.
-- Truth mass (how much belief sat on the real positions) is computed by the backend, not here.
-- Privacy: no user ids or names leave the server. Players are "p1".."p4" within one run.
-- run.roster maps each logged slot to { pid, prior }: pid is a random pseudonym kept in the
-- player's DataStore record (Progress), prior = logged nights they began before this one. It lets
-- the analysis group nights by person and split first-time from repeat players.
-- Closed mode (ServerStorage DataSource = "closed", a supervised playtest): a player is logged only
-- after pressing Accept on the consent screen (player attribute NoLog = false). Declined or not yet
-- answered (NoLog true / nil): their own player rows and the events they cause (events with them as
-- `who`) are dropped, but their slot still exists so p-numbers stay stable; run.players counts logged
-- players only. NOT dropped, on purpose: the hunter's own record (hunter rows with brain.trace(), what it
-- heard and believed, and catch_try nodes), which is partly built from every player's sounds. It holds no
-- names or user ids and is the AI data the research needs; the consent text says so. A night with nobody
-- logged is still sent. The run gets one survey code (run.surveyCode, also the SurveyCode attribute on the state folder).
-- Public mode: everyone is logged anonymously, the title screen shows a notice, there is no code.
--
-- With no backend configured (or HttpService disabled) logs stay in a small in-memory queue and
-- one warning is printed; the game is unaffected. A night still open when the server closes is
-- sent as "aborted".

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

local Shared = ReplicatedStorage:WaitForChild("NightHunter")
local HouseGraph = require(Shared:WaitForChild("HouseGraph"))
local RunLog = require(Shared:WaitForChild("RunLog"))
local Research = require(Shared:WaitForChild("Research"))
local TelemetryRows = require(Shared:WaitForChild("TelemetryRows"))
local Config = require(script.Parent.Config)
local Progress = require(script.Parent.Progress)

local SECRET_NAME = "nighthunter_api_key"
local SAMPLE_SECONDS = 0.2 -- player rows at 5 Hz (RunLog BASE_HZ)

local Telemetry = {}

local function encode(value): string
	return HttpService:JSONEncode(value)
end

-- status: an Instance that gets TelemetryQueued / TelemetrySent / TelemetryError / TelemetryLogMsMax attributes.
-- ctx: { graph, origin, progress = () -> number } (the house graph and origin, tonight's progress for aborted nights)
function Telemetry.start(status: Instance?, ctx)
	local graph, origin = ctx.graph, ctx.origin
	local tel = { queue = {}, sent = 0, lastError = nil } -- queue: encoded night logs (JSON strings)

	local function publish()
		if status then
			status:SetAttribute("TelemetryQueued", #tel.queue)
			status:SetAttribute("TelemetrySent", tel.sent)
			status:SetAttribute("TelemetryError", tel.lastError or "")
		end
	end
	local runId = HttpService:GenerateGUID(false)
	local codeRng = Random.new() -- seeded per server
	local surveyCode = nil -- closed runs only
	local runStarted = false -- a night of this run has begun: answers can no longer change
	local function dataSource(): string
		return TelemetryRows.source(ServerStorage:GetAttribute("DataSource"), Config.dataSource)
	end
	local function isLogged(player: Player): boolean
		return Research.shouldLog(dataSource(), player:GetAttribute("NoLog"))
	end
	if status then
		status:SetAttribute("DataSource", dataSource())
	end

	local remotes = ReplicatedStorage:FindFirstChild("NightHunterRemotes") or Instance.new("Folder")
	remotes.Name = "NightHunterRemotes"
	remotes.Parent = ReplicatedStorage
	local consentRemote = Instance.new("RemoteEvent")
	consentRemote.Name = "Consent"
	consentRemote.Parent = remotes
	local slots = {} -- [Player] = "p1".. for this run
	local slotCount = 0
	local current = nil -- { log, startClock, goal, players, downed = { [slot] = true }, cost = TelemetryRows.newCost() }
	local warned = false
	local warnedSites = {} -- [site] = true: a logging error is reported once per place, never breaks the game

	local function baseUrl(): string?
		local url = ServerStorage:GetAttribute("TelemetryUrl")
		if type(url) == "string" and url ~= "" then
			return (url:gsub("/+$", ""))
		end
		return nil
	end

	local function apiKey()
		local ok, secret = pcall(function()
			return HttpService:GetSecret(SECRET_NAME)
		end)
		if ok and secret then
			return secret
		end
		local key = ServerStorage:GetAttribute("TelemetryKey")
		return if type(key) == "string" and key ~= "" then key else nil
	end

	local function warnOnce(message: string)
		tel.lastError = message
		if not warned then
			warned = true
			warn("[NightHunter] Telemetry offline (game unaffected): " .. message)
		end
	end

	local function request(method: string, path: string, body: string?)
		local url = baseUrl()
		if not url then
			return false, "no TelemetryUrl set"
		end
		local headers = { ["Content-Type"] = "application/json" }
		local key = apiKey()
		if key then
			headers["X-Api-Key"] = key
		end
		local ok, response = pcall(function()
			return HttpService:RequestAsync({ Url = url .. path, Method = method, Headers = headers, Body = body })
		end)
		if not ok then
			return false, tostring(response)
		elseif not response.Success then
			return false, ("HTTP %d %s"):format(response.StatusCode, response.StatusMessage)
		end
		return true, response.Body
	end

	-- One night's log: POST /v1/nights, gzipped by Roblox (compress = true sets Content-Encoding: gzip).
	local function postNight(body: string): (boolean, string?)
		local url = baseUrl()
		if not url then
			return false, "no TelemetryUrl set"
		end
		local headers = {}
		local key = apiKey()
		if key then
			headers["X-Api-Key"] = key
		end
		local ok, err = pcall(function()
			return HttpService:PostAsync(url .. "/v1/nights", body, Enum.HttpContentType.ApplicationJson, true, headers)
		end)
		return ok, if ok then nil else tostring(err)
	end

	local function slotOf(player: Player): string
		local slot = slots[player]
		if not slot then
			slotCount += 1
			slot = "p" .. slotCount
			slots[player] = slot
		end
		return slot
	end

	local function elapsed(): number
		return math.round((os.clock() - current.startClock) * 100) / 100
	end

	-- Frame counter for the per-frame logging cost. Bumped in PreSimulation, which runs once per frame
	-- before every Heartbeat callback (Telemetry's sampler and HunterService's decision are separate
	-- Heartbeat connections in no fixed order), so all logging work of one frame shares one number.
	local frame = 0
	RunService.PreSimulation:Connect(function()
		frame += 1
	end)

	local function cost(started: number)
		TelemetryRows.addCost(current.cost, frame, (os.clock() - started) * 1000)
	end

	local function reportError(site: string, err)
		if not warnedSites[site] then
			warnedSites[site] = true
			warn(("[NightHunter] Telemetry error in %s (game unaffected, logging continues): %s"):format(site, tostring(err)))
		end
	end

	local function rootOf(player: Player): BasePart?
		local character = player.Character
		return character and character:FindFirstChild("HumanoidRootPart")
	end

	-- Players at 5 Hz, read on the server (the client never reports its own position).
	local sampleAcc = 0
	local function samplePlayers()
		local started = os.clock()
		local t = elapsed()
		local log = current.log
		for _, player in Players:GetPlayers() do
			local slot = slotOf(player) -- every player keeps a slot, logged or not
			local root = if isLogged(player) then rootOf(player) else nil
			if root then
				local cf = root.CFrame
				local look = cf.LookVector
				local x, z, floor, yaw, node, state, light = TelemetryRows.playerSample(
					graph,
					cf.Position - origin,
					look.X,
					look.Z,
					player:GetAttribute("Downed") == true,
					player:GetAttribute("Hidden"),
					player:GetAttribute("Stance"),
					player:GetAttribute("Flashlight") == true
				)
				log:player(t, slot, x, z, floor, yaw, node, state, light)
			end
		end
		cost(started)
	end
	RunService.Heartbeat:Connect(function(dt)
		if not current then
			sampleAcc = 0
			return
		end
		sampleAcc += dt
		if sampleAcc < SAMPLE_SECONDS then
			return
		end
		sampleAcc %= SAMPLE_SECONDS -- after a hitch: one row, not a catch-up burst on the next frames
		local ok, err = pcall(samplePlayers)
		if not ok then
			reportError("player sampler", err)
		end
	end)

	function tel.beginRun()
		runId = HttpService:GenerateGUID(false)
		slots, slotCount = {}, 0
		runStarted = false
		surveyCode = if dataSource() == "closed" then Research.surveyCode(codeRng) else nil
		if status then
			status:SetAttribute("SurveyCode", surveyCode or "")
		end
	end

	-- Consent answers from the client (closed mode only; boolean true = accept).
	consentRemote.OnServerEvent:Connect(function(player, accepted)
		local choice = Research.parseConsent(accepted)
		if choice == nil or dataSource() ~= "closed" then
			return
		end
		local previous = player:GetAttribute("NoLog")
		if not Research.mayAnswer(if type(previous) == "boolean" then previous else nil, runStarted) then
			return
		end
		player:SetAttribute("NoLog", not choice)
	end)

	-- Queues the encoded log of the open night and closes it.
	local function close(result: string, progress: number, extra)
		local downed = 0
		for _ in current.downed do
			downed += 1
		end
		local outcome = TelemetryRows.outcome(result, os.clock() - current.startClock, progress, current.goal, current.players, downed)
		for k, v in extra or {} do
			outcome[k] = v
		end
		local tbl = TelemetryRows.finish(current.log, outcome, current.cost.maxMs)
		current = nil
		local ok, body = pcall(TelemetryRows.encodeNight, tbl, encode)
		if not ok then
			warnOnce("could not encode the night: " .. tostring(body))
			return
		end
		table.insert(tel.queue, body)
		while #tel.queue > Config.telemetry.maxQueue do
			table.remove(tel.queue, 1)
		end
		if status then
			status:SetAttribute("TelemetryLogMsMax", tbl.run.logMsMax)
		end
		publish()
	end

	function tel.abortNight()
		if current then
			close("aborted", if ctx.progress then ctx.progress() else 0, nil)
		end
	end

	-- info: { night, objective, goal, condition, hunterMode, items }
	function tel.beginNight(info)
		tel.abortNight() -- a night left open (debug jump, everyone left) is recorded, not lost
		runStarted = true
		local players = 0 -- logged players only
		local roster = {}
		for _, player in Players:GetPlayers() do
			local slot = slotOf(player)
			if isLogged(player) then
				players += 1
				local pid, prior = Progress.countNight(player)
				if pid then
					roster[slot] = { pid = pid, prior = prior }
				end
			end
		end
		current = {
			log = RunLog.new(TelemetryRows.header({
				runId = runId,
				source = dataSource(),
				surveyCode = surveyCode,
				mode = info.hunterMode,
				condition = info.condition,
				night = info.night,
				players = players,
				gitCommit = ServerStorage:GetAttribute("GitCommit"),
				startedAt = os.time(),
				objective = info.objective,
				goal = info.goal,
				placeVersion = game.PlaceVersion,
				items = info.items,
				roster = roster,
			})),
			startClock = os.clock(),
			goal = info.goal or 0,
			players = players,
			downed = {},
			cost = TelemetryRows.newCost(),
		}
		sampleAcc = SAMPLE_SECONDS -- first player rows at t = 0
	end

	-- Called by HunterService on every brain decision (only while the hunter is awake).
	-- trace: brain.trace, called here so it costs nothing when no night is open.
	local function logHunter(node: number, trace: () -> any, localPos: Vector3?)
		local started = os.clock()
		current.log:hunter(elapsed(), node, trace(), localPos and localPos.X, localPos and localPos.Z)
		cost(started)
	end
	function tel.hunterTick(node: number, trace: () -> any, localPos: Vector3?)
		if not current then
			return
		end
		local ok, err = pcall(logHunter, node, trace, localPos)
		if not ok then
			reportError("hunter row", err)
		end
	end

	-- kind: "noise" | "catch_try" | "down" | "revive" | "objective" | "item" | "escape" | "hide" | "unhide"
	--       | "gasp" | "search"; data: small table of numbers/strings; data.node = where (graph node).
	-- With a player and no node, the event is placed at that player's node.
	local function logEvent(kind: string, player: Player?, data)
		local started = os.clock()
		local node, extra = TelemetryRows.splitEvent(data)
		local who = nil
		if player then
			if not isLogged(player) then
				return -- declined / not asked yet: nothing about this player is recorded
			end
			who = slotOf(player)
			if not node then
				local root = rootOf(player)
				node = root and HouseGraph.nodeAt(graph, root.Position - origin, TelemetryRows.HIDE_RADIUS) or nil
			end
			if kind == "down" then
				current.downed[who] = true
			end
		end
		current.log:event(elapsed(), kind, who, node, extra)
		cost(started)
	end
	function tel.event(kind: string, player: Player?, data)
		if not current then
			return
		end
		local ok, err = pcall(logEvent, kind, player, data)
		if not ok then
			reportError("event " .. tostring(kind), err)
		end
	end

	-- Removes one queued night by identity: while a POST yields, close() may have added a night
	-- and trimmed the oldest, so index 1 is not necessarily the night just sent.
	local function dequeue(body: string)
		local i = table.find(tel.queue, body)
		if i then
			table.remove(tel.queue, i)
		end
	end

	-- Sends the queue oldest first, one night per POST (a night can be up to 1.5 MB before gzip).
	-- Stops at the first failure and tries again later; a night the backend rejects outright is dropped.
	local flushing, retryPending = false, false
	function tel.flush()
		if flushing then
			return false
		end
		flushing = true
		local ok = true
		while #tel.queue > 0 do
			local body = tel.queue[1]
			local sent, err = postNight(body)
			if sent then
				dequeue(body)
				tel.sent += 1
				tel.lastError = nil
			elseif TelemetryRows.isPermanentError(err) then
				dequeue(body)
				warn("[NightHunter] Telemetry: the backend rejected a night (dropped): " .. err)
				tel.lastError = err
			else
				ok = false
				warnOnce(err)
				break
			end
		end
		flushing = false
		publish()
		if not ok and not retryPending and baseUrl() then
			retryPending = true
			task.delay(Config.telemetry.timeoutRetrySeconds, function()
				retryPending = false
				tel.flush()
			end)
		end
		return ok
	end

	-- result: { outcome = "Win"|"Fail"|"Complete", progress, downs, hunter = HunterService stats() }
	function tel.endNight(result)
		if not current then
			return
		end
		close(result.outcome, result.progress or 0, { downs = result.downs, hunter = result.hunter })
		task.spawn(tel.flush)
	end

	-- The latest opponent model the backend fitted from real players (decoded JSON), or nil.
	function tel.fetchModelParams()
		local ok, body = request("GET", "/v1/params/latest", nil)
		if not ok then
			if not tostring(body):find("HTTP 404", 1, true) then -- 404 = no model trained yet: normal
				warnOnce(body)
			end
			return nil
		end
		local decoded, params = pcall(function()
			return HttpService:JSONDecode(body)
		end)
		return if decoded then params else nil
	end

	function tel.isConfigured(): boolean
		return baseUrl() ~= nil
	end

	-- Server closing (or Studio Stop): the open night goes out as "aborted" with whatever is queued.
	game:BindToClose(function()
		tel.abortNight()
		local deadline = os.clock() + 20 -- Roblox allows 30 s here
		while flushing and os.clock() < deadline do
			task.wait(0.2) -- a flush already running picks the new night up; wait for it
		end
		if #tel.queue > 0 then
			tel.flush()
		end
	end)

	return tel
end

return Telemetry
