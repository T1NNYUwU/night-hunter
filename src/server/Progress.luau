--!nonstrict
-- Saved per-player progress (DataStore): the furthest night reached and how many times they
-- escaped. Shown on the title screen through the BestNight / Escapes player attributes.
-- If DataStores are unavailable (e.g. Studio without "Enable Studio Access to API Services"),
-- the game still runs; progress is just not saved, and one warning is printed.
-- The same record holds the research pseudonym: `pid`, a random id made once per player, and
-- `nights`, how many logged nights they began before. Only the pid (never the UserId) goes into
-- research logs, so nights of one person can be grouped without knowing who they are.

local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")

local STORE_NAME = "NightHunterProgress_v1"

local Progress = {}

local store = nil
local warned = false
local research = {} -- [Player] = { pid = string?, nights = number }, server only

local function getStore()
	if store == nil then
		local ok, result = pcall(function()
			return DataStoreService:GetDataStore(STORE_NAME)
		end)
		store = if ok then result else false
	end
	return store or nil
end

local function warnOnce(err)
	if not warned then
		warned = true
		warn("[NightHunter] Progress is not being saved: " .. tostring(err))
	end
end

local function keyFor(player: Player): string
	return "u_" .. player.UserId
end

local function apply(player: Player, data)
	player:SetAttribute("BestNight", data.bestNight or 0)
	player:SetAttribute("Escapes", data.escapes or 0)
end

function Progress.load(player: Player)
	apply(player, {})
	research[player] = { nights = 0 }
	local ds = getStore()
	if not ds then
		return
	end
	task.spawn(function()
		local fresh = HttpService:GenerateGUID(false)
		local saved = nil
		local ok, err = pcall(function()
			ds:UpdateAsync(keyFor(player), function(old)
				old = type(old) == "table" and old or {}
				if type(old.pid) ~= "string" then
					old.pid = fresh -- first visit: make the pseudonym once
				end
				saved = old
				return old
			end)
		end)
		if ok and saved and player.Parent then
			apply(player, saved)
			local r = research[player]
			if r then
				r.pid = saved.pid
				r.nights = math.max(r.nights, saved.nights or 0)
			end
		elseif not ok then
			warnOnce(err)
		end
	end)
end

-- A logged night begins for this player: returns their pid (nil when not loaded / no DataStore)
-- and how many logged nights they began before this one, then counts this night.
function Progress.countNight(player: Player): (string?, number?)
	local r = research[player]
	if not r or not r.pid then
		return nil, nil
	end
	local prior = r.nights
	r.nights += 1
	local ds = getStore()
	if ds then
		task.spawn(function()
			local ok, err = pcall(function()
				ds:UpdateAsync(keyFor(player), function(old)
					old = type(old) == "table" and old or {}
					old.nights = math.max((old.nights or 0) + 1, prior + 1)
					return old
				end)
			end)
			if not ok then
				warnOnce(err)
			end
		end)
	end
	return r.pid, prior
end

-- Record a finished run for everyone in the server: `nightReached` = the night they got to,
-- `escaped` = they beat night 7.
function Progress.recordRun(nightReached: number, escaped: boolean)
	local ds = getStore()
	for _, player in Players:GetPlayers() do
		local best = math.max(player:GetAttribute("BestNight") or 0, nightReached)
		local escapes = (player:GetAttribute("Escapes") or 0) + (if escaped then 1 else 0)
		apply(player, { bestNight = best, escapes = escapes })
		if ds then
			task.spawn(function()
				local ok, err = pcall(function()
					ds:UpdateAsync(keyFor(player), function(old)
						old = type(old) == "table" and old or {}
						old.bestNight = math.max(old.bestNight or 0, nightReached)
						old.escapes = (old.escapes or 0) + (if escaped then 1 else 0)
						return old -- keeps pid and nights
					end)
				end)
				if not ok then
					warnOnce(err)
				end
			end)
		end
	end
end

function Progress.start()
	Players.PlayerAdded:Connect(Progress.load)
	Players.PlayerRemoving:Connect(function(player)
		research[player] = nil
	end)
	for _, player in Players:GetPlayers() do
		Progress.load(player)
	end
end

return Progress
