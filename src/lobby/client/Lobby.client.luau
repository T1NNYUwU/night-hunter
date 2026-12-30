--!nonstrict
-- The lobby on this player's own computer: the music, the radio that turns it off for them alone, the rain outside,
-- and the dark while they travel to the mansion.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")

local Sounds = require(ReplicatedStorage:WaitForChild("NightHunter"):WaitForChild("Sounds"))
local Theme = require(script.Parent:WaitForChild("Theme"))

local MUSIC, RAIN = 0.5, 0.25
local player = Players.LocalPlayer

local function loop(id: string, volume: number): Sound
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Looped = true
	s.Volume = volume
	s.Parent = SoundService
	s:Play()
	return s
end
loop(Sounds.rain, RAIN)
local music = loop(Sounds.menu, MUSIC)

local radio = workspace:WaitForChild("NightHunterLobby"):WaitForChild("Radio")
local prompt = radio:WaitForChild("Body"):WaitForChild("Toggle")
local dial = radio:WaitForChild("Dial")
local light = dial:WaitForChild("PointLight")
local on = true
prompt.Triggered:Connect(function() -- (on a client this fires for that player only)
	on = not on
	TweenService:Create(music, TweenInfo.new(0.8), { Volume = if on then MUSIC else 0 }):Play()
	dial.Material = if on then Enum.Material.Neon else Enum.Material.Glass
	dial.Color = if on then Color3.fromRGB(255, 190, 110) else Color3.fromRGB(46, 36, 28)
	light.Enabled = on
	prompt.ActionText = if on then "ปิดเพลง" else "เปิดเพลง"
end)

local gui = Instance.new("ScreenGui")
gui.Name = "NightHunterLobby"
gui.IgnoreGuiInset = true
gui.ResetOnSpawn = false
gui.Parent = player:WaitForChild("PlayerGui")
local dark = Instance.new("TextLabel")
dark.Size = UDim2.fromScale(1, 1)
dark.BackgroundColor3 = Color3.new(0, 0, 0)
dark.BackgroundTransparency = 1
dark.TextTransparency = 1
dark.BorderSizePixel = 0
dark.Font = Enum.Font.GothamMedium
dark.TextSize = 24
dark.TextColor3 = Theme.BONE
dark.Text = "กำลังไปที่คฤหาสน์"
dark.Parent = gui
local failed = Instance.new("TextLabel")
failed.AnchorPoint = Vector2.new(0.5, 0)
failed.Position = UDim2.fromScale(0.5, 0.16)
failed.Size = UDim2.new(0.9, 0, 0, 40)
failed.BackgroundTransparency = 1
failed.Font = Enum.Font.GothamMedium
failed.TextSize = 20
failed.TextWrapped = true
failed.TextColor3 = Theme.ALARM
failed.TextStrokeTransparency = 0.4
failed.Text = "ไปคฤหาสน์ไม่สำเร็จ ลองยืนบนพรมอีกครั้ง"
failed.Visible = false
failed.Parent = gui

player:GetAttributeChangedSignal("Travelling"):Connect(function()
	local away = player:GetAttribute("Travelling") == true
	TweenService:Create(dark, TweenInfo.new(if away then 0.8 else 0.4), {
		BackgroundTransparency = if away then 0 else 1,
		TextTransparency = if away then 0 else 1,
	}):Play()
end)
player:GetAttributeChangedSignal("TravelFailedAt"):Connect(function()
	local at = player:GetAttribute("TravelFailedAt")
	failed.Visible = true
	task.wait(6)
	if player:GetAttribute("TravelFailedAt") == at then
		failed.Visible = false
	end
end)
