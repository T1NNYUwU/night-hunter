--!nonstrict
-- What a hidden player sees and does (the server decides everything; see HideService):
--   camera   fixed at the spot's Eye (the gap between the wardrobe doors / under the cloth's
--            edge); the mouse (or a finger drag) turns the head a little
--   overlay  the wardrobe doors on both sides with a bright slit between them, or the cloth
--            hanging over the top of the view
--   meters   breath (hold SPACE, or the big button on a phone, to stop breathing; empty = you gasp)
--            and the hunter's suspicion of this spot (its real belief)
--   keys     E to get out (phone: the small button). On a phone the stock touch controls and the
--            hotbar are hidden while you hide; text is Thai.
--   sign     a big SPACE key the moment the hunter is in your room and you are breathing
-- Players attributes read: Hidden, HideKind, HideEye, Breath, HoldingBreath, BreathHeard, Suspicion.

local ContextActionService = game:GetService("ContextActionService")
local StarterGui = game:GetService("StarterGui")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Acoustics = require(game:GetService("ReplicatedStorage"):WaitForChild("NightHunter"):WaitForChild("Acoustics"))

local HideView = {}

local LOOK = { -- yaw / pitch limits (radians) per kind
	wardrobe = { yaw = 0.8, up = 0.3, down = 0.45 },
	table = { yaw = 0.9, up = 0.12, down = 0.25 },
}
local SENSITIVITY = 0.0035

local function frame(parent, props)
	local f = Instance.new("Frame")
	f.BorderSizePixel = 0
	f.BackgroundColor3 = props.color or Color3.new(0, 0, 0)
	f.BackgroundTransparency = props.transparency or 0
	f.Size = props.size
	f.Position = props.pos or UDim2.new()
	f.AnchorPoint = props.anchor or Vector2.zero
	f.ZIndex = props.z or 5
	f.Parent = parent
	return f
end

local function gradient(parent, rotation, from, to)
	local g = Instance.new("UIGradient")
	g.Rotation = rotation
	g.Transparency = NumberSequence.new(from, to)
	g.Parent = parent
	return g
end

local function text(parent, props)
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.Font = props.font or Enum.Font.GothamBold
	l.TextSize = props.size or 14
	l.TextColor3 = props.color or Color3.new(1, 1, 1)
	l.TextStrokeTransparency = 0.5
	l.Size = props.frame
	l.Position = props.pos
	l.AnchorPoint = props.anchor or Vector2.new(0.5, 0)
	l.ZIndex = 7
	l.Text = props.text or ""
	l.Parent = parent
	return l
end

function HideView.mount(gui: ScreenGui, player: Player, remotes: Folder)
	local root = frame(gui, { size = UDim2.fromScale(1, 1), transparency = 1, z = 5 })
	root.Name = "HideView"
	root.Visible = false

	-- Wardrobe: two dark wooden doors with a thin bright gap between them.
	local doors = frame(root, { size = UDim2.fromScale(1, 1), transparency = 1 })
	local woodColor = Color3.fromRGB(22, 15, 11)
	local left = frame(doors, { size = UDim2.fromScale(0.3, 1), color = woodColor })
	local right = frame(doors, { size = UDim2.fromScale(0.3, 1), pos = UDim2.fromScale(1, 0), anchor = Vector2.new(1, 0), color = woodColor })
	-- (No UIGradient on solid panels: it made them see-through. They must be opaque.)
	-- Slats: a few faint horizontal lines on each door, so it reads as wood.
	for i = 1, 6 do
		for _, door in { left, right } do
			frame(door, { size = UDim2.new(1, 0, 0, 2), pos = UDim2.fromScale(0, i / 7), color = Color3.fromRGB(40, 28, 20), z = 6 })
		end
	end
	-- Soft shadow where the doors meet the view.
	for _, side in { { 0.3, 0 }, { 0.62, 180 } } do
		local edge = frame(doors, { size = UDim2.fromScale(0.08, 1), pos = UDim2.fromScale(side[1], 0), color = woodColor })
		gradient(edge, side[2], 0.1, 1)
	end

	-- Table: the cloth hangs over most of the view; you see the floor under its hem.
	local cloth = frame(root, { size = UDim2.fromScale(1, 0.34), color = Color3.fromRGB(70, 62, 52) })
	frame(cloth, { size = UDim2.new(1, 0, 0, 14), pos = UDim2.fromScale(0, 1), color = Color3.fromRGB(95, 86, 72), z = 6 })
	local under = frame(root, { size = UDim2.fromScale(1, 0.1), pos = UDim2.fromScale(0, 1), anchor = Vector2.new(0, 1), color = Color3.new(0, 0, 0), transparency = 0.6 })

	-- HUD. Sizes are fractions of the screen (capped), so it fits a landscape phone as well as a monitor.
	-- On a phone the stock touch controls are hidden while you hide; two big buttons replace them.
	local touch = UserInputService.TouchEnabled
	local function cap(o: GuiObject, maxW: number)
		local c = Instance.new("UISizeConstraint")
		c.MaxSize = Vector2.new(maxW, math.huge)
		c.Parent = o
	end
	local hint = text(root, {
		frame = UDim2.new(0.9, 0, 0, 22),
		pos = UDim2.new(0.5, 0, 1, -16),
		anchor = Vector2.new(0.5, 1),
		size = 15,
	})
	hint.TextWrapped = true
	local warn = text(root, { frame = UDim2.new(0.9, 0, 0, 30), pos = UDim2.fromScale(0.5, 0.12), size = if touch then 20 else 24, color = Color3.fromRGB(255, 90, 90) })
	warn.TextWrapped = true
	cap(warn, 620)

	-- Meters: bottom centre on a computer; bottom left on a phone (the buttons take the right side).
	local meters = frame(root, {
		size = UDim2.new(if touch then 0.38 else 0.3, 0, 0, 62),
		pos = if touch then UDim2.new(0, 24, 1, -48) else UDim2.new(0.5, 0, 1, -48),
		anchor = if touch then Vector2.new(0, 1) else Vector2.new(0.5, 1),
		transparency = 1,
		z = 7,
	})
	cap(meters, 280)
	local function meter(y: number, label: string, color: Color3)
		local back = frame(meters, { size = UDim2.new(1, 0, 0, 10), pos = UDim2.new(0, 0, 0, y), color = Color3.fromRGB(20, 20, 24), transparency = 0.2, z = 7 })
		local fill = frame(back, { size = UDim2.fromScale(1, 1), color = color, z = 8 })
		local l = text(back, { frame = UDim2.new(1, 0, 0, 16), pos = UDim2.new(0, 0, 0, -18), anchor = Vector2.zero, size = 13, text = label, color = Color3.fromRGB(215, 215, 220) })
		l.TextXAlignment = Enum.TextXAlignment.Left
		return fill
	end
	local breathFill = meter(18, "ลมหายใจ", Color3.fromRGB(140, 210, 255))
	local suspicionFill = meter(52, "ปีศาจสงสัยที่นี่", Color3.fromRGB(230, 60, 60))

	-- Phone buttons: hold the big one to hold your breath, tap the small one to get out.
	local function roundButton(label: string, size: number, pos: UDim2, color: Color3)
		local b = Instance.new("TextButton")
		b.AutoButtonColor = false
		b.Size = UDim2.fromOffset(size, size)
		b.AnchorPoint = Vector2.new(1, 1)
		b.Position = pos
		b.BackgroundColor3 = color
		b.BackgroundTransparency = 0.25
		b.TextColor3 = Color3.new(1, 1, 1)
		b.Font = Enum.Font.GothamBold
		b.TextSize = if size > 100 then 18 else 15
		b.TextWrapped = true
		b.Text = label
		b.ZIndex = 9
		b.Visible = touch
		b.Parent = root
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(1, 0)
		corner.Parent = b
		local stroke = Instance.new("UIStroke")
		stroke.Color = Color3.new(1, 1, 1)
		stroke.Transparency = 0.6
		stroke.Thickness = 2
		stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
		stroke.Parent = b
		return b
	end
	local breathButton = roundButton("กลั้น\nหายใจ", 120, UDim2.new(1, -28, 1, -28), Color3.fromRGB(40, 90, 130))
	local leaveButton = roundButton("ออก", 76, UDim2.new(1, -164, 1, -28), Color3.fromRGB(70, 40, 40))
	local function holdBreath(on: boolean)
		remotes:WaitForChild("HoldBreath"):FireServer(on)
	end
	breathButton.InputBegan:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1 then
			holdBreath(true)
		end
	end)
	breathButton.InputEnded:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseButton1 then
			holdBreath(false)
		end
	end)
	leaveButton.Activated:Connect(function()
		remotes:WaitForChild("Unhide"):FireServer()
	end)

	-- The sign: a key you cannot miss, beating like a heart, in the middle of the gap you look through.
	local sign = frame(root, { size = UDim2.fromOffset(330, 104), pos = UDim2.fromScale(0.5, 0.62), anchor = Vector2.new(0.5, 0.5), transparency = 1, z = 8 })
	sign.Visible = false
	local signScale = Instance.new("UIScale")
	signScale.Parent = sign
	local key = frame(sign, { size = UDim2.new(1, -90, 0, 52), pos = UDim2.fromScale(0.5, 0), anchor = Vector2.new(0.5, 0), color = Color3.fromRGB(16, 13, 12), transparency = 0.15, z = 8 })
	local keyCorner = Instance.new("UICorner")
	keyCorner.CornerRadius = UDim.new(0, 6)
	keyCorner.Parent = key
	local keyEdge = Instance.new("UIStroke")
	keyEdge.Color = Color3.fromRGB(205, 190, 160)
	keyEdge.Thickness = 2
	keyEdge.Parent = key
	local keyName = text(key, { frame = UDim2.fromScale(1, 1), pos = UDim2.fromScale(0.5, 0), size = 26, color = Color3.fromRGB(235, 222, 195), text = "SPACE" })
	keyName.ZIndex = 9
	local signText = text(sign, { frame = UDim2.new(1, 0, 0, 40), pos = UDim2.new(0.5, 0, 0, 60), size = 26, color = Color3.fromRGB(235, 222, 195) })

	-- The stock thumbstick, jump and action buttons do nothing in a wardrobe and cover the view.
	local function setStockTouch(on: boolean)
		if not touch then
			return
		end
		local playerGui = player:FindFirstChild("PlayerGui")
		for _, name in { "TouchGui", "ContextActionGui" } do
			local g = playerGui and playerGui:FindFirstChild(name)
			if g and g:IsA("ScreenGui") then
				g.Enabled = on
			end
		end
	end

	------------------------------------------------------------ input

	local yaw, pitch = 0, 0
	local hidden = false
	local kind = "wardrobe"

	-- Your eyes have adjusted: only you get a faint light on the room outside, and the hunter's outline, so
	-- you can watch it walk past the gap.
	local glow = Instance.new("Part")
	glow.Name = "HideGlow"
	glow.Anchored = true
	glow.CanCollide = false
	glow.CanQuery = false
	glow.CanTouch = false
	glow.CastShadow = false
	glow.Transparency = 1
	glow.Size = Vector3.one
	local glowLight = Instance.new("PointLight")
	glowLight.Color = Color3.fromRGB(170, 185, 225)
	glowLight.Range = 40
	glowLight.Brightness = 1.1
	glowLight.Shadows = false
	glowLight.Parent = glow
	local outline = Instance.new("Highlight")
	outline.Name = "HiddenHunterOutline"
	outline.FillTransparency = 0.92
	outline.FillColor = Color3.fromRGB(150, 20, 20)
	outline.OutlineColor = Color3.fromRGB(190, 40, 40)
	outline.OutlineTransparency = 0.35
	outline.DepthMode = Enum.HighlightDepthMode.Occluded

	local function setSight(on: boolean)
		glow.Parent = if on then Workspace else nil
		local house = Workspace:FindFirstChild("NightHunterHouse")
		local hunter = house and house:FindFirstChild("Hunter")
		outline.Adornee = if on then hunter else nil
		outline.Parent = if on and hunter then Workspace else nil
	end

	local function bindControls(on: boolean)
		if on then
			ContextActionService:BindActionAtPriority("NightHunterUnhide", function(_, state)
				if state == Enum.UserInputState.Begin then
					remotes:WaitForChild("Unhide"):FireServer()
				end
				return Enum.ContextActionResult.Sink
			end, false, 3000, Enum.KeyCode.E, Enum.KeyCode.ButtonX)
			ContextActionService:BindActionAtPriority("NightHunterBreath", function(_, state)
				if state == Enum.UserInputState.Begin then
					holdBreath(true)
				elseif state == Enum.UserInputState.End or state == Enum.UserInputState.Cancel then
					holdBreath(false)
				end
				return Enum.ContextActionResult.Sink
			end, false, 3000, Enum.KeyCode.Space, Enum.KeyCode.ButtonA)
		else
			ContextActionService:UnbindAction("NightHunterUnhide")
			ContextActionService:UnbindAction("NightHunterBreath")
		end
		setStockTouch(not on)
		pcall(function() -- the hotbar would sit on the meters
			StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Backpack, not on)
		end)
	end

	UserInputService.InputChanged:Connect(function(input, processed)
		if not hidden then
			return
		end
		local limits = LOOK[kind] or LOOK.wardrobe
		if input.UserInputType == Enum.UserInputType.MouseMovement or (input.UserInputType == Enum.UserInputType.Touch and not processed) then
			local k = if input.UserInputType == Enum.UserInputType.Touch then SENSITIVITY * 1.5 else SENSITIVITY
			yaw = math.clamp(yaw - input.Delta.X * k, -limits.yaw, limits.yaw)
			pitch = math.clamp(pitch - input.Delta.Y * k, -limits.down, limits.up)
		end
	end)

	------------------------------------------------------------ per frame

	local view = {}

	function view.isHidden(): boolean
		return hidden
	end

	-- Called every render step (before camera shake). Returns true while it owns the camera.
	function view.update(_dt: number): boolean
		local camera = Workspace.CurrentCamera
		local node = player:GetAttribute("Hidden") or 0
		local nowHidden = node ~= 0
		if nowHidden ~= hidden then
			hidden = nowHidden
			yaw, pitch = 0, 0
			bindControls(hidden)
			root.Visible = hidden
			setSight(hidden)
			if hidden then
				camera.CameraType = Enum.CameraType.Scriptable
			else
				camera.CameraType = Enum.CameraType.Custom
				local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
				if humanoid then
					camera.CameraSubject = humanoid
				end
			end
		end
		if not hidden then
			return false
		end

		kind = player:GetAttribute("HideKind") or "wardrobe"
		doors.Visible = kind == "wardrobe"
		cloth.Visible = kind == "table"
		under.Visible = kind == "table"
		if camera.CameraType ~= Enum.CameraType.Scriptable then
			camera.CameraType = Enum.CameraType.Scriptable -- something else reset it: take it back
		end
		UserInputService.MouseBehavior = Enum.MouseBehavior.LockCenter
		local eye = player:GetAttribute("HideEye")
		if typeof(eye) == "CFrame" then
			camera.CFrame = eye * CFrame.Angles(0, yaw, 0) * CFrame.Angles(pitch, 0, 0)
			glow.CFrame = eye * CFrame.new(0, 2, -9)
		end

		local breath = player:GetAttribute("Breath") or 1
		local holding = player:GetAttribute("HoldingBreath") == true
		local suspicion = player:GetAttribute("Suspicion") or 0
		breathFill.Size = UDim2.fromScale(breath, 1)
		breathFill.BackgroundColor3 = if holding and breath < 0.3 then Color3.fromRGB(255, 120, 90) else Color3.fromRGB(140, 210, 255)
		suspicionFill.Size = UDim2.fromScale(math.clamp(suspicion, 0, 1), 1)
		local mustHold = player:GetAttribute("BreathHeard") == true and not holding
		sign.Visible = mustHold
		if mustHold then
			local ready = breath >= Acoustics.BREATH.resume
			key.Visible = ready and UserInputService.PreferredInput ~= Enum.PreferredInput.Touch
			keyName.Text = if UserInputService.PreferredInput == Enum.PreferredInput.Gamepad then "A" else "SPACE"
			signText.Text = if ready then "กดค้าง กลั้นหายใจ" else "หายใจให้ทันก่อน..."
			signScale.Scale = if ready then 1 + 0.06 * math.abs(math.sin(os.clock() * 5)) else 0.9
		end
		warn.Text = if suspicion >= 0.85 then "มันกำลังมาที่นี่"
			elseif holding and breath < 0.3 then "...กลั้นได้อีกไม่นาน"
			elseif holding then "กำลังกลั้นหายใจ..."
			else ""
		local where = if kind == "table" then "ใต้โต๊ะ" else "ในตู้"
		breathButton.BackgroundColor3 = if holding then Color3.fromRGB(70, 150, 210)
			elseif mustHold then Color3.fromRGB(150, 35, 35):Lerp(Color3.fromRGB(215, 70, 60), math.abs(math.sin(os.clock() * 5)))
			else Color3.fromRGB(40, 90, 130)
		hint.Text = if touch then ("ซ่อนอยู่%s   ·   ลากนิ้วเพื่อมอง"):format(where)
			else ("ซ่อนอยู่%s   ·   E ออก   ·   กด SPACE ค้างเพื่อกลั้นหายใจ   ·   ขยับเมาส์เพื่อมอง"):format(where)
		return true
	end

	function view.suspicion(): number
		return if hidden then (player:GetAttribute("Suspicion") or 0) else 0
	end

	return view
end

return HideView
