--!nonstrict
-- Day-time shop: one row per item with price, what it does, how many you carry, and BUY.
-- Opened at the pedlar's wardrobe (server: Merchant); closes when you walk away and at night.
-- Its buttons are Modal, so the mouse is free while it is open (the game is first person).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Theme = require(script.Parent:WaitForChild("Theme"))
local Items = require(ReplicatedStorage:WaitForChild("NightHunter"):WaitForChild("Items"))

local REACH = 18 -- studs from the wardrobe at which the panel closes

local ShopPanel = {}

function ShopPanel.mount(gui: ScreenGui, state: Instance, player: Player, remotes: Folder)
	local panel = Instance.new("Frame")
	panel.Name = "Shop"
	panel.Size = UDim2.fromOffset(340, 74 + #Items.order * 84)
	panel.AnchorPoint = Vector2.new(1, 0.5)
	panel.Position = UDim2.new(1, -16, 0.5, 0)
	panel.BackgroundColor3 = Theme.INK
	panel.BackgroundTransparency = 0.08
	panel.BorderSizePixel = 0
	panel.Visible = false
	panel.ZIndex = 10
	panel.Parent = gui
	local stroke = Instance.new("UIStroke")
	stroke.Color = Theme.EDGE
	stroke.Parent = panel
	local fit = Instance.new("UIScale") -- shrink to fit a landscape phone (about 360 px tall)
	fit.Parent = panel

	local header = Instance.new("TextLabel")
	header.BackgroundTransparency = 1
	header.Size = UDim2.new(1, -20, 0, 34)
	header.Position = UDim2.fromOffset(10, 8)
	header.Font = Enum.Font.GothamBold
	header.TextSize = 20
	header.TextColor3 = Theme.BONE
	header.RichText = true
	header.TextXAlignment = Enum.TextXAlignment.Left
	header.ZIndex = 11
	header.Parent = panel

	local close = Instance.new("TextButton")
	close.Size = UDim2.fromOffset(32, 32)
	close.AnchorPoint = Vector2.new(1, 0)
	close.Position = UDim2.new(1, -8, 0, 8)
	close.BackgroundTransparency = 1
	close.TextColor3 = Theme.ASH
	close.Font = Enum.Font.GothamBold
	close.TextSize = 18
	close.Text = "X"
	close.Modal = true
	close.ZIndex = 11
	close.Parent = panel

	local rows = {}
	for i, id in Items.order do
		local item = Items.list[id]
		local row = Instance.new("Frame")
		row.Size = UDim2.new(1, -20, 0, 76)
		row.Position = UDim2.fromOffset(10, 48 + (i - 1) * 84)
		row.BackgroundColor3 = Color3.fromRGB(24, 18, 20)
		row.BorderSizePixel = 0
		row.ZIndex = 11
		row.Parent = panel

		local title = Instance.new("TextLabel")
		title.BackgroundTransparency = 1
		title.Size = UDim2.new(1, -110, 0, 22)
		title.Position = UDim2.fromOffset(8, 4)
		title.Font = Enum.Font.GothamBold
		title.TextSize = 16
		title.TextColor3 = Theme.BONE
		title.RichText = true
		title.TextXAlignment = Enum.TextXAlignment.Left
		title.ZIndex = 12
		title.Parent = row

		local desc = Instance.new("TextLabel")
		desc.BackgroundTransparency = 1
		desc.Size = UDim2.new(1, -110, 0, 44)
		desc.Position = UDim2.fromOffset(8, 26)
		desc.Font = Enum.Font.Gotham
		desc.TextSize = 13
		desc.TextWrapped = true
		desc.TextColor3 = Theme.ASH
		desc.TextXAlignment = Enum.TextXAlignment.Left
		desc.TextYAlignment = Enum.TextYAlignment.Top
		desc.Text = item.desc
		desc.ZIndex = 12
		desc.Parent = row

		local buy = Instance.new("TextButton")
		buy.Size = UDim2.fromOffset(92, 40)
		buy.AnchorPoint = Vector2.new(1, 0.5)
		buy.Position = UDim2.new(1, -8, 0.5, 0)
		buy.BorderSizePixel = 0
		buy.Font = Enum.Font.GothamBold
		buy.TextSize = 15
		buy.Modal = true
		buy.ZIndex = 12
		buy.Parent = row
		buy.Activated:Connect(function()
			remotes.Buy:FireServer(id)
		end)

		rows[id] = { title = title, buy = buy }
	end

	local open = false
	local counter: BasePart? = nil
	close.Activated:Connect(function()
		open = false
	end)

	local shop = {}

	function shop.open(at: BasePart)
		counter = at
		open = true
	end

	function shop.update()
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
		if state:GetAttribute("Phase") ~= "Day" or not (root and counter) or (root.Position - counter.Position).Magnitude > REACH then
			open = false
		end
		panel.Visible = open
		if not open then
			return
		end
		local camera = workspace.CurrentCamera
		fit.Scale = if camera then math.min(1, (camera.ViewportSize.Y - 24) / panel.Size.Y.Offset) else 1
		local coins = player:GetAttribute("Coins") or 0
		header.Text = ('คนขายของ     <font color="#c4a468">%d เหรียญ</font>'):format(coins)
		for id, row in rows do
			local item = Items.list[id]
			local owned = player:GetAttribute("Inv_" .. id) or 0
			row.title.Text = ('%s   <font color="#968e86">%d/%d</font>'):format(item.name, owned, item.max)
			local canBuy = coins >= item.price and owned < item.max
			row.buy.Text = if owned >= item.max then "เต็มแล้ว" else ("%d เหรียญ"):format(item.price)
			row.buy.BackgroundColor3 = if canBuy then Color3.fromRGB(110, 26, 28) else Color3.fromRGB(40, 34, 36)
			row.buy.TextColor3 = if canBuy then Theme.BONE else Theme.ASH
			row.buy.AutoButtonColor = canBuy
		end
	end

	return shop
end

return ShopPanel
