--!strict
-- Difficulty per night, shared by the game (NightCycle) and the simulator (Sim experiments with
-- "night": n), so a simulated night uses the same hunter speeds, hearing and objective size as the game.
-- 2026-12-31: back to the first, gentler hunter (it was one to three studs/s faster from 2026-10-08 on): a sprint outruns
-- its charge on every night, and only on the last are its rounds faster than a walk. Players: crouch 6, walk 12, sprint 20 studs/s.
local Difficulty = {}

Difficulty.LAST_NIGHT = 7
Difficulty.SCHEDULE = { "supplies", "supplies", "power", "supplies", "power", "supplies", "escape" }
Difficulty.PATROL_SPEED = { 9, 10, 10, 11, 12, 12, 13 }
Difficulty.CHARGE_SPEED = { 14, 15, 16, 17, 18, 18, 19 }
Difficulty.HEARING = { 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0 }
Difficulty.NIGHT_SECONDS = { 180, 180, 180, 180, 180, 180, 240 } -- four relics, the key and the front door take longer

-- How many crates (supplies) or fuse boxes (power) night n asks for; nil for the escape night.
function Difficulty.goal(night: number): number?
	local objective = Difficulty.SCHEDULE[math.min(night, #Difficulty.SCHEDULE)]
	if objective == "supplies" then
		return math.min(2 + night, 9)
	elseif objective == "power" then
		return if night <= 3 then 3 else 4
	end
	return nil
end

-- Hunter settings of night n (index clamped to the last night).
function Difficulty.night(night: number): { patrolSpeed: number, chargeSpeed: number, hearing: number, seconds: number }
	local i = math.clamp(night, 1, #Difficulty.PATROL_SPEED)
	return { patrolSpeed = Difficulty.PATROL_SPEED[i], chargeSpeed = Difficulty.CHARGE_SPEED[i], hearing = Difficulty.HEARING[i], seconds = Difficulty.NIGHT_SECONDS[i] }
end

return Difficulty
