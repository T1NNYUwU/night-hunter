--!nonstrict
-- The place of the scenes with the car (Story.luau, `outside`): a road through the wood, the gate, the front of the house, the car
-- and the players in it. Built on this client when a scene needs it, far from the house, and taken away after.
-- Models: ReplicatedStorage.NightHunterOutside (Main.server copies them there; blender/08_outside). Without them new() gives nil.

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("NightHunter")
local Story = require(Shared:WaitForChild("Story"))

local PLACE = Vector3.new(0, 0, 6000) -- from the world's middle
local WHEEL = 1.05 -- radius
local SEATS = { Vector3.new(1.22, 3, -0.35), Vector3.new(-1.22, 3, -0.35), Vector3.new(-1.3, 3, 2.4), Vector3.new(1.3, 3, 2.4) }
local SMALL = 0.78 -- Roblox bodies are wide: this is how four fit in a car
local ELBOWROOM = 1.18 -- from the middle of somebody who sits to the outside of an arm: two sit 2.44 apart
local HEADROOM = 1.8 -- from the middle of somebody who sits to the car's roof
local FOG = Color3.fromRGB(74, 82, 92)
local MOVES = { -- Roblox's own movements, by the kind of body
	[Enum.HumanoidRigType.R15] = { walk = "rbxassetid://507777826", sit = "rbxassetid://2506281703" },
	[Enum.HumanoidRigType.R6] = { walk = "rbxassetid://180426354", sit = "rbxassetid://178130996" },
}
-- glass and lamps come without a picture: name = colour, material, transparency
local LOOKS = {
	Glass = { Color3.fromRGB(96, 112, 118), Enum.Material.Glass, 0.7, 0.12 }, -- (the last: how much it mirrors)
	HeadLights = { Color3.fromRGB(214, 210, 196), Enum.Material.Glass, 0 }, -- (Neon while they burn)
	Reflector = { Color3.fromRGB(255, 200, 130), Enum.Material.Neon, 0 },
	Puddles = { Color3.fromRGB(24, 29, 36), Enum.Material.SmoothPlastic, 0.1, 0.35 },
	Dials = { Color3.fromRGB(255, 176, 96), Enum.Material.Neon, 0 }, -- (the clocks and the radio)
	TailLights = { Color3.fromRGB(190, 24, 18), Enum.Material.Neon, 0 },
	Panes = { Color3.fromRGB(58, 70, 80), Enum.Material.Glass, 0.55, 0.12 }, -- curtains and a dark room are modelled behind it
	Lamps = { Color3.fromRGB(214, 140, 66), Enum.Material.Neon, 0 },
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

-- The shoulders of a body: what to move, how it is without a change, and how it is with the arms held in, so that two fit side by side.
local function shoulders(double)
	local out = {}
	for _, joint in double:GetDescendants() do
		local holder, key, arm, rest
		if joint:IsA("Motor6D") then
			holder, key, arm = joint, "C0", joint.Part1
			rest = joint.C0 * joint.C1:Inverse()
		elseif joint:IsA("AnimationConstraint") and joint.Attachment0 and joint.Attachment1 then
			holder, key, arm = joint.Attachment0, "CFrame", joint.Attachment1.Parent
			rest = joint.Attachment0.CFrame * joint.Attachment1.CFrame:Inverse()
		end
		if arm and (arm.Name == "LeftUpperArm" or arm.Name == "RightUpperArm" or arm.Name == "Left Arm" or arm.Name == "Right Arm") then
			local over = math.max(0, math.abs(rest.X) + arm.Size.X / 2 - ELBOWROOM)
			table.insert(out, { holder = holder, key = key, open = holder[key], held = CFrame.new(-math.sign(rest.X) * over, 0, -over * 0.6) * holder[key] })
		end
	end
	return out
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
			local middle, head = double.PrimaryPart, double:FindFirstChild("Head")
			if head then -- a tall body is made smaller still
				local rise = middle.CFrame:PointToObjectSpace(head.Position).Y + head.Size.Y / 2
				if rise > HEADROOM then
					double:ScaleTo(double:GetScale() * HEADROOM / rise)
				end
			end
			local bulky = {} -- hats, wings and swords that would stick out of the car: not seen while they sit in it
			for _, d in double:GetChildren() do
				local handle = d:IsA("Accessory") and d:FindFirstChild("Handle")
				if handle and not handle:FindFirstChildWhichIsA("BaseWrap") then
					local at, half = middle.CFrame:PointToObjectSpace(handle.Position), handle.Size / 2
					if at.Y + half.Y > HEADROOM + 0.2 or math.abs(at.X) + half.X > 1.5 or at.Z + half.Z > 0.9 then
						table.insert(bulky, handle)
					end
				end
			end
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
			table.insert(out, { model = double, tracks = tracks, high = high, bulky = bulky, arms = shoulders(double) })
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
			if d:IsA("MeshPart") and (d.Name == "Grass" or d.Name == "Boughs") then
				d.DoubleSided = true -- (its cards are made with one side only: half the triangles)
				d.CastShadow = d.Name ~= "Grass"
			end
			local look = LOOKS[d.Name]
			if look and d:IsA("BasePart") then
				d.Color, d.Material, d.Transparency, d.Reflectance = look[1], look[2], look[3], look[4] or 0
				d.CastShadow = false
			end
		end
		m:PivotTo(CFrame.new(PLACE) * at)
		m.Parent = root
		return m
	end

	-- the ground under everything, the gravel before the house, then the road and its sides piece by piece
	slab(root, Vector3.new(700, 1, 1400), PLACE + Vector3.new(0, -1.6, 560), Color3.fromRGB(30, 28, 25), Enum.Material.Ground)
	slab(root, Vector3.new(74, 1, 75), PLACE + Vector3.new(0, -1.5, 37.5), Color3.fromRGB(70, 68, 64), Enum.Material.Pebble)
	slab(root, Vector3.new(22, 1, 74), PLACE + Vector3.new(0, -1.5, 113), Color3.fromRGB(70, 68, 64), Enum.Material.Pebble)
	local rng = Random.new(7)
	for i, z in { 12.5, 37.5, 62.5 } do
		stand("Gravel", CFrame.new(0, 0, z) * CFrame.Angles(0, (i - 1) * math.pi, 0))
		local name = if i == 3 then "GravelCorner" else "GravelSide"
		stand(name, CFrame.new(-25, 0, z)) -- (a piece runs out into the lawn on its -X, the corner on its +Z too)
		stand(name, CFrame.new(25, 0, z) * CFrame.Angles(0, if i == 3 then math.pi / 2 else math.pi, 0))
		stand("GravelDrive", CFrame.new(0, 0, z + 75) * CFrame.Angles(0, i * math.pi, 0))
	end
	for z = 165, 1125, 30 do
		stand("Road", CFrame.new(0, -0.24, z))
		stand("Verge", CFrame.new(-10.9, 0, z))
		stand("Verge", CFrame.new(10.9, 0, z) * CFrame.Angles(0, math.pi, 0))
	end
	for z = 180, 1080, 60 do
		stand("Pole", CFrame.new(15.5, 0.6, z))
	end
	for _, row in {
		{ 20, 52, 82 }, { 34, 52, 82, 112 }, { 60, 52, 82, 112 }, { 89.5, 26, 56, 86, 116 }, { 120, 26, 56, 86, 116 }, { 146, 26, 56, 86, 116 }, -- before the house
		{ 0, 93, 123 }, { -30, 93, 123 }, { -44, 15, 45, 75 }, { -74, 15, 45, 75, 105 }, -- beside and behind it
	} do
		for i = 2, #row do
			for _, side in { -1, 1 } do
				stand("Lawn", CFrame.new(side * row[i], if row[1] == 146 then -0.05 elseif row[1] == 20 then -0.35 else -0.15, row[1]) * CFrame.Angles(0, rng:NextInteger(0, 3) * math.pi / 2, 0))
			end
		end
	end
	local function tree(name: string, x: number, z: number)
		stand(name, CFrame.new(x, 0, z) * CFrame.Angles(0, rng:NextNumber(0, 6.28), 0), rng:NextNumber(0.8, 1.35))
	end
	for z = 172, 1100, 15 do
		for _, side in { -1, 1 } do
			tree(if rng:NextNumber() < 0.12 then "DeadTree" else "Pine", side * rng:NextNumber(23, 28), z + rng:NextNumber(-5, 5))
			tree("Pine", side * rng:NextNumber(36, 52), z + rng:NextNumber(-6, 6))
		end
	end
	for row, z in { -46, -62, -80 } do -- the wood behind the house
		for x = -130 + 6 * row, 130, 18 do
			tree(if row == 1 and rng:NextNumber() < 0.15 then "DeadTree" else "Pine", x, z + rng:NextNumber(-6, 6))
		end
	end
	for z = -10, 160, 17 do
		for _, side in { -1, 1 } do
			tree("Pine", side * (rng:NextNumber(74, 96) + if z < 30 then 14 else 0), z) -- (clear of the house)
			tree("Pine", side * rng:NextNumber(100, 120), z + 8)
			if z > 40 then -- single ones in the garden
				tree(if rng:NextNumber() < 0.2 then "DeadTree" else "Pine", side * rng:NextNumber(46, 68), z + rng:NextNumber(-7, 7))
			end
		end
	end
	for _, spot in { { -34, 66 }, { 37, 58 }, { -46, 108 }, { 44, 120 } } do
		tree("DeadTree", spot[1], spot[2])
	end
	stand("Gate", CFrame.new(0, 0, 150) * CFrame.Angles(0, math.pi, 0))
	local mansion = stand("MansionFront", CFrame.new(0, 0, -5) * CFrame.Angles(0, math.pi, 0)) -- its steps end at z = 15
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
	-- the light one can see in the air before each lamp
	local shafts = {}
	for _, side in { -1, 1 } do
		local near, far = Instance.new("Attachment"), Instance.new("Attachment")
		near.Position, far.Position = Vector3.new(side * 2.05, 0, 0), Vector3.new(side * 4, -1.2, -46)
		near.Parent, far.Parent = lamps, lamps
		local shaft = Instance.new("Beam")
		shaft.Attachment0, shaft.Attachment1 = near, far
		shaft.Width0, shaft.Width1 = 0.8, 17
		shaft.FaceCamera, shaft.Segments = true, 1
		shaft.LightEmission, shaft.LightInfluence = 1, 0
		shaft.Color = ColorSequence.new(Color3.fromRGB(255, 226, 180))
		shaft.Parent = lamps
		table.insert(shafts, shaft)
	end
	local dash = Instance.new("PointLight") -- the clocks behind the wheel
	dash.Color, dash.Range, dash.Brightness = Color3.fromRGB(255, 160, 80), 5, 0.6
	local dial = slab(car, Vector3.new(0.1, 0.1, 0.1), PLACE, Color3.new(), Enum.Material.SmoothPlastic)
	dial.Transparency = 1
	dial.CFrame = car:GetPivot() * CFrame.new(1.2, 3.2, -1.6)
	dash.Parent = dial
	-- wisps of mist that drift over the road
	local mist = slab(root, Vector3.new(60, 1, 90), PLACE, Color3.new(), Enum.Material.SmoothPlastic)
	mist.Transparency = 1
	local wisps = Instance.new("ParticleEmitter")
	wisps.Texture = "rbxasset://textures/particles/smoke_main.dds"
	wisps.Color = ColorSequence.new(FOG)
	wisps.LightInfluence = 0.4
	wisps.Size = NumberSequence.new(14, 24)
	wisps.Lifetime = NumberRange.new(5, 8)
	wisps.Speed = NumberRange.new(0.3, 1.2)
	wisps.Rotation, wisps.RotSpeed = NumberRange.new(0, 360), NumberRange.new(-6, 6)
	wisps.Rate = 9
	wisps.Parent = mist
	local headLights, glass = car:FindFirstChild("HeadLights", true), car:FindFirstChild("Glass", true)
	local red = Instance.new("PointLight")
	red.Color, red.Range, red.Brightness = Color3.fromRGB(255, 40, 25), 12, 1.5
	red.Parent = car:FindFirstChild("TailLights", true) or lamps

	local cast = doubles(root)
	root.Parent = Workspace

	if glass and #cast == 0 then
		glass.Transparency, glass.Color = 0.3, Color3.fromRGB(9, 11, 13) -- nobody to show: do not show empty seats
	end

	-- how the picture is developed: cold, a little more contrast, lamps that bloom
	local bloom, grade = Instance.new("BloomEffect"), Instance.new("ColorCorrectionEffect")
	bloom.Intensity, bloom.Size, bloom.Threshold = 0.7, 30, 1.1
	grade.Contrast, grade.Saturation, grade.TintColor = 0.12, -0.12, Color3.fromRGB(232, 240, 255)
	bloom.Enabled, grade.Enabled = false, false
	bloom.Parent, grade.Parent = Lighting, Lighting

	-- The night outside, while an outside shot is on. The house's own light comes back between them.
	local air = Lighting:FindFirstChildOfClass("Atmosphere")
	local kept = nil
	local function sky(fog: number?)
		bloom.Enabled, grade.Enabled = fog ~= nil, fog ~= nil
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
			return nil, 0
		end
		if shown ~= shot then
			shown = shot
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
		local lit = Story.lampsOn(shot, along)
		beam.Enabled, red.Enabled = lit, lit
		for _, shaft in shafts do
			shaft.Enabled = lit
			shaft.Transparency = NumberSequence.new(0.8 - 0.25 * fog, 1)
		end
		if headLights then
			headLights.Material = if lit then Enum.Material.Neon else Enum.Material.Glass
		end
		dash.Enabled = shot.joins == true -- (the shot from inside)
		mist.Position = PLACE + Vector3.new(0, 1.5, z + (if out then 30 else -30))
		wisps.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.4, 0.94 - 0.14 * fog), NumberSequenceKeypoint.new(1, 1) })
		if window then
			window.Transparency = if shot.lightOut and along > shot.lightOut then 1 else 0
		end

		for i, d in cast do
			for _, handle in d.bulky do
				handle.LocalTransparencyModifier = if shot.people == "ride" then 1 else 0
			end
			for _, arm in d.arms do
				arm.holder[arm.key] = if shot.people == "ride" then arm.held else arm.open
			end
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
			local shiver = 0.04 * math.min(1, moving / 40)
			eye += Vector3.new(shiver * math.noise(along * 60, 1), shiver * math.noise(along * 60, 9), 0)
			return CFrame.lookAt(body * eye, body * look), fog
		end
		return CFrame.lookAt(PLACE + eye, PLACE + look), fog
	end

	function set.destroy()
		sky(nil)
		bloom:Destroy()
		grade:Destroy()
		root:Destroy()
	end

	return set
end

return DriveSet
