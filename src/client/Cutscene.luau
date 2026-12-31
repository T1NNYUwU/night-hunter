--!nonstrict
-- Shows the scenes of Story.luau: the camera, two black bars, a line of text, and the way to skip.
-- "Story" phase (before night 1, after night 7): the server keeps the time and ends it, early if everybody who watches
-- has asked to. After a lost night the short "caught" scene runs behind the result; that one you leave on your own.

local ContextActionService = game:GetService("ContextActionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("NightHunter")
local Story = require(Shared:WaitForChild("Story"))
local HouseGraph = require(Shared:WaitForChild("HouseGraph"))
local Sounds = require(Shared:WaitForChild("Sounds"))
local Clips = require(Shared:WaitForChild("Clips"))
local Theme = require(script.Parent:WaitForChild("Theme"))
local DriveSet = require(script.Parent:WaitForChild("DriveSet"))

local PAINTING_ROOMS = { 16, 17, 10 } -- the master's own room first, then the gallery

local Cutscene = {}

-- The farthest clear place (up to `far` studs) from which `point` can be seen, trying the side it faces first.
local function viewOf(point: Vector3, facing: Vector3, far: number, ignore: { Instance }): Vector3
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = ignore
	local flat = Vector3.new(facing.X, 0, facing.Z)
	flat = if flat.Magnitude > 0.1 then flat.Unit else Vector3.zAxis
	local best, bestRoom = point + flat * 2, 0
	for _, turn in { 0, 30, -30, 60, -60, 100, -100, 150 } do
		local dir = (CFrame.Angles(0, math.rad(turn), 0) * flat + Vector3.new(0, 0.12, 0)).Unit
		local hit = Workspace:Raycast(point, dir * far, params)
		local room = if hit then hit.Distance - 0.7 else far
		if room >= far * 0.8 then
			return point + dir * room
		elseif room > bestRoom then
			best, bestRoom = point + dir * room, room
		end
	end
	return best
end

local function findPainting(house: Instance, origin: Vector3): Model?
	local found = {}
	for _, d in house:GetDescendants() do
		if d:IsA("Model") and d.Name:lower():find("painting", 1, true) then
			local room = HouseGraph.roomAt(d:GetPivot().Position - origin)
			if room then
				found[room] = found[room] or d
			end
		end
	end
	for _, room in PAINTING_ROOMS do
		if found[room] then
			return found[room]
		end
	end
	local _, any = next(found)
	return any
end

function Cutscene.mount(gui: ScreenGui, state: Instance, player: Player, remotes: Instance)
	local frame = Instance.new("Frame")
	frame.Name = "Cutscene"
	frame.Size = UDim2.fromScale(1, 1)
	frame.BackgroundColor3 = Color3.new(0, 0, 0)
	frame.BorderSizePixel = 0
	frame.Visible = false
	frame.ZIndex = 14
	frame.Parent = gui
	for _, y in { 0, 1 } do
		local bar = Instance.new("Frame")
		bar.Size = UDim2.fromScale(1, 0.13)
		bar.AnchorPoint = Vector2.new(0, y)
		bar.Position = UDim2.fromScale(0, y)
		bar.BackgroundColor3 = Color3.new(0, 0, 0)
		bar.BorderSizePixel = 0
		bar.ZIndex = 15
		bar.Parent = frame
	end
	local words = Instance.new("TextLabel")
	words.BackgroundTransparency = 1
	words.AnchorPoint = Vector2.new(0.5, 0.5)
	words.Position = UDim2.fromScale(0.5, 0.79)
	words.Size = UDim2.fromScale(0.8, 0.12)
	words.Font = Enum.Font.GothamMedium
	words.TextSize = 24
	words.TextWrapped = true
	words.TextColor3 = Theme.BONE
	words.TextStrokeTransparency = 0.5
	words.ZIndex = 16
	words.Parent = frame
	local skip = Instance.new("TextButton")
	skip.BackgroundTransparency = 1
	skip.AnchorPoint = Vector2.new(1, 0.5)
	skip.Position = UDim2.new(1, -28, 0.935, 0)
	skip.Size = UDim2.fromOffset(240, 44)
	skip.Font = Enum.Font.Gotham
	skip.TextSize = 16
	skip.TextColor3 = Theme.ASH
	skip.TextXAlignment = Enum.TextXAlignment.Right
	skip.Modal = true
	skip.ZIndex = 16
	skip.Parent = frame

	local tune: Sound? = nil
	local scene: string? = nil -- the one on screen
	local dismissed: number? = nil -- PhaseEndsAt of the "caught" scene you left
	local asked = false
	local places = {} -- [shot] = { from eye, from look, to eye, to look }
	local outside = nil -- the road and the car, while a scene shows them

	local function askSkip()
		if scene == "caught" then
			dismissed = state:GetAttribute("PhaseEndsAt")
		elseif scene and not asked then
			asked = true
			remotes:WaitForChild("SkipScene"):FireServer()
		end
	end
	skip.Activated:Connect(askSkip)

	local function controls(on: boolean)
		task.spawn(pcall, function()
			local module = require(player.PlayerScripts:WaitForChild("PlayerModule")):GetControls()
			if on then
				module:Enable()
			else
				module:Disable()
			end
		end)
	end

	-- Where a shot's camera goes, in the world. nil = nothing to show (black, with its text).
	local function placeOf(shot)
		local house = Workspace:FindFirstChild("NightHunterHouse")
		local origin = house and house:GetAttribute("Origin")
		if not origin then
			return nil
		end
		if shot.outside then
			return nil -- (DriveSet)
		elseif shot.at then
			local target = if shot.at == "hunter" then house:FindFirstChild("Hunter") else findPainting(house, origin)
			if not target then
				return nil
			end
			local pivot = target:GetPivot()
			local look = if shot.at == "hunter" then pivot.Position + Vector3.new(0, 2.5, 0) else target:GetBoundingBox().Position
			local eye = viewOf(look, pivot.LookVector, if shot.at == "hunter" then 11 else 8, { target, player.Character })
			return { eye, look, eye:Lerp(look, 0.25), look }
		elseif shot.from then
			local up = origin + Vector3.new(0, shot.level * HouseGraph.LEVEL_HEIGHT, 0)
			return { up + shot.from[1], up + shot.from[2], up + shot.to[1], up + shot.to[2] }
		end
		return nil
	end

	-- The front door slams by itself. Only on this screen: on the server it is shut all along.
	local leaves = {} -- [leaf] = where it stands when shut
	local slammed = false

	local function swingDoor(angle: number)
		if next(leaves) == nil then
			local house = Workspace:FindFirstChild("NightHunterHouse")
			local door = house and house:FindFirstChild("FrontDoor", true)
			for _, name in { "LeafL", "LeafR" } do
				local leaf = door and door:FindFirstChild(name)
				if leaf then
					leaves[leaf] = leaf:GetPivot()
				end
			end
		end
		for leaf, home in leaves do
			leaf:PivotTo(home * CFrame.Angles(0, math.rad(if leaf.Name == "LeafL" then -angle else angle), 0))
		end
		if angle == 0 and not slammed then
			slammed = true
			if not Clips.play(SoundService, "doorShut", 1) then
				local bang = Instance.new("Sound")
				bang.SoundId = Sounds.door
				bang.PlayOnRemove = true
				bang.Parent = SoundService
				bang:Destroy()
			end
		end
	end

	local function finish()
		for leaf, home in leaves do
			leaf:PivotTo(home) -- (skipped halfway)
		end
		table.clear(leaves)
		scene = nil
		if outside then
			outside.destroy()
			outside = nil
		end
		frame.Visible = false
		ContextActionService:UnbindAction("NightHunterSkip")
		controls(true)
		if tune then
			tune:Destroy()
			tune = nil
		end
		local camera = Workspace.CurrentCamera
		camera.CameraType = Enum.CameraType.Custom
		camera.FieldOfView = 70
		local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
		if humanoid then
			camera.CameraSubject = humanoid
		end
	end

	local function begin(name: string)
		scene, asked, slammed = name, false, false
		table.clear(places)
		frame.Visible = true
		controls(false)
		for _, shot in Story.SCENES[name] do
			if shot.outside then
				outside = DriveSet.new()
				break
			end
		end
		ContextActionService:BindActionAtPriority("NightHunterSkip", function(_, inputState)
			if inputState == Enum.UserInputState.Begin then
				askSkip()
			end
			return Enum.ContextActionResult.Sink
		end, false, 3000, Enum.KeyCode.Space, Enum.KeyCode.ButtonA)
		-- its own track, as long as the scene; without one, the music box for the way out
		local track = if name == "intro" then Sounds.sceneIntro elseif name == "escaped" then Sounds.sceneEscaped else nil
		local id = track or (name == "escaped" and Sounds.musicBox)
		if id and state:GetAttribute("Peace") ~= true then
			tune = Instance.new("Sound")
			tune.SoundId = id
			tune.Volume = if track then 1 else 0.7
			tune.Looped = not track
			tune.Parent = SoundService
			tune:Play()
		end
	end

	-- What should be on the screen now, if anything.
	local function wanted(titleOpen: boolean): string?
		local phase = state:GetAttribute("Phase")
		if titleOpen then
			return nil
		elseif phase == "Story" then
			return state:GetAttribute("Scene")
		elseif phase == "Report" and state:GetAttribute("Result") == "Fail" and dismissed ~= state:GetAttribute("PhaseEndsAt") then
			return "caught"
		end
		return nil
	end

	local cutscene = {}

	function cutscene.isOpen(): boolean
		return scene ~= nil
	end

	-- After every other camera script of the frame.
	function cutscene.start(titleIsOpen: () -> boolean)
		RunService:BindToRenderStep("NightHunterCutscene", Enum.RenderPriority.Camera.Value + 4, function()
			local want = wanted(titleIsOpen())
			if want ~= scene then
				if scene then
					finish()
				end
				if want and Story.SCENES[want] then
					begin(want)
				end
			end
			if not scene then
				return
			end
			local t = Story.length(scene) - ((state:GetAttribute("PhaseEndsAt") or 0) - Workspace:GetServerTimeNow())
			local index, along, dark = Story.at(scene, t)
			local shot = Story.SCENES[scene][index]
			if places[index] == nil then
				places[index] = placeOf(shot) or false
			end
			if shot.door == "slam" then
				swingDoor(Story.doorAngle(along))
			end
			local place = places[index]
			local view, fog = nil, 0
			if outside then
				view, fog = outside.update(shot, along)
			end
			if place then
				local ease = along * along * (3 - 2 * along)
				view = CFrame.lookAt(place[1]:Lerp(place[3], ease), place[2]:Lerp(place[4], ease))
			end
			if view then
				local camera = Workspace.CurrentCamera
				camera.CameraType = Enum.CameraType.Scriptable
				camera.CFrame = view
				camera.Focus = view
				camera.FieldOfView = 55
			end
			-- black between the shots; in the thickest fog the whole picture goes grey
			local grey = math.clamp((fog - 0.7) / 0.3, 0, 1)
			frame.BackgroundColor3 = DriveSet.FOG:Lerp(Color3.new(), if grey > 0 then dark else 1)
			frame.BackgroundTransparency = if view then 1 - math.max(dark, grey) else 0
			words.Text = if shot.outside and view then "" else shot.text -- (the drive tells itself)
			if tune and not tune.Looped and tune.IsLoaded and t < tune.TimeLength and math.abs(tune.TimePosition - t) > 0.3 then
				tune.TimePosition = math.max(0, t) -- (loaded late, or came in late)
			end
			words.Position = UDim2.fromScale(0.5, if scene == "caught" then 0.58 elseif view then 0.79 else 0.5) -- (after a lost night the survey code stands at the foot)
			words.TextTransparency = 1 - math.clamp(math.min(along, 1 - along) * shot.seconds / 0.6, 0, 1)
			words.TextStrokeTransparency = 0.5 + 0.5 * words.TextTransparency
			local need = state:GetAttribute("SceneNeed") or 1
			skip.Text = if asked and need > 1 then ("รอเพื่อน %d/%d"):format(state:GetAttribute("SceneSkips") or 0, need)
				elseif UserInputService.PreferredInput == Enum.PreferredInput.Touch then "แตะที่นี่เพื่อข้าม"
				elseif UserInputService.PreferredInput == Enum.PreferredInput.Gamepad then "กด A เพื่อข้าม"
				else "กด SPACE เพื่อข้าม"
		end)
	end

	return cutscene
end

return Cutscene
