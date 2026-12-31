--!nonstrict
-- The lobby: the coach house at the foot of the hill, where people gather before they go to look into the haunted house. One room, a fire, a radio,
-- and four doors in the far wall (Party.luau says where). Built from plain parts, with the mansion's own furniture
-- where the place has the AssetLibrary. Its floor is at y 0, so a place in the world is a place in the room.

local Lighting = game:GetService("Lighting")

local Party = require(game:GetService("ReplicatedStorage"):WaitForChild("NightHunter"):WaitForChild("Party"))
local HouseKit = require(script.Parent:WaitForChild("HouseKit"))

local V = Vector3.new
local X, Z, H = Party.ROOM.x, Party.ROOM.z, Party.ROOM.height
local DOOR_W, DOOR_H = 7, 9.5
local PLASTER = Color3.fromRGB(92, 88, 80)
local STONE = Color3.fromRGB(70, 68, 66)

local LobbyMap = {}

-- A piece from the library, standing on `at` with its front to -Z. Nil if the place has none.
local function furniture(root, name: string, at: CFrame): Model?
	local template = HouseKit.libraryModel(name)
	if not template then
		return nil
	end
	local m = template:Clone()
	m:PivotTo(at)
	for _, d in m:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = true
		end
	end
	m.Parent = root
	return m
end

local function board(part: BasePart, face: Enum.NormalId, size: number, text: string): TextLabel
	local gui = Instance.new("SurfaceGui")
	gui.Face = face
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 50
	gui.LightInfluence = 0.15
	gui.Parent = part
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.Size = UDim2.fromScale(0.94, 0.92)
	l.Position = UDim2.fromScale(0.03, 0.04)
	l.Font = Enum.Font.GothamMedium
	l.TextSize = size
	l.TextWrapped = true
	l.RichText = true
	l.TextColor3 = Color3.fromRGB(226, 216, 200)
	l.Text = text
	l.Parent = gui
	return l
end

local function shell(root)
	local box = HouseKit.box
	local planks, plaster, wood = Enum.Material.WoodPlanks, Enum.Material.Plaster, Enum.Material.Wood
	box(root, "Floor", V(X * 2 + 2, 1, Z * 2 + 2), CFrame.new(0, -0.5, 0), HouseKit.WOOD_DARK, planks)
	box(root, "Ceiling", V(X * 2 + 2, 1, Z * 2 + 2), CFrame.new(0, H + 0.5, 0), HouseKit.WOOD_DARK, planks)
	for _, x in { -20, -10, 0, 10, 20 } do
		box(root, "Beam", V(0.9, 1, Z * 2), CFrame.new(x, H - 0.5, 0), HouseKit.WOOD_DARK, wood, false)
	end
	box(root, "WallS", V(X * 2 + 2, H, 1), CFrame.new(0, H / 2, Z + 0.5), PLASTER, plaster)
	box(root, "WallW", V(1, H, Z * 2), CFrame.new(-X - 0.5, H / 2, 0), PLASTER, plaster)
	box(root, "WallE", V(1, H, Z * 2), CFrame.new(X + 0.5, H / 2, 0), PLASTER, plaster)
	-- wainscot and a skirting line, on the three plain walls
	box(root, "Wainscot", V(X * 2, 3.6, 0.2), CFrame.new(0, 1.8, Z - 0.1), HouseKit.WOOD_DARK, wood, false)
	for _, side in { -1, 1 } do
		box(root, "Wainscot", V(0.2, 3.6, Z * 2 - 0.4), CFrame.new(side * (X - 0.1), 1.8, 0), HouseKit.WOOD_DARK, wood, false)
	end
	-- the wall with the doors: a pier between every two, and a lintel over all
	local edge = -X - 1
	for _, x in Party.DOORS do
		local left = x - DOOR_W / 2
		box(root, "Pier", V(left - edge, DOOR_H, 1), CFrame.new((left + edge) / 2, DOOR_H / 2, -Z - 0.5), PLASTER, plaster)
		edge = x + DOOR_W / 2
	end
	box(root, "Pier", V(X + 1 - edge, DOOR_H, 1), CFrame.new((X + 1 + edge) / 2, DOOR_H / 2, -Z - 0.5), PLASTER, plaster)
	box(root, "Lintel", V(X * 2 + 2, H - DOOR_H, 1), CFrame.new(0, (H + DOOR_H) / 2, -Z - 0.5), PLASTER, plaster)
end

-- One door: two leaves in a frame, its carpet, a lantern over it and the sign above. Returns { sign, light }.
local function door(root, x: number)
	local m = Instance.new("Model")
	m.Name = "PartyDoor"
	local box = HouseKit.box
	local wood = Enum.Material.Wood
	for _, side in { -1, 1 } do
		box(m, "Leaf", V(DOOR_W / 2 - 0.04, DOOR_H, 0.4), CFrame.new(x + side * DOOR_W / 4, DOOR_H / 2, -Z - 0.6), HouseKit.WOOD, wood)
		for _, panel in { { 2.4, 3.2 }, { 6.6, 4 } } do
			box(m, "Panel", V(2.3, panel[2], 0.12), CFrame.new(x + side * DOOR_W / 4, panel[1], -Z - 0.36), HouseKit.WOOD_DARK, wood, false)
		end
		local knob = box(m, "Knob", V(0.3, 0.3, 0.3), CFrame.new(x + side * 0.4, 4.3, -Z - 0.25), HouseKit.BRASS, Enum.Material.Metal, false)
		knob.Shape = Enum.PartType.Ball
		box(m, "Jamb", V(0.6, DOOR_H + 0.6, 0.5), CFrame.new(x + side * (DOOR_W / 2 + 0.3), (DOOR_H + 0.6) / 2, -Z + 0.25), HouseKit.WOOD_DARK, wood)
	end
	box(m, "Head", V(DOOR_W, 0.6, 0.5), CFrame.new(x, DOOR_H + 0.3, -Z + 0.25), HouseKit.WOOD_DARK, wood)

	local c = Party.CARPET
	box(m, "Carpet", V(c.halfX * 2, 0.06, c.z1 - c.z0), CFrame.new(x, 0.03, (c.z0 + c.z1) / 2), HouseKit.CLOTH_RED, Enum.Material.Fabric, false)

	local plate = box(m, "Sign", V(7, 2.6, 0.2), CFrame.new(x, 11.8, -Z + 0.1), HouseKit.WOOD_DARK, wood, false)
	local sign = board(plate, Enum.NormalId.Back, 44, "")

	-- the lantern hangs before the sign's foot and burns up as people come
	box(m, "Arm", V(0.12, 0.12, 1.6), CFrame.new(x, 10.45, -Z + 0.8), HouseKit.METAL, Enum.Material.Metal, false)
	box(m, "Cap", V(0.8, 0.12, 0.8), CFrame.new(x, 10.35, -Z + 1.6), HouseKit.METAL, Enum.Material.Metal, false).CastShadow = false
	HouseKit.box(m, "Pan", V(0.7, 0.1, 0.7), CFrame.new(x, 9.45, -Z + 1.6), HouseKit.METAL, Enum.Material.Metal, false).CastShadow = false
	local flame = HouseKit.flame(m, CFrame.new(x, 9.5, -Z + 1.6), 0.6, 16)
	m.Parent = root
	return { sign = sign, light = flame:FindFirstChildOfClass("PointLight") }
end

local function fireplace(root)
	local at = CFrame.new(-X + 1.8, 0, 4) * CFrame.Angles(0, math.rad(HouseKit.WALL_YAW.W), 0) -- (its front looks into the room)
	if not furniture(root, "NH_fireplaceOak", at) then
		local box, brick = HouseKit.box, Enum.Material.Brick
		for _, side in { -1, 1 } do
			box(root, "Cheek", V(2, 5, 3.6), at * CFrame.new(side * 3.2, 2.5, 0), STONE, brick)
		end
		box(root, "Breast", V(8.4, 2, 3.6), at * CFrame.new(0, 6, 0), STONE, brick)
		box(root, "Back", V(4.4, 5, 0.4), at * CFrame.new(0, 2.5, 1.6), Color3.fromRGB(24, 22, 22), brick)
		box(root, "Mantel", V(9.4, 0.5, 4), at * CFrame.new(0, 7.25, -0.2), HouseKit.WOOD_DARK, Enum.Material.Wood)
		box(root, "Chimney", V(6.4, H - 7.5, 2.4), at * CFrame.new(0, (H + 7.5) / 2, 0.6), STONE, brick)
		box(root, "Hearthstone", V(8.4, 0.3, 2), at * CFrame.new(0, 0.15, -2.6), STONE, Enum.Material.Slate)
	end
	local embers = HouseKit.box(root, "Embers", V(2.4, 0.15, 0.9), at * CFrame.new(0, 0.86, 0.35), Color3.fromRGB(255, 84, 24), Enum.Material.Neon, false)
	HouseKit.light(embers, HouseKit.WARM_LIGHT, 26, 1.4, true)
	HouseKit.hearth(embers)
end

-- An old table radio, its front to -Z. The dial is lit; each player's own game puts it out (Lobby.client).
local function radio(root, at: CFrame)
	local m = Instance.new("Model")
	m.Name = "Radio"
	local box = HouseKit.box
	local wood, metal = Enum.Material.Wood, Enum.Material.Metal
	local body = box(m, "Body", V(1.9, 0.9, 0.8), at * CFrame.new(0, 0.5, 0), HouseKit.WOOD, wood)
	local crown = box(m, "Crown", V(0.8, 1.2, 1.2), at * CFrame.new(0, 0.95, 0) * CFrame.Angles(0, math.pi / 2, 0), HouseKit.WOOD, wood, false)
	crown.Shape = Enum.PartType.Cylinder
	box(m, "Foot", V(2, 0.08, 0.9), at * CFrame.new(0, 0.04, 0), HouseKit.WOOD_DARK, wood, false)
	local cloth = box(m, "Cloth", V(0.84, 0.86, 0.86), at * CFrame.new(0, 1, 0) * CFrame.Angles(0, math.pi / 2, 0), Color3.fromRGB(120, 100, 72), Enum.Material.Fabric, false)
	cloth.Shape = Enum.PartType.Cylinder
	for _, dx in { -0.2, 0, 0.2 } do
		box(m, "Slat", V(0.06, 0.84, 0.05), at * CFrame.new(dx, 1, -0.43), HouseKit.WOOD_DARK, wood, false)
	end
	local dial = box(m, "Dial", V(0.8, 0.2, 0.04), at * CFrame.new(0, 0.34, -0.41), Color3.fromRGB(255, 190, 110), Enum.Material.Neon, false)
	for _, side in { -1, 1 } do
		local knob = box(m, "Knob", V(0.14, 0.24, 0.24), at * CFrame.new(side * 0.68, 0.34, -0.45) * CFrame.Angles(0, math.pi / 2, 0), HouseKit.BRASS, metal, false)
		knob.Shape = Enum.PartType.Cylinder
	end
	local art = furniture(root, "NH_Radio", at)
	local glass = art and art:FindFirstChild("DialGlow", true)
	if art and glass then -- the sculpted one: of the plain parts only the body stays, unseen, to bump into and press E on
		for _, part in m:GetChildren() do
			if part ~= body then
				part:Destroy()
			end
		end
		body.Transparency = 1
		body.Size = V(1.66, 1.7, 0.98)
		body.CFrame = at * CFrame.new(0, 0.85, 0)
		glass.Color = dial.Color
		glass.Material = dial.Material
		glass.Name = "Dial"
		dial = glass
		art.Name = "Art"
		dial.Parent = m
		art.Parent = m
	end
	HouseKit.light(dial, HouseKit.WARM_LIGHT, 4, 0.5, false)
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "Toggle"
	prompt.ActionText = "ปิดเพลง"
	prompt.ObjectText = "วิทยุ"
	prompt.KeyboardKeyCode = Enum.KeyCode.E
	prompt.MaxActivationDistance = 9
	prompt.RequiresLineOfSight = false
	prompt.Parent = body
	m.PrimaryPart = body
	m.Parent = root
end

local function windowOn(root, z: number)
	local box = HouseKit.box
	local at = CFrame.new(X - 0.1, 7.5, z)
	box(root, "Glass", V(0.1, 6, 4), at, Color3.fromRGB(60, 74, 104), Enum.Material.Neon, false).Transparency = 0.35
	for _, d in { -2.1, 0, 2.1 } do
		box(root, "Bar", V(0.3, 6.4, 0.2), at * CFrame.new(-0.05, 0, d), HouseKit.WOOD_DARK, Enum.Material.Wood, false)
	end
	for _, y in { -3.1, 0, 3.1 } do
		box(root, "Bar", V(0.3, 0.2, 4.4), at * CFrame.new(-0.05, y, 0), HouseKit.WOOD_DARK, Enum.Material.Wood, false)
	end
	local lamp = box(root, "Moon", V(0.2, 0.2, 0.2), at * CFrame.new(-0.4, 0, 0), Color3.new(1, 1, 1), nil, false)
	lamp.Transparency = 1
	HouseKit.light(lamp, HouseKit.MOON_LIGHT, 16, 0.6, false)
end

local RULES = [[
<b>รอดให้ครบ 7 คืน</b>

ปีศาจตาบอด แต่ได้ยินทุกอย่าง
วิ่งเสียงดัง ย่องเกือบเงียบ ยืนนิ่งไม่มีเสียง

<b>จะเข้าคฤหาสน์</b>
ยืนบนพรมหน้าประตูเดียวกัน 1 ถึง 4 คน
ครบเวลาแล้วไปพร้อมกัน เปลี่ยนใจก็เดินออกจากพรม]]

-- Builds the room under Workspace. Returns the folder and, for each door, { sign, light }.
function LobbyMap.build()
	local root = Instance.new("Folder")
	root.Name = "NightHunterLobby"
	shell(root)
	local doors = {}
	for i, x in Party.DOORS do
		doors[i] = door(root, x)
	end
	fireplace(root)
	local east = CFrame.Angles(0, math.rad(HouseKit.WALL_YAW.W), 0) -- a front that looks east, into the room
	local west = CFrame.Angles(0, math.rad(HouseKit.WALL_YAW.E), 0)
	local table_ = CFrame.new(-X + 1.4, 0, -4.5) * east
	if not furniture(root, "NH_smallTable", table_) then
		HouseKit.box(root, "Table", V(2.4, 2.1, 1.6), table_ * CFrame.new(0, 1.05, 0), HouseKit.WOOD_DARK, Enum.Material.Wood)
	end
	radio(root, table_ * CFrame.new(0, 2.1, 0))
	for _, spot in { CFrame.new(-17, 0, 4) * west, CFrame.new(-23, 0, 13) } do -- before the fire and beside it
		if not furniture(root, "NH_sofa", spot) then
			HouseKit.box(root, "Bench", V(6.8, 1.6, 2.2), spot * CFrame.new(0, 0.8, 0), HouseKit.WOOD, Enum.Material.Wood)
		end
	end
	for _, z in { -8, 12 } do
		windowOn(root, z)
	end
	local slate = HouseKit.box(root, "Rules", V(0.2, 6.4, 9), CFrame.new(X - 0.2, 7.4, 2), HouseKit.WOOD_DARK, Enum.Material.Wood, false)
	board(slate, Enum.NormalId.Left, 26, RULES)
	for _, x in { -12, 14 } do
		HouseKit.box(root, "Chain", V(0.1, 3, 0.1), CFrame.new(x, H - 1.5, 2), HouseKit.METAL, Enum.Material.Metal, false).CastShadow = false
		local lamp = HouseKit.box(root, "Bulb", V(0.7, 0.9, 0.7), CFrame.new(x, H - 3.4, 2), HouseKit.WARM_LIGHT, Enum.Material.Neon, false)
		lamp.CastShadow = false
		HouseKit.light(lamp, HouseKit.WARM_LIGHT, 34, 1, true, true)
	end

	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "LobbySpawn"
	spawn.Size = V(12, 0.2, 6)
	spawn.CFrame = CFrame.new(4, 0.1, 12) -- faces the doors
	spawn.Anchored = true
	spawn.CanCollide = false
	spawn.Transparency = 1
	spawn.Neutral = true
	spawn.Duration = 0
	spawn.Parent = root
	root.Parent = workspace
	return root, doors
end

-- The mansion's light (docs/lighting.md), a little kinder: nobody is hunted here.
function LobbyMap.light()
	Lighting.Ambient = Color3.fromRGB(64, 69, 82)
	Lighting.OutdoorAmbient = Color3.fromRGB(40, 45, 58)
	Lighting.Brightness = 0.25
	HouseKit.applyLighting()
end

return LobbyMap
