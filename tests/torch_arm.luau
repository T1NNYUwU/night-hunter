-- The torch arm: with the arm posed, the forearm points where the player looks, inside what an arm can do.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local CFrame, Vector3 = roblox.CFrame, roblox.Vector3

local env = setmetatable({ CFrame = CFrame, Vector3 = Vector3, game = { GetService = function() return {} end } }, { __index = _G })
local TorchArm = luau.load(fs.readFile("src/client/TorchArm.luau"), { environment = env })()

local HANGING = Vector3.new(0, -1, 0) -- which way an arm points with every joint at rest
local function forearm(look)
	local upper, lower = TorchArm.pose(look.Unit)
	return (upper * lower):VectorToWorldSpace(HANGING)
end
for _, look in { Vector3.new(0, 0, -1), Vector3.new(0, 0.7, -1), Vector3.new(0, -1.2, -1), Vector3.new(0.5, 0.2, -1), Vector3.new(-0.5, -0.4, -1) } do
	local d = forearm(look):Dot(look.Unit)
	assert(d > 0.999, `looking {look}: the torch points {forearm(look)}`)
end
local back = forearm(Vector3.new(0.3, 0, 1)) -- behind: the arm stops at its limit, on the nearer side
assert(back.Z < -0.5 and back.X > 0.7, `{back}`)
local up = forearm(Vector3.new(0, 1, -0.001))
assert(up.Y > 0.9 and up.Z < 0, `{up}`)
print("ok: the torch arm points where the player looks")
