-- Holding the breath (Acoustics.breathStep): how long it lasts, when it can be held again, when you gasp.
local Acoustics = require("../sim/shim").load("Acoustics")
local step, B = Acoustics.breathStep, Acoustics.BREATH

local function holdUntilGasp(air)
	local holding, gasped, t = false, false, 0
	while not gasped do
		air, holding, gasped = step(air, holding, true, 0.5)
		t += 0.5
		assert(t < 60, "never gasps")
	end
	assert(air == 0 and not holding, "a gasp ends the hold with no air")
	return t
end
assert(holdUntilGasp(1) == B.hold, "a full breath lasts BREATH.hold")

-- empty: pressing does nothing until there is enough air, then it holds without pressing again
local air, holding, t = 0, false, 0
while not holding do
	air, holding = step(air, holding, true, 0.5)
	t += 0.5
	assert(t < 60, "never holds again")
end
assert(t >= B.resume * B.recover and t <= B.resume * B.recover + 1, "held again after " .. t)

-- not pressing: back to full, and a started hold goes on below `resume`
air = 0
for _ = 1, B.recover / 0.5 do
	air, holding = step(air, holding, false, 0.5)
end
assert(math.abs(air - 1) < 1e-9 and not holding, "full after BREATH.recover")
air, holding = step(0.2, true, true, 0.5)
assert(holding and air < 0.2, "a started hold continues below resume")
print("ok: breath")
