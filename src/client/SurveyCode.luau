--!nonstrict
-- The survey code, shown at the end of a closed-playtest run (after the night that ended the run).
-- The server puts it on the state folder (SurveyCode); it is the same code as run.surveyCode in the logs.
-- Shown only to players who accepted (NoLog == false). Never shown in public mode.
-- The code sits in a read-only TextBox so it can be selected and copied.

local SurveyCode = {}

local Theme = require(script.Parent:WaitForChild("Theme"))
local BLOOD, BONE = Theme.BLOOD, Theme.BONE

function SurveyCode.mount(gui: ScreenGui, state: Instance, player: Player)
	local frame = Instance.new("Frame")
	frame.Name = "SurveyCode"
	frame.AnchorPoint = Vector2.new(0.5, 1)
	frame.Position = UDim2.new(0.5, 0, 1, -16)
	frame.Size = UDim2.fromScale(0.8, 0.3)
	frame.BackgroundColor3 = Color3.fromRGB(10, 8, 10)
	frame.BackgroundTransparency = 0.1
	frame.BorderSizePixel = 0
	frame.Visible = false
	frame.ZIndex = 30
	frame.Parent = gui
	local cap = Instance.new("UISizeConstraint")
	cap.MaxSize = Vector2.new(460, 150)
	cap.MinSize = Vector2.new(0, 100)
	cap.Parent = frame
	local stroke = Instance.new("UIStroke")
	stroke.Color = Color3.fromRGB(70, 24, 26)
	stroke.Parent = frame

	local caption = Instance.new("TextLabel")
	caption.BackgroundTransparency = 1
	caption.Size = UDim2.new(1, 0, 0.3, 0)
	caption.Font = Enum.Font.GothamMedium
	caption.TextSize = 18
	caption.TextColor3 = BONE
	caption.Text = "กรอกรหัสนี้ในแบบสอบถาม"
	caption.ZIndex = 31
	caption.Parent = frame

	local code = Instance.new("TextBox")
	code.BackgroundTransparency = 1
	code.Position = UDim2.fromScale(0, 0.3)
	code.Size = UDim2.fromScale(1, 0.7)
	code.Font = Enum.Font.GothamBold
	code.TextScaled = true
	code.TextColor3 = BLOOD
	code.TextEditable = false -- selectable, so it can be copied
	code.ClearTextOnFocus = false
	code.Text = ""
	code.ZIndex = 31
	code.Parent = frame
	local limit = Instance.new("UITextSizeConstraint")
	limit.MaxTextSize = 64
	limit.Parent = code

	local view = {}

	-- Call every UI tick.
	function view.update()
		local phase = state:GetAttribute("Phase")
		local c = state:GetAttribute("SurveyCode")
		local runEnded = phase == "Report" and state:GetAttribute("Result") ~= "Win"
		local show = runEnded
			and state:GetAttribute("DataSource") == "closed"
			and player:GetAttribute("NoLog") == false
			and type(c) == "string"
			and c ~= ""
		frame.Visible = show
		if show then
			code.Text = c
		end
	end

	return view
end

return SurveyCode
