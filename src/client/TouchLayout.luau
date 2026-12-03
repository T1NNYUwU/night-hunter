--!nonstrict
-- Places the phone action buttons (ContextActionService) on a grid around the jump button, sized
-- from the buttons and the jump button the device actually has, so they stay on screen on small
-- phones too. Fixed offsets from the corner overflowed there (Galaxy A06: RUN cut off, Q off screen).
-- A slot is (column, row): columns count left from the jump button's right edge, rows count up
-- from its bottom edge, one button plus a gap per step. The jump button covers columns 0-1, rows 0-1.

local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")

local TouchLayout = {}
local slots = {} -- [actionName] = { column, row }
local GAP = 6

local function jumpButton()
	local gui = Players.LocalPlayer:FindFirstChild("PlayerGui")
	local touch = gui and gui:FindFirstChild("TouchGui")
	return touch and touch:FindFirstChild("JumpButton", true)
end

local function apply(name: string)
	local button = ContextActionService:GetButton(name)
	local jump = jumpButton()
	local slot = slots[name]
	if not (button and jump and slot and button.Parent) then
		return
	end
	local size = button.AbsoluteSize.X
	local step = math.max(size + GAP, jump.AbsoluteSize.X / 2 + 2) -- the jump button always spans two steps
	local origin = button.Parent.AbsolutePosition
	local right = jump.AbsolutePosition.X + jump.AbsoluteSize.X - origin.X
	local bottom = jump.AbsolutePosition.Y + jump.AbsoluteSize.Y - origin.Y
	button.Position = UDim2.fromOffset(right - size - slot[1] * step, bottom - size - slot[2] * step)
end

function TouchLayout.relayout()
	for name in slots do
		apply(name)
	end
end

-- Call after BindAction (the button exists only then, and only on touch devices).
function TouchLayout.place(name: string, column: number, row: number)
	slots[name] = { column, row }
	apply(name)
end

task.spawn(function()
	local gui = Players.LocalPlayer:WaitForChild("PlayerGui")
	local touch = gui:WaitForChild("TouchGui", 30)
	local jump = touch and touch:WaitForChild("TouchControlFrame", 10)
	jump = jump and jump:WaitForChild("JumpButton", 10)
	if not jump then
		return -- not a touch device
	end
	jump:GetPropertyChangedSignal("AbsolutePosition"):Connect(TouchLayout.relayout)
	jump:GetPropertyChangedSignal("AbsoluteSize"):Connect(TouchLayout.relayout)
	TouchLayout.relayout()
end)

return TouchLayout
