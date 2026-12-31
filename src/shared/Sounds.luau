--!strict
-- Every sound the game plays, in one place. All are free Creator Store audio (see docs/assets.md
-- for sources). If one does not play in your place (audio privacy) or you dislike it, swap the id here.

-- Our own sounds, made by audio/make.py. Upload audio/NAME.ogg, then put its id here; while an id is nil the
-- game keeps the sound it had.
local own: { [string]: string? } = {
	menu = nil, -- music_lobby: the title now, the lobby later; it may run for ten minutes under people talking
	day = nil, -- music_day: a quiet hour, the theme half remembered
	ambience = nil, -- music_night: walking the dark house, hardly music
	stalk = nil, -- music_stalk: the hunter is near and does not know
	chase = nil, -- music_chase: it is after you
	hunterSlam = nil, -- hunter_slam: one hand comes down, in time with the walk
	hunterBreath = nil, -- hunter_breath: looped on the hunter while it sleeps or listens
	hunterScream = nil, -- hunter_scream: it has heard you
	hunterTear = nil, -- hunter_growl: it tears a hiding place open
	hunterCatch = nil, -- hunter_catch: it has you
	musicBox = nil, -- music_box: the relic of night 7 plays the theme by itself
	-- sheets of many short sounds (Clips.luau cuts them out, ClipTimes.luau says where)
	steps = nil, -- steps: feet on wood, rug, stone and stairs
	house = nil, -- house: doors, wardrobes, what settles and knocks at night
	body = nil, -- body: your own breath
	car = nil, -- car: its door, the motor starting, coming to a halt (the first and the last scene)
	carDrive = nil, -- car_drive: on the road, heard from inside, looped
	things = nil, -- things: crates, keys, relics, coins, buttons, the clock, the end of the night
}

local Sounds: { [string]: string } = {
	ambience = "rbxassetid://138890398994853", -- "Horror Cinematic Dark Scary Ambience" (DistrokidOfficial), looped at night
	heartbeat = "rbxassetid://9043365842", -- "HEARTBEAT 02 96BPM" (APM Music), louder as the hunter gets close
	hunterSteps = "rbxassetid://9114166413", -- "Dragon Footsteps 23" (Pro Sound Effects), heavy steps on the hunter
	menu = "rbxassetid://9038330682", -- "Unsure of Anything (A)" (APM Music), sparse low piano, title screen
	day = "rbxassetid://9112775414", -- "Eerie Ambience 2" (Pro Sound Effects), the uneasy quiet of the day
	chase = "rbxassetid://9042592600", -- "Time Bomb" (APM Music), comes in when the hunter is close or charging
	door = "rbxassetid://9120829478", -- "Wood Creak 1" (Pro Sound Effects), every door in the house
	creak = "rbxassetid://9114496277", -- "Floor Creaks" (Pro Sound Effects), the house settling at night
	thunder = "rbxassetid://9113169432", -- "Artillery Distant 2" (Pro Sound Effects), thunder outside
	rain = "rbxassetid://9112855242", -- "Rain On Water 2" (Pro Sound Effects), distant muffled rain, looped on rainy nights
	wind = "rbxassetid://9118747853", -- "Rumble Ambience Interior Wind Turbo Shaft 5" (Pro Sound Effects), a low howl through the house at night
	whisper = "rbxassetid://109589086076673", -- "Ghost Whisper" (Iiosakail), now and then, somewhere near you
	noiseMaker = "rbxassetid://9113087543", -- "Alarm Buzzer 2" (Pro Sound Effects), the thrown alarm clock ringing
	fuseHum = "rbxassetid://9112889082", -- "Transformer Hum 1" (Pro Sound Effects), looped on every broken fuse box
	fuseArc = "rbxassetid://9114237705", -- "Electric Arcing 6" (Pro Sound Effects), a broken fuse box spitting now and then
	fuseFixed = "rbxassetid://9119717074", -- "Switch Circuit Breaker Clicks 5" (Pro Sound Effects), the breaker thrown back in
	hearth = "rbxassetid://9112780193", -- "Fireplace Constant Burning Flame 1" (Pro Sound Effects), looped on every lit fireplace
	hunterGrowl = "rbxassetid://2184044761", -- "Monster Growl" (Freesound, ztrees1), when it charges and when it catches you
}
for name, id in own do
	Sounds[name] = id
end
return Sounds
