--!nonstrict
-- Small building blocks shared by the house shell (HouseDecor) and the furniture (Furniture).
-- Coordinates are room-local: the room's centre point (HouseGraph room.center) = 0,0,0, floor top = y 0.

local CollectionService = game:GetService("CollectionService")
local Lighting = game:GetService("Lighting")
local ServerStorage = game:GetService("ServerStorage")
local Sounds = require(game:GetService("ReplicatedStorage"):WaitForChild("NightHunter"):WaitForChild("Sounds"))

local HouseKit = {}

HouseKit.WALL_FACE = 0.5 -- the wall's inner face is this far inside the room rectangle's edge
-- Yaw that turns a -Z-facing model so its front faces into the room from wall `side`.
HouseKit.WALL_YAW = { N = 180, S = 0, W = -90, E = 90 }

-- The palette of docs/theme.md: near-black wood, dull blood red, aged pale stone, tarnished brass. Nothing bright.
HouseKit.WOOD_DARK = Color3.fromRGB(44, 30, 22)
HouseKit.WOOD = Color3.fromRGB(72, 50, 36)
HouseKit.WOOD_LIGHT = Color3.fromRGB(104, 78, 56)
HouseKit.CLOTH_RED = Color3.fromRGB(92, 30, 34)
HouseKit.CLOTH_GREEN = Color3.fromRGB(42, 56, 46)
HouseKit.CLOTH_BLUE = Color3.fromRGB(44, 50, 70)
HouseKit.DIRTY_WHITE = Color3.fromRGB(170, 164, 150)
HouseKit.METAL = Color3.fromRGB(80, 80, 86)
HouseKit.BRASS = Color3.fromRGB(118, 94, 52)
HouseKit.WARM_LIGHT = Color3.fromRGB(255, 178, 104)
HouseKit.MOON_LIGHT = Color3.fromRGB(150, 175, 255)

-- Light levels the builders start from. The FINAL levels are the LIGHTS table of HouseKit.relight (below).
HouseKit.LAMP_BRIGHTNESS = 0.5
HouseKit.LAMP_RANGE = 30
HouseKit.CHANDELIER_BRIGHTNESS = 0.6
HouseKit.CHANDELIER_RANGE = 48
HouseKit.CANDLE_BRIGHTNESS = 0.5
HouseKit.WINDOW_BRIGHTNESS = 0.6

function HouseKit.box(parent, name, size, cf, color, material, collide)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.CanCollide = collide ~= false
	p.Parent = parent
	return p
end

-- A room-local placement helper: at(x, y, z, yawDegrees) -> world CFrame.
function HouseKit.placer(roomOrigin: Vector3)
	return function(x, y, z, yaw)
		return CFrame.new(roomOrigin + Vector3.new(x or 0, y or 0, z or 0)) * CFrame.Angles(0, math.rad(yaw or 0), 0)
	end
end

function HouseKit.light(parent, color, range, brightness, flicker, shadows)
	local l = Instance.new("PointLight")
	l.Color = color
	l.Range = range
	l.Brightness = brightness
	l.Shadows = shadows == true -- only the few lamps that light a room: candles stay cheap
	l.Parent = parent
	if flicker then
		CollectionService:AddTag(parent, "NightHunterFlicker")
	end
	return l
end

-- One layer of fire. `spec` holds the ParticleEmitter's own properties.
local FIRE = "rbxasset://textures/particles/fire_main.dds"
local function emitter(parent, name, spec)
	local e = Instance.new("ParticleEmitter")
	e.Name = name
	e.Texture = FIRE
	e.LightEmission = 1
	e.LightInfluence = 0
	e.EmissionDirection = Enum.NormalId.Top
	for key, value in spec do
		(e :: any)[key] = value
	end
	e.Parent = parent
	return e
end

local function fade(...)
	local keys = {}
	for i, k in { ... } do
		keys[i] = NumberSequenceKeypoint.new(k[1], k[2])
	end
	return NumberSequence.new(keys)
end

local FLAME_COLORS = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 226, 160)),
	ColorSequenceKeypoint.new(0.35, Color3.fromRGB(255, 160, 62)),
	ColorSequenceKeypoint.new(1, Color3.fromRGB(200, 50, 14)),
})

-- Makes the candle flame `part` move: a thin tongue of fire licks up around it. About four particles alive a candle.
local function burn(part: BasePart)
	if part:FindFirstChild("Foot") then
		return
	end
	local h = part.Size.Y / 0.8 -- (the flame's height: see HouseKit.flame)
	part.Transparency = 0.45 -- the block is only the glow inside the moving flame
	local foot = Instance.new("Attachment")
	foot.Name = "Foot"
	foot.Position = Vector3.new(0, -part.Size.Y * 0.4, 0)
	foot.Parent = part
	emitter(foot, "Tongue", {
		Color = FLAME_COLORS,
		Size = fade({ 0, h * 0.4 }, { 0.3, h * 0.55 }, { 1, 0 }),
		Transparency = fade({ 0, 0.5 }, { 0.25, 0.15 }, { 1, 1 }),
		Lifetime = NumberRange.new(0.28, 0.45),
		Rate = 11,
		Speed = NumberRange.new(h * 1.4, h * 2.2),
		SpreadAngle = Vector2.new(4, 4),
		Rotation = NumberRange.new(-12, 12),
		LockedToPart = true,
	})
end

-- The fire on the hearth: tall flames, a hot heart, sparks and a little smoke, all from the bed of embers.
function HouseKit.hearth(embers: BasePart)
	if embers:FindFirstChild("Heart") then
		return
	end
	for _, d in embers:GetChildren() do
		if d:IsA("ParticleEmitter") then
			d:Destroy() -- the single flame that older houses were saved with
		end
	end
	emitter(embers, "Flames", {
		Color = FLAME_COLORS,
		Size = fade({ 0, 0.9 }, { 0.25, 1.5 }, { 1, 0.2 }),
		Transparency = fade({ 0, 0.7 }, { 0.2, 0.25 }, { 0.7, 0.6 }, { 1, 1 }),
		Lifetime = NumberRange.new(0.5, 0.95),
		Rate = 22,
		Speed = NumberRange.new(1.4, 2.8),
		SpreadAngle = Vector2.new(9, 9),
		Rotation = NumberRange.new(-20, 20),
		RotSpeed = NumberRange.new(-25, 25),
	})
	emitter(embers, "Heart", {
		Color = ColorSequence.new(Color3.fromRGB(255, 214, 130), Color3.fromRGB(255, 120, 30)),
		Size = fade({ 0, 0.7 }, { 1, 0.15 }),
		Transparency = fade({ 0, 0.4 }, { 1, 1 }),
		Lifetime = NumberRange.new(0.25, 0.5),
		Rate = 14,
		Speed = NumberRange.new(0.8, 1.6),
		SpreadAngle = Vector2.new(6, 6),
		ZOffset = 0.2,
	})
	emitter(embers, "Sparks", {
		Texture = "rbxasset://textures/particles/sparkles_main.dds",
		Color = ColorSequence.new(Color3.fromRGB(255, 190, 90), Color3.fromRGB(255, 70, 10)),
		Size = fade({ 0, 0.09 }, { 1, 0.02 }),
		Transparency = fade({ 0, 0 }, { 0.8, 0.2 }, { 1, 1 }),
		Lifetime = NumberRange.new(0.7, 1.4),
		Rate = 3,
		Speed = NumberRange.new(2, 4),
		SpreadAngle = Vector2.new(22, 22),
		Drag = 1.2,
	})
	emitter(embers, "Smoke", {
		Texture = "rbxasset://textures/particles/smoke_main.dds",
		Color = ColorSequence.new(Color3.fromRGB(40, 36, 34)),
		LightEmission = 0,
		LightInfluence = 0.6,
		Size = fade({ 0, 0.6 }, { 1, 1.8 }),
		Transparency = fade({ 0, 1 }, { 0.3, 0.86 }, { 1, 1 }),
		Lifetime = NumberRange.new(1, 1.6),
		Rate = 3,
		Speed = NumberRange.new(1.6, 2.4),
		SpreadAngle = Vector2.new(8, 8),
	})
	-- Only players hear it: the hunter reacts to emitSound, never to a Sound instance.
	local crackle = Instance.new("Sound")
	crackle.Name = "Crackle"
	crackle.SoundId = Sounds.hearth
	crackle.Looped = true
	crackle.Volume = 0.35
	crackle.RollOffMode = Enum.RollOffMode.InverseTapered
	crackle.RollOffMinDistance = 6
	crackle.RollOffMaxDistance = 40
	crackle.Parent = embers
	crackle:Play()
end

-- Lights the moving fire on every flame under `root`. Runs with relight, so the saved house has it too.
function HouseKit.ignite(root: Instance)
	for _, d in root:GetDescendants() do
		if d:IsA("BasePart") then
			if d.Name == "Flame" then
				burn(d)
			elseif d.Name == "Embers" then
				HouseKit.hearth(d)
			end
		end
	end
end

-- A candle's flame: small, a deep orange teardrop with a pale heart on a black wick, standing on `foot` (the wick's
-- base). `size` = its height (0.3 for a candle). Every one lights its surroundings a little; `range` widens it.
function HouseKit.flame(parent, foot: CFrame, size: number?, range: number?)
	local h = size or 0.3
	local function blob(name, s, y, color, transparency)
		local p = HouseKit.box(parent, name, s, foot * CFrame.new(0, y, 0), color, Enum.Material.Neon, false)
		p.Transparency = transparency
		p.CastShadow = false
		p.CanQuery = false
		p.CanTouch = false
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType = Enum.MeshType.Sphere
		mesh.Parent = p
		return p
	end
	local wick = HouseKit.box(parent, "Wick", Vector3.new(h * 0.08, h * 0.25, h * 0.08), foot * CFrame.new(0, h * 0.12, 0), Color3.fromRGB(20, 16, 14), Enum.Material.SmoothPlastic, false)
	wick.CastShadow = false
	local outer = blob("Flame", Vector3.new(h * 0.3, h * 0.8, h * 0.3), h * 0.55, Color3.fromRGB(255, 118, 24), 0.12)
	blob("FlameCore", Vector3.new(h * 0.14, h * 0.36, h * 0.14), h * 0.4, Color3.fromRGB(255, 214, 120), 0)
	HouseKit.light(outer, HouseKit.WARM_LIGHT, range or 7, HouseKit.CANDLE_BRIGHTNESS, true)
	burn(outer)
	return outer
end

-- THE light levels of the house, by "<piece>/<the part its light sits in>":
--   { brightness, range (nil = keep), casts shadows, one light per piece }   ·   false = no light there.
-- The rules behind the numbers (docs/lighting.md):
--   key     one ceiling lamp or chandelier per room. It casts the room's shadows, and its pool ends short of the
--           corners, so every room keeps dark edges.
--   accent  candles and sconces: small warm pools you can see from far off and walk toward. No shadows (cost).
--   A source lights what is around it about as much as it glows itself: a 5-stud candle pool beside a
--   blazing flame reads as a sticker, not a light.
--   A fixture never casts a shadow from its own lamp: the chandelier's stem and the lamp's brass frame stood
--   round their lights and blacked the rooms out.
local LIGHTS = {
	["Ceiling light/Bulb"] = { 1.1, 38, true },
	["Chandelier/ChandelierGlow"] = { 1.2, 52, true },
	["Fireplace/Flame"] = false, -- candles on the mantel: the fire below them is the light
	["Wall sconce/Flame"] = { 0.8, 14 },
	["StandingCandelabra/Flame"] = { 0.9, 14, false, true }, -- one light for its five candles, not five
	["Candelabra/Flame"] = { 0.7, 11, false, true },
	["Candlesticks/Flame"] = { 0.6, 10, false, true },
	["Candle/Flame"] = { 0.5, 9 },
	["Fireplace/Embers"] = { 1, 18 },
}

-- Sets every light under `root` to the table above. Runs on every server start (HouseBuilder.ensure) and in
-- Edit mode after a rebuild, so the saved house and freshly built pieces always agree.
function HouseKit.relight(root: Instance)
	local kept = {}
	for _, d in root:GetDescendants() do
		if d:IsA("Light") then
			local top = d:FindFirstAncestorWhichIsA("Model")
			while top and top.Parent:IsA("Model") do
				top = top.Parent
			end
			local spec = top and LIGHTS[top.Name .. "/" .. d.Parent.Name]
			if spec == false or (spec and spec[4] and kept[top]) then
				d:Destroy()
			elseif spec then
				kept[top] = true
				d.Brightness = spec[1]
				d.Range = spec[2] or d.Range
				d.Shadows = spec[3] == true
				if spec[3] then
					for _, p in top:GetDescendants() do
						if p:IsA("BasePart") then
							p.CastShadow = false
						end
					end
				end
			end
		end
	end
end

-- The audited Creator Store models (see docs/assets.md). May be missing in another place.
function HouseKit.library(): Folder?
	return ServerStorage:FindFirstChild("AssetLibrary")
end

function HouseKit.libraryModel(name: string): Model?
	local lib = HouseKit.library()
	return lib and lib:FindFirstChild(name)
end

-- The sculpted pieces of the house itself (AssetLibrary.House_<name>, blender/07_house): looks only, every part of them
-- is passed through; what you stand on or bump into is a plain part beside them. `at` = where the piece's origin goes,
-- `stretch` widens it along its own axes. Returns false if the library is missing (the plain parts then stay visible).
function HouseKit.structure(parent, name: string, at: CFrame, stretch: Vector3?): boolean
	local template = HouseKit.libraryModel("House_" .. name)
	if not template then
		return false
	end
	local by = stretch or Vector3.one
	for _, source in template:GetChildren() do
		local p = source:Clone()
		p.Size *= by
		p.CFrame = at * (CFrame.new(source.Position * by) * source.CFrame.Rotation)
		p.Parent = parent
	end
	return true
end

-- Puts the sculpted model NH_<name> over something you hold: its middle on the handle's, turned by `turn` from "front to
-- -Z, up to Y" to the way the handle lies. The plain parts stay, unseen. Without the library nothing changes.
function HouseKit.wear(handle: BasePart, name: string, turn: CFrame?)
	local template = HouseKit.libraryModel("NH_" .. name)
	if not template then
		return
	end
	for _, d in handle.Parent:GetDescendants() do
		if d:IsA("BasePart") then
			d.Transparency = 1
		end
	end
	local art = template:Clone()
	art.Name = "Art"
	local middle = CFrame.new((art:GetBoundingBox()).Position)
	art:PivotTo(handle.CFrame * (turn or CFrame.identity) * middle:Inverse() * art:GetPivot())
	for _, d in art:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = false
			d.CanCollide, d.CanQuery, d.CanTouch, d.CastShadow = false, false, false, false
			d.Massless = true
			local weld = Instance.new("WeldConstraint")
			weld.Part0, weld.Part1 = handle, d
			weld.Parent = d
		end
	end
	art.Parent = handle
end

-- A bare wax candle (the library candle without its holder), `h` high and `d` thick, standing on `foot`.
function HouseKit.waxCandle(parent, foot: CFrame, h: number, d: number)
	local template = HouseKit.libraryModel("NH_candle")
	local wax = template and template:FindFirstChild("candle_2")
	if not wax then
		return HouseKit.box(parent, "Candle", Vector3.new(d, h, d), foot * CFrame.new(0, h / 2, 0), HouseKit.DIRTY_WHITE, Enum.Material.SmoothPlastic, false)
	end
	local c = wax:Clone()
	c.Name = "Candle"
	c.Size = Vector3.new(d, h, d)
	c.CFrame = foot * CFrame.new(0, h / 2, 0)
	c.Parent = parent
	return c
end

-- Colours you can set without code: give a model in the AssetLibrary a Color3 attribute "Tint" and every copy of
-- it under `root` takes that colour (through its SurfaceAppearance, so the sculpted detail stays).
-- Edit mode only: game scripts may not read SurfaceAppearance.ColorMap (Plugin capability). The tints are saved with
-- the place, and the library's own SurfaceAppearances are tinted too, so copies made while the game runs match.
function HouseKit.applyTints(root: Instance)
	local lib = HouseKit.library()
	if not lib or game:GetService("RunService"):IsRunning() then
		return
	end
	local tintOf = {}
	for _, model in lib:GetChildren() do
		local tint = model:GetAttribute("Tint")
		if typeof(tint) == "Color3" then
			for _, d in model:GetDescendants() do
				if d:IsA("SurfaceAppearance") then
					tintOf[d.ColorMap] = tint
					d.Color = tint
				end
			end
		end
	end
	for _, d in root:GetDescendants() do
		if d:IsA("SurfaceAppearance") and tintOf[d.ColorMap] then
			d.Color = tintOf[d.ColorMap]
		end
	end
end

local function effect(className, name, props)
	local e = Lighting:FindFirstChild(name) or Instance.new(className)
	e.Name = name
	for k, v in props do
		e[k] = v
	end
	e.Parent = Lighting
end

-- An old mansion at night: pools of amber lamp light, deep brown shadow between them, a faint film over
-- everything. You can make out the room, but the corners belong to the dark.
function HouseKit.applyLighting()
	local atmosphere = Lighting:FindFirstChildOfClass("Atmosphere") or Instance.new("Atmosphere")
	atmosphere.Density = 0.22 -- (thin enough that a lit doorway at the far end of a corridor still shows: lights are landmarks)
	atmosphere.Offset = 0
	atmosphere.Color = Color3.fromRGB(26, 32, 40) -- a cold blue-grey haze, the candles the only warm light
	atmosphere.Decay = Color3.fromRGB(10, 12, 16)
	atmosphere.Glare = 0
	atmosphere.Haze = 0.6
	atmosphere.Parent = Lighting
	Lighting.ClockTime = 0
	-- Lighting.LightingStyle = Realistic and PrioritizeLightingQuality = true (Future lighting) are saved in the place:
	-- game scripts may not write them (Plugin capability). See docs/lighting.md.
	Lighting.GlobalShadows = true
	Lighting.ShadowSoftness = 0.2
	Lighting.EnvironmentDiffuseScale = 0.15
	Lighting.EnvironmentSpecularScale = 0.2
	-- The place template's own "Bloom" (intensity 1, size 24) ran on top of ours: every bulb became a ball of fog.
	for _, child in Lighting:GetChildren() do
		if child:IsA("PostEffect") and not child.Name:match("^NightHunter") then
			child.Enabled = false
		end
	end
	effect("ColorCorrectionEffect", "NightHunterGrade", { Saturation = -0.12, Contrast = 0.1, Brightness = 0, TintColor = Color3.fromRGB(226, 234, 255) })
	-- (Contrast was 0.22: it crushed every shadow to pure black. Dark should still show the shape of the room.)
	-- Bloom: a small tight glow on flames and bulbs only. A wide one turned each lamp into a ball of fog.
	effect("BloomEffect", "NightHunterBloom", { Intensity = 0.25, Size = 10, Threshold = 1.3 })
end

return HouseKit
