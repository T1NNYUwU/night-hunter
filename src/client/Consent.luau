--!nonstrict
-- Consent screen (closed research playtest only). Shown before the first night; Accept / Decline go to
-- the server (RemoteEvent "Consent", a boolean), which sets the player attribute NoLog. Declining still
-- lets the player play; that player's positions, actions and outcome are not recorded (the hunter's
-- decisions still are, with no name or user id). Sized by screen fraction with a pixel cap, the text scrolls,
-- so it fits a phone in landscape. Removed from the screen as soon as it is answered.

local Consent = {}

local Theme = require(script.Parent:WaitForChild("Theme"))
local BLOOD, BONE, ASH = Theme.BLOOD, Theme.BONE, Theme.ASH

Consent.TEXT = table.concat({
	"งานวิจัยเรื่อง AI ของเกม (KMUTT)",
	"",
	"เกมนี้เป็นส่วนหนึ่งของโครงการวิจัยเรื่อง AI ของเกม ที่ KMUTT",
	"",
	"ข้อมูลที่เก็บ: ตำแหน่งของคุณในบ้าน การกระทำ และผลของแต่ละคืน",
	"ไม่เก็บชื่อ ไม่เก็บ user id ใช้รหัสสุ่มแทนตัวคุณ เพื่อรู้ว่าคืนไหนเป็นของคนเดียวกันและเล่นมาแล้วกี่คืน",
	"",
	"ผู้เข้าร่วมต้องอายุ 18 ปีขึ้นไป ถ้ายังไม่ถึง กรุณากด \"ไม่ยอมรับ\"",
	"การเข้าร่วมเป็นแบบไม่ระบุตัวตนและสมัครใจ",
	"ถ้าไม่ยอมรับ คุณยังเล่นได้ตามปกติ ตำแหน่ง การกระทำ และผลของคุณจะไม่ถูกบันทึก",
	"แต่การตัดสินใจของผี (สิ่งที่ผีได้ยินและที่ที่ผีคิดว่าผู้เล่นอยู่) ยังถูกบันทึกทุกคืน โดยไม่มีชื่อหรือ user id",
	"",
	"ถ้าต้องการให้ลบข้อมูลของรอบการเล่นนั้น แจ้งผู้จัดพร้อมรหัสแบบสอบถามของรอบนั้นได้",
}, "\n")

local function button(parent, text, color, order)
	local b = Instance.new("TextButton")
	b.AutoButtonColor = true
	b.BackgroundColor3 = color
	b.BorderSizePixel = 0
	b.Size = UDim2.new(0.48, 0, 1, 0)
	b.Position = UDim2.fromScale(if order == 1 then 0 else 0.52, 0)
	b.Font = Enum.Font.GothamBold
	b.TextSize = 20
	b.TextWrapped = true
	b.TextScaled = true
	local limit = Instance.new("UITextSizeConstraint")
	limit.MaxTextSize = 20
	limit.Parent = b
	b.TextColor3 = BONE
	b.Text = text
	b.Modal = true
	b.ZIndex = 52
	b.Parent = parent
	return b
end

-- remotes: the NightHunterRemotes folder. Returns { ask(onAnswered), isOpen() }.
function Consent.mount(gui: ScreenGui, remotes: Instance)
	local frame = Instance.new("Frame")
	frame.Name = "Consent"
	frame.Size = UDim2.fromScale(1, 1)
	frame.BackgroundColor3 = Color3.fromRGB(4, 3, 5)
	frame.BackgroundTransparency = 0.25
	frame.BorderSizePixel = 0
	frame.Active = true -- eats clicks while open
	frame.Visible = false
	frame.ZIndex = 50
	-- Its own ScreenGui above the touch buttons (ContextActionGui, TouchGui), which would otherwise cover Decline on phones.
	local layer = Instance.new("ScreenGui")
	layer.Name = "NightHunterConsent"
	layer.DisplayOrder = 20
	layer.IgnoreGuiInset = true
	layer.ResetOnSpawn = false
	layer.Parent = gui.Parent
	frame.Parent = layer

	local panel = Instance.new("Frame")
	panel.AnchorPoint = Vector2.new(0.5, 0.5)
	panel.Position = UDim2.fromScale(0.5, 0.5)
	panel.Size = UDim2.fromScale(0.92, 0.88)
	panel.BackgroundColor3 = Color3.fromRGB(10, 8, 10)
	panel.BorderSizePixel = 0
	panel.ZIndex = 51
	panel.Parent = frame
	local cap = Instance.new("UISizeConstraint")
	cap.MaxSize = Vector2.new(620, 470)
	cap.Parent = panel
	local stroke = Instance.new("UIStroke")
	stroke.Color = Color3.fromRGB(70, 24, 26)
	stroke.Parent = panel
	local pad = Instance.new("UIPadding")
	for _, side in { "PaddingLeft", "PaddingRight", "PaddingTop", "PaddingBottom" } do
		pad[side] = UDim.new(0, 14)
	end
	pad.Parent = panel

	local title = Instance.new("TextLabel")
	title.BackgroundTransparency = 1
	title.Size = UDim2.new(1, 0, 0, 40)
	title.TextScaled = true
	title.TextWrapped = true
	local titleLimit = Instance.new("UITextSizeConstraint")
	titleLimit.MaxTextSize = 22
	titleLimit.Parent = title
	title.Font = Enum.Font.GothamBold
	title.TextSize = 22
	title.TextColor3 = BLOOD
	title.TextXAlignment = Enum.TextXAlignment.Left
	title.Text = "ขอความยินยอมเก็บข้อมูลการเล่น"
	title.ZIndex = 52
	title.Parent = panel

	local scroll = Instance.new("ScrollingFrame")
	scroll.BackgroundTransparency = 1
	scroll.BorderSizePixel = 0
	scroll.Position = UDim2.fromOffset(0, 46)
	scroll.Size = UDim2.new(1, 0, 1, -46 - 58)
	scroll.CanvasSize = UDim2.new()
	scroll.AutomaticCanvasSize = Enum.AutomaticSize.Y
	scroll.ScrollBarThickness = 4
	scroll.ZIndex = 52
	scroll.Parent = panel

	local body = Instance.new("TextLabel")
	body.BackgroundTransparency = 1
	body.Size = UDim2.new(1, -8, 0, 0)
	body.AutomaticSize = Enum.AutomaticSize.Y
	body.Font = Enum.Font.Gotham
	body.TextSize = 17
	body.TextColor3 = BONE
	body.TextWrapped = true
	body.TextXAlignment = Enum.TextXAlignment.Left
	body.TextYAlignment = Enum.TextYAlignment.Top
	body.Text = Consent.TEXT
	body.ZIndex = 52
	body.Parent = scroll

	local row = Instance.new("Frame")
	row.BackgroundTransparency = 1
	row.AnchorPoint = Vector2.new(0, 1)
	row.Position = UDim2.fromScale(0, 1)
	row.Size = UDim2.new(1, 0, 0, 48)
	row.ZIndex = 52
	row.Parent = panel
	local accept = button(row, "อายุ 18 ปีขึ้นไป และยอมรับ", Color3.fromRGB(60, 24, 26), 1)
	local decline = button(row, "ไม่ยอมรับ (เล่นได้ ไม่บันทึกตัวคุณ)", Color3.fromRGB(32, 30, 32), 2)
	decline.TextSize = 16
	decline:FindFirstChildOfClass("UITextSizeConstraint").MaxTextSize = 16
	decline.TextColor3 = ASH

	local consent = {}
	local pending = nil

	local function answer(accepted: boolean)
		if not pending then
			return
		end
		frame.Visible = false
		remotes:WaitForChild("Consent"):FireServer(accepted)
		local done = pending
		pending = nil
		done(accepted)
	end
	accept.Activated:Connect(function()
		answer(true)
	end)
	decline.Activated:Connect(function()
		answer(false)
	end)

	-- onAnswered(accepted) is called once, after the choice has been sent.
	function consent.ask(onAnswered: (boolean) -> ())
		pending = onAnswered
		frame.Visible = true
	end

	function consent.isOpen(): boolean
		return frame.Visible
	end

	return consent
end

return Consent
