--!nonstrict
-- Seeded PRNG shared by the simulator, so a Studio run and a Lune run of the same seed draw the
-- same numbers (Roblox's Random is not reproducible outside Roblox). xorshift32 on bit32 only,
-- so every step is exact in both runtimes. The live game keeps Roblox's Random.
--   Rng.new(seed), :NextNumber() in [0,1), :NextNumber(min, max), :NextInteger(min, max)

local Rng = {}
Rng.__index = Rng

-- exact 32-bit multiply (mod 2^32) from 16-bit halves: no partial product exceeds 2^53
local function mul32(a: number, b: number): number
	local ah, al = bit32.rshift(a, 16), bit32.band(a, 0xFFFF)
	local bh, bl = bit32.rshift(b, 16), bit32.band(b, 0xFFFF)
	local cross = bit32.band(ah * bl + al * bh, 0xFFFF)
	return (al * bl + cross * 65536) % 4294967296
end

function Rng.new(seed: number?)
	-- fold the seed into 32 bits (a float modulo is exact), then avalanche it (murmur3 fmix32)
	-- so sequential seeds start in unrelated states
	local h = bit32.bxor(math.floor(seed or 0) % 4294967296, 0x9E3779B9)
	h = bit32.bxor(h, bit32.rshift(h, 16))
	h = mul32(h, 0x85EBCA6B)
	h = bit32.bxor(h, bit32.rshift(h, 13))
	h = mul32(h, 0xC2B2AE35)
	h = bit32.bxor(h, bit32.rshift(h, 16))
	if h == 0 then
		h = 1
	end
	return setmetatable({ s = h }, Rng)
end

function Rng:_next(): number
	local x = self.s
	x = bit32.bxor(x, bit32.lshift(x, 13))
	x = bit32.bxor(x, bit32.rshift(x, 17))
	x = bit32.bxor(x, bit32.lshift(x, 5))
	self.s = x
	return x / 4294967296
end

function Rng:NextNumber(min: number?, max: number?): number
	local u = self:_next()
	if min == nil then
		return u
	end
	return min + (max :: number - min) * u
end

function Rng:NextInteger(min: number, max: number): number
	return min + math.floor(self:_next() * (max - min + 1))
end

return Rng
