--!nonstrict
-- By day everybody stays in the front of the Entrance Hall: a wall nobody sees stands before the stairs and the side
-- doors (DAY_WALL_Z). There a pedlar sells from inside a big wardrobe. At nightfall the wardrobe shuts and the wall goes.
-- The shop itself is Economy (server) and ShopPanel (client, opened by "ShopPrompt"); PedlarView turns the man's head.
-- Art: AssetLibrary.NH_MerchantCase (parts Case, DoorL with its hinge at -X, DoorR) and NH_Merchant (Man, Head);
-- plain parts stand in for either.

local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Clips = require(ReplicatedStorage:WaitForChild("NightHunter"):WaitForChild("Clips"))
local HouseKit = require(script.Parent.HouseKit)

local V = Vector3.new
local box = HouseKit.box

local Merchant = {}

Merchant.DAY_WALL_Z = 48 -- house-local: before the foot of the stairs (z 41) and the doors to the library and dining room (z 38..44)
Merchant.SIZE = V(9, 10.5, 5) -- the wardrobe
Merchant.Z = 54.5 -- its middle, against the east wall (x 36)
local DOOR_OPEN = 105
local HALL_HALF, HALL_WALL = 36, HouseKit.WALL_FACE + 0.62 -- half the hall's width; the wall's inner face with its panelling

local function ball(parent, name, size, cf, color, material)
	local p = box(parent, name, size, cf, color, material, false)
	p.Shape = Enum.PartType.Ball
	return p
end

local function plainCase(m: Model, at: CFrame)
	local w, h, d = Merchant.SIZE.X, Merchant.SIZE.Y, Merchant.SIZE.Z
	local wood, dark = HouseKit.WOOD, HouseKit.WOOD:Lerp(Color3.new(0, 0, 0), 0.45)
	local WOOD = Enum.Material.Wood
	box(m, "Case", V(w, h, 0.3), at * CFrame.new(0, h / 2, d / 2 - 0.15), dark, WOOD, false)
	box(m, "Case", V(w, 0.5, d), at * CFrame.new(0, h - 0.25, 0), wood, WOOD, false)
	box(m, "Case", V(w, 0.6, d), at * CFrame.new(0, 0.3, 0), wood, WOOD, false)
	for _, s in { -1, 1 } do
		box(m, "Case", V(0.3, h, d), at * CFrame.new(s * (w / 2 - 0.15), h / 2, 0), wood, WOOD, false)
		box(m, "Case", V(1.7, 0.2, d - 1), at * CFrame.new(s * 3.4, 5.6, 0.4), wood, WOOD, false) -- shelves either side of him
		box(m, "Case", V(1.7, 0.2, d - 1), at * CFrame.new(s * 3.4, 7.8, 0.4), wood, WOOD, false)
		local door = box(m, if s < 0 then "DoorL" else "DoorR", V(w / 2, h - 1.1, 0.3), at * CFrame.new(s * w / 4, h / 2, -d / 2 - 0.15), wood, WOOD, false)
		door.PivotOffset = CFrame.new(s * w / 4, 0, 0)
	end
end

-- A stout man in a heavy coat, a scarf over his mouth and a wide hat, sitting among his wares.
local function plainMan(m: Model, at: CFrame)
	local CLOTH, dark = Enum.Material.Fabric, HouseKit.WOOD:Lerp(Color3.new(0, 0, 0), 0.45)
	local coat, scarf = Color3.fromRGB(58, 44, 40), Color3.fromRGB(84, 24, 26)
	ball(m, "Man", V(4.6, 4.6, 4.6), at * CFrame.new(0, 3, 0.1), coat, CLOTH)
	ball(m, "Man", V(3.7, 3.7, 3.7), at * CFrame.new(0, 4.9, 0.2), coat, CLOTH)
	for _, s in { -1, 1 } do
		ball(m, "Man", V(1.7, 1.7, 1.7), at * CFrame.new(s * 1.8, 5.2, -0.3), coat, CLOTH)
		ball(m, "Man", V(1.4, 1.4, 1.4), at * CFrame.new(s * 1.6, 3.9, -1.6), coat, CLOTH)
	end
	local head = ball(m, "Head", V(1.9, 1.9, 1.9), at * CFrame.new(0, 7.1, -0.2), Color3.fromRGB(150, 122, 104), Enum.Material.SmoothPlastic)
	local function wear(name, size, offset, color, shape)
		local p = box(head, name, size, head.CFrame * offset, color, CLOTH, false)
		p.Shape = shape
	end
	wear("Scarf", V(2.1, 2.1, 2.1), CFrame.new(0, -0.45, 0.02), scarf, Enum.PartType.Ball)
	wear("Brim", V(0.15, 3.4, 3.4), CFrame.new(0, 0.55, 0) * CFrame.Angles(0, 0, math.pi / 2), dark, Enum.PartType.Cylinder)
	wear("Crown", V(1, 1.8, 1.8), CFrame.new(0, 1.05, 0) * CFrame.Angles(0, 0, math.pi / 2), dark, Enum.PartType.Cylinder)
end

function Merchant.start(house)
	local origin = house.origin
	local w, h, d = Merchant.SIZE.X, Merchant.SIZE.Y, Merchant.SIZE.Z
	local at = CFrame.new(origin + V(HALL_HALF - HALL_WALL - d / 2, 0, Merchant.Z)) * CFrame.Angles(0, math.rad(HouseKit.WALL_YAW.E), 0)

	local model = Instance.new("Model")
	model.Name = "Merchant"
	for name, plain in { NH_MerchantCase = plainCase, NH_Merchant = plainMan } do
		local template = HouseKit.libraryModel(name)
		if template then
			local art = template:Clone()
			art:PivotTo(at)
			for _, part in art:GetChildren() do
				part.Parent = model
			end
		else
			plain(model, at)
		end
	end
	box(model, "Solid", V(w, h, d), at * CFrame.new(0, h / 2, 0), Color3.new(), Enum.Material.SmoothPlastic).Transparency = 1
	local counter = box(model, "Counter", V(0.4, 0.4, 0.4), at * CFrame.new(0, 4.5, -d / 2 - 0.4), Color3.new(), Enum.Material.SmoothPlastic, false)
	counter.Transparency = 1
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "ShopPrompt"
	prompt.ActionText = "ซื้อของ"
	prompt.ObjectText = "คนขายของ"
	prompt.MaxActivationDistance = 11
	prompt.RequiresLineOfSight = false
	prompt.Enabled = false
	prompt.Parent = counter
	local lamp = HouseKit.light(counter, Color3.fromRGB(255, 186, 120), 22, 1.1, true)
	lamp.Enabled = false
	model.Parent = house.root

	local wall = box(house.root, "DayWall", V(HALL_HALF * 2, 28, 1), CFrame.new(origin + V(0, 14, Merchant.DAY_WALL_Z)), Color3.new(), Enum.Material.SmoothPlastic)
	wall.Transparency = 1
	wall.CanQuery = false
	wall.CanCollide = false

	local doors = {} -- { door, where it stands shut, which way it opens }
	for name, way in { DoorL = 1, DoorR = -1 } do
		local door = model:FindFirstChild(name)
		if door then
			table.insert(doors, { door, door:GetPivot(), way })
		end
	end
	local angle = Instance.new("NumberValue")
	angle.Changed:Connect(function(degrees)
		for _, door in doors do
			door[1]:PivotTo(door[2] * CFrame.Angles(0, math.rad(degrees * door[3]), 0))
		end
	end)

	local state = Workspace:WaitForChild("NightHunterState")
	local open = false
	local function update()
		local day = state:GetAttribute("Phase") == "Day"
		wall.CanCollide = day
		if day == open then
			return
		end
		open = day
		prompt.Enabled, lamp.Enabled = day, day
		Clips.play(counter, if day then "wardrobeOpen" else "wardrobeShut", 0.7, 60)
		TweenService:Create(angle, TweenInfo.new(if day then 1.2 else 0.5, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Value = if day then DOOR_OPEN else 0 }):Play()
	end
	state:GetAttributeChangedSignal("Phase"):Connect(update)
	update()
end

return Merchant
