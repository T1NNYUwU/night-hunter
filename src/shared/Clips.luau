--!nonstrict
-- One short sound out of a sheet (audio/make.py puts many in one file; ClipTimes.luau says where each lies).
-- While a sheet has no id in Sounds.luau nothing plays and play() returns nil, so the caller can keep its old sound.
-- Only players hear these: the hunter reacts to emitSound, never to a Sound instance.

local Workspace = game:GetService("Workspace")

local Sounds = require(script.Parent:WaitForChild("Sounds"))
local ClipTimes = require(script.Parent:WaitForChild("ClipTimes"))

local Clips = {}

function Clips.has(name: string): boolean
	return Sounds[ClipTimes[name][1]] ~= nil
end

-- parent: a part (heard from there, up to `reach` studs) or SoundService (heard by this player alone).
function Clips.play(parent: Instance, name: string, volume: number, reach: number?): Sound?
	local clip = ClipTimes[name]
	local id = Sounds[clip[1]]
	if not id then
		return nil
	end
	local s = Instance.new("Sound")
	s.Name = name
	s.SoundId = id
	s.PlaybackRegionsEnabled = true
	s.PlaybackRegion = NumberRange.new(clip[2], clip[3])
	s.Volume = volume
	s.PlaybackSpeed = 0.95 + math.random() * 0.1
	s.RollOffMode = Enum.RollOffMode.InverseTapered
	s.RollOffMinDistance = 8
	s.RollOffMaxDistance = reach or 60
	s.Parent = parent
	s:Play()
	task.delay(clip[3] - clip[2] + 1.5, s.Destroy, s) -- (some time to load, the first time)
	return s
end

-- The same at a point of the world, for a thing that is gone a moment later.
function Clips.at(position: Vector3, name: string, volume: number, reach: number?)
	if not Clips.has(name) then
		return
	end
	local spot = Instance.new("Part")
	spot.Name = "Clip"
	spot.Anchored = true
	spot.CanCollide = false
	spot.CanQuery = false
	spot.CanTouch = false
	spot.Transparency = 1
	spot.Size = Vector3.one
	spot.Position = position
	spot.Parent = Workspace
	Clips.play(spot, name, volume, reach)
	task.delay(ClipTimes[name][3] - ClipTimes[name][2] + 1.6, spot.Destroy, spot)
end

return Clips
