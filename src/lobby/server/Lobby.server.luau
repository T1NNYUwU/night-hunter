--!nonstrict
-- The lobby place: people gather on the carpet before one of four doors, and each party goes to a mansion of its own.
-- Set the ServerStorage attribute MansionPlaceId (number) to the mansion's place id (docs/lobby.md).
-- The rules of who is in a party are in Party.luau; the server alone decides them, from where the characters stand.

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local Party = require(ReplicatedStorage:WaitForChild("NightHunter"):WaitForChild("Party"))
local LobbyMap = require(script.Parent:WaitForChild("LobbyMap"))
local Travel = require(script.Parent:WaitForChild("Travel"))

local LEAVE_LIMIT = 40 -- seconds a door stays shut for a party that has not left yet

LobbyMap.light()
local _, doors = LobbyMap.build()

local parties = {}
for i in doors do
	parties[i] = Party.new()
end

local function mansion(): number?
	local id = ServerStorage:GetAttribute("MansionPlaceId")
	return if type(id) == "number" and id > 0 then id else nil
end
if not mansion() then
	warn("[NightHunter] Lobby: set the ServerStorage attribute MansionPlaceId, nobody can leave until then (docs/lobby.md)")
end

-- Travelling = the player's screen goes dark (Lobby.client). It clears when the journey fails.
Travel.onGiveUp(function(player)
	player:SetAttribute("Travelling", nil)
	player:SetAttribute("TravelFailedAt", workspace:GetServerTimeNow())
end)

local function leave(party)
	local players = party.members
	for _, player in players do
		player:SetAttribute("Travelling", true)
	end
	local options = Instance.new("TeleportOptions")
	options.ReservedServerId = HttpService:GenerateGUID(false) -- a mansion for this party alone
	options:SetTeleportData({ party = #players })
	Travel.send(mansion(), players, options)
	local limit = os.clock() + LEAVE_LIMIT
	while os.clock() < limit do
		local waiting = false
		for _, player in players do
			waiting = waiting or (player.Parent ~= nil and player:GetAttribute("Travelling") == true)
		end
		if not waiting then
			break
		end
		task.wait(0.5)
	end
	for _, player in players do
		if player.Parent then
			player:SetAttribute("Travelling", nil)
		end
	end
	Party.release(party)
end

local function signText(party, now: number): string
	if party.away then
		return "กำลังออกเดินทาง"
	elseif not mansion() then
		return "ประตูยังไม่เปิด"
	elseif #party.members == 0 then
		return ("ยืนบนพรมเพื่อเข้ากลุ่ม\n0 / %d"):format(Party.MAX)
	end
	return ("<b>%d / %d</b>\nออกเดินทางใน %d วินาที"):format(#party.members, Party.MAX, math.max(0, math.ceil(party.leavesAt - now)))
end

while true do
	local now = os.clock()
	local standing = {}
	for i in doors do
		standing[i] = {}
	end
	for _, player in Players:GetPlayers() do
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		local i = root and humanoid and humanoid.Health > 0 and Party.doorAt(root.Position)
		if i and not player:GetAttribute("Travelling") then
			table.insert(standing[i], player)
		end
	end
	for i, door in doors do
		local party = parties[i]
		if mansion() and Party.update(party, standing[i], now) then
			task.spawn(leave, party)
		end
		door.sign.Text = signText(party, now)
		if door.light then
			door.light.Brightness = 0.35 + 0.35 * #party.members
		end
	end
	task.wait(0.25)
end
