--!nonstrict
-- The pedlar in his room (server: Merchant) is a Roblox character without an animation: every screen poses him itself.
-- One hand offers, the other lies on his belly, he breathes, and his head turns to this screen's camera.

local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local TorchArm = require(script.Parent:WaitForChild("TorchArm"))

local MAX_TURN, MAX_NOD = math.rad(50), math.rad(15)
-- degrees: the upper arm raised forward and held out to the side; the elbow turned inwards and bent
local ARMS = { Right = { 30, 14, 8, 62 }, Left = { 34, 6, 32, 60 } }
local NAMES = { Neck = true, RightShoulder = true, RightElbow = true, LeftShoulder = true, LeftElbow = true }

local PedlarView = {}

-- Returns how the upper arm hangs from the chest and the lower arm from the upper one.
function PedlarView.arm(name: string, breath: number): (CFrame, CFrame)
	local a, side = ARMS[name], if name == "Right" then 1 else -1
	return CFrame.Angles(0, 0, math.rad(a[2] + breath) * side) * CFrame.Angles(math.rad(a[1] + breath), 0, 0),
		CFrame.Angles(0, math.rad(a[3]) * side, 0) * CFrame.Angles(math.rad(a[4]), 0, 0)
end

function PedlarView.start(state: Instance)
	local man: Instance? = nil
	local joints = {}
	local turn, nod, lookAgain = 0, 0, 0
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
				if NAMES[d.Name] and (d:IsA("AnimationConstraint") or d:IsA("Motor6D")) then
					joints[d.Name] = d
				end
			end
			if not joints.Neck then
				return
			end
		end
		local breath = math.sin(os.clock() * 1.3) * 1.5
		for name in ARMS do
			local upper, lower = PedlarView.arm(name, breath)
			if joints[name .. "Shoulder"] and joints[name .. "Elbow"] then
				TorchArm.setJoint(joints[name .. "Shoulder"], upper)
				TorchArm.setJoint(joints[name .. "Elbow"], lower)
			end
		end
		local chest, head = man:FindFirstChild("UpperTorso"), man:FindFirstChild("Head")
		if chest and head then
			local to = chest.CFrame:VectorToObjectSpace(Workspace.CurrentCamera.CFrame.Position - head.Position)
			local ease = math.min(1, dt * 3)
			turn += (math.clamp(math.atan2(-to.X, -to.Z), -MAX_TURN, MAX_TURN) - turn) * ease
			nod += (math.clamp(math.atan2(to.Y, math.sqrt(to.X * to.X + to.Z * to.Z)), -MAX_NOD, MAX_NOD) - nod) * ease
			TorchArm.setJoint(joints.Neck, CFrame.Angles(0, turn, 0) * CFrame.Angles(nod + math.rad(breath), 0, 0))
		end
	end)
end

return PedlarView
