--!nonstrict
-- The arm that holds the flashlight points it where its owner looks, up, down and to the side, for everybody to see.
-- The arm's joints are posed here, on every client, after the walking animation and in place of it: the torch hand
-- does not swing. Your own look is read off the camera; the others' comes from the player attribute "Aim", which the
-- server fills from what each client sends (PlayerKit: checked and rate limited there).
-- In first person Roblox hides your own body; the arm with the torch is shown again while you hold it.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local RAISE = math.rad(75) -- the upper arm, from hanging down; the elbow bends the rest of the way to level
local ELBOW = math.rad(15)
local MAX_PITCH, MAX_YAW = math.rad(75), math.rad(55) -- how far an arm turns away from straight ahead
local SEND_EVERY = 0.12 -- seconds
local ARM = { "RightUpperArm", "RightLowerArm", "RightHand", "Right Arm" }
local JOINTS = { shoulder = "RightShoulder", elbow = "RightElbow", wrist = "RightWrist", whole = "Right Shoulder" } -- (whole: an R6 arm)

local TorchArm = {}

-- look: a unit vector in the space of the chest (-Z = straight ahead, +Y = up).
-- Returns how the upper arm hangs from the chest and the lower arm from the upper one.
function TorchArm.pose(look: Vector3): (CFrame, CFrame)
	local pitch = math.clamp(math.asin(math.clamp(look.Y, -1, 1)), -MAX_PITCH, MAX_PITCH)
	local yaw = math.clamp(math.atan2(-look.X, -look.Z), -MAX_YAW, MAX_YAW)
	return CFrame.Angles(0, yaw, 0) * CFrame.Angles(RAISE + pitch, 0, 0), CFrame.Angles(ELBOW, 0, 0)
end

local function jointsOf(character: Model)
	local found = {}
	for _, d in character:GetDescendants() do
		if d:IsA("AnimationConstraint") or d:IsA("Motor6D") then
			for key, name in JOINTS do
				if d.Name == name then
					found[key] = d
				end
			end
		end
	end
	return found
end

-- turn = the wanted rotation of the outer part as the inner part sees it.
function TorchArm.setJoint(joint, turn: CFrame)
	joint.Transform = joint.C0.Rotation:Inverse() * turn * joint.C1.Rotation
end

function TorchArm.start()
	local me = Players.LocalPlayer
	local remote = ReplicatedStorage:WaitForChild("NightHunterRemotes"):WaitForChild("SetAim")
	local arms = {} -- [Player] = { character, joints, look }
	local sent, sentAt = Vector3.zero, 0

	local function holding(player: Player): boolean
		return player.Character ~= nil and player.Character:FindFirstChild("Flashlight") ~= nil
			and not player:GetAttribute("Downed") and (player:GetAttribute("Hidden") or 0) == 0
	end

	Players.PlayerRemoving:Connect(function(player)
		arms[player] = nil
	end)

	RunService.PreSimulation:Connect(function(dt)
		for _, player in Players:GetPlayers() do
			local character = player.Character
			if not holding(player) then
				arms[player] = nil
				continue
			end
			local arm = arms[player]
			if not arm or arm.character ~= character then
				arm = { character = character, joints = jointsOf(character), look = nil }
				arms[player] = arm
			end
			local shoulder = arm.joints.shoulder or arm.joints.whole
			local chest = shoulder and shoulder.Part0
			if not chest then
				arms[player] = nil -- (still loading: look again next frame)
				continue
			end
			local want = if player == me then Workspace.CurrentCamera.CFrame.LookVector else player:GetAttribute("Aim")
			if typeof(want) ~= "Vector3" or want.Magnitude < 0.5 then
				want = chest.CFrame.LookVector
			end
			-- the others' look arrives a few times a second: glide between
			arm.look = if player == me or not arm.look then want else arm.look:Lerp(want, 1 - math.exp(-12 * dt))
			if arm.look.Magnitude < 0.1 then
				arm.look = want
			end
			local upper, lower = TorchArm.pose(chest.CFrame:VectorToObjectSpace(arm.look.Unit))
			if arm.joints.shoulder then
				TorchArm.setJoint(shoulder, upper)
				if arm.joints.elbow then
					TorchArm.setJoint(arm.joints.elbow, lower)
				end
				if arm.joints.wrist then
					TorchArm.setJoint(arm.joints.wrist, CFrame.identity)
				end
			else
				TorchArm.setJoint(shoulder, upper * lower) -- a straight arm
			end
		end

		if arms[me] and os.clock() - sentAt >= SEND_EVERY then
			local look = Workspace.CurrentCamera.CFrame.LookVector
			if (look - sent).Magnitude > 0.03 then
				sent, sentAt = look, os.clock()
				remote:FireServer(look)
			end
		end
	end)

	RunService.RenderStepped:Connect(function()
		local character = me.Character
		local head = character and character:FindFirstChild("Head")
		if head then
			for _, name in ARM do
				local part = character:FindFirstChild(name)
				if part and part:IsA("BasePart") then
					part.LocalTransparencyModifier = if arms[me] then 0 else head.LocalTransparencyModifier
				end
			end
		end
	end)
end

return TorchArm
