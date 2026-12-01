-- Rng must give the same stream in Studio and Lune. Studio prints these same values as the
-- header of sim/studio_capture.luau; a mismatch there means bit32 or float behaviour differs.
local shim = require("../sim/shim")
local Rng = shim.load("Rng")

local EXPECT = {
	0.40933959512040019,
	0.83554899110458791,
	0.62339942390099168,
	0.89457613532431424,
	0.87211031373590231,
}
local r = Rng.new(1)
for i, want in EXPECT do
	local got = r:NextNumber()
	assert(math.abs(got - want) < 1e-15, `Rng(1) draw {i}: {got} ~= {want}`)
end

local a, b = Rng.new(42), Rng.new(42)
for _ = 1, 100 do
	assert(a:NextNumber() == b:NextNumber(), "same seed, same stream")
end
local c = Rng.new(7)
for _ = 1, 1000 do
	local n = c:NextNumber(4, 8)
	assert(n >= 4 and n < 8, "NextNumber(min,max) range")
	local k = c:NextInteger(2, 5)
	assert(k >= 2 and k <= 5 and k == math.floor(k), "NextInteger range")
end
assert(Rng.new(1):NextNumber() ~= Rng.new(2):NextNumber(), "seeds differ")
print("ok: rng")
