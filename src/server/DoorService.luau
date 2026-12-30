--!nonstrict
-- The doors of the mansion. Every doorway (HouseBuilder) has a Model "Leaf" tagged NightHunterDoor,
-- pivoting on its hinge. Shut, it blocks you; E swings it away from whoever opens it, to either side, and it
-- comes to rest square to the wall against its jamb.
--
-- The hunter pushes through any shut door in its path (the creak is your warning). Doors are scenery for
-- the AI: the graph, the belief model and the simulator are unchanged. All doors are shut again each night.

local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Sounds = require(game:GetService("ReplicatedStorage"):WaitForChild("NightHunter"):WaitForChild("Sounds"))
local Clips = require(game:GetService("ReplicatedStorage"):WaitForChild("NightHunter"):WaitForChild("Clips"))

local OPEN_ANGLE = math.rad(90)
local SWING_TIME = 0.32
local CREAK_VOLUME = 0.9
local HUNTER_REACH = 11

local DoorService = {}

local function swing(door, target: number)
	door.target = target
	if door.moving then
		return
	end
	door.moving = true
	door.slab.CanCollide = false
	if not Clips.play(door.creak.Parent, if target == 0 then "doorShut" else "doorOpen", CREAK_VOLUME, 90) then
		-- The creak clip is long: play its start only, fading out just after the door stops.
		door.creak.Volume = CREAK_VOLUME
		door.creak:Play()
	end
	door.creakId = (door.creakId or 0) + 1
	local id = door.creakId
	task.delay(SWING_TIME + 0.15, function()
		if door.creakId == id then
			local fade = TweenService:Create(door.creak, TweenInfo.new(0.2), { Volume = 0 })
			fade.Completed:Once(function()
				if door.creakId == id then
					door.creak:Stop()
				end
			end)
			fade:Play()
		end
	end)
	task.spawn(function()
		while math.abs(door.angle - door.target) > 1e-3 do
			local dt = RunService.Heartbeat:Wait()
			local step = OPEN_ANGLE * dt / SWING_TIME
			door.angle += math.clamp(door.target - door.angle, -step, step)
			door.leaf:PivotTo(door.hinge * CFrame.Angles(0, door.angle, 0))
		end
		door.moving = false
		door.slab.CanCollide = true
	end)
end

-- Swings away from `from`, the position of whoever pushes it.
local function open(door, from: Vector3)
	door.isOpen = true
	door.prompt.ActionText = "Close"
	local away = if door.hinge:PointToObjectSpace(from).Z > 0 then -1 else 1
	swing(door, away * door.side * OPEN_ANGLE) -- (the leaf reaches out along -side: a yaw of +a takes its tip toward local Z = side)
end

local function close(door)
	door.isOpen = false
	door.prompt.ActionText = "Open"
	swing(door, 0)
end

function DoorService.start(house)
	local doors = {}
	for _, leaf in CollectionService:GetTagged("NightHunterDoor") do
		local promptPart = leaf:IsDescendantOf(house.root) and leaf.Parent:FindFirstChild("DoorPrompt")
		if promptPart then
			local prompt = Instance.new("ProximityPrompt")
			prompt.ActionText = "Open"
			prompt.ObjectText = "Door"
			prompt.KeyboardKeyCode = Enum.KeyCode.E
			prompt.MaxActivationDistance = 9
			prompt.RequiresLineOfSight = false
			prompt.Parent = promptPart
			local creak = Instance.new("Sound")
			creak.Name = "Creak"
			creak.SoundId = Sounds.door
			creak.Volume = CREAK_VOLUME
			creak.RollOffMinDistance = 10
			creak.RollOffMaxDistance = 90
			creak.Parent = promptPart
			local door = {
				leaf = leaf,
				hinge = leaf:GetPivot(),
				slab = leaf:FindFirstChild("Slab"),
				side = leaf:GetAttribute("Side"),
				prompt = prompt,
				creak = creak,
				at = promptPart.Position,
				angle = 0,
				target = 0,
				isOpen = false,
				moving = false,
			}
			prompt.Triggered:Connect(function(player)
				if door.isOpen then
					close(door)
				elseif player.Character then
					open(door, player.Character:GetPivot().Position)
				end
			end)
			table.insert(doors, door)
		end
	end

	local state = Workspace:WaitForChild("NightHunterState")
	state:GetAttributeChangedSignal("Phase"):Connect(function()
		if state:GetAttribute("Phase") == "Night" then
			for _, door in doors do
				if door.isOpen then
					close(door)
				end
			end
		end
	end)

	-- Now and then at night a shut door near someone swings open on its own, and shuts again.
	task.spawn(function()
		local rng = Random.new()
		while true do
			task.wait(rng:NextNumber(80, 200))
			if state:GetAttribute("Phase") == "Night" and state:GetAttribute("Peace") ~= true then
				local near = {}
				for _, player in game:GetService("Players"):GetPlayers() do
					local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
					for _, door in doors do
						local d = root and (door.at - root.Position).Magnitude
						if d and not door.isOpen and d > 12 and d < 60 then
							table.insert(near, door)
						end
					end
				end
				local pick = near[1] and near[rng:NextInteger(1, #near)]
				if pick then
					open(pick, pick.at + pick.hinge.LookVector * (if rng:NextNumber() < 0.5 then 1 else -1))
					task.delay(6, function()
						if pick.isOpen then
							close(pick)
						end
					end)
				end
			end
		end
	end)

	task.spawn(function()
		while true do
			task.wait(0.15)
			local hunter = house.root:FindFirstChild("Hunter")
			if hunter and (state:GetAttribute("HunterMode") or "asleep") ~= "asleep" then
				local pos = hunter:GetPivot().Position
				for _, door in doors do
					local delta = door.at - pos
					if not door.isOpen and math.abs(delta.Y) < 8 and delta.Magnitude < HUNTER_REACH then
						open(door, pos)
					end
				end
			end
		end
	end)
end

return DoorService
