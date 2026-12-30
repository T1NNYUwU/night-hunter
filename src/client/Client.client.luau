-- Survivor client: first-person view, controls, HUD and the scary bits.
--   Shift (hold) sprint · C crouch on/off · 1 take out the flashlight, click = light on/off · E interact (prompts)
--   V shop (day) · bought items sit in the hotbar: take out + click (night)
--   Mobile: on-screen RUN / SNEAK / SHOP buttons (ContextActionService touch buttons) + the hotbar
--   Studio only: G decoy · M switch brain · B show/hide the hunter's belief · P peace mode (debug)

local CollectionService = game:GetService("CollectionService")
local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TeleportService = game:GetService("TeleportService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local SoundService = game:GetService("SoundService")

local player = Players.LocalPlayer
local Shared = ReplicatedStorage:WaitForChild("NightHunter")
local Sounds = require(Shared:WaitForChild("Sounds"))
local Items = require(Shared:WaitForChild("Items"))
local HouseGraph = require(Shared:WaitForChild("HouseGraph"))
local Party = require(Shared:WaitForChild("Party"))
local TitleScreen = require(script.Parent:WaitForChild("TitleScreen"))
local ShopPanel = require(script.Parent:WaitForChild("ShopPanel"))
local HideView = require(script.Parent:WaitForChild("HideView"))
local Consent = require(script.Parent:WaitForChild("Consent"))
local TouchLayout = require(script.Parent:WaitForChild("TouchLayout"))
local SurveyCode = require(script.Parent:WaitForChild("SurveyCode"))
local FlashlightBeam = require(script.Parent:WaitForChild("FlashlightBeam"))
local TorchArm = require(script.Parent:WaitForChild("TorchArm"))
local Atmosphere = require(script.Parent:WaitForChild("Atmosphere"))
local HunterAnim = require(script.Parent:WaitForChild("HunterAnim"))
local Cutscene = require(script.Parent:WaitForChild("Cutscene"))
local Theme = require(script.Parent:WaitForChild("Theme"))
local Foley = require(script.Parent:WaitForChild("Foley"))
local remotes = ReplicatedStorage:WaitForChild("NightHunterRemotes")
local state = Workspace:WaitForChild("NightHunterState")

player.CameraMode = Enum.CameraMode.LockFirstPerson
FlashlightBeam.start() -- the light follows the camera, not the swinging hand
task.spawn(TorchArm.start) -- and the arm holds the torch up to where you look
-- The flashlight is a normal inventory item: Roblox's own hotbar shows it (press 1, or tap it).
pcall(function()
	game:GetService("StarterGui"):SetCoreGuiEnabled(Enum.CoreGuiType.Backpack, true)
end)

---------------------------------------------------------------- controls

local crouching = false
local sprintHeld = false

local function sendStance()
	local stance = if sprintHeld then "sprint" elseif crouching then "crouch" else "walk"
	remotes:WaitForChild("SetStance"):FireServer(stance)
end

ContextActionService:BindAction("NightHunterSprint", function(_, inputState)
	if inputState == Enum.UserInputState.Begin then
		sprintHeld = true
	elseif inputState == Enum.UserInputState.End or inputState == Enum.UserInputState.Cancel then
		sprintHeld = false
	end
	sendStance()
	return Enum.ContextActionResult.Sink
end, true, Enum.KeyCode.LeftShift, Enum.KeyCode.ButtonL3)

ContextActionService:BindAction("NightHunterCrouch", function(_, inputState)
	if inputState == Enum.UserInputState.Begin then
		crouching = not crouching
		sendStance()
	end
	return Enum.ContextActionResult.Sink
end, true, Enum.KeyCode.C, Enum.KeyCode.ButtonB)

ContextActionService:SetTitle("NightHunterSprint", "วิ่ง")
ContextActionService:SetTitle("NightHunterCrouch", "ย่อง")
TouchLayout.place("NightHunterSprint", 2, 0)
TouchLayout.place("NightHunterCrouch", 3, 0)

-- Items sit in the hotbar like the flashlight (Economy makes the Tools): take one out, click or tap.

if RunService:IsStudio() then
	for actionName, binding in { NightHunterDecoy = { Enum.KeyCode.G, "Decoy" }, NightHunterMode = { Enum.KeyCode.M, "ToggleMode" }, NightHunterBelief = { Enum.KeyCode.B, "ToggleBelief" }, NightHunterPeace = { Enum.KeyCode.P, "TogglePeace" } } do
		ContextActionService:BindAction(actionName, function(_, inputState)
			if inputState == Enum.UserInputState.Begin then
				remotes[binding[2]]:FireServer()
			end
			return Enum.ContextActionResult.Pass
		end, false, binding[1])
	end
end

---------------------------------------------------------------- HUD

local gui = Instance.new("ScreenGui")
gui.Name = "NightHunterHud"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = true
gui.Parent = player:WaitForChild("PlayerGui")

local shop = ShopPanel.mount(gui, state, player, remotes)
local hideView = HideView.mount(gui, player, remotes)
local consent = Consent.mount(gui, remotes)
local surveyCode = SurveyCode.mount(gui, state, player)
local title = TitleScreen.mount(gui, state, player, function()
	-- Closed research playtest: ask once before the first night (NoLog is nil until answered).
	if state:GetAttribute("DataSource") == "closed" and player:GetAttribute("NoLog") == nil then
		consent.ask(function()
			remotes:WaitForChild("Ready"):FireServer()
		end)
	else
		remotes:WaitForChild("Ready"):FireServer()
	end
end)

if Party.sizeFrom(TeleportService:GetLocalPlayerTeleportData()) then
	task.spawn(function() -- sent here by the lobby: they have already said they want to play
		while not state:GetAttribute("Phase") do -- (the server has said by then whether to ask for consent)
			task.wait()
		end
		title.play()
	end)
end

local cutscene = Cutscene.mount(gui, state, player, remotes)
cutscene.start(title.isOpen)

ContextActionService:BindAction("NightHunterShop", function(_, inputState)
	if inputState == Enum.UserInputState.Begin then
		shop.toggle()
	end
	return Enum.ContextActionResult.Sink
end, true, Enum.KeyCode.V, Enum.KeyCode.ButtonSelect)
ContextActionService:SetTitle("NightHunterShop", "ร้านค้า")
TouchLayout.place("NightHunterShop", 0, 3)

local function label(props)
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = props.bg or 1
	l.BackgroundColor3 = Theme.INK
	l.TextColor3 = props.color or Theme.BONE
	l.RichText = true
	l.Font = props.font or Enum.Font.GothamMedium
	l.TextSize = props.size or 15
	l.Size = props.frame
	l.Position = props.pos
	l.AnchorPoint = props.anchor or Vector2.zero
	l.TextXAlignment = props.alignX or Enum.TextXAlignment.Center
	l.TextYAlignment = props.alignY or Enum.TextYAlignment.Center
	l.TextWrapped = true
	l.TextStrokeTransparency = props.stroke or 1
	l.Text = ""
	l.ZIndex = props.z or 1
	l.Parent = props.parent or gui
	return l
end

local info = label({ bg = 0.35, frame = UDim2.fromOffset(280, 64), pos = UDim2.fromOffset(12, 48), alignX = Enum.TextXAlignment.Left, alignY = Enum.TextYAlignment.Top })
local padding = Instance.new("UIPadding")
padding.PaddingLeft = UDim.new(0, 10)
padding.PaddingTop = UDim.new(0, 8)
padding.PaddingBottom = UDim.new(0, 8)
padding.Parent = info
info.LineHeight = 1.2
local infoEdge = Instance.new("Frame") -- a thin red line down its left side
infoEdge.Size = UDim2.new(0, 2, 1, 16)
infoEdge.Position = UDim2.fromOffset(-10, -8)
infoEdge.BackgroundColor3 = Theme.BLOOD
infoEdge.BorderSizePixel = 0
infoEdge.Parent = info
info.AutomaticSize = Enum.AutomaticSize.Y -- grows with its text (fuse nights name the rooms); 64 is the least
local wallet = label({ bg = 0.35, frame = UDim2.fromOffset(280, 26), pos = UDim2.fromOffset(12, 116), size = 13, color = Theme.BRASS, alignX = Enum.TextXAlignment.Left })
local walletPadding = Instance.new("UIPadding")
walletPadding.PaddingLeft = UDim.new(0, 10)
walletPadding.Parent = wallet
local debugInfo = label({ frame = UDim2.fromOffset(280, 20), pos = UDim2.fromOffset(12, 146), size = 12, color = Theme.ASH, alignX = Enum.TextXAlignment.Left })
debugInfo.Visible = RunService:IsStudio()

local peaceTag = label({ frame = UDim2.fromOffset(520, 22), pos = UDim2.fromScale(0.5, 0), anchor = Vector2.new(0.5, 0), size = 13, font = Enum.Font.GothamBold, color = Theme.BRASS, stroke = 0.4 })
local banner = label({ z = 17, frame = UDim2.fromOffset(780, 130), pos = UDim2.fromScale(0.5, 0.22), anchor = Vector2.new(0.5, 0.5), size = 32, font = Enum.Font.GothamBold, stroke = 0.4 })
local downNotice = label({ frame = UDim2.fromOffset(620, 70), pos = UDim2.fromScale(0.5, 0.62), anchor = Vector2.new(0.5, 0.5), size = 22, font = Enum.Font.GothamBold, color = Theme.ALARM, stroke = 0.3 })

-- Status (bottom left, clear of the hotbar in the bottom centre):
--   STAMINA  a slim bar that only shows while you are using it or it is refilling
--   BATTERY  five cells, shown while the flashlight is in your hand (below it, "[1] FLASHLIGHT")
-- What an item just did (or why it could not): Economy sets ItemNote + ItemNoteUntil.
local itemNote = label({ frame = UDim2.fromOffset(520, 30), pos = UDim2.fromScale(0.5, 0.72), anchor = Vector2.new(0.5, 0.5), size = 20, font = Enum.Font.GothamBold, color = Theme.BRASS, stroke = 0.3 })
local status = Instance.new("Frame")
status.Name = "Status"
status.Size = UDim2.fromOffset(190, 52)
status.AnchorPoint = Vector2.new(0, 1)
status.Position = UDim2.new(0, 18, 1, -18)
status.BackgroundTransparency = 1
status.Parent = gui

local staminaBack = Instance.new("Frame")
staminaBack.Size = UDim2.fromOffset(190, 6)
staminaBack.Position = UDim2.fromOffset(0, 40)
staminaBack.BackgroundColor3 = Theme.INK
staminaBack.BorderSizePixel = 0
staminaBack.Parent = status
local staminaFill = Instance.new("Frame")
staminaFill.Size = UDim2.fromScale(1, 1)
staminaFill.BackgroundColor3 = Theme.BONE
staminaFill.BorderSizePixel = 0
staminaFill.Parent = staminaBack

local batteryRow = Instance.new("Frame")
batteryRow.Size = UDim2.fromOffset(190, 28)
batteryRow.Position = UDim2.fromOffset(0, 8)
batteryRow.BackgroundTransparency = 1
batteryRow.Parent = status
local cells = {}
for i = 1, 5 do
	local cell = Instance.new("Frame")
	cell.Size = UDim2.fromOffset(34, 9)
	cell.Position = UDim2.fromOffset((i - 1) * 39, 2)
	cell.BackgroundColor3 = Theme.BRASS
	cell.BorderSizePixel = 0
	cell.Parent = batteryRow
	cells[i] = cell
end
local batteryHint = label({ parent = batteryRow, frame = UDim2.fromOffset(190, 14), pos = UDim2.fromOffset(0, 14), size = 12, color = Theme.ASH, alignX = Enum.TextXAlignment.Left, stroke = 0.5 })

-- Red edges that thicken as the hunter gets close (four gradient strips = a cheap vignette).
local vignette = {}
for _, side in { "Top", "Bottom", "Left", "Right" } do
	local f = Instance.new("Frame")
	f.BackgroundColor3 = Color3.fromRGB(120, 0, 0)
	f.BorderSizePixel = 0
	f.BackgroundTransparency = 1
	local horizontal = side == "Top" or side == "Bottom"
	f.Size = if horizontal then UDim2.new(1, 0, 0.22, 0) else UDim2.new(0.18, 0, 1, 0)
	f.Position = if side == "Bottom" then UDim2.fromScale(0, 0.78) elseif side == "Right" then UDim2.fromScale(0.82, 0) else UDim2.fromScale(0, 0)
	local g = Instance.new("UIGradient")
	g.Rotation = ({ Top = 90, Bottom = -90, Left = 0, Right = 180 })[side]
	g.Transparency = NumberSequence.new(0, 1)
	g.Parent = f
	f.Parent = gui
	table.insert(vignette, f)
end

local flash = Instance.new("Frame")
flash.Size = UDim2.fromScale(1, 1)
flash.BackgroundColor3 = Color3.fromRGB(150, 0, 0)
flash.BackgroundTransparency = 1
flash.BorderSizePixel = 0
flash.ZIndex = 10
flash.Parent = gui

---------------------------------------------------------------- sound (2D, this player only)

local function localSound(id: string, volume: number, looped: boolean): Sound
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Volume = volume
	s.Looped = looped
	s.Parent = SoundService
	return s
end
local atmosphere = Atmosphere.start(state, player)
Foley.start(state, player)
local heartbeat = localSound(Sounds.heartbeat, 0, true)
local scare = localSound(Sounds.hunterCatch or Sounds.hunterGrowl, 2, false)

-- Peace mode silences EVERY sound (music, heartbeat, footsteps, the flashlight click...). Roblox has no
-- master volume, so each Sound is set to 0 (its own volume is remembered) and new ones are caught.
local peaceMuted = false
local function muteSound(sound: Sound)
	if sound:GetAttribute("OrigVolume") == nil then
		sound:SetAttribute("OrigVolume", sound.Volume)
	end
	sound.Volume = if peaceMuted then 0 else sound:GetAttribute("OrigVolume")
end
local function setPeaceMute(peace: boolean)
	if peace == peaceMuted then
		return
	end
	peaceMuted = peace
	for _, root in { SoundService, Workspace } do
		for _, d in root:GetDescendants() do
			if d:IsA("Sound") and not d:GetAttribute("Managed") and d ~= heartbeat and d ~= scare then
				muteSound(d)
			end
		end
	end
end
local function watchSounds(root: Instance)
	root.DescendantAdded:Connect(function(d)
		if d:IsA("Sound") and peaceMuted and not d:GetAttribute("Managed") then
			muteSound(d)
		end
	end)
end
watchSounds(Workspace)
watchSounds(SoundService)
heartbeat:Play()

---------------------------------------------------------------- feedback loops

local shakeUntil = 0
local wasDown = false
local caughtAt: number? = nil

-- The moment you are caught: your eyes are pulled to its face, then everything goes black and you lie there.
local CATCH_SECONDS = 1.2
local FACE = 2.8 -- studs between your eyes and its face, at the least
local function catchView(camera: Camera, hunterModel: Model?)
	local t = os.clock() - (caughtAt :: number)
	if t > CATCH_SECONDS or not hunterModel or not hunterModel.PrimaryPart then
		caughtAt = nil
		camera.FieldOfView = 70
		flash.BackgroundColor3 = Color3.new(0, 0, 0)
		flash.BackgroundTransparency = 0
		local wake = TweenService:Create(flash, TweenInfo.new(1.4, Enum.EasingStyle.Quad, Enum.EasingDirection.In), { BackgroundTransparency = 1 })
		wake.Completed:Connect(function()
			flash.BackgroundColor3 = Color3.fromRGB(150, 0, 0)
		end)
		wake:Play()
		return
	end
	local bone = hunterModel:FindFirstChild("Head", true)
	local face = if bone and bone:IsA("Bone") then bone.TransformedWorldCFrame.Position
		elseif bone and bone:IsA("BasePart") then bone.Position
		else hunterModel.PrimaryPart.Position
	local eye = camera.CFrame.Position
	local away = eye - face
	if away.Magnitude < FACE then
		eye = face + (if away.Magnitude > 0.1 then away.Unit else hunterModel:GetPivot().LookVector) * FACE
	end
	local turn = 1 - (1 - math.min(1, t / 0.18)) ^ 3 -- (your head is there in a fifth of a second)
	camera.CFrame = camera.CFrame:Lerp(CFrame.lookAt(eye, face), turn)
	camera.FieldOfView = 70 - 22 * turn
end

player:GetAttributeChangedSignal("Downed"):Connect(function()
	local down = player:GetAttribute("Downed") == true
	if down and not wasDown then
		-- Jumpscare: a short red flash, a hard shake, and the hunter's face (catchView).
		flash.BackgroundTransparency = 0.45
		TweenService:Create(flash, TweenInfo.new(0.35), { BackgroundTransparency = 1 }):Play()
		shakeUntil = os.clock() + 0.8
		caughtAt = os.clock()
		scare:Play()
	end
	wasDown = down
end)

-- The hunter's limbs are animated here, on each client (Roblox will not play animations
-- this game does not own, and posing joints locally costs the server nothing). Small angles
-- on the rig's Motor6D joints: legs and arms swing with its real speed, the body sways and
-- breathes, and the head twitches while it stands still listening.
local hunterAnim = { phase = 0, lastPos = nil, speed = 0, twitch = CFrame.new(), nextTwitch = 0 }

-- The skinned hunter: its movements (HunterAnim), its blows on the floor in time with them, its breath.
local skinned = { model = nil, anim = nil, slam = nil, breath = nil, tear = nil, mode = nil, wall = nil, hall = nil }

local function bodySound(root: BasePart, id: string?, volume: number, reach: number, looped: boolean): Sound?
	if not id then
		return nil
	end
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Volume = volume
	s.Looped = looped
	s.RollOffMode = Enum.RollOffMode.InverseTapered
	s.RollOffMinDistance = 14
	s.RollOffMaxDistance = reach
	s.Parent = root
	return s
end

-- In another room its blows come through the walls: the top is gone and the house answers them.
local function throughWalls(root: BasePart): boolean
	local house = Workspace:FindFirstChild("NightHunterHouse")
	local origin = house and house:GetAttribute("Origin")
	local camera = Workspace.CurrentCamera
	if not origin or not camera then
		return false
	end
	return HouseGraph.roomAt(root.Position - origin) ~= HouseGraph.roomAt(camera.CFrame.Position - origin)
end

local function dressHunter(model: Model, root: BasePart)
	skinned.model = model
	skinned.slam = bodySound(root, Sounds.hunterSlam, 1, 130, false)
	skinned.breath = bodySound(root, Sounds.hunterBreath, 0.8, 45, true)
	skinned.tear = bodySound(root, Sounds.hunterTear, 1.3, 80, false)
	if skinned.slam then
		skinned.wall = Instance.new("EqualizerSoundEffect")
		skinned.wall.HighGain, skinned.wall.MidGain, skinned.wall.LowGain = -30, -12, 2
		skinned.wall.Parent = skinned.slam
		skinned.hall = Instance.new("ReverbSoundEffect")
		skinned.hall.DecayTime, skinned.hall.WetLevel, skinned.hall.DryLevel = 2.2, -4, 0
		skinned.hall.Parent = skinned.slam
	end
	skinned.anim = HunterAnim.new(model, function(strength)
		local slam = skinned.slam
		if slam then
			local far = throughWalls(root)
			skinned.wall.Enabled, skinned.hall.Enabled = far, far
			slam.PlaybackSpeed = (1.12 - 0.12 * strength) * (0.94 + math.random() * 0.12)
			if not peaceMuted then
				slam.Volume = 1.6 * strength
			end
			slam:Play()
		end
	end)
end

local function watchCatch(p: Player)
	p:GetAttributeChangedSignal("Downed"):Connect(function()
		if p:GetAttribute("Downed") and skinned.anim then
			skinned.anim.catch()
		end
	end)
end
Players.PlayerAdded:Connect(watchCatch)
for _, p in Players:GetPlayers() do
	watchCatch(p)
end

local function animateHunter(model: Model, dt: number)
	local root = model.PrimaryPart
	if not root then
		return
	end
	if skinned.model ~= model then
		dressHunter(model, root)
	end
	local pos = root.Position
	if hunterAnim.lastPos and dt > 0 then
		local v = (Vector3.new(pos.X, 0, pos.Z) - Vector3.new(hunterAnim.lastPos.X, 0, hunterAnim.lastPos.Z)).Magnitude / dt
		hunterAnim.speed += (v - hunterAnim.speed) * math.min(1, dt * 8)
	end
	hunterAnim.lastPos = pos
	if skinned.anim then
		local mode = state:GetAttribute("HunterMode")
		skinned.anim.update(dt, mode, hunterAnim.speed)
		if mode == "search-closet" and skinned.mode ~= mode and skinned.tear then
			skinned.tear:Play()
		end
		skinned.mode = mode
		local breath = skinned.breath
		local still = hunterAnim.speed < 1 and mode ~= "search-closet"
		if breath and breath.Playing ~= still then
			breath.Playing = still
		end
		return
	end
	local gait = math.clamp(hunterAnim.speed / 12, 0, 1.4)
	hunterAnim.phase += dt * (2 + hunterAnim.speed * 0.45)
	local s = math.sin(hunterAnim.phase)
	local breathe = math.sin(os.clock() * 1.6) * 0.04

	local mode = state:GetAttribute("HunterMode")
	if (mode == "listen" or mode == "search-closet") and os.clock() > hunterAnim.nextTwitch then
		hunterAnim.nextTwitch = os.clock() + math.random() * 0.5 + 0.15
		hunterAnim.twitch = CFrame.Angles(math.rad(math.random(-18, 18)), math.rad(math.random(-35, 35)), math.rad(math.random(-15, 15)))
	elseif mode ~= "listen" and mode ~= "search-closet" then
		hunterAnim.twitch = hunterAnim.twitch:Lerp(CFrame.new(), math.min(1, dt * 6))
	end

	for _, joint in model:GetDescendants() do
		if joint:IsA("Motor6D") then
			local name = joint.Name
			if name == "Torso" then
				joint.Transform = CFrame.new(0, -math.abs(s) * 0.25 * gait + breathe, 0) * CFrame.Angles(0, 0, s * 0.06 * gait)
			elseif name == "Head" then
				joint.Transform = hunterAnim.twitch
			elseif name == "Left Leg" then
				joint.Transform = CFrame.Angles(s * 0.45 * gait, 0, 0)
			elseif name == "Right Leg" then
				joint.Transform = CFrame.Angles(-s * 0.45 * gait, 0, 0)
			elseif name == "Left Forearm" then
				joint.Transform = CFrame.Angles(-s * 0.3 * gait + breathe, 0, 0)
			elseif name == "Right Forearm" then
				joint.Transform = CFrame.Angles(s * 0.3 * gait + breathe, 0, 0)
			end
		end
	end
end

local function hunterPart(): BasePart?
	local house = Workspace:FindFirstChild("NightHunterHouse")
	local model = house and house:FindFirstChild("Hunter")
	return model and model.PrimaryPart
end

-- Runs right after Roblox's camera script, so the shake and the beam use this frame's camera.
RunService:BindToRenderStep("NightHunterView", Enum.RenderPriority.Camera.Value + 1, function(dt)
	local camera = Workspace.CurrentCamera
	local houseFolder = Workspace:FindFirstChild("NightHunterHouse")
	local hunterModel = houseFolder and houseFolder:FindFirstChild("Hunter")
	if hunterModel then
		animateHunter(hunterModel, dt)
	end
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local hiding = hideView.update(dt) -- hidden: the camera peeks out of the spot

	-- Crouch lowers the eyes.
	if humanoid and not hiding then
		local targetY = if crouching and not sprintHeld then -1.6 else 0
		local y = humanoid.CameraOffset.Y
		humanoid.CameraOffset = Vector3.new(0, y + (targetY - y) * 0.2, 0)
	end

	-- Hunter proximity: vignette pulses faster and harder the closer it is.
	local part = hunterPart()
	local closeness = 0
	if part and character and character.PrimaryPart and state:GetAttribute("Phase") == "Night" then
		local d = (part.Position - character.PrimaryPart.Position).Magnitude
		closeness = math.clamp((26 - d) / 20, 0, 1)
	end
	closeness = math.max(closeness, hideView.suspicion()) -- hidden: your heart follows its suspicion
	local pulse = 0.5 + 0.5 * math.sin(os.clock() * (4 + closeness * 8))
	local peace = state:GetAttribute("Peace") == true
	setPeaceMute(peace)
	atmosphere.update(dt, if peace then 0 else closeness, title.isOpen())
	heartbeat.Volume = if peace then 0 else closeness * 1.1
	scare.Volume = if peace then 0 else 2
	heartbeat.PlaybackSpeed = 1 + closeness * 0.5
	for _, f in vignette do
		f.BackgroundTransparency = 1 - closeness * (0.55 + 0.25 * pulse)
	end

	if caughtAt then
		catchView(camera, hunterModel)
	end

	-- Shake: jumpscare, or a light tremor when it is right next to you.
	local shake = if os.clock() < shakeUntil then 0.35 else closeness * 0.04
	if shake > 0 then
		camera.CFrame *= CFrame.Angles(math.rad((math.random() - 0.5) * shake * 10), math.rad((math.random() - 0.5) * shake * 10), 0)
	end
end)

-- Flickering lamps and candles: purely cosmetic, so each client animates its own copy. Every light (not
-- only the flickering ones) stutters and dies when the hunter walks past it: you can see it coming.
task.spawn(function()
	local rng = Random.new()
	local dead = {} -- [Light] = time it comes back
	local lights = {}
	local lastScan = 0
	while true do
		local now = os.clock()
		local house = Workspace:FindFirstChild("NightHunterHouse")
		if now - lastScan > 5 and house then
			lastScan = now
			table.clear(lights)
			for _, l in house:GetDescendants() do
				if l:IsA("PointLight") and l.Parent:IsA("BasePart") then
					table.insert(lights, l)
				end
			end
		end
		local hunterModel = house and house:FindFirstChild("Hunter")
		local hunterPos = hunterModel and hunterModel:GetPivot().Position
		local hunting = (state:GetAttribute("HunterMode") or "asleep") ~= "asleep"
		for _, light in lights do
			if light.Parent then
				local base = light:GetAttribute("BaseBrightness")
				if not base then
					base = light.Brightness
					light:SetAttribute("BaseBrightness", base)
				end
				local near = hunting and hunterPos and (light.Parent.Position - hunterPos).Magnitude < 26
				if near then
					light.Brightness = if rng:NextNumber() < 0.45 then 0 else base * rng:NextNumber(0.1, 0.7)
				elseif dead[light] and now < dead[light] then
					light.Brightness = 0
				elseif CollectionService:HasTag(light.Parent, "NightHunterFlicker") then
					if rng:NextNumber() < 0.003 then -- (0.011 kept one light in eight dark at any moment)
						dead[light] = now + rng:NextNumber(0.4, 2.5) -- the bulb gives out for a moment
					end
					light.Brightness = if rng:NextNumber() < 0.08 then base * 0.15 else base * rng:NextNumber(0.85, 1.1)
				else
					light.Brightness = base
				end
				-- a flame shrinks and stretches with its light, and goes out with it
				local foot = light.Parent:FindFirstChild("Foot")
				if foot then
					local lit = light.Brightness > 0
					local shape = light.Parent:FindFirstChildOfClass("SpecialMesh")
					if shape then
						shape.Scale = if lit then Vector3.new(1, 0.7 + 0.3 * light.Brightness / base + rng:NextNumber(-0.08, 0.08), 1) else Vector3.zero
					end
					local tongue = foot:FindFirstChild("Tongue")
					if tongue then
						tongue.Enabled = lit
					end
				end
			end
		end
		task.wait(0.12)
	end
end)

-- A dark vignette closes in on the edges of the screen.
do
	local vignette = Instance.new("Frame")
	vignette.Name = "Vignette"
	vignette.Size = UDim2.fromScale(1, 1)
	vignette.BackgroundTransparency = 1
	vignette.ZIndex = 0
	vignette.Parent = gui
	for _, rot in { 0, 90, 180, 270 } do
		local edge = Instance.new("Frame")
		edge.Size = UDim2.fromScale(1, 1)
		edge.BackgroundColor3 = Color3.new(0, 0, 0)
		edge.BorderSizePixel = 0
		edge.ZIndex = 0
		edge.Parent = vignette
		local g = Instance.new("UIGradient")
		g.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.55), NumberSequenceKeypoint.new(0.16, 1), NumberSequenceKeypoint.new(1, 1) })
		g.Rotation = rot -- one edge each: left, top, right, bottom
		g.Parent = edge
	end
end

---------------------------------------------------------------- text

local RESULT_TEXT = {
	Win = "รอดคืนนี้แล้ว",
	Fail = "ปีศาจจับได้ทุกคน\n" .. '<font size="20">เริ่มใหม่จากคืนที่ 1</font>',
	Complete = "หนีออกจากคฤหาสน์ได้แล้ว",
}

local PHASE_TEXT = { Waiting = "รอเริ่ม", Day = "กลางวัน", Night = "กลางคืน", Report = "จบคืน", Story = "" }
local LEVEL_TEXT = { [-1] = "ชั้นใต้ดิน", [0] = "ชั้น 1", [1] = "ชั้น 2" }

local function clock(seconds: number): string
	seconds = math.max(0, math.floor(seconds))
	return ("%d:%02d"):format(seconds // 60, seconds % 60)
end

while true do
	local phase = state:GetAttribute("Phase") or "Waiting"
	local night = state:GetAttribute("Night") or 1
	local left = (state:GetAttribute("PhaseEndsAt") or 0) - Workspace:GetServerTimeNow()

	title.update()
	surveyCode.update()
	shop.update()
	do -- the title screen stands alone: no HUD behind it
		local playing = not title.isOpen() and not cutscene.isOpen()
		for _, element in { info, wallet, status, peaceTag, itemNote, downNotice } do
			element.Visible = playing
		end
		banner.Visible = not title.isOpen() -- (the result stays up while the last scene plays behind it)
		debugInfo.Visible = playing and RunService:IsStudio()
	end
	peaceTag.Text = if state:GetAttribute("Peace") == true then "โหมดสงบ: ไม่มีปีศาจ ไม่มีเพลง คืนไม่จบ" .. (if RunService:IsStudio() then "  (กด P เพื่อปิด)" else "") else ""

	-- Where am I: "ชั้น 1  Library" (rooms keep their names: that is how players call them to each other)
	local whereText = ""
	local house = Workspace:FindFirstChild("NightHunterHouse")
	local origin = house and house:GetAttribute("Origin")
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	local roomId = origin and root and HouseGraph.roomAt(root.Position - origin)
	if roomId then
		local r = HouseGraph.ROOMS[roomId]
		whereText = ("%s  %s"):format(LEVEL_TEXT[r.level] or "", r.name)
	end
	info.Text = ('<b>คืนที่ %d / %d</b>   %s %s\n<font color="#968e86">%s</font>\n%s'):format(
		night,
		state:GetAttribute("LastNight") or 7,
		PHASE_TEXT[phase] or phase,
		clock(left),
		whereText,
		state:GetAttribute("ObjectiveText") or ""
	)
	local infoHeight = info.AbsoluteSize.Y -- the lines under the box move down with it
	wallet.Position = UDim2.fromOffset(12, 52 + infoHeight)
	debugInfo.Position = UDim2.fromOffset(12, 82 + infoHeight)

	-- Wallet line: coins, the relics, the key, and the adrenaline timer (items show in the hotbar).
	local parts = { ("%d เหรียญ"):format(player:GetAttribute("Coins") or 0) }
	if (player:GetAttribute("Relics") or 0) > 0 then
		table.insert(parts, ("ของเก่า x%d: เอาไปวางที่แท่นหน้าสิงโต"):format(player:GetAttribute("Relics")))
	end
	if player:GetAttribute("HasKey") then
		table.insert(parts, "มีกุญแจแล้ว: ไปไขประตูหน้า")
	end
	local boostLeft = (player:GetAttribute("AdrenalineUntil") or 0) - Workspace:GetServerTimeNow()
	if boostLeft > 0 then
		table.insert(parts, ("อะดรีนาลีน %d วิ"):format(math.ceil(boostLeft)))
	end
	wallet.Text = table.concat(parts, "     ")
	debugInfo.Text = ("[debug] brain %s · %s · %.3f ms · G/M/B/P"):format(
		string.upper(state:GetAttribute("Mode") or "?"),
		state:GetAttribute("HunterMode") or "?",
		state:GetAttribute("BrainMs") or 0
	)

	local stamina = player:GetAttribute("Stamina") or 1
	local battery = player:GetAttribute("Battery") or 1
	staminaFill.Size = UDim2.fromScale(stamina, 1)
	local staminaShown = stamina < 0.99 or player:GetAttribute("Stance") == "sprint"
	staminaBack.BackgroundTransparency = if staminaShown then 0.35 else 1
	staminaFill.BackgroundTransparency = if staminaShown then 0 else 1
	staminaFill.BackgroundColor3 = if stamina < 0.2 then Theme.ALARM else Theme.BONE

	local held = player.Character ~= nil and player.Character:FindFirstChild("Flashlight") ~= nil
	local on = player:GetAttribute("Flashlight") == true
	local filled = math.ceil(battery * 5 - 1e-6)
	for i, cell in cells do
		cell.Visible = held
		cell.BackgroundTransparency = if i <= filled then (if on then 0 else 0.35) else 0.85
		cell.BackgroundColor3 = if battery < 0.25 then Theme.ALARM else Theme.BRASS
	end
	batteryHint.Position = UDim2.fromOffset(0, if held then 14 else 0)
	batteryHint.Text = if held then (if on then "คลิกเพื่อปิดไฟ" else "คลิกเพื่อเปิดไฟ") else "[1]  ไฟฉาย"

	if phase == "Waiting" or phase == "Story" then
		banner.TextColor3 = Theme.BONE
		local party = state:GetAttribute("PartySize") or 1
		banner.Text = if phase == "Waiting" and party > 1 then ("รอเพื่อน %d / %d"):format(state:GetAttribute("PartyHere") or 0, party) else ""
	elseif phase == "Day" then
		banner.Text = ('วันที่ %d  เตรียมตัว %s\n<font size="20">ปีศาจหลับอยู่ที่ %s     %s</font>'):format(
			night, clock(left), state:GetAttribute("LairRoom") or "?",
			if UserInputService.PreferredInput == Enum.PreferredInput.Touch then "แตะปุ่มร้านค้าเพื่อซื้อของ" else "กด V เปิดร้านค้า")
		banner.TextColor3 = Theme.BONE
	elseif phase == "Report" then
		local result = state:GetAttribute("Result") or ""
		banner.Text = RESULT_TEXT[result] or result
		banner.TextColor3 = if result == "Fail" then Theme.ALARM else Theme.BRASS
	elseif phase == "Night" and (state:GetAttribute("WakeAt") or 0) > 0 then
		local wake = (state:GetAttribute("WakeAt") or 0) - Workspace:GetServerTimeNow()
		banner.Text = ('คืนที่ %d\n<font size="20">%s</font>\n<font size="20">มันตาบอด แต่ได้ยินทุกอย่าง ตื่นในอีก %d วินาที</font>'):format(night, state:GetAttribute("ObjectiveText") or "", math.max(0, math.ceil(wake)))
		banner.TextColor3 = Theme.ALARM
	else
		banner.Text = ""
	end

	itemNote.Text = if (player:GetAttribute("ItemNoteUntil") or 0) > Workspace:GetServerTimeNow() then player:GetAttribute("ItemNote") or "" else ""
	downNotice.Text = if player:GetAttribute("Downed") then "คุณล้มแล้ว เพื่อนกด E ค้างที่ตัวคุณเพื่อช่วยได้" else ""
	task.wait(0.1)
end
