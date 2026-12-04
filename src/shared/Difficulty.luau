--!strict
-- Difficulty per night, shared by the game (NightCycle) and the simulator (Sim experiments with
-- "night": n), so a simulated night uses the same hunter speeds, hearing and objective size as the game.
-- First tuned with Sim on the 16-room house (2 crate-collecting bots, 120 nights each): belief-hunter
-- win rate ~97% on night 1 -> ~63% on night 7. Players: crouch 6, walk 12, sprint 20 studs/s.
local Difficulty = {}

Difficulty.LAST_NIGHT = 7
Difficulty.SCHEDULE = { "supplies", "supplies", "power", "supplies", "power", "supplies", "escape" }
Difficulty.PATROL_SPEED = { 10, 11, 12, 13, 14, 15, 16 }
Difficulty.CHARGE_SPEED = { 15, 16, 17, 18, 19, 19, 20 }
Difficulty.HEARING = { 0.75, 0.8, 0.85, 0.9, 0.95, 1.0, 1.0 }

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
function Difficulty.night(night: number): { patrolSpeed: number, chargeSpeed: number, hearing: number }
	local i = math.clamp(night, 1, #Difficulty.PATROL_SPEED)
	return { patrolSpeed = Difficulty.PATROL_SPEED[i], chargeSpeed = Difficulty.CHARGE_SPEED[i], hearing = Difficulty.HEARING[i] }
end

return Difficulty
