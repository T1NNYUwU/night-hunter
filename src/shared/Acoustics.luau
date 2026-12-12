--!strict
-- The hunter is blind: everything it knows comes from sound. This module is the single
-- source of truth for how loud things are and how far sound carries, shared by the game
-- (HunterService) and the simulator (Sim) so experiments match what players experience.

local Acoustics = {}

-- How loud each kind of sound is (1 = as loud as it gets).
Acoustics.LOUDNESS = {
	sprint = 1.0,
	walk = 0.45,
	crouch = 0.1,
	crate = 1.0, -- prying a supply crate open
	decoy = 1.0,
	revive = 0.6,
	click = 0.15, -- flashlight switch
	-- Hiding. Diving into a spot at a run slams it; a walk creaks; sneaking in is almost silent.
	-- Heard from the SAME room, these tell the hunter WHICH spot (breathing gives away only the room).
	hideSlam = 1.0,
	hideCreak = 0.2,
	hideSoft = 0.06,
	unhide = 0.1,
	breath = 0.06, -- breathing while hidden with the hunter in the room (unless holding breath)
	gasp = 0.6, -- held the breath too long
}

-- Holding the breath while hidden: seconds a full breath lasts, seconds from empty to full, and how much
-- air (0..1) it takes to start holding again.
Acoustics.BREATH = { hold = 8, recover = 3, resume = 0.35 }

-- One step of `dt` seconds. `wants` = the player is pressing the button. Returns the air left, whether the
-- breath is held now, and whether it just ran out (a gasp).
function Acoustics.breathStep(air: number, holding: boolean, wants: boolean, dt: number): (number, boolean, boolean)
	holding = wants and (holding or air >= Acoustics.BREATH.resume)
	if not holding then
		return math.min(1, air + dt / Acoustics.BREATH.recover), false, false
	end
	air -= dt / Acoustics.BREATH.hold
	if air <= 1e-6 then
		return 0, false, true
	end
	return air, true, false
end

-- The entry sound for a player diving into a hiding spot at `stance` (nil = standing still).
function Acoustics.hideEntry(stance: string?): string
	if stance == "sprint" then
		return "hideSlam"
	elseif stance == "walk" then
		return "hideCreak"
	end
	return "hideSoft"
end

-- How much of a sound survives per room boundary (index = rooms between the sound and the hunter).
Acoustics.FALLOFF = { [0] = 1, [1] = 0.7, [2] = 0.35, [3] = 0.12 }

-- Player movement speeds (studs/s) per stance.
Acoustics.SPEED = { crouch = 6, walk = 12, sprint = 20 }

-- Chance the hunter hears one sound event. `hearing` scales with the night (difficulty).
function Acoustics.hearChance(loudness: number, roomsAway: number, hearing: number): number
	local falloff = Acoustics.FALLOFF[roomsAway] or 0
	return math.clamp(loudness * falloff * hearing, 0, 1)
end

-- Stance from measured horizontal speed: the server trusts physics, not what the client claims.
function Acoustics.stanceFromSpeed(speed: number): string?
	if speed > 15 then
		return "sprint"
	elseif speed > 8 then
		return "walk"
	elseif speed > 1 then
		return "crouch"
	end
	return nil -- standing still is silent
end

return Acoustics
