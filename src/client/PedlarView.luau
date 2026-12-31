--!nonstrict
-- The pedlar in his room (server: Merchant) is a Roblox character without an animation: every screen poses him itself.
-- He sits, breathes, and turns his head to this screen's camera. When somebody buys (state "PedlarDeals", Economy) his
-- hand goes up and down and he nods.

local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local TorchArm = require(script.Parent:WaitForChild("TorchArm"))

local MAX_TURN, MAX_NOD = math.rad(50), math.rad(15)
local DEAL_SECONDS = 1.8

local PedlarView = {}

local function turned(x: number, y: number, z: number): CFrame
	return CFrame.Angles(0, 0, math.rad(z)) * CFrame.Angles(0, math.rad(y), 0) * CFrame.Angles(math.rad(x), 0, 0)
end

-- breath: -1 to 1. deal: how far the movement of a sale has come, 0 to 1 (1 = over).
-- Returns how each joint's outer part is turned in its inner part, and the nod (radians, down is negative).
function PedlarView.pose(breath: number, deal: number)
	local up = (1 - math.cos(deal * math.pi * 4)) / 2 -- twice up and down
	local b = breath * 1.5
	return {
		RightShoulder = turned(18 + b + 24 * up, 0, 10 + b),
		RightElbow = turned(62 + 48 * up, 6, 0),
		LeftShoulder = turned(20 + b, 0, -8 - b),
		LeftElbow = turned(62, -28, 0),
		RightHip = turned(88, 0, 8),
		LeftHip = turned(88, 0, -8),
		RightKnee = turned(-86, 0, 0),
		LeftKnee = turned(-86, 0, 0),
	}, math.rad(-18) * up
end

function PedlarView.start(state: Instance)
	local man: Instance? = nil
	local joints = {}
	local turn, nod, lookAgain, dealAt = 0, 0, 0, -math.huge
	state:GetAttributeChangedSignal("PedlarDeals"):Connect(function()
		if os.clock() - dealAt > DEAL_SECONDS then -- (one at a time)
			dealAt = os.clock()
		end
	end)
	RunService.PreSimulation:Connect(function(dt)
		if state:GetAttribute("Phase") ~= "Day" then
			return
		end
		if not (man and man.Parent and joints.Neck) then
			if os.clock() < lookAgain then
				return
			end
			lookAgain = os.clock() + 1
			local house = Workspace:FindFirstChild("NightHunterHouse")
			man = house and house:FindFirstChild("Pedlar", true)
			joints = {}
			for _, d in if man then man:GetDescendants() else {} do
				if d:IsA("AnimationConstraint") or d:IsA("Motor6D") then
					joints[d.Name] = d
				end
			end
			if not joints.Neck then
				return
			end
		end
		local breath = math.sin(os.clock() * 1.3)
		local pose, yes = PedlarView.pose(breath, math.min(1, (os.clock() - dealAt) / DEAL_SECONDS))
		for name, cf in pose do
			if joints[name] then
				TorchArm.setJoint(joints[name], cf)
			end
		end
		local chest, head = man:FindFirstChild("UpperTorso"), man:FindFirstChild("Head")
		if chest and head then
			local to = chest.CFrame:VectorToObjectSpace(Workspace.CurrentCamera.CFrame.Position - head.Position)
			local ease = math.min(1, dt * 3)
			turn += (math.clamp(math.atan2(-to.X, -to.Z), -MAX_TURN, MAX_TURN) - turn) * ease
			nod += (math.clamp(math.atan2(to.Y, math.sqrt(to.X * to.X + to.Z * to.Z)), -MAX_NOD, MAX_NOD) - nod) * ease
			TorchArm.setJoint(joints.Neck, CFrame.Angles(0, turn, 0) * CFrame.Angles(nod + yes + math.rad(breath), 0, 0))
		end
	end)
end

return PedlarView
