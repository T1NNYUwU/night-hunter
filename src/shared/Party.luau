--!strict
-- The lobby's four doors: who stands before one, and when they leave together. No Roblox objects in here, so the
-- rules can be tested (tests/party.luau). Whoever stands on the carpet before a door is in that party.

export type Party = { members: { any }, leavesAt: number?, away: boolean }

local Party = {}

Party.MAX = 4
Party.WAIT = 20 -- seconds from the first person on the carpet
Party.SOON = 5 -- the wait left once it is full, and the least a newcomer gets to change their mind

-- The room: x -30..30, z -20..20, its floor at y 0. The doors stand in the wall at z = -20.
Party.ROOM = { x = 30, z = 20, height = 15 }
Party.DOORS = { -21, -7, 7, 21 } -- x of each door
Party.CARPET = { halfX = 4, z0 = -19.5, z1 = -10.5 }

function Party.new(): Party
	return { members = {}, leavesAt = nil, away = false }
end

-- Which door's carpet a place in the room is on.
function Party.doorAt(place: Vector3): number?
	if place.Z < Party.CARPET.z0 or place.Z > Party.CARPET.z1 or place.Y < -1 or place.Y > Party.ROOM.height then
		return nil
	end
	for i, x in Party.DOORS do
		if math.abs(place.X - x) <= Party.CARPET.halfX then
			return i
		end
	end
	return nil
end

-- standing: everybody on this door's carpet now. True = they leave, this moment (then `away` until release).
function Party.update(party: Party, standing: { any }, now: number): boolean
	if party.away then
		return false
	end
	local members = {}
	for _, who in party.members do -- those who were here keep their place
		if table.find(standing, who) then
			table.insert(members, who)
		end
	end
	local joined = false
	for _, who in standing do
		if #members < Party.MAX and not table.find(members, who) then
			table.insert(members, who)
			joined = true
		end
	end
	party.members = members
	if #members == 0 then
		party.leavesAt = nil
		return false
	end
	local leavesAt = party.leavesAt or now + Party.WAIT
	if joined then
		leavesAt = math.max(leavesAt, now + Party.SOON)
	end
	if #members == Party.MAX then
		leavesAt = math.min(leavesAt, now + Party.SOON)
	end
	party.leavesAt = leavesAt
	if now >= leavesAt then
		party.away = true
		return true
	end
	return false
end

-- The door is free again: they have gone, or could not.
function Party.release(party: Party)
	party.members = {}
	party.leavesAt = nil
	party.away = false
end

-- What the players sent from the lobby say about their party (teleport data can be anything): 1..4.
function Party.sizeFrom(data: any): number?
	local n = type(data) == "table" and data.party
	if type(n) ~= "number" or n ~= n then
		return nil
	end
	return math.clamp(math.floor(n), 1, Party.MAX)
end

return Party
