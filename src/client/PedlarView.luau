--!nonstrict
-- The pedlar in the wardrobe (server: Merchant) follows you with his eyes: on this screen his head turns to the camera.

local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local MAX_TURN = math.rad(50)

local PedlarView = {}

function PedlarView.start(state: Instance)
	local head: BasePart? = nil
	local home, worn = CFrame.identity, {} -- how the head looks straight ahead; what sits on it, measured from it
	local turn = 0
	RunService.RenderStepped:Connect(function(dt)
		if state:GetAttribute("Phase") ~= "Day" then
			return
		end
		if not (head and head.Parent) then
			local model = Workspace:FindFirstChild("Merchant", true)
			head = model and model:FindFirstChild("Head")
			if not head then
				return
			end
			home, worn = head.CFrame, {}
			for _, part in head:GetChildren() do
				if part:IsA("BasePart") then
					worn[part] = home:ToObjectSpace(part.CFrame)
				end
			end
		end
		local to = home:PointToObjectSpace(Workspace.CurrentCamera.CFrame.Position)
		local want = math.clamp(math.atan2(-to.X, -to.Z), -MAX_TURN, MAX_TURN)
		turn += (want - turn) * math.min(1, dt * 3)
		local pivot = head.PivotOffset
		head.CFrame = home * pivot * CFrame.Angles(math.sin(os.clock() * 1.3) * 0.03, turn, 0) * pivot:Inverse()
		for part, offset in worn do
			part.CFrame = head.CFrame * offset
		end
	end)
end

return PedlarView
