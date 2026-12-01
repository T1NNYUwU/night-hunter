--!nonstrict
-- Seeded PRNG shared by the simulator, so a Studio run and a Lune run of the same seed draw the
-- same numbers (Roblox's Random is not reproducible outside Roblox). xorshift32 on bit32 only,
-- so every step is exact in both runtimes. The live game keeps Roblox's Random.
--   Rng.new(seed), :NextNumber() in [0,1), :NextNumber(min, max), :NextInteger(min, max)

local Rng = {}
Rng.__index = Rng

function Rng.new(seed: number?)
	-- fold the seed into 32 bits (a float modulo is exact), then scatter it
	local s = bit32.bxor(math.floor(seed or 0) % 4294967296, 0x9E3779B9)
	if s == 0 then
		s = 1
	end
	local self = setmetatable({ s = s }, Rng)
	for _ = 1, 4 do -- warm-up: nearby seeds start far apart
		self:_next()
	end
	return self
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
