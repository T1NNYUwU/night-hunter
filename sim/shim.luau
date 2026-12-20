-- Loads src/shared/<Name>.luau under Lune. Modules `require(script.Parent.X)`; each gets an
-- environment where `script.Parent.X` is a handle that `require` resolves to src/shared/X.luau.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local SHARED = "src/shared/"

-- Roblox's Random (deterministic xorshift32; not bit-identical to Roblox's, only seed-stable).
local Random = {}
Random.__index = Random
function Random.new(seed: number?)
	local s = (math.floor(seed or 0) * 2654435761 + 1) % 4294967296
	return setmetatable({ s = if s == 0 then 1 else s }, Random)
end
function Random:_next(): number
	local x = self.s
	x = bit32.bxor(x, bit32.lshift(x, 13))
	x = bit32.bxor(x, bit32.rshift(x, 17))
	x = bit32.bxor(x, bit32.lshift(x, 5))
	self.s = x
	return x / 4294967296
end
function Random:NextNumber(min: number?, max: number?): number
	local u = self:_next()
	if min == nil then
		return u
	end
	return min + (max :: number - min) * u
end
function Random:NextInteger(min: number, max: number): number
	return min + math.floor(self:_next() * (max - min + 1))
end

-- shim.clock: a test may set its own clock (os.clock for the shared modules), so time budgets replay exactly.
local shim = { Random = Random, clock = nil }
local handles = {} -- name -> { name = ... }
local cache = {} -- name -> module value
local load

local function env(): { [string]: any }
	local folder = setmetatable({}, {
		__index = function(_, name)
			handles[name] = handles[name] or { __module = name }
			return handles[name]
		end,
	})
	local e = {
		script = { Parent = folder },
		Vector3 = roblox.Vector3,
		Random = Random,
		task = { wait = function() end },
		os = setmetatable({ clock = function() return if shim.clock then shim.clock() else os.clock() end }, { __index = os }),
		require = function(h)
			return load(h.__module)
		end,
	}
	return setmetatable(e, { __index = _G })
end

function load(name: string)
	if cache[name] == nil then
		local source = fs.readFile(SHARED .. name .. ".luau")
		cache[name] = luau.load(source, { debugName = name, environment = env() })()
	end
	return cache[name]
end

shim.load = load
return shim
