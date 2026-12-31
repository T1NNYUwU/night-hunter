--!nonstrict
-- By day everybody stays in the front of the Entrance Hall: a wall nobody sees stands before the stairs and the side
-- doors (DAY_WALL_Z). The pedlar's room (HouseGeometry.SHOP) opens off it: he sells there from behind his table. At
-- nightfall his doors shut, whoever is still inside is put out into the hall, and the wall goes.
-- The room is furniture like any other (FurnitureLayout.rooms[26]). The shop itself is Economy (server) and ShopPanel
-- (client, opened by "ShopPrompt"). The man is a Roblox R15 character made big, in clothes and a face of our own (dress),
-- on an armchair of the house. PedlarView (client) poses and moves him.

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

-- The pedlar himself, in his chair. Yields.
local BIG = 1.4 -- times a player's size
local SEAT = 2.27 -- how high the chair's cushion is over its foot (NH_armchair at the size FurnitureLayout gives it)
local SKIN, WAISTCOAT, TROUSERS = Color3.fromRGB(204, 164, 136), Color3.fromRGB(84, 24, 26), Color3.fromRGB(30, 28, 30)

-- NH_PedlarWear (blender/05_decor/PedlarWear): each part has the name of the limb it goes on, its pivot in that limb's
-- middle. The coat and trousers of a very fat man take the place of his body; his head and hands stay the character's own.
local function dress(man: Model)
	local wear = HouseKit.libraryModel("NH_PedlarWear")
	if not wear then
		return
	end
	local face = man.Head:FindFirstChildOfClass("Decal")
	if face then
		face:Destroy() -- (his own is part of what he wears)
	end
	for _, limb in man:GetChildren() do
		if limb:IsA("BasePart") and limb.Name:find("Hand$") then
			limb.Size *= V(0.64, 1.2, 0.64) -- (to come out of the sleeves)
		elseif limb:IsA("BasePart") and limb.Name ~= "Head" then
			limb.Transparency = 1
		end
	end
	for _, source in wear:GetChildren() do
		local limb = source:IsA("BasePart") and man:FindFirstChild(source.Name:match("^(.-)Glass$") or source.Name:match("^(.-)Hair%d$") or source.Name)
		if limb then
			local piece = source:Clone()
			piece.Name = "Wear" .. source.Name
			piece.Anchored = false
			piece.Massless = true
			piece:PivotTo(limb.CFrame)
			local weld = Instance.new("WeldConstraint")
			weld.Part0, weld.Part1 = limb, piece
			weld.Parent = piece
			piece.Parent = man
		end
	end
end

local function seat(chair: Model)
	local look = Instance.new("HumanoidDescription")
	look.HeadColor, look.LeftArmColor, look.RightArmColor = SKIN, SKIN, SKIN
	look.TorsoColor, look.LeftLegColor, look.RightLegColor = WAISTCOAT, TROUSERS, TROUSERS
	local ok, man = pcall(function()
		return Players:CreateHumanoidModelFromDescriptionAsync(look, Enum.HumanoidRigType.R15)
	end)
	if not ok then
		warn("[Merchant] the pedlar's character:", man)
		return
	end
	dress(man)
	man.Name = "Pedlar"
	for _, d in man:GetDescendants() do
		if d:IsA("LuaSourceContainer") then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.Anchored = d.Name == "HumanoidRootPart"
			d.CanCollide = false
			d.CanTouch = false
		end
	end
	local humanoid = man:FindFirstChildOfClass("Humanoid")
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	humanoid.EvaluateStateMachine = false -- he sits: no walking, no falling
	man:ScaleTo(BIG)
	-- the middle of his chest is 1.7 over what he sits on, at a player's size
	local foot = chair:GetPivot()
	man:PivotTo(foot)
	man:PivotTo(man:GetPivot() + (foot * V(0, SEAT + 1.7 * BIG, 0.1) - man.UpperTorso.Position))
	man.Parent = chair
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
	local chair = room and room:FindFirstChild("PedlarChair")
	if chair then
		task.spawn(seat, chair)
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
