--!nonstrict
-- The small sounds around the players, made on this client (nothing here is heard by the hunter: the server decides that).
--   steps    every player's feet: by the floor (wood, rug, stone, a creaking stair) and by how fast they go
--   breath   yours: panting when you have run yourself out, holding, letting go, the gasp when it runs out
--   things   key and relic in your hand, coins, buttons, the clock at nightfall, how the night ended

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local Workspace = game:GetService("Workspace")

local Clips = require(game:GetService("ReplicatedStorage"):WaitForChild("NightHunter"):WaitForChild("Clips"))

local Foley = {}

-- Studs between two steps and how loud they are, at a speed (Acoustics.SPEED: 6, 12, 20).
function Foley.stride(speed: number): (number, number)
	return 2.6 + 0.24 * speed, math.clamp((speed - 2) / 14, 0.08, 1) ^ 1.3 * 0.7
end

-- What a foot meets: the name and material of the part under it.
function Foley.surface(name: string, material: Enum.Material): string
	if name == "Step" then
		return "stair"
	elseif name:find("Rug") or name:find("Carpet") or material == Enum.Material.Fabric or material == Enum.Material.Carpet then
		return "rug"
	elseif material == Enum.Material.Wood or material == Enum.Material.WoodPlanks then
		return "wood"
	end
	return "stone"
end

function Foley.start(state: Instance, player: Player)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local walked = {} -- [Player] = { pos, distance since the last step, the clip it was }

	local function footsteps(p: Player)
		local character = p.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if not root or (p:GetAttribute("Hidden") or 0) ~= 0 or p:GetAttribute("Downed") then
			walked[p] = nil
			return
		end
		local engine = root:FindFirstChild("Running")
		if engine and engine:IsA("Sound") and engine.Volume > 0 then
			engine.Volume = 0 -- Roblox's own footsteps
		end
		local w = walked[p]
		if not w then
			walked[p] = { pos = root.Position, d = 0, last = 0 }
			return
		end
		local move = root.Position - w.pos
		w.pos = root.Position
		if move.Magnitude > 12 then
			return -- (put somewhere else)
		end
		w.d += Vector3.new(move.X, 0, move.Z).Magnitude
		local v = root.AssemblyLinearVelocity
		local speed = Vector3.new(v.X, 0, v.Z).Magnitude
		local stride, volume = Foley.stride(speed)
		if speed < 1 or w.d < stride then
			return
		end
		w.d = 0
		params.FilterDescendantsInstances = { character }
		local floor = Workspace:Raycast(root.Position, Vector3.new(0, -4.5, 0), params)
		if floor then
			local i = math.random(1, 3)
			w.last = if i >= w.last then i + 1 else i -- (never the same one twice)
			Clips.play(root, Foley.surface(floor.Instance.Name, floor.Material) .. w.last, if p == player then volume * 0.6 else volume, 45)
		end
	end
	if Clips.has("wood1") then
		RunService.Heartbeat:Connect(function()
			for _, p in Players:GetPlayers() do
				footsteps(p)
			end
		end)
		Players.PlayerRemoving:Connect(function(p)
			walked[p] = nil
		end)
	end

	local function here(name: string, volume: number)
		Clips.play(SoundService, name, volume)
	end
	local function on(source: Instance, attribute: string, fn: (any, any) -> ())
		local was = source:GetAttribute(attribute)
		source:GetAttributeChangedSignal(attribute):Connect(function()
			local before = was
			was = source:GetAttribute(attribute)
			fn(was, before)
		end)
	end

	task.spawn(function()
		local spent, i = false, 1
		while true do
			local stamina = player:GetAttribute("Stamina") or 1
			spent = stamina < 0.2 or (spent and stamina < 0.6)
			if spent and player:GetAttribute("HoldingBreath") ~= true then
				here("pant" .. i, 0.5 * (1 - stamina))
				i = 3 - i
			end
			task.wait(1.1)
		end
	end)
	on(player, "HoldingBreath", function(holding, was)
		if holding then
			here("holdIn", 0.5)
		elseif was then
			here(if (player:GetAttribute("Breath") or 1) <= 0.05 then "gasp" else "letGo", 0.6)
		end
	end)
	on(player, "HasKey", function(has)
		if has then
			here("key", 0.7)
		end
	end)
	on(player, "Relics", function(count, was)
		if (count or 0) > (was or 0) then
			here("relicTake", 0.7)
		end
	end)
	on(player, "Coins", function(coins, was)
		if was and (coins or 0) > was then
			here("coin", 0.35)
		end
	end)
	on(state, "Phase", function(phase, was)
		if phase == "Night" then
			here("bell", 0.6)
		elseif phase == "Report" and was == "Night" then
			task.defer(function() -- (the result arrives with the phase)
				here(if state:GetAttribute("Result") == "Fail" then "fail" else "win", 0.7)
			end)
		end
	end)

	local function button(d: Instance)
		if d:IsA("GuiButton") then
			d.Activated:Connect(function()
				here("press", 0.4)
			end)
		end
	end
	local gui = player:WaitForChild("PlayerGui")
	gui.DescendantAdded:Connect(button)
	for _, d in gui:GetDescendants() do
		button(d)
	end
end

return Foley
