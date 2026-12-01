-- Rng must give the same stream in Studio and Lune. Studio prints these same values as the
-- header of sim/studio_capture.luau; a mismatch there means bit32 or float behaviour differs.
local shim = require("../sim/shim")
local Rng = shim.load("Rng")

local EXPECT = {
	0.93618790712207556,
	0.31359082506969571,
	0.26189022161997855,
	0.71363626257516444,
	0.054486064705997705,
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
-- sequential seeds (the experiment uses 1..200) must start in unrelated states
local seen, sum = {}, 0
for seed = 1, 200 do
	local u = Rng.new(seed):NextNumber()
	assert(not seen[u], `seed {seed}: first draw repeats`)
	seen[u] = true
	sum += u
end
assert(math.abs(sum / 200 - 0.5) < 0.05, `first-draw mean {sum / 200} not near 0.5`)
print("ok: rng")
