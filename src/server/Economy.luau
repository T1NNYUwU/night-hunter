--!nonstrict
-- Coins and items. Everything is decided here; clients may only ask to Buy(itemId) or
-- UseItem(itemId), and every request is checked (phase, price, stock, cooldown, downed).
--
-- Player attributes (read by the HUD): Coins, Inv_<itemId> (count), AdrenalineUntil (server time)

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("NightHunter")
local HouseGraph = require(Shared:WaitForChild("HouseGraph"))
local Items = require(Shared:WaitForChild("Items"))

local USE_COOLDOWN = 0.5
local THROW_DISTANCE = 18

local Economy = {}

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
	local useRemote = Instance.new("RemoteEvent")
	useRemote.Name = "UseItem"
	useRemote.Parent = remotes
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

		local can = Instance.new("Part")
		can.Name = "NoiseMaker"
		can.Size = Vector3.new(0.6, 0.9, 0.6)
		can.Color = Color3.fromRGB(150, 140, 120)
		can.Material = Enum.Material.Metal
		can.Anchored = true
		can.CanCollide = false
		can.CanQuery = false
		can.Position = root.Position + Vector3.new(0, 1, 0)
		can.Parent = house.root
		local fly = TweenService:Create(can, TweenInfo.new(0.5, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = landing })
		fly.Completed:Once(function()
			ctx.hunter.emitSound(room, landing, "decoy")
			house.ping(room, Color3.fromRGB(170, 90, 255))
			task.delay(4, function()
				can:Destroy()
			end)
		end)
		fly:Play()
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
	end)

	local function useItem(player: Player, itemId)
		local item = type(itemId) == "string" and Items.list[itemId]
		local now = os.clock()
		if not item or ctx.phase() ~= "Night" or ctx.isDowned(player) or now - (lastUse[player] or 0) < USE_COOLDOWN then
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
				return -- full already: keep it
			end
			player:SetAttribute("Battery", 1)
		elseif itemId == "adrenaline" then
			player:SetAttribute("AdrenalineUntil", Workspace:GetServerTimeNow() + Items.ADRENALINE_SECONDS)
		end
		player:SetAttribute(inventoryKey(itemId), owned - 1)
		if ctx.onItemUsed then
			ctx.onItemUsed(player, itemId)
		end
	end
	useRemote.OnServerEvent:Connect(useItem) -- the Q / R / X keys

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
					tool.RequiresHandle = false
					tool.CanBeDropped = false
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
