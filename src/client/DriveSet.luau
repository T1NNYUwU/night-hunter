--!nonstrict
-- The place of the scenes with the car (Story.luau, `outside`): a road through the wood, the gate, the front of the house, the car
-- and the players in it. Built on this client when a scene needs it, far from the house, and taken away after.
-- Models: ReplicatedStorage.NightHunterOutside (Main.server copies them there; blender/08_outside). Without them new() gives nil.

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("NightHunter")
local Story = require(Shared:WaitForChild("Story"))
local Sounds = require(Shared:WaitForChild("Sounds"))
local Clips = require(Shared:WaitForChild("Clips"))

local PLACE = Vector3.new(0, 0, 6000) -- from the world's middle
local WHEEL = 1.05 -- radius
local SEATS = { Vector3.new(-1.22, 2.85, -0.35), Vector3.new(1.22, 2.85, -0.35), Vector3.new(-1.3, 2.85, 2.4), Vector3.new(1.3, 2.85, 2.4) }
local SMALL = 0.78 -- Roblox bodies are wide: this is how four fit in a car
local FOG = Color3.fromRGB(74, 82, 92)
local MOVES = { -- Roblox's own movements, by the kind of body
	[Enum.HumanoidRigType.R15] = { walk = "rbxassetid://507777826", sit = "rbxassetid://2506281703" },
	[Enum.HumanoidRigType.R6] = { walk = "rbxassetid://180426354", sit = "rbxassetid://178130996" },
}
-- glass and lamps come without a picture: name = colour, material, transparency
local LOOKS = {
	Glass = { Color3.fromRGB(120, 140, 150), Enum.Material.Glass, 0.8 },
	HeadLights = { Color3.fromRGB(255, 232, 190), Enum.Material.Neon, 0 },
	TailLights = { Color3.fromRGB(190, 24, 18), Enum.Material.Neon, 0 },
	Panes = { Color3.fromRGB(16, 21, 32), Enum.Material.Glass, 0 },
	LitPanes = { Color3.fromRGB(214, 140, 66), Enum.Material.Neon, 0 },
}

local DriveSet = {}
DriveSet.FOG = FOG

local function slab(parent, size: Vector3, position: Vector3, color: Color3, material: Enum.Material)
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = false, false, false, false
	p.Size, p.Position, p.Color, p.Material = size, position, color, material
	p.TopSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

-- A double of each player, for the seats and the walk. They do nothing by themselves.
local function doubles(parent)
	local out = {}
	for _, player in Players:GetPlayers() do
		local character = player.Character
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		if humanoid and character.PrimaryPart and #out < #SEATS then
			local was = character.Archivable
			character.Archivable = true
			local double = character:Clone()
			character.Archivable = was
			for _, d in double:GetDescendants() do
				if d:IsA("LuaSourceContainer") or d:IsA("Tool") or d:IsA("Sound") or d:IsA("ForceField") then
					d:Destroy()
				elseif d:IsA("BasePart") then
					d.CanCollide, d.CanQuery, d.CanTouch = false, false, false
				end
			end
			local body = double:FindFirstChildOfClass("Humanoid")
			body.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
			body.EvaluateStateMachine = false
			double.PrimaryPart.Anchored = true
			double:ScaleTo(double:GetScale() * SMALL)
			double.Parent = parent
			local animator = body:FindFirstChildOfClass("Animator") or Instance.new("Animator", body)
			local tracks = {}
			for name, id in MOVES[body.RigType] do
				local animation = Instance.new("Animation")
				animation.AnimationId = id
				local ok, track = pcall(animator.LoadAnimation, animator, animation)
				if ok then
					track.Looped = true
					tracks[name] = track
				end
			end
			-- how high its middle stands over the ground
			local high = double.PrimaryPart.Size.Y / 2 + (if body.RigType == Enum.HumanoidRigType.R15 then body.HipHeight else 2 * SMALL)
			table.insert(out, { model = double, tracks = tracks, high = high })
		end
	end
	return out
end

function DriveSet.new()
	local art = ReplicatedStorage:FindFirstChild("NightHunterOutside")
	if not art or not art:FindFirstChild("Car") or not art:FindFirstChild("MansionFront") then
		return nil
	end
	local root = Instance.new("Folder")
	root.Name = "NightHunterDrive"

	local function stand(name: string, at: CFrame, scale: number?)
		local template = art:FindFirstChild(name)
		if not template then
			return nil
		end
		local m = template:Clone()
		if scale then
			m:ScaleTo(scale)
		end
		for _, d in m:GetDescendants() do
			local look = LOOKS[d.Name]
			if look and d:IsA("BasePart") then
				d.Color, d.Material, d.Transparency = look[1], look[2], look[3]
				d.CastShadow = false
			end
		end
		m:PivotTo(CFrame.new(PLACE) * at)
		m.Parent = root
		return m
	end

	-- the ground: wood and lawn, the road with its worn middle line, the gravel before the house
	slab(root, Vector3.new(700, 1, 1200), PLACE + Vector3.new(0, -0.62, 500), Color3.fromRGB(34, 40, 34), Enum.Material.Grass)
	slab(root, Vector3.new(22, 1, 950), PLACE + Vector3.new(0, -0.55, 625), Color3.fromRGB(44, 45, 48), Enum.Material.Asphalt)
	slab(root, Vector3.new(74, 1, 62), PLACE + Vector3.new(0, -0.53, 44), Color3.fromRGB(70, 68, 64), Enum.Material.Pebble)
	slab(root, Vector3.new(22, 1, 80), PLACE + Vector3.new(0, -0.54, 112), Color3.fromRGB(70, 68, 64), Enum.Material.Pebble)
	for z = 170, 1090, 20 do
		slab(root, Vector3.new(0.5, 0.1, 8), PLACE + Vector3.new(0, -0.08, z), Color3.fromRGB(120, 118, 108), Enum.Material.Asphalt)
	end
	local rng = Random.new(7)
	local function tree(name: string, x: number, z: number)
		stand(name, CFrame.new(x, 0, z) * CFrame.Angles(0, rng:NextNumber(0, 6.28), 0), rng:NextNumber(0.8, 1.35))
	end
	for z = 172, 1090, 15 do
		for _, side in { -1, 1 } do
			tree(if rng:NextNumber() < 0.12 then "DeadTree" else "Pine", side * rng:NextNumber(20, 25), z + rng:NextNumber(-5, 5))
			tree("Pine", side * rng:NextNumber(33, 45), z + rng:NextNumber(-6, 6))
		end
	end
	for z = -10, 160, 17 do
		for _, side in { -1, 1 } do
			tree("Pine", side * rng:NextNumber(74, 96), z)
		end
	end
	for _, spot in { { -34, 66 }, { 37, 58 }, { -46, 108 }, { 44, 120 } } do
		tree("DeadTree", spot[1], spot[2])
	end
	stand("Gate", CFrame.new(0, 0, 150) * CFrame.Angles(0, math.pi, 0))
	local mansion = stand("MansionFront", CFrame.Angles(0, math.pi, 0))
	local window = mansion:FindFirstChild("LitPanes", true)

	local car = stand("Car", CFrame.new())
	local wheels = {}
	for i = 1, 4 do
		local wheel = car:FindFirstChild("Wheel" .. i, true)
		if wheel then
			table.insert(wheels, { part = wheel, home = car:GetPivot():ToObjectSpace(wheel.CFrame) })
		end
	end
	local lamps = slab(car, Vector3.new(0.2, 0.2, 0.2), PLACE, Color3.new(), Enum.Material.SmoothPlastic)
	lamps.Transparency = 1
	lamps.CFrame = car:GetPivot() * CFrame.new(0, 2.2, -7.8) * CFrame.Angles(math.rad(-4), 0, 0)
	local beam = Instance.new("SpotLight")
	beam.Color, beam.Range, beam.Angle, beam.Brightness, beam.Shadows = Color3.fromRGB(255, 232, 196), 60, 65, 5, true
	beam.Face = Enum.NormalId.Front
	beam.Parent = lamps
	local red = Instance.new("PointLight")
	red.Color, red.Range, red.Brightness = Color3.fromRGB(255, 40, 25), 12, 1.5
	red.Parent = car:FindFirstChild("TailLights", true) or lamps

	local cast = doubles(root)
	root.Parent = Workspace

	local drive: Sound? = nil
	if Sounds.carDrive then
		drive = Instance.new("Sound")
		drive.SoundId, drive.Looped, drive.Volume = Sounds.carDrive, true, 0
		drive.Parent = SoundService
		drive:Play()
	end

	-- The night outside, while an outside shot is on. The house's own light comes back between them.
	local air = Lighting:FindFirstChildOfClass("Atmosphere")
	local kept = nil
	local function sky(fog: number?)
		if fog and not kept then
			kept = { Lighting.Ambient, Lighting.OutdoorAmbient, Lighting.Brightness, air and { air.Density, air.Color, air.Haze } }
		end
		if fog then
			Lighting.Ambient, Lighting.OutdoorAmbient, Lighting.Brightness = Color3.fromRGB(38, 44, 56), Color3.fromRGB(58, 68, 88), 1.1
			if air then
				air.Density, air.Color, air.Haze = 0.18 + 0.8 * fog, FOG, 0.6 + 9 * fog
			end
		elseif kept then
			Lighting.Ambient, Lighting.OutdoorAmbient, Lighting.Brightness = kept[1], kept[2], kept[3]
			if air then
				air.Density, air.Color, air.Haze = table.unpack(kept[4])
			end
			kept = nil
		end
	end

	local set = {}
	local shown = nil -- the shot on the screen
	local rang = false

	local function act(name: string?)
		for _, d in cast do
			for key, track in d.tracks do
				if key == name then
					track:Play(0)
				else
					track:Stop(0)
				end
			end
		end
	end

	-- What shot `shot` shows at `along`: the camera's place, and how thick the fog is. nil: not outside now.
	function set.update(shot, along: number): (CFrame?, number)
		if not shot.outside then
			if shown then
				shown = nil
				sky(nil)
			end
			if drive then
				drive.Volume = 0
			end
			return nil, 0
		end
		if shown ~= shot then
			shown, rang = shot, false
			act(if shot.people == "ride" then "sit" else "walk")
		end
		local fog = Story.fogAt(shot, along)
		sky(fog)

		local x, z = Story.carAt(shot, along)
		local x2, z2 = Story.carAt(shot, math.min(1, along + 0.01))
		local moving = math.abs(z2 - z) / (0.01 * shot.seconds) -- studs a second
		local out = shot.car[2] > shot.car[1] or shot.people == "car" -- away from the house
		local heading = if moving > 1 and along < 0.98 then math.atan2(x - x2, z - z2) elseif out then math.pi else 0
		local body = CFrame.new(PLACE + Vector3.new(x, 0.02 * math.sin(z * 0.9) * math.min(1, moving / 30), z)) * CFrame.Angles(0, heading, 0)
		car:PivotTo(body)
		for _, w in wheels do
			w.part.CFrame = body * CFrame.new(w.home.Position) * CFrame.Angles(-math.abs(z - shot.car[1]) / WHEEL, 0, 0) * w.home.Rotation
		end
		local lit = moving > 1 or shot.pace ~= nil
		beam.Enabled, red.Enabled = lit, lit
		if drive then
			drive.Volume = 0.5 * math.min(1, moving / 40)
			drive.PlaybackSpeed = 0.7 + 0.3 * math.min(1, moving / 45)
		end
		if shot.sound and not rang and along >= (if shot.sound == "carDoor" then 0.9 elseif shot.sound == "carStop" then 0.45 else 0) then
			rang = true
			Clips.play(SoundService, shot.sound, 0.8)
		end
		if window then
			window.Transparency = if shot.lightOut and along > shot.lightOut then 1 else 0
		end

		for i, d in cast do
			if shot.people == "ride" then
				d.model:PivotTo(body * CFrame.new(SEATS[i]))
			else
				local side = if i % 2 == 1 then -1 else 1
				local row = math.floor((i - 1) / 2)
				local door, seat = Vector3.new(side * 1.6, d.high, 18 + 3.5 * row), Vector3.new(x + side * 4.4, d.high, z - 1 + 3 * row)
				local a, b = seat, door
				if shot.people == "car" then
					a, b = door, seat
				end
				local k = math.min(1, along / 0.92)
				d.model:PivotTo(if shot.people == "car" and k >= 1 then CFrame.new(PLACE - Vector3.new(0, 60, 0)) else CFrame.lookAt(PLACE + a:Lerp(b, k), PLACE + a:Lerp(b, k) + (b - a)))
			end
		end

		local ease = along * along * (3 - 2 * along)
		local eye, look = shot.from[1]:Lerp(shot.to[1], ease), shot.from[2]:Lerp(shot.to[2], ease)
		if shot.ride then
			local shiver = 0.025 * math.min(1, moving / 40)
			eye += Vector3.new(shiver * math.noise(along * 60, 1), shiver * math.noise(along * 60, 9), 0)
			return CFrame.lookAt(body * eye, body * look), fog
		end
		return CFrame.lookAt(PLACE + eye, PLACE + look), fog
	end

	function set.destroy()
		sky(nil)
		if drive then
			drive:Destroy()
		end
		root:Destroy()
	end

	return set
end

return DriveSet
