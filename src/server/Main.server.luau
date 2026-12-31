local ReplicatedStorage = game:GetService("ReplicatedStorage")

local HouseGraph = require(ReplicatedStorage:WaitForChild("NightHunter"):WaitForChild("HouseGraph"))
local HouseBuilder = require(script.Parent.HouseBuilder)
local HouseKit = require(script.Parent.HouseKit)
local NightCycle = require(script.Parent.NightCycle)
local DoorService = require(script.Parent.DoorService)
local Merchant = require(script.Parent.Merchant)

local graph = HouseGraph.build()
local house = HouseBuilder.ensure(graph)
house.graph = graph
NightCycle.start(house)
DoorService.start(house)
Merchant.start(house)

-- What stands in the scenes with the car: every client builds that place for itself (client/DriveSet).
local outside = Instance.new("Folder")
outside.Name = "NightHunterOutside"
for _, name in { "Car", "MansionFront", "Pine", "DeadTree", "Gate", "Road", "Verge", "Lawn", "Gravel", "GravelSide", "GravelCorner", "GravelDrive", "Pole" } do
	local model = HouseKit.libraryModel("NH_" .. name)
	if model then
		local copy = model:Clone()
		copy.Name = name
		copy.PrimaryPart = nil
		copy.WorldPivot = CFrame.identity -- (a library model lies where it was made: its foot at the world's middle)
		copy.Parent = outside
	end
end
outside.Parent = ReplicatedStorage
