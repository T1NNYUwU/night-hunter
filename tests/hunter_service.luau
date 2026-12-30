-- The real HunterService (src/server) under Lune, with just enough fake Roblox around it: which sounds reach the
-- hunter, and when it changes its mind. The clock is simulated (step), so nights run instantly.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")
local shim = require("../sim/shim")
local HouseGraph = shim.load("HouseGraph")

local now = 0
shim.clock = function() return now end -- Pomcp's planning budget reads the same clock, so a night replays exactly
local heartbeat = {}

local methods = {}
function methods:FindFirstChild(name)
	for _, child in self._children do
		if child.Name == name then
			return child
		end
	end
	return nil
end
methods.FindFirstChildOfClass = function() end
methods.FindFirstChildWhichIsA = function() end
function methods:WaitForChild(name)
	return self:FindFirstChild(name) or { __module = name }
end
function methods:SetAttribute(k, v)
	self._attributes[k] = v
end
function methods:GetAttribute(k)
	return self._attributes[k]
end
function methods:Play()
	self.IsPlaying = true
end
function methods:Stop()
	self.IsPlaying = false
end
function methods:PivotTo() end

local signal = { Connect = function() end }
local function instance(name)
	return setmetatable({ _children = {}, _attributes = {}, Name = name, IsPlaying = false }, {
		__index = function(self, key)
			return methods[key] or (if key == "OnServerEvent" then signal else methods.FindFirstChild(self, key))
		end,
		__newindex = function(self, key, value)
			if key == "Parent" then
				table.insert(value._children, self)
			end
			rawset(self, key, value)
		end,
	})
end

local services = {
	Players = { GetPlayers = function() return {} end, PlayerRemoving = signal },
	ReplicatedStorage = instance("ReplicatedStorage"),
	ServerStorage = instance("ServerStorage"),
	Workspace = instance("Workspace"),
	RunService = {
		IsStudio = function() return false end,
		Heartbeat = { Connect = function(_, fn) table.insert(heartbeat, fn) end },
	},
}
local env = setmetatable({
	game = { GetService = function(_, name) return services[name] end },
	Instance = { new = instance },
	Vector3 = roblox.Vector3,
	CFrame = roblox.CFrame,
	Color3 = roblox.Color3,
	Enum = roblox.Enum,
	Random = shim.Random,
	os = { clock = function() return now end },
	require = function(handle)
		return if handle.__module then shim.load(handle.__module) else shim.load("Sounds")
	end,
}, { __index = _G })
services.ReplicatedStorage.WaitForChild = function()
	return { WaitForChild = function(_, name) return { __module = name } end }
end

local path = process.env.HUNTER_SERVICE or "src/server/HunterService.luau"
local HunterService = luau.load(fs.readFile(path), { debugName = "HunterService", environment = env })()

local graph = HouseGraph.build()
local trace
local house = { graph = graph, origin = roblox.Vector3.new(0, 0, 0), root = instance("House"), markers = {}, ping = function() end, setLair = function() end }
local hunter = HunterService.start(house, {
	onTick = function(_, getTrace)
		trace = getTrace()
	end,
})

local function step(seconds)
	for _ = 1, math.round(seconds / 0.1) do
		now += 0.1
		for _, fn in heartbeat do
			fn(0.1)
		end
	end
end
local function crate(room)
	hunter.emitSound(room, nil, "crate")
end
local function goingTo(room)
	return hunter.suspicionAt({ UserId = 0 }, room) == 0.9 -- 0.9 = it is on its way to that node
end

hunter.setHearing(100) -- everything within 3 rooms is heard, so nothing here depends on luck
hunter.setBrain("rule")
local lair = HouseGraph.DEFAULT_LAIR

-- 1. a sound made while it sleeps is gone when it wakes
hunter.newNight()
crate(lair)
hunter.setActive(true)
step(0.6)
assert(#trace.obs.noises == 0, "heard a sound made while it was asleep")

-- 2. the crate that ended last night is not heard on the next night
crate(lair)
hunter.setActive(false)
hunter.newNight()
hunter.setActive(true)
step(0.6)
assert(#trace.obs.noises == 0, "heard last night's crate")

-- 3. awake, it does hear
crate(lair)
step(0.5)
assert(trace.obs.noises[1] == lair, "deaf while awake")

-- 4. a new sound 2 rooms away changes where it is walking, for every brain that follows sounds
local far, farther
for room = 1, graph.roomCount do
	if graph.dist[lair][room] == 2 then
		far, farther = far or room, room
	end
end
assert(far ~= farther, "need two rooms at distance 2")
hunter.setActive(false)
hunter.newNight()
hunter.setActive(true)
step(0.6)
crate(far)
step(0.5)
assert(goingTo(far), "ignored a sound 2 rooms away")
local changed = hunter.hunterRoom() == lair
crate(farther)
step(0.5)
assert(changed, "left the lair too soon for this test")
-- rule goes to the nearest of the sounds it knows, so either room is right; it must still be walking to a sound
assert(goingTo(far) or goingTo(farther), "lost the sound it was walking to")

-- 5. belief: it wakes with no idea where anyone is (they left the spawn room during the day)
local player = { UserId = 7, Name = "p" }
services.Players.GetPlayers = function() return { player } end
player.Character = {
	FindFirstChildOfClass = function() return { Health = 100 } end,
	FindFirstChild = function()
		return { Position = graph.nodes[17].pos, AssemblyLinearVelocity = roblox.Vector3.new(0, 0, 0) }
	end,
}
for _, brain in { "belief", "pomcp" } do
	hunter.setActive(false)
	hunter.setBrain(brain)
	hunter.newNight()
	hunter.setActive(true)
	step(0.6)
	assert(trace.belief.entropy > 3, brain .. " woke up sure of where the player is: entropy " .. trace.belief.entropy)
end

-- 6. no cheating, in the real service: the same sounds with the player standing still in another room give the
-- same hunter, tick for tick. A fresh service per house, so both start from the same random numbers.
local function night(brain, playerNode, speed)
	table.clear(heartbeat)
	now = 0
	local service = HunterService.start(house, {
		onTick = function(_, getTrace)
			trace = getTrace()
		end,
	})
	player.Character = {
		FindFirstChildOfClass = function() return { Health = 100 } end,
		FindFirstChild = function()
			return { Position = graph.nodes[playerNode].pos, AssemblyLinearVelocity = roblox.Vector3.new(speed, 0, 0) }
		end,
	}
	service.setHearing(1)
	service.setBrain(brain)
	service.newNight()
	service.setActive(true)
	local ticks = {}
	for second = 1, 40 do
		if second % 4 == 0 then
			service.emitSound(far, nil, "crate") -- the same sounds in both houses
		end
		step(1)
		if service.hunterRoom() == graph.nodes[playerNode].room then
			break -- from here on it may bump into the player, which the game is allowed to use
		end
		table.insert(ticks, { target = trace.decision.target, noises = table.concat(trace.obs.noises, ","),
			top = if trace.belief then `{trace.belief.top[1][1]}:{trace.belief.top[1][2]}` else "" })
	end
	return ticks
end
local function same(a, b)
	for i = 1, math.min(#a, #b) do
		if a[i].target ~= b[i].target or a[i].noises ~= b[i].noises or a[i].top ~= b[i].top then
			return false
		end
	end
	return math.min(#a, #b) >= 10
end
local quietA, quietB
for room = 1, graph.roomCount do
	if graph.dist[lair][room] >= 3 and room ~= far then
		quietA, quietB = quietA or room, room
	end
end
assert(quietA ~= quietB, "need two far rooms for the player")
for _, brain in { "rule", "belief", "pomcp" } do
	assert(same(night(brain, quietA, 0), night(brain, quietB, 0)), brain .. ": a player standing still elsewhere changed the hunter")
end
-- control: a walking player makes sounds, so where they walk must matter
assert(not same(night("belief", quietA, 8), night("belief", quietB, 8)), "the check cannot tell two different houses apart")

print("ok: hunter service")
