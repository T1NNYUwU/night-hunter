--!nonstrict
-- Coins and items. Everything is decided here; clients may only ask to Buy(itemId); items are used
-- by clicking their hotbar Tool, and every request is checked (phase, price, stock, cooldown, downed).
--
-- Player attributes (read by the HUD): Coins, Inv_<itemId> (count), AdrenalineUntil (server time)

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("NightHunter")
local HouseGraph = require(Shared:WaitForChild("HouseGraph"))
local HouseKit = require(script.Parent.HouseKit)
local Items = require(Shared:WaitForChild("Items"))
local Sounds = require(Shared:WaitForChild("Sounds"))

local USE_COOLDOWN = 0.5
local THROW_DISTANCE = 32 -- far enough to land in another room

local Economy = {}

-- A plain part for an item model (no collisions, no mass, no shadow).
local function piece(parent: Instance, props): BasePart
	local part = Instance.new("Part")
	part.Name = props.name or "Piece"
	part.Shape = props.shape or Enum.PartType.Block
	part.Size = props.size
	part.Color = props.color
	part.Material = props.material or Enum.Material.SmoothPlastic
	part.Transparency = props.transparency or 0
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Massless = true
	part.CastShadow = false
	part.Parent = parent
	return part
end

-- The model in your hand: a part named Handle with the rest welded to it. Cylinders lie along X,
-- so CFrame.Angles(0, 0, pi/2) stands one up.
local UP = CFrame.Angles(0, 0, math.pi / 2)
local ART = { -- the sculpted model of each item, and how it lies on the plain one's handle
	decoy = { "NoiseMaker", CFrame.Angles(0, math.pi / 2, 0) },
	battery = { "Battery", CFrame.Angles(0, 0, -math.pi / 2) },
	adrenaline = { "Adrenaline", CFrame.Angles(0, -math.pi / 2, 0) },
}
local function buildParts(itemId: string, parent: Instance): BasePart
	local function attach(handle: BasePart, part: BasePart, offset: CFrame)
		part.CFrame = handle.CFrame * offset
		local weld = Instance.new("WeldConstraint")
		weld.Part0, weld.Part1 = handle, part
		weld.Parent = part
	end
	if itemId == "decoy" then -- a wind-up alarm clock: round body, two bells, little feet
		local handle = piece(parent, { name = "Handle", shape = Enum.PartType.Cylinder, size = Vector3.new(0.35, 0.8, 0.8), color = Color3.fromRGB(150, 30, 28), material = Enum.Material.Metal })
		attach(handle, piece(parent, { shape = Enum.PartType.Cylinder, size = Vector3.new(0.05, 0.62, 0.62), color = Color3.fromRGB(235, 228, 205) }), CFrame.new(-0.18, 0, 0))
		for _, z in { -0.24, 0.24 } do
			attach(handle, piece(parent, { shape = Enum.PartType.Ball, size = Vector3.new(0.3, 0.3, 0.3), color = Color3.fromRGB(200, 165, 70), material = Enum.Material.Metal }), CFrame.new(0, 0.42, z))
			attach(handle, piece(parent, { size = Vector3.new(0.1, 0.18, 0.1), color = Color3.fromRGB(40, 40, 40), material = Enum.Material.Metal }), CFrame.new(0, -0.42, z))
		end
		return handle
	elseif itemId == "battery" then -- a big D cell: black body, copper top, a nub
		local handle = piece(parent, { name = "Handle", shape = Enum.PartType.Cylinder, size = Vector3.new(0.9, 0.42, 0.42), color = Color3.fromRGB(28, 28, 30), material = Enum.Material.Metal })
		handle.CFrame = UP
		attach(handle, piece(parent, { shape = Enum.PartType.Cylinder, size = Vector3.new(0.3, 0.43, 0.43), color = Color3.fromRGB(196, 120, 50), material = Enum.Material.Metal }), CFrame.new(0.32, 0, 0))
		attach(handle, piece(parent, { shape = Enum.PartType.Cylinder, size = Vector3.new(0.08, 0.14, 0.14), color = Color3.fromRGB(190, 190, 195), material = Enum.Material.Metal }), CFrame.new(0.49, 0, 0))
		return handle
	else -- adrenaline: a syringe, clear barrel with red inside, plunger and needle
		local handle = piece(parent, { name = "Handle", shape = Enum.PartType.Cylinder, size = Vector3.new(0.9, 0.2, 0.2), color = Color3.fromRGB(220, 230, 235), material = Enum.Material.Glass, transparency = 0.4 })
		attach(handle, piece(parent, { shape = Enum.PartType.Cylinder, size = Vector3.new(0.6, 0.14, 0.14), color = Color3.fromRGB(200, 30, 40), material = Enum.Material.Neon }), CFrame.new(0.1, 0, 0))
		attach(handle, piece(parent, { shape = Enum.PartType.Cylinder, size = Vector3.new(0.35, 0.06, 0.06), color = Color3.fromRGB(200, 200, 205), material = Enum.Material.Metal }), CFrame.new(-0.6, 0, 0))
		attach(handle, piece(parent, { shape = Enum.PartType.Cylinder, size = Vector3.new(0.04, 0.26, 0.26), color = Color3.fromRGB(200, 200, 205) }), CFrame.new(-0.78, 0, 0))
		attach(handle, piece(parent, { shape = Enum.PartType.Cylinder, size = Vector3.new(0.4, 0.025, 0.025), color = Color3.fromRGB(210, 210, 215), material = Enum.Material.Metal }), CFrame.new(0.65, 0, 0))
		return handle
	end
end

local function buildModel(itemId: string, parent: Instance): BasePart
	local handle = buildParts(itemId, parent)
	HouseKit.wear(handle, ART[itemId][1], ART[itemId][2])
	return handle
end

local function inventoryKey(itemId: string): string
	return "Inv_" .. itemId
end

-- ctx = { house, hunter, phase: () -> string, isDowned: (Player) -> boolean }
function Economy.start(ctx)
	local house = ctx.house
	local remotes = ReplicatedStorage:FindFirstChild("NightHunterRemotes") or Instance.new("Folder")
	remotes.Name = "NightHunterRemotes"
	local buyRemote = Instance.new("RemoteEvent")
	buyRemote.Name = "Buy"
	buyRemote.Parent = remotes
	remotes.Parent = ReplicatedStorage

	local lastUse = {}
	local econ = {}

	local function resetPlayer(player: Player)
		player:SetAttribute("Coins", 0)
		player:SetAttribute("AdrenalineUntil", 0)
		for _, id in Items.order do
			player:SetAttribute(inventoryKey(id), 0)
		end
	end

	function econ.addCoins(player: Player, amount: number)
		player:SetAttribute("Coins", (player:GetAttribute("Coins") or 0) + amount)
	end

	-- A new run (night 1): everyone starts broke with empty pockets.
	function econ.resetRun()
		for _, player in Players:GetPlayers() do
			resetPlayer(player)
		end
	end

	-- Throw a noise maker ahead of the player; it clatters where it lands.
	local function throwDecoy(player: Player, root: BasePart)
		local flat = Vector3.new(root.CFrame.LookVector.X, 0, root.CFrame.LookVector.Z)
		if flat.Magnitude < 1e-3 then
			flat = Vector3.new(0, 0, -1)
		end
		-- Fly ahead along the floor the thrower stands on; stop short of the wall if it would leave the house.
		local from = root.Position - house.origin
		local floorY = HouseGraph.floorY(HouseGraph.roomAt(from) or HouseGraph.SPAWN_ROOM)
		local localPos
		for distance = THROW_DISTANCE, 2, -2 do
			local p = from + flat.Unit * distance
			localPos = Vector3.new(p.X, floorY, p.Z)
			if HouseGraph.roomAt(localPos) then
				break
			end
			localPos = nil
		end
		local room = localPos and HouseGraph.roomAt(localPos)
		if not room then
			return
		end
		local landing = house.origin + localPos + Vector3.new(0, 0.3, 0)

		-- The clock itself flies and lands, then rings: a sound every player can hear, not only the hunter.
		local clock = Instance.new("Model")
		clock.Name = "NoiseMaker"
		local body = buildModel("decoy", clock)
		clock.PrimaryPart = body
		for _, part in clock:GetChildren() do
			part.Anchored = true
		end
		clock:PivotTo(CFrame.new(root.Position + Vector3.new(0, 1, 0)))
		clock.Parent = house.root
		local ring = Instance.new("Sound")
		ring.SoundId = Sounds.noiseMaker
		ring.Volume = 2
		ring.Looped = true
		ring.RollOffMode = Enum.RollOffMode.InverseTapered
		ring.RollOffMinDistance = 12
		ring.RollOffMaxDistance = 220
		ring.Parent = body
		local start = clock:GetPivot()
		local finish = CFrame.new(landing) * CFrame.Angles(0, math.random() * math.pi * 2, 0)
		local t0 = os.clock()
		local flight
		flight = RunService.Heartbeat:Connect(function()
			local a = math.min(1, (os.clock() - t0) / 0.5)
			local arc = Vector3.new(0, math.sin(a * math.pi) * 3, 0)
			clock:PivotTo(start:Lerp(finish, a) + arc)
			if a < 1 then
				return
			end
			flight:Disconnect()
			ring:Play()
			ctx.hunter.emitSound(room, landing, "decoy")
			house.ping(room, Color3.fromRGB(170, 90, 255))
			task.delay(Items.DECOY_RING_SECONDS, function()
				ring:Stop()
				task.delay(2, function()
					clock:Destroy()
				end)
			end)
		end)
	end

	buyRemote.OnServerEvent:Connect(function(player, itemId)
		local item = type(itemId) == "string" and Items.list[itemId]
		if not item or ctx.phase() ~= "Day" then
			return
		end
		local coins = player:GetAttribute("Coins") or 0
		local owned = player:GetAttribute(inventoryKey(itemId)) or 0
		if coins < item.price or owned >= item.max then
			return
		end
		player:SetAttribute("Coins", coins - item.price)
		player:SetAttribute(inventoryKey(itemId), owned + 1)
		local state = Workspace:FindFirstChild("NightHunterState")
		if state then
			state:SetAttribute("PedlarDeals", (state:GetAttribute("PedlarDeals") or 0) + 1) -- he nods at the buyer (PedlarView)
		end
	end)

	-- A short line in the middle of the screen (Client shows ItemNote until ItemNoteUntil).
	local function note(player: Player, text: string)
		player:SetAttribute("ItemNote", text)
		player:SetAttribute("ItemNoteUntil", Workspace:GetServerTimeNow() + 2)
	end

	local function useItem(player: Player, itemId)
		local item = type(itemId) == "string" and Items.list[itemId]
		local now = os.clock()
		if not item or ctx.isDowned(player) or now - (lastUse[player] or 0) < USE_COOLDOWN then
			return
		end
		if ctx.phase() ~= "Night" then
			note(player, "ใช้ได้เฉพาะตอนกลางคืน")
			return
		end
		local owned = player:GetAttribute(inventoryKey(itemId)) or 0
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
		if owned <= 0 or not root then
			return
		end
		lastUse[player] = now
		if itemId == "decoy" then
			throwDecoy(player, root)
		elseif itemId == "battery" then
			if (player:GetAttribute("Battery") or 1) >= 0.99 then
				note(player, "แบตไฟฉายเต็มอยู่แล้ว")
				return -- full already: keep it
			end
			player:SetAttribute("Battery", 1)
			note(player, "แบตไฟฉายเต็มแล้ว")
		elseif itemId == "adrenaline" then
			player:SetAttribute("Stamina", 1)
			player:SetAttribute("AdrenalineUntil", Workspace:GetServerTimeNow() + Items.ADRENALINE_SECONDS)
			note(player, "อะดรีนาลีน! วิ่งเร็วและไม่เหนื่อย")
		end
		player:SetAttribute(inventoryKey(itemId), owned - 1)
		if ctx.onItemUsed then
			ctx.onItemUsed(player, itemId)
		end
	end

	-- Every item you carry is a Tool in the hotbar, like the flashlight: take it out, click to use.
	-- Its name carries the count ("Battery x2"); it goes away at 0. The Inv_ attribute stays the truth.
	local function toolOf(player: Player, itemId: string): Tool?
		for _, where in { player.Character, player:FindFirstChildOfClass("Backpack") } do
			for _, t in where and where:GetChildren() or {} do
				if t:IsA("Tool") and t:GetAttribute("ItemId") == itemId then
					return t
				end
			end
		end
		return nil
	end

	local function syncTools(player: Player)
		local backpack = player:FindFirstChildOfClass("Backpack")
		if not backpack then
			return
		end
		for _, id in Items.order do
			local item = Items.list[id]
			local count = player:GetAttribute(inventoryKey(id)) or 0
			local tool = toolOf(player, id)
			if count <= 0 then
				if tool then
					tool:Destroy()
				end
			else
				if not tool then
					tool = Instance.new("Tool")
					tool:SetAttribute("ItemId", id)
					tool.RequiresHandle = true
					tool.CanBeDropped = false
					tool.Grip = CFrame.new(0, 0, -0.2)
					buildModel(id, tool)
					tool.ToolTip = item.desc
					tool.Activated:Connect(function()
						useItem(player, id)
					end)
					tool.Parent = backpack
				end
				tool.Name = ("%s x%d"):format(item.name, count)
			end
		end
	end

	local function onPlayer(player: Player)
		resetPlayer(player)
		for _, id in Items.order do
			player:GetAttributeChangedSignal(inventoryKey(id)):Connect(function()
				syncTools(player)
			end)
		end
		player.CharacterAdded:Connect(function()
			task.defer(syncTools, player) -- a respawn empties the Backpack
		end)
	end

	Players.PlayerAdded:Connect(onPlayer)
	for _, player in Players:GetPlayers() do
		onPlayer(player)
	end
	Players.PlayerRemoving:Connect(function(player)
		lastUse[player] = nil
	end)

	return econ
end

return Economy
