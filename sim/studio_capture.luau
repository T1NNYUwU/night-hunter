--[[
Paste into Roblox Studio's command bar (with THIS branch's code synced, in Edit mode).
Prints two lines:
  RNG <5 numbers>   must equal the EXPECT list in tests/rng.luau (else bit32/float differ):
                    0.93618790712207556,0.31359082506969571,0.26189022161997855,0.71363626257516444,0.054486064705997705
  FIXTURE <json>    save the JSON (everything after "FIXTURE ") as tests/fixtures/parity_seed1.json
Then run `lune run tests/parity` -> "ok: parity with Studio fixture".
Options must match tests/parity.luau (OPTS).

local HttpService = game:GetService("HttpService")
local nh = game.ReplicatedStorage.NightHunter
local Sim = require(nh:Clone().Sim)
local Rng = require(nh:Clone().Rng)

local r = Rng.new(1)
local nums = {}
for i = 1, 5 do nums[i] = string.format("%.17g", r:NextNumber()) end
print("RNG " .. table.concat(nums, ","))

local res = Sim.runEpisode({ seed = 1, brain = "pomcp", players = 2, policy = "hider", keepLog = true })
local out = {}
for i, row in res.log.hunter do
	local top = {}
	for j, e in (row.belief and row.belief.top or {}) do top[j] = { e[1], e[2] } end
	out[i] = { node = row.node, target = row.decision.target, top = top }
end
print("FIXTURE " .. HttpService:JSONEncode(out))
]]
