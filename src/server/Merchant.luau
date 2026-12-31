--!nonstrict
-- By day everybody stays in the front of the Entrance Hall: a wall nobody sees stands before the stairs and the side
-- doors (DAY_WALL_Z). The pedlar's room (HouseGeometry.SHOP) opens off it: he sells there from behind his table. At
-- nightfall his doors shut, whoever is still inside is put out into the hall, and the wall goes.
-- The room is furniture like any other (FurnitureLayout.rooms[26]). The shop itself is Economy (server) and ShopPanel
-- (client, opened by "ShopPrompt"). The man is a Roblox R15 character made big; what he wears and sits on is the piece
-- "Merchant" (blender/05_decor/Merchant). PedlarView (client) poses his arms and turns his head.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Clips = require(ReplicatedStorage:WaitForChild("NightHunter"):WaitForChild("Clips"))
local HouseGeometry = require(script.Parent.HouseGeometry)
local HouseKit = require(script.Parent.HouseKit)

local V = Vector3.new
local box = HouseKit.box

local Merchant = {}

Merchant.DAY_WALL_Z = 48 -- house-local: before the foot of the stairs (z 41) and the doors to the library and dining room (z 38..44)
local HALL_WIDTH = 72
local DOOR_OPEN = 100
local SHUT_SECONDS = 0.6
local ROOM = HouseGeometry.SHOP

local function unseen(parent, name, size, cf)
	local p = box(parent, name, size, cf, Color3.new(), Enum.Material.SmoothPlastic, false)
	p.Transparency = 1
	p.CanQuery = false
	p.CanTouch = false
	return p
end

-- The pedlar himself, in his robe. Yields.
local BIG = 1.7 -- times a player's size
local CHEST, HEAD_WIDTH = 3.7, 2.04 -- from blender/05_decor/Merchant: the middle of his chest over his seat's foot; the head his hat was made on
local COAT, SKIN, GLOVE = Color3.fromRGB(40, 36, 37), Color3.fromRGB(176, 138, 114), Color3.fromRGB(58, 38, 28)
local function seat(robe: Model)
	local ok, man = pcall(function()
		return Players:CreateHumanoidModelFromDescriptionAsync(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)
	end)
	if not ok then
		warn("[Merchant] no character:", man)
		return
	end
	man.Name = "Pedlar"
	for _, d in man:GetDescendants() do
		if d:IsA("LuaSourceContainer") or d:IsA("BodyColors") then
			d:Destroy()
		end
	end
	local humanoid = man:FindFirstChildOfClass("Humanoid")
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	humanoid.EvaluateStateMachine = false -- he sits: no walking, no falling
	man:ScaleTo(BIG)
	for _, part in man:GetDescendants() do
		if part:IsA("BasePart") then
			local arm = part.Name:find("Arm")
			part.Anchored = part.Name == "HumanoidRootPart"
			part.CanCollide = false
			part.CanTouch = false
			part.Color = if part.Name == "Head" then SKIN elseif part.Name:find("Hand") then GLOVE else COAT
			part.Material = if arm then Enum.Material.Fabric else Enum.Material.SmoothPlastic
			if part.Name:find("Leg") or part.Name:find("Foot") then
				part.Transparency = 1 -- (crossed under the robe, which has his knees)
			elseif arm and part.Name:find("Lower") then
				local cuff = box(man, "Cuff", V(0.5, part.Size.X * 1.3, part.Size.Z * 1.3), part.CFrame * CFrame.new(0, -part.Size.Y * 0.42, 0) * CFrame.Angles(0, 0, math.pi / 2), Color3.fromRGB(18, 16, 17), Enum.Material.Fabric, false)
				cuff.Shape = Enum.PartType.Cylinder
				cuff.Anchored = false
				cuff.Massless = true
				local weld = Instance.new("WeldConstraint")
				weld.Part0, weld.Part1 = part, cuff
				weld.Parent = cuff
			end
		end
	end
	local foot = robe:GetPivot()
	local chest = man:FindFirstChild("UpperTorso")
	man:PivotTo(foot)
	man:PivotTo(man:GetPivot() + (foot * V(0, CHEST, 0) - chest.Position))
	local hat, head = robe:FindFirstChild("Hat"), man:FindFirstChild("Head")
	if hat then
		local k = head.Size.X / HEAD_WIDTH
		local pivot = CFrame.new(hat.PivotOffset.Position * k) * hat.PivotOffset.Rotation -- (the hat's pivot is the middle of the head)
		hat.Size *= k
		hat.CFrame = head.CFrame * pivot:Inverse()
		hat.Anchored = false
		hat.Massless = true
		local weld = Instance.new("WeldConstraint")
		weld.Part0, weld.Part1 = head, hat
		weld.Parent = hat
	end
	man.Parent = robe
end

function Merchant.start(house)
	local origin = house.origin
	local wall = unseen(house.root, "DayWall", V(HALL_WIDTH, 28, 1), CFrame.new(origin + V(0, 14, Merchant.DAY_WALL_Z)))

	-- two leaves in the archway, hung like the house's other doors; what stops you is the unseen part between them
	local width, height = HouseGeometry.SHOP_DOOR_WIDTH, HouseGeometry.ARCH_HEIGHT
	local foot = CFrame.new(origin + V(ROOM.x0, 0, HouseGeometry.SHOP_DOOR)) * CFrame.Angles(0, math.pi / 2, 0) -- (local Z points into the room)
	local barrier = unseen(house.root, "ShopBarrier", V(width, height, 1), foot * CFrame.new(0, height / 2, 0))
	local leaves = {} -- { leaf, its hinge, which way it opens }
	local leafW, leafH = width / 2 - 0.03, height - 0.1
	for _, side in { -1, 1 } do
		local hinge = foot * CFrame.new(side * width / 2, 0.05, 0)
		local leaf = Instance.new("Model")
		leaf.Name = "ShopDoor"
		-- (the model reaches out along -X from its hinge: turned half round for the other side)
		if not HouseKit.structure(leaf, "DoorLeaf", hinge * CFrame.Angles(0, if side > 0 then 0 else math.pi, 0), V(leafW / 5.04, leafH / 7.68, 1)) then
			box(leaf, "Slab", V(leafW, leafH, 0.4), hinge * CFrame.new(-side * leafW / 2, leafH / 2, 0), HouseKit.WOOD, Enum.Material.Wood, false)
		end
		leaf.WorldPivot = hinge
		leaf.Parent = house.root
		table.insert(leaves, { leaf, hinge, side })
	end
	local angle = Instance.new("NumberValue")
	angle.Changed:Connect(function(degrees)
		for _, l in leaves do
			l[1]:PivotTo(l[2] * CFrame.Angles(0, math.rad(degrees * l[3]), 0))
		end
	end)

	local room = house.root.Furniture:FindFirstChild(ROOM.name)
	local robe = room and room:FindFirstChild("Merchant")
	if robe then
		task.spawn(seat, robe)
	end

	-- the prompt over his table
	local top = room and room:FindFirstChild("PedlarTable")
	local counter = unseen(house.root, "Counter", V(0.4, 0.4, 0.4), if top then top:GetPivot() * CFrame.new(0, 4.4, -1) else CFrame.new(origin + ROOM.center + V(2, 4.4, 0)))
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "ShopPrompt"
	prompt.ActionText = "ซื้อของ"
	prompt.ObjectText = "คนขายของ"
	prompt.MaxActivationDistance = 11
	prompt.RequiresLineOfSight = false
	prompt.Enabled = false
	prompt.Parent = counter
	HouseKit.light(counter, Color3.fromRGB(255, 176, 108), 16, 0.8, true) -- the candles on the table, on his face

	local function putOut()
		for _, player in Players:GetPlayers() do
			local character = player.Character
			local root = character and character:FindFirstChild("HumanoidRootPart")
			local at = root and root.Position - origin
			if at and at.X > ROOM.x0 - 1 and at.X < ROOM.x1 and at.Z > ROOM.z0 and at.Z < ROOM.z1 and at.Y > -2 and at.Y < 14 then
				-- (side by side before the doors, looking into the hall)
				local spot = origin + V(ROOM.x0 - 5, at.Y, math.clamp(at.Z, HouseGeometry.SHOP_DOOR - 6, HouseGeometry.SHOP_DOOR + 6))
				character:PivotTo(CFrame.lookAt(spot, spot - V(1, 0, 0)))
			end
		end
	end

	local state = Workspace:WaitForChild("NightHunterState")
	local open = false
	local function update()
		local day = state:GetAttribute("Phase") == "Day"
		wall.CanCollide = day
		barrier.CanCollide = not day
		if day == open then
			return
		end
		open = day
		prompt.Enabled = day
		Clips.play(barrier, if day then "wardrobeOpen" else "wardrobeShut", 0.8, 70)
		TweenService:Create(angle, TweenInfo.new(if day then 1.2 else SHUT_SECONDS, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Value = if day then DOOR_OPEN else 0 }):Play()
		if not day then
			putOut()
			task.delay(SHUT_SECONDS, function() -- (someone who was just walking in)
				if not open then
					putOut()
				end
			end)
		end
	end
	state:GetAttributeChangedSignal("Phase"):Connect(update)
	update()
end

return Merchant
