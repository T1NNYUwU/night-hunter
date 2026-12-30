--!strict
-- Sends players to another place of this experience, and tries again when Roblox says no.
-- Used by the lobby (to the mansion) and by the mansion (back to the lobby).

local TeleportService = game:GetService("TeleportService")

local TRIES = 4
local FLOOD_WAIT = 15 -- Roblox asks for a long pause after too many teleports

local Travel = {}

local tries: { [Player]: number } = {}
local gaveUp: (Player) -> () = function() end

-- Tells `f` about every player who could not be sent after all.
function Travel.onGiveUp(f: (Player) -> ())
	gaveUp = f
end

local function here(players: { Player }): { Player }
	local left = {}
	for _, player in players do
		if player.Parent then
			table.insert(left, player)
		end
	end
	return left
end

-- Yields until the request is accepted or given up. True = accepted; a player can still fail later (below).
function Travel.send(placeId: number, players: { Player }, options: TeleportOptions?): boolean
	for try = 1, TRIES do
		players = here(players)
		if #players == 0 then
			return true
		end
		local ok, err = pcall(TeleportService.TeleportAsync, TeleportService, placeId, players, options)
		if ok then
			return true
		end
		warn(("[NightHunter] Teleport to %d failed (%d/%d): %s"):format(placeId, try, TRIES, tostring(err)))
		if try < TRIES then
			task.wait(try)
		end
	end
	for _, player in here(players) do
		gaveUp(player)
	end
	return false
end

-- Accepted, but the player is still here: Roblox gives the options that lead to the same server.
TeleportService.TeleportInitFailed:Connect(function(player: Player, result, message, placeId, options)
	tries[player] = (tries[player] or 0) + 1
	warn(("[NightHunter] Teleport did not start (%s): %s"):format(result.Name, tostring(message)))
	if tries[player] >= TRIES or result == Enum.TeleportResult.IsTeleporting then
		if result ~= Enum.TeleportResult.IsTeleporting then
			tries[player] = nil
			gaveUp(player)
		end
		return
	end
	task.wait(if result == Enum.TeleportResult.Flooded then FLOOD_WAIT else 1)
	Travel.send(placeId, { player }, options)
end)

game:GetService("Players").PlayerRemoving:Connect(function(player)
	tries[player] = nil
end)

return Travel
