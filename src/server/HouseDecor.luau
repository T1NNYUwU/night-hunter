--!nonstrict
-- The mansion SHELL's finish: everything that makes a bare box of walls look like an old, haunted
-- house. One Model per room inside the house's "Shell" folder:
--   walls     damask wallpaper (Victorian textures) over dark panelled wainscot, chair rail, crown
--             moulding; stone rooms get masonry with pilasters
--   decay     torn wallpaper, water stains running down from the ceiling, claw scratches, grime
--             smears (placed by a fixed seed per wall, so every rebuild looks the same)
--   windows   tall windows with tattered curtains, some boarded up, a cold moonbeam in each room
--   ceiling   dark beams; a pendant lamp or chandelier; candle sconces that flicker; cobwebs
--   air       drifting dust that only shows where light falls on it (your flashlight beam)
--   hall      the front door, the lion's head with its four stands, words scrawled on the wall
--
-- Furniture is NOT here: it lives in Workspace.NightHunterHouse.Furniture (see Furniture.luau), one
-- independent Model per piece, so it can be moved or swapped in Studio and survives a rebuild of the
-- shell. Walls, floors, ceilings, stairs and doors are built by HouseBuilder from HouseGeometry.
--
-- Coordinates in here are house-local studs (add `origin` for the world).

local CollectionService = game:GetService("CollectionService")

local HouseGraph = require(game:GetService("ReplicatedStorage"):WaitForChild("NightHunter"):WaitForChild("HouseGraph"))
local HouseKit = require(script.Parent.HouseKit)
local Geometry = require(script.Parent.HouseGeometry)

local box, light = HouseKit.box, HouseKit.light
local WOOD_DARK, WOOD, WOOD_LIGHT = HouseKit.WOOD_DARK, HouseKit.WOOD, HouseKit.WOOD_LIGHT
local DIRTY_WHITE, WARM_LIGHT, MOON_LIGHT = HouseKit.DIRTY_WHITE, HouseKit.WARM_LIGHT, HouseKit.MOON_LIGHT
local V = Vector3.new
local CLEAR = HouseGraph.CLEAR
local LEVEL = HouseGraph.LEVEL_HEIGHT

local HouseDecor = {}
HouseDecor.VERSION = 51 -- bump when the shell finish changes, so a saved shell gets rebuilt

-- Where the last night's relics go. Local to the house.
HouseDecor.LION_POS = V(0, 6.4, 26.75) -- the lion's head on the wall under the landing
HouseDecor.SOCKETS = 4

-- Victorian damask wallpapers (textures from ValyziaFortens' "No-Blox Revolution" set, see docs/assets.md).
local PAPER = {
	blue = "rbxassetid://4871615427",
	pink = "rbxassetid://4871616234",
	green = "rbxassetid://4871637380",
	maroon = "rbxassetid://4871614772",
	grey = "rbxassetid://4871614264",
	floral = "rbxassetid://4871613662",
}

-- Room themes, by room id. Paper rooms: `paper` texture tinted by `tint` (darker = older). `stone` rooms
-- have masonry (`wallMat`) and pilasters instead.
-- Every room has its panelling (or tiles) up to the same line, with a rail on top.
local WAINSCOT = 3
local RAIL_TOP = WAINSCOT + 0.35
local SAND = Enum.Material.Sandstone
HouseDecor.THEMES = {
	[1] = { name = "Entrance Hall", paper = PAPER.green, tint = Color3.fromRGB(70, 84, 74), floor = Color3.fromRGB(148, 138, 122), floorMat = Enum.Material.Marble },
	[2] = { name = "Library", paper = PAPER.green, tint = Color3.fromRGB(120, 130, 118), floor = WOOD, floorMat = Enum.Material.WoodPlanks },
	[3] = { name = "Dining Room", paper = PAPER.maroon, tint = Color3.fromRGB(150, 128, 128), floor = WOOD, floorMat = Enum.Material.WoodPlanks },
	[4] = { name = "Study", paper = PAPER.grey, tint = Color3.fromRGB(120, 108, 96), floor = WOOD, floorMat = Enum.Material.WoodPlanks },
	[5] = { name = "Ballroom", paper = PAPER.floral, tint = Color3.fromRGB(130, 112, 96), floor = Color3.fromRGB(58, 38, 30), floorMat = Enum.Material.WoodPlanks },
	[6] = { name = "Kitchen", stone = true, wall = Color3.fromRGB(150, 146, 128), wallMat = Enum.Material.CeramicTiles, floor = Color3.fromRGB(110, 108, 100), floorMat = Enum.Material.Slate },
	[7] = { name = "Conservatory", stone = true, wall = Color3.fromRGB(70, 84, 78), wallMat = Enum.Material.Glass, floor = Color3.fromRGB(96, 96, 92), floorMat = Enum.Material.Marble },
	[8] = { name = "Servants' Hall", paper = PAPER.grey, tint = Color3.fromRGB(124, 116, 100), floor = WOOD, floorMat = Enum.Material.WoodPlanks },
	[9] = { name = "Main Corridor", paper = PAPER.maroon, tint = Color3.fromRGB(120, 100, 100), floor = WOOD_DARK, floorMat = Enum.Material.WoodPlanks },
	[10] = { name = "Landing", paper = PAPER.green, tint = Color3.fromRGB(70, 84, 74), floor = Color3.fromRGB(58, 30, 26), floorMat = Enum.Material.WoodPlanks },
	[11] = { name = "Upper Corridor", paper = PAPER.grey, tint = Color3.fromRGB(110, 106, 110), floor = WOOD_DARK, floorMat = Enum.Material.WoodPlanks },
	[12] = { name = "Nursery", paper = PAPER.pink, tint = Color3.fromRGB(150, 128, 130), floor = WOOD_LIGHT, floorMat = Enum.Material.WoodPlanks },
	[13] = { name = "Lady's Bedroom", paper = PAPER.floral, tint = Color3.fromRGB(128, 110, 100), floor = WOOD, floorMat = Enum.Material.WoodPlanks },
	[14] = { name = "Bathroom", stone = true, wall = Color3.fromRGB(112, 132, 124), wallMat = Enum.Material.CeramicTiles, floor = Color3.fromRGB(150, 152, 148), floorMat = Enum.Material.Marble },
	[15] = { name = "Guest Bedroom", paper = PAPER.green, tint = Color3.fromRGB(112, 120, 116), floor = WOOD_LIGHT, floorMat = Enum.Material.WoodPlanks },
	[16] = { name = "Master Bedroom", paper = PAPER.blue, tint = Color3.fromRGB(104, 110, 132), floor = WOOD, floorMat = Enum.Material.WoodPlanks },
	[17] = { name = "Portrait Gallery", paper = PAPER.maroon, tint = Color3.fromRGB(120, 100, 104), floor = WOOD_DARK, floorMat = Enum.Material.WoodPlanks },
	[18] = { name = "Maid's Room", paper = PAPER.grey, tint = Color3.fromRGB(116, 112, 104), floor = WOOD_LIGHT, floorMat = Enum.Material.WoodPlanks },
	[19] = { name = "Service Tunnel", stone = true, wall = Color3.fromRGB(74, 58, 50), wallMat = Enum.Material.Brick, floor = Color3.fromRGB(60, 58, 56), floorMat = Enum.Material.Concrete },
	[20] = { name = "Boiler Room", stone = true, wall = Color3.fromRGB(70, 66, 64), wallMat = Enum.Material.Concrete, floor = Color3.fromRGB(62, 60, 58), floorMat = Enum.Material.Concrete },
	[21] = { name = "Cellar", stone = true, wall = Color3.fromRGB(88, 62, 52), wallMat = Enum.Material.Brick, floor = Color3.fromRGB(70, 66, 62), floorMat = Enum.Material.Cobblestone },
	[22] = { name = "Laundry", stone = true, wall = Color3.fromRGB(96, 100, 104), wallMat = Enum.Material.Plaster, floor = Color3.fromRGB(78, 80, 82), floorMat = Enum.Material.Slate },
	[23] = { name = "Catacombs", stone = true, wall = Color3.fromRGB(58, 54, 50), wallMat = Enum.Material.Cobblestone, floor = Color3.fromRGB(48, 46, 44), floorMat = Enum.Material.Basalt },
	[24] = { name = "Crypt", stone = true, wall = Color3.fromRGB(64, 64, 68), wallMat = Enum.Material.Cobblestone, floor = Color3.fromRGB(56, 56, 60), floorMat = Enum.Material.Slate },
	[25] = { name = "Cold Storage", stone = true, wall = Color3.fromRGB(78, 88, 92), wallMat = Enum.Material.Slate, floor = Color3.fromRGB(70, 78, 82), floorMat = Enum.Material.Slate },
}

-- docs/theme.md: every room in the same aged, dark, desaturated palette as the hall.
do
	local function age(c: Color3, darken: number): Color3
		local h, sat, v = c:ToHSV()
		return Color3.fromHSV(h, sat * 0.7, v * darken)
	end
	for id, theme in HouseDecor.THEMES do
		if id ~= 1 and id ~= 10 then
			if theme.tint then
				theme.tint = age(theme.tint, 0.72)
			end
			if theme.wall then
				theme.wall = age(theme.wall, 0.78)
			end
			if theme.floor then
				theme.floor = age(theme.floor, 0.8)
			end
		end
	end
end

-- Rooms whose ceiling light still works. Everywhere else the bulb is dead: candles, moonlight and your
-- flashlight are all there is, and the dark between them is where the fear lives.
local LIT_ROOMS = setmetatable({}, { __index = function() return true end }) -- (every lamp works: the gloom comes from their low brightness and the cold grade)
-- Lights that flicker (picked by hand so the house has a rhythm, not noise).
local FLICKER_ROOMS = { [6] = true, [11] = true, [17] = true, [19] = true, [20] = true, [22] = true }
-- Rooms lit by a chandelier instead of a pendant lamp.
local CHANDELIER_ROOMS = { [10] = true, [3] = true, [5] = true, [16] = true, [17] = true }
-- Windows that are boarded up (by room): the rest have curtains.
local BOARDED = { [4] = true, [6] = true, [12] = true, [18] = true }

local PLASTER = Color3.fromRGB(84, 76, 66)
local GRIME = Color3.fromRGB(26, 20, 16)

-- The NormalId of a part's face that points in direction `dir` (+1/-1) across a wall.
local function faceId(axisX: boolean, dir: number): Enum.NormalId
	if axisX then
		return if dir > 0 then Enum.NormalId.Back else Enum.NormalId.Front
	end
	return if dir > 0 then Enum.NormalId.Right else Enum.NormalId.Left
end

-- Top of the mouldings that stand out from a room's walls (chair rail, tile band): pictures hang above this.
function HouseDecor.railTop(roomId: number): number
	local theme = HouseDecor.THEMES[roomId]
	if theme.stone then
		return if theme.wallMat == Enum.Material.CeramicTiles then RAIL_TOP else 0
	end
	return RAIL_TOP
end

---------------------------------------------------------------- walls

-- One face of a wall segment, seen from inside `room`: wallpaper or masonry, panelling, mouldings, and
-- a few marks of what happened here.
local function finishFace(m, origin, seg, room, theme)
	local dir = Geometry.faceDir(seg, room.id)
	local face = seg.line + dir * 0.5
	local y0 = seg.floorY
	local rng = Random.new(room.id * 1000 + math.floor(seg.lo * 7 + seg.line * 13))

	-- A box flat against the wall: from..to along it, yBottom..yTop up, `depth` out from the face.
	local function strip(name, from, to, yBottom, yTop, depth, color, material, out)
		local len, h = to - from, yTop - yBottom
		if len <= 0.05 or h <= 0.05 then
			return nil
		end
		len += depth * 0.5 -- (what stands out further also ends further: no two end faces in one plane, they would flicker)
		local mid, offset = (from + to) / 2, face + dir * ((out or 0) + depth / 2)
		local size = if seg.axisX then V(len, h, depth) else V(depth, h, len)
		local pos = if seg.axisX then V(mid, yBottom + h / 2, offset) else V(offset, yBottom + h / 2, mid)
		return box(m, name, size, CFrame.new(origin + pos), color, material, false)
	end
	local function paperSpan(from, to, yFrom)
		local top = y0 + CLEAR
		local wain = WAINSCOT
		local paper = strip("Wallpaper", from, to, math.max(y0 + wain, yFrom), top - 0.9, 0.1, theme.tint, Enum.Material.SmoothPlastic)
		if paper then
			local tex = Instance.new("Texture")
			tex.Texture = theme.paper
			tex.Face = faceId(seg.axisX, dir)
			tex.StudsPerTileU = 6
			tex.StudsPerTileV = 6
			tex.Color3 = theme.tint:Lerp(Color3.new(1, 1, 1), 0.3) -- (the pattern a step lighter than the room's tone, or it drowns)
			tex.Parent = paper
		end
		strip("Cornice", from, to, top - 0.9, top, 0.35, WOOD_DARK, Enum.Material.Wood)
		strip("CorniceStep", from, to, top - 1.25, top - 0.9, 0.2, WOOD, Enum.Material.Wood)
		if yFrom > y0 + wain then
			return
		end
		strip("Wainscot", from, to, y0, y0 + wain, 0.25, WOOD_DARK, Enum.Material.Wood)
		strip("ChairRail", from, to, y0 + wain, y0 + wain + 0.35, 0.45, WOOD, Enum.Material.Wood)
		strip("Skirting", from, to, y0, y0 + 0.7, 0.4, Color3.fromRGB(34, 24, 18), Enum.Material.Wood)
		-- raised panels between stiles
		local bays = math.max(1, math.floor((to - from) / 3.6))
		local bay = (to - from) / bays
		for i = 0, bays - 1 do
			local a = from + i * bay
			strip("Panel", a + 0.45, a + bay - 0.45, y0 + 1.05, y0 + wain - 0.4, 0.1, Color3.fromRGB(48, 32, 24), Enum.Material.Wood, 0.25)
		end
	end

	local function stoneSpan(from, to, yFrom)
		strip("Masonry", from, to, math.max(y0, yFrom), y0 + CLEAR, 0.1, theme.wall, theme.wallMat)
		if yFrom > y0 then
			return
		end
		strip("Plinth", from, to, y0, y0 + 0.8, 0.35, theme.wall:Lerp(Color3.new(0, 0, 0), 0.35), theme.wallMat)
		if theme.wallMat == Enum.Material.CeramicTiles then
			strip("TileDado", from, to, y0 + 0.8, y0 + WAINSCOT, 0.16, theme.wall:Lerp(Color3.new(0, 0, 0), 0.4), theme.wallMat)
			strip("TileBand", from, to, y0 + WAINSCOT, y0 + RAIL_TOP, 0.24, Color3.fromRGB(24, 26, 26), theme.wallMat)
			strip("TileBand", from, to, y0 + CLEAR - 1.2, y0 + CLEAR - 0.8, 0.2, Color3.fromRGB(24, 26, 26), theme.wallMat)
		end
		-- pilasters every ~10 studs (not at the very ends, where the corners are)
		local count = if room.level < 0 then math.floor((to - from) / 10) else 0 -- (above ground the windows stand there)
		for i = 1, count do
			local at = from + i * (to - from) / (count + 1)
			strip("Pilaster", at - 0.8, at + 0.8, y0, y0 + CLEAR, 0.55, theme.wall:Lerp(Color3.new(0, 0, 0), 0.15), theme.wallMat)
			strip("PilasterCap", at - 1.1, at + 1.1, y0 + CLEAR - 1.06, y0 + CLEAR, 0.75, theme.wall:Lerp(Color3.new(0, 0, 0), 0.25), theme.wallMat)
		end
	end

	local function span(from, to, yFrom)
		if theme.stone then
			stoneSpan(from, to, yFrom)
		else
			paperSpan(from, to, yFrom)
		end
	end

	if seg.doorAt then
		local w, h = Geometry.doorSize(seg)
		span(seg.lo, seg.doorAt - w / 2 - 1, y0) -- (the door frame stands in the last stud)
		span(seg.doorAt + w / 2 + 1, seg.hi, y0)
		span(seg.doorAt - w / 2 - 1, seg.doorAt + w / 2 + 1, y0 + h + 1.4) -- above the doorway
	else
		span(seg.lo, seg.hi, y0)
	end
end

-- Tall windows on an outer wall (one per ~14 studs): frame, panes, sill, and tattered curtains, or
-- planks nailed across. The first window of a room lets in a faint cold moonbeam.
local WINDOW_HALF = 5.2 -- half the width of a window with its curtains and valance

-- The parts of [lo, hi] not covered by `taken` ({ from, to } pairs).
local function freeSpans(lo: number, hi: number, taken)
	table.sort(taken, function(a, b)
		return a[1] < b[1]
	end)
	local out, cursor = {}, lo
	for _, t in taken do
		if t[1] > cursor then
			table.insert(out, { cursor, math.min(t[1], hi) })
		end
		cursor = math.max(cursor, t[2])
	end
	if cursor < hi then
		table.insert(out, { cursor, hi })
	end
	return out
end

local function windowsOn(parent, origin, seg, room, theme, withMoon: boolean, taken)
	local dir = Geometry.faceDir(seg, room.id)
	local big = room.id == 10 -- the landing's great window over the front door
	local look = V(if seg.axisX then 0 else dir, 0, if seg.axisX then dir else 0)
	local rng = Random.new(room.id * 77 + math.floor(seg.lo))
	local places = {}
	if big then
		places[1] = (seg.lo + seg.hi) / 2
	else
		for _, span in freeSpans(seg.lo + 0.6, seg.hi - 0.6, taken) do
			local len = span[2] - span[1]
			if len >= WINDOW_HALF * 2 then
				local n = math.max(1, math.floor(len / 14))
				for i = 1, n do
					table.insert(places, span[1] + i * len / (n + 1))
				end
			end
		end
	end
	for i, along in places do
		local m = Instance.new("Model")
		m.Name = "Window"
		m.Parent = parent
		local w, h = if big then 9 else 5, 5.6
		local y = seg.floorY + 5.1 + h / 2 -- the sill sits on top of the chair rail, nothing crosses the glass
		local face = seg.line + dir * 0.85
		local pos = origin + (if seg.axisX then V(along, y, face) else V(face, y, along))
		local function at(x, yy, out)
			local base = CFrame.lookAt(pos + look * out, pos + look * (out + 1))
			return base * CFrame.new(x, yy, 0)
		end
		-- the pane is a plain part (it glows, flashes with the lightning and holds the moonbeam) behind the sculpted sash
		local glass = box(m, "WindowGlass", V(w, h, 0.1), at(0, 0, -0.15), Color3.fromRGB(16, 22, 44), Enum.Material.Neon, false)
		HouseKit.structure(m, if big then "WindowLarge" else "Window", at(0, 0, 0))
		if BOARDED[room.id] or (not theme.stone and rng:NextNumber() < 0.2) then
			HouseKit.structure(m, "WindowBoards", at(0, 0, 0.66), V((w + 1.5) / 6.5, 1, 1))
		elseif not theme.stone or big then
			-- hung from the ceiling to the floor: the rod grows with the window, the two curtains stand at its edges
			local before = #m:GetChildren()
			HouseKit.structure(m, "Curtain", at(0, seg.floorY - y, 0.61))
			for i, p in m:GetChildren() do
				if i <= before then
					continue
				elseif p.Name == "Rod" then
					p.Size *= V((w + 5) / 10, 1, 1)
				else
					p.CFrame *= CFrame.new((w - 5) / 2 * (if p.Name == "CurtainLeft" then -1 else 1), 0, 0)
				end
			end
		end
		if withMoon and i == 1 then
			local beam = Instance.new("SpotLight")
			beam.Color = MOON_LIGHT
			beam.Range = if big then 48 else 30
			beam.Brightness = HouseKit.WINDOW_BRIGHTNESS
			beam.Angle = 55
			beam.Shadows = true -- window bars and curtains throw long shadows across the floor
			beam.Face = Enum.NormalId.Front
			local from = Instance.new("Attachment")
			from.Parent = glass
			from.WorldCFrame = CFrame.lookAt(glass.Position + look * 0.3, glass.Position + look * 1.3 - V(0, 0.35, 0))
			beam.Parent = from
		end
	end
end

---------------------------------------------------------------- ceiling, light, air

-- Where a room's ceiling light hangs: the middle of its rectangle (`center` can be a standing point instead).
local function lightSpot(room): Vector3
	return V((room.x0 + room.x1) / 2, room.floorY, if room.id == 10 then 70 else (room.z0 + room.z1) / 2) -- (the hall's hangs over the carpet, clear of the lion)
end

-- Dark beams across the room every ~8 studs (along its shorter side), under the ceiling.
local function beams(m, origin, room, theme, graph)
	local hang, half = lightSpot(room), if room.id == 10 then 6 else 4
	-- not under a hole in the floor above (the hall's void, the stairwells): they would hang in the air
	for _, other in graph.rooms do
		if other.level == room.level + 1 and #other.holes > 0 and other.x0 < room.x1 and other.x1 > room.x0 and other.z0 < room.z1 and other.z1 > room.z0 then
			return
		end
	end
	local w, d = room.x1 - room.x0, room.z1 - room.z0
	local top = room.floorY + CLEAR
	local acrossX = w <= d -- beams run along X, spaced along Z
	local length = if acrossX then w else d
	local span = if acrossX then d else w
	local count = math.floor(span / 8)
	local color = if theme.stone and room.level < 0 then Color3.fromRGB(40, 32, 26) else Color3.fromRGB(44, 30, 22)
	for i = 1, count do
		local t = (if acrossX then room.z0 else room.x0) + i * span / (count + 1)
		local pos = if acrossX then V((room.x0 + room.x1) / 2, top - 0.5, t) else V(t, top - 0.5, (room.z0 + room.z1) / 2)
		local size = if acrossX then V(length - 1, 1, 1) else V(1, 1, length - 1)
		if CHANDELIER_ROOMS[room.id] and math.abs(t - (if acrossX then hang.Z else hang.X)) < half + 0.5 then
			-- this beam would run through the chandelier: it stops at the frame on either side
			local middle = if acrossX then hang.X - pos.X else hang.Z - pos.Z
			for _, s in { -1, 1 } do
				local from, to = middle + s * half, s * (length - 1) / 2
				local at = if acrossX then V((from + to) / 2, 0, 0) else V(0, 0, (from + to) / 2)
				local len = math.abs(to - from)
				box(m, "Beam", if acrossX then V(len, 1, 1) else V(1, 1, len), CFrame.new(origin + pos + at), color, Enum.Material.Wood, false)
			end
		else
			box(m, "Beam", size, CFrame.new(origin + pos), color, Enum.Material.Wood, false)
		end
	end
	if CHANDELIER_ROOMS[room.id] then
		-- a framed coffer with a plaster rose, made for the chandelier that hangs in it
		for _, s in { -1, 1 } do
			box(m, "CofferFrame", V(half * 2 + 1.2, 1.2, 1.2), CFrame.new(origin + V(hang.X, top - 0.6, hang.Z + s * half)), color, Enum.Material.Wood, false)
			box(m, "CofferFrame", V(1.2, 1.2, half * 2 - 1.2), CFrame.new(origin + V(hang.X + s * half, top - 0.6, hang.Z)), color, Enum.Material.Wood, false)
		end
		for i, ring in { { half * 2 - 1.8, 0.16, PLASTER }, { half * 2 - 2.6, 0.22, WOOD_DARK }, { half * 2 - 3, 0.28, PLASTER } } do
			local disc = box(m, "CofferRose" .. i, V(ring[2], ring[1], ring[1]), CFrame.new(origin + V(hang.X, top - ring[2] / 2, hang.Z)) * CFrame.Angles(0, 0, math.pi / 2), ring[3], if i == 2 then Enum.Material.Wood else Enum.Material.Plaster, false)
			disc.Shape = Enum.PartType.Cylinder
		end
	end
end

-- Ceiling light: a pendant lamp, or (the grand rooms) the chandelier model.
local function ceilingLight(parent, origin, room)
	local m = Instance.new("Model")
	m.Name = "Ceiling light"
	m.Parent = parent
	local c = origin + lightSpot(room)
	local function at(x, y, z)
		return CFrame.new(c + V(x, y, z))
	end
	local flicker = FLICKER_ROOMS[room.id]
	if CHANDELIER_ROOMS[room.id] then
		local template = HouseKit.libraryModel("NH_Chandelier")
		local scale = if room.id == 10 then 1.4 else 0.6
		local drop = if room.id == 10 then 3 else 0.8 -- the hall's chandelier hangs from a long chain
		local h = 5
		if template then
			h = (template:GetAttribute("Size") or V(0, 8.7, 0)).Y * scale
			local chandelier = template:Clone()
			chandelier:ScaleTo(chandelier:GetScale() * scale)
			chandelier:PivotTo(at(0, CLEAR - drop - h, 0))
			chandelier.Name = "Chandelier"
			chandelier.Parent = m
		end
		-- a brass chain of real links and a ceiling rose (a plain dark bar read as something hanging there)
		local links = math.max(2, math.floor(drop / 0.55))
		for i = 1, links do
			local turn = if i % 2 == 0 then math.pi / 2 else 0
			box(m, "ChainLink", V(0.09, drop / links + 0.14, 0.32), at(0, CLEAR - (i - 0.5) * drop / links, 0) * CFrame.Angles(0, turn, 0), HouseKit.BRASS, Enum.Material.Metal, false)
		end
		local rose = box(m, "CeilingRose", V(0.35, 3, 3), at(0, CLEAR - 0.17, 0) * CFrame.Angles(0, 0, math.pi / 2), HouseKit.BRASS, Enum.Material.Metal, false)
		rose.Shape = Enum.PartType.Cylinder
		if LIT_ROOMS[room.id] then
			local glow = box(m, "ChandelierGlow", V(0.2, 0.2, 0.2), at(0, CLEAR - drop - h * 0.5, 0), WARM_LIGHT, Enum.Material.Neon, false)
			glow.Transparency = 1
			-- (the big one over the hall keeps its reach; in a room it is a soft pool of light)
			light(glow, WARM_LIGHT, if room.id == 10 then HouseKit.CHANDELIER_RANGE else 34, if room.id == 10 then HouseKit.CHANDELIER_BRIGHTNESS else 0.45, flicker, true)
		end
		return
	end
	-- the room's ceiling light: a brass fitting with a frosted glass bowl hung on chains (AssetLibrary.NH_Asset_CeilingLight)
	local lit = LIT_ROOMS[room.id]
	local glowAt = at(0, CLEAR - 2.6, 0)
	local template = HouseKit.libraryModel("NH_Asset_CeilingLight")
	if template then
		local lamp = template:Clone()
		lamp:PivotTo(at(0, CLEAR - (template:GetAttribute("Size") or V(3, 3.6, 3)).Y, 0))
		lamp.Name = "Lamp"
		for _, d in lamp:GetDescendants() do
			if d.Name == "bowl" then
				glowAt = d.CFrame
			elseif d.Name == "Bulbs" and not lit then -- a dead lamp
				d.Material = Enum.Material.Glass
				d.Color = Color3.fromRGB(40, 36, 30)
			end
		end
		lamp.Parent = m
	end
	local bulb = box(m, "Bulb", V(0.5, 0.5, 0.5), glowAt, if lit then Color3.fromRGB(255, 196, 120) else Color3.fromRGB(40, 36, 30), if lit then Enum.Material.Neon else Enum.Material.Glass, false)
	bulb.Shape = Enum.PartType.Ball
	bulb.CastShadow = false
	bulb.Transparency = if template then 1 else 0
	if lit then
		light(bulb, WARM_LIGHT, HouseKit.LAMP_RANGE, HouseKit.LAMP_BRIGHTNESS, flicker, true)
	else
		-- a dead bulb: only a faint cold glow from outside, so the room's shape still reads in the dark
		light(bulb, MOON_LIGHT, 40, 0.2, false, false)
	end
end

-- Two candle sconces on the room's longest solid wall: little islands of warm light that flicker.
local function sconces(parent, origin, room, segments, takenOn)
	local best, bestLen = nil, 0
	for _, seg in segments do
		local windowed = seg.b == nil and room.level >= 0
		if (seg.a == room.id or seg.b == room.id) and not seg.doorAt and not windowed and seg.hi - seg.lo > bestLen then
			best, bestLen = seg, seg.hi - seg.lo
		end
	end
	if not best or bestLen < 14 then
		return
	end
	local dir = Geometry.faceDir(best, room.id)
	local taken = takenOn(best, room)
	local placed = 0
	for _, t in { 0.3, 0.7, 0.15, 0.85, 0.5 } do
		local along = best.lo + t * bestLen
		local clear = placed < 2
		for _, span in taken do
			if along > span[1] - 1 and along < span[2] + 1 then
				clear = false
			end
		end
		if clear then
			placed += 1
			table.insert(taken, { along - 1, along + 1 })
			-- a brass bracket: back plate on the wall, an arm curling out and up to a drip pan, one candle
			local m = Instance.new("Model")
			m.Name = "Wall sconce"
			m.Parent = parent
			local face = best.line + dir * 0.62
			local pos = origin + (if best.axisX then V(along, room.floorY + 7.5, face) else V(face, room.floorY + 7.5, along))
			local cf = CFrame.lookAt(pos, pos + (if best.axisX then V(0, 0, dir) else V(dir, 0, 0))) -- (-Z = out from the wall)
			local template = HouseKit.libraryModel("NH_Wallsconce")
			if template then
				local bracket = template:Clone()
				bracket:PivotTo(cf)
				for _, d in bracket:GetChildren() do
					d.Parent = m
				end
				bracket:Destroy()
			end
			HouseKit.flame(m, cf * CFrame.new(0, 1.4, -1.3), 0.36, 18)
			m.WorldPivot = cf
		end
	end
end

-- Cobwebs in two ceiling corners (library art; nothing if the place has no AssetLibrary).
-- Old grime: in about half the rooms a dark water stain on the floor and a muddy trail leading from it.
-- (Not blood: kept free of blood so the game can be rated for younger players.)
local function stains(m, origin, room)
	local rng = Random.new(room.id * 131 + 7)
	if rng:NextNumber() < 0.45 then
		return
	end
	local x, z = rng:NextNumber(room.x0 + 7, room.x1 - 7), rng:NextNumber(room.z0 + 5, room.z1 - 5)
	for _, hole in room.holes do
		if x > hole.x0 - 6 and x < hole.x1 + 6 and z > hole.z0 - 6 and z < hole.z1 + 6 then
			return
		end
	end
	local grime = Color3.fromRGB(38, 33, 27) -- grime, not blood
	local y = room.floorY + 0.02
	for _ = 1, 4 do
		local d = rng:NextNumber(1.4, 3.6)
		local pool = box(m, "Stain", V(0.03, d, d * rng:NextNumber(0.7, 1)), CFrame.new(origin + V(x + rng:NextNumber(-1.4, 1.4), y, z + rng:NextNumber(-1.4, 1.4))) * CFrame.Angles(0, rng:NextNumber(0, 3), math.pi / 2), grime, Enum.Material.SmoothPlastic, false)
		pool.Shape = Enum.PartType.Cylinder
		pool.CastShadow = false
	end
	local a = rng:NextNumber(0, math.pi * 2)
	local dir = V(math.cos(a), 0, math.sin(a))
	for k = 1, 6 do
		local p = V(x, y, z) + dir * (1.5 + k * 1.7)
		if p.X > room.x0 + 2 and p.X < room.x1 - 2 and p.Z > room.z0 + 2 and p.Z < room.z1 - 2 then
			local streak = box(m, "Stain", V(rng:NextNumber(0.4, 0.9), 0.03, 1.5), CFrame.lookAt(origin + p, origin + p + dir) * CFrame.Angles(0, rng:NextNumber(-0.2, 0.2), 0), grime, Enum.Material.SmoothPlastic, false)
			streak.Transparency = 0.15 + k * 0.12
			streak.CastShadow = false
		end
	end
end

local function cobwebs(m, origin, room)
	local template = HouseKit.libraryModel("NH_Cobwebs")
	if not template then
		return
	end
	local corners = { { room.x0, room.z0, 45 }, { room.x1, room.z1, 225 } }
	for _, c in corners do
		local web = template:Clone()
		web:ScaleTo(web:GetScale() * 0.42)
		local inward = V(if c[1] == room.x0 then 2.4 else -2.4, 0, if c[2] == room.z0 then 2.4 else -2.4)
		web:PivotTo(CFrame.new(origin + V(c[1], room.floorY + CLEAR - 1.3, c[2]) + inward) * CFrame.Angles(0, math.rad(c[3]), 0))
		web.Name = "Cobwebs"
		web.Parent = m
	end
end

-- Dust hanging in the air of the room. It only shows where light falls on it, so it drifts through
-- the flashlight beam and the moonlight and is invisible in the dark.
local function dust(m, origin, room)
	local w, d = room.x1 - room.x0, room.z1 - room.z0
	local volume = box(m, "DustVolume", V(w - 2, CLEAR - 3, d - 2), CFrame.new(origin + V((room.x0 + room.x1) / 2, room.floorY + CLEAR / 2, (room.z0 + room.z1) / 2)), Color3.new(1, 1, 1), Enum.Material.SmoothPlastic, false)
	volume.Transparency = 1
	volume.CanQuery = false
	volume.CanTouch = false
	volume.CastShadow = false
	local e = Instance.new("ParticleEmitter")
	e.Shape = Enum.ParticleEmitterShape.Box
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	e.Rate = math.max(2, math.floor(w * d / 260))
	e.Lifetime = NumberRange.new(10, 16)
	e.Speed = NumberRange.new(0.05, 0.25)
	e.SpreadAngle = Vector2.new(180, 180)
	e.Acceleration = V(0, -0.02, 0)
	e.Size = NumberSequence.new(0.07)
	e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.2, 0.35), NumberSequenceKeypoint.new(0.8, 0.35), NumberSequenceKeypoint.new(1, 1) })
	e.Color = ColorSequence.new(Color3.fromRGB(230, 220, 200))
	e.LightInfluence = 1
	e.LightEmission = 0
	e.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	e.Parent = volume
end

---------------------------------------------------------------- the hall

-- The front door the players escape through: one slab in the entrance gap, drawn on both faces.
-- NightCycle finds the Model "FrontDoor" (its PrimaryPart is the slab) and swings it open.
local function frontDoor(m, origin, seg)
	local w, h = Geometry.doorSize(seg)
	local door = Instance.new("Model")
	door.Name = "FrontDoor"
	local pos = origin + (if seg.axisX then V(seg.doorAt, seg.floorY + h / 2, seg.line) else V(seg.line, seg.floorY + h / 2, seg.doorAt))
	local cf = CFrame.new(pos) * (if seg.axisX then CFrame.new() else CFrame.Angles(0, math.pi / 2, 0))
	local slab = box(door, "DoorSlab", V(w + 0.1, h + 0.1, 0.5), cf, WOOD_DARK, Enum.Material.Wood)
	for _, sz in { -1, 1 } do
		for _, sx in { -1, 1 } do
			for _, py in { -h / 4, h / 4 } do
				box(door, "Panel", V(w / 2 - 1.2, h / 2 - 1.6, 0.12), cf * CFrame.new(sx * (w / 4), py, sz * 0.28), WOOD, Enum.Material.Wood, false)
			end
		end
		for _, y in { -h / 2 + 1.5, h / 2 - 1.5 } do
			box(door, "Strap", V(w - 0.6, 0.45, 0.18), cf * CFrame.new(0, y, sz * 0.3), HouseKit.METAL, Enum.Material.Metal, false)
		end
		for _, sx in { -1, 1 } do
			box(door, "Ring", V(0.2, 1.4, 1.4), cf * CFrame.new(sx * 0.65, -0.5, sz * 0.5), HouseKit.BRASS, Enum.Material.Metal, false)
		end
	end
	local anchor = box(door, "DoorPrompt", V(0.5, 0.5, 0.5), cf * CFrame.new(0, -h / 2 + 3, -1.4), Color3.new(1, 1, 1), Enum.Material.SmoothPlastic, false)
	anchor.Transparency = 1
	anchor.CanQuery = false
	door.PrimaryPart = slab
	door.WorldPivot = cf
	door.Parent = m
	-- behind it nothing but the dark: a black chamber deep enough for the door to swing out into. Walk in and you are out
	-- (NightCycle listens to ExitTrigger).
	for _, w2 in { { V(14, h + 1, 1), V(-1, h / 2, 13.5) }, { V(1, h + 1, 13), V(-8.5, h / 2, 7) }, { V(1, h + 1, 13), V(6.5, h / 2, 7) }, { V(16, 1, 14), V(-1, h + 1, 7.05) }, { V(16, 1, 13.5), V(-1, -0.5, 7.27) } } do
		box(m, "Dark", w2[1], cf * CFrame.new(w2[2] - V(0, h / 2, 0)), Color3.new(0, 0, 0), Enum.Material.Neon).CastShadow = false -- (Neon: black in any light)
	end
	local exit = box(m, "ExitTrigger", V(w + 3, h, 1), cf * CFrame.new(0, 0, 4.5), Color3.new(0, 0, 0), Enum.Material.SmoothPlastic, false)
	exit.Transparency = 1
	exit.CanQuery = false
	exit.CanTouch = true
	-- a heavy stone frame around it
	local stone = Color3.fromRGB(96, 80, 66)
	local frameCF = cf * CFrame.new(0, -h / 2, 0)
	for _, sx in { -1, 1 } do
		box(m, "DoorFrame", V(1.4, h + 1, 2), frameCF * CFrame.new(sx * (w / 2 + 0.65), (h + 1) / 2, 0), stone, Enum.Material.Sandstone, false)
	end
	box(m, "DoorFrame", V(w + 3.6, 1.4, 2.1), frameCF * CFrame.new(0, h + 0.65, 0), stone, Enum.Material.Sandstone, false)
	box(m, "DoorFrameKey", V(1.6, 2.2, 2.2), frameCF * CFrame.new(0, h + 1, 0), stone:Lerp(Color3.new(1, 1, 1), 0.1), Enum.Material.Sandstone, false)
end

-- The hall's centrepiece: a bronze lion's head on the round wall under the landing, looking at the front door, and four
-- empty stands in a bow before it. When all four carry their relic NightCycle opens the lion's jaw: the front door's
-- key lies on its tongue. NightCycle looks up the Model "LionGate": Socket1..4, the Model Jaw (pivot = its hinge),
-- KeySpot, GateLight.
local function lionGate(shell, origin)
	local m = Instance.new("Model")
	m.Name = "LionGate"
	local at = CFrame.new(origin + HouseDecor.LION_POS) * CFrame.Angles(0, math.pi, 0) -- (the head is made looking along -Z)
	local jaw = Instance.new("Model")
	jaw.Name = "Jaw"
	local lion = HouseKit.libraryModel("House_LionGate")
	if lion then
		for _, d in lion:GetDescendants() do
			if d:IsA("BasePart") then
				local p = d:Clone()
				p.CFrame = at * d.CFrame
				p.Parent = if d.Name:match("^Jaw") then jaw else m
			end
		end
	else
		box(m, "Lion", V(5, 5, 1.4), at * CFrame.new(0, 0, -0.7), HouseKit.BRASS, Enum.Material.Metal, false)
	end
	local keySpot = box(jaw, "KeySpot", V(0.2, 0.2, 0.2), at * CFrame.new(0, -0.96, -1.18), Color3.new(1, 1, 1), Enum.Material.SmoothPlastic, false)
	keySpot.Transparency = 1
	keySpot.CanQuery = false
	jaw.WorldPivot = at * CFrame.new(0, -0.9, -0.79)
	jaw.Parent = m

	-- its frame is solid; the words stand on the brass plate below it
	box(m, "GateSolid", V(8.6, 11.6, 2), CFrame.new(origin + V(0, 5.8, 26.75)), HouseKit.WOOD, Enum.Material.Wood).Transparency = if lion then 1 else 0
	local plaque = box(m, "GatePlaque", V(4.2, 0.9, 0.1), at * CFrame.new(0, -4.35, -0.76), HouseKit.BRASS, Enum.Material.Metal, false)
	plaque.Transparency = if lion then 1 else 0
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 60
	gui.LightInfluence = 0.25 -- (legible by candlelight)
	gui.Parent = plaque
	local words = Instance.new("TextLabel")
	words.Size = UDim2.fromScale(0.94, 1)
	words.Position = UDim2.fromScale(0.03, 0)
	words.BackgroundTransparency = 1
	words.Font = Enum.Font.Antique
	words.TextScaled = true
	words.TextColor3 = Color3.fromRGB(30, 20, 10)
	words.Text = "FOUR OFFERINGS OPEN THE WAY"
	words.Parent = gui

	-- the four stands
	for i = 1, HouseDecor.SOCKETS do
		local a = math.rad(({ -40, -14, 14, 40 })[i])
		local foot = CFrame.new(origin + V(math.sin(a) * 13, 0, 20 + math.cos(a) * 13)) * CFrame.Angles(0, a, 0)
		local made = HouseKit.structure(m, "OfferingStand", foot)
		local solid = box(m, "StandSolid", V(1.7, 3, 1.7), foot * CFrame.new(0, 1.5, 0), HouseKit.WOOD, Enum.Material.Wood)
		solid.Transparency = if made then 1 else 0
		-- the place on the cushion: unseen, a small light says whether it is filled (NightCycle)
		local socket = box(m, "Socket" .. i, V(0.8, 0.12, 0.8), foot * CFrame.new(0, 3.15, 0), Color3.new(1, 1, 1), Enum.Material.SmoothPlastic, false)
		socket.Transparency = 1
		light(socket, Color3.fromRGB(255, 90, 50), 5, 0.5, false)
	end

	-- plants in urns: two beside the lion, two in the corners under the flights
	for _, spot in { V(5.9, 0, 26), V(14.4, 0, 24.2) } do
		for _, side in { -1, 1 } do
			local foot = CFrame.new(origin + V(side * spot.X, 0, spot.Z)) * CFrame.Angles(0, side * spot.X, 0) -- (each turned its own way)
			if HouseKit.structure(m, "HallPlant", foot) then
				box(m, "UrnSolid", V(1.8, 2.2, 1.8), foot * CFrame.new(0, 1.1, 0), HouseKit.WOOD, Enum.Material.Wood).Transparency = 1
			end
		end
	end

	-- a cold shaft on the lion, and the warm glow that grows with every relic
	local lamp = box(m, "GateLamp", V(0.4, 0.4, 0.4), CFrame.lookAt(origin + V(0, 17, 46), origin + HouseDecor.LION_POS), Color3.new(1, 1, 1), Enum.Material.SmoothPlastic, false)
	lamp.Transparency = 1
	lamp.CanQuery = false
	local shaft = Instance.new("SpotLight")
	shaft.Color = Color3.fromRGB(190, 200, 230)
	shaft.Brightness = 1.6
	shaft.Range = 34
	shaft.Angle = 34
	shaft.Shadows = true
	shaft.Face = Enum.NormalId.Front
	shaft.Parent = lamp
	local glow = box(m, "GateGlow", V(0.4, 0.4, 0.4), CFrame.new(origin + V(0, 5, 33)), Color3.new(1, 1, 1), Enum.Material.SmoothPlastic, false)
	glow.Transparency = 1
	glow.CanQuery = false
	light(glow, Color3.fromRGB(255, 186, 120), 20, 0.9, true).Name = "GateLight"
	m.Parent = shell

	-- a black and white marble checkerboard over the whole hall floor
	local tiles = Instance.new("Model")
	tiles.Name = "Checker floor"
	for ix = 0, 8 do
		for iz = 0, 11 do
			if (ix + iz) % 2 == 0 then
				local tile = box(tiles, "Tile", V(8, 0.05, math.min(8, 92 - iz * 8)), CFrame.new(origin + V(-36 + ix * 8 + 4, 0.025, iz * 8 + math.min(8, 92 - iz * 8) / 2)), Color3.fromRGB(64, 64, 70), Enum.Material.Marble, false)
				tile.CanQuery = false
				tile.CastShadow = false
			end
		end
	end
	tiles.Parent = shell
	-- the compass inlaid before the stairs: one flat disc, its whole pattern in the picture (thin layers flicker)
	HouseKit.structure(shell, "Floorcompass", CFrame.new(origin + V(0, 0.05, 53.6)))

	-- the moulded beam along the galleries' edge
	local arcade = Instance.new("Model")
	arcade.Name = "Gallery beams"
	for _, sx in { -1, 1 } do
		box(arcade, "GalleryBeam", V(1, 1.4, 72), CFrame.new(origin + V(sx * 27, LEVEL - 0.9, 48)), Color3.fromRGB(44, 28, 20), Enum.Material.Wood, false)
	end
	box(arcade, "GalleryBeam", V(55, 1.4, 1), CFrame.new(origin + V(0, LEVEL - 0.9, 84)), Color3.fromRGB(44, 28, 20), Enum.Material.Wood, false)
	box(arcade, "GalleryBeam", V(20, 1.4, 1), CFrame.new(origin + V(-17, LEVEL - 0.9, 12)), Color3.fromRGB(44, 28, 20), Enum.Material.Wood, false)
	box(arcade, "GalleryBeam", V(20, 1.4, 1), CFrame.new(origin + V(17, LEVEL - 0.9, 12)), Color3.fromRGB(44, 28, 20), Enum.Material.Wood, false)
	arcade.Parent = shell
end

---------------------------------------------------------------- assembly

-- One Model per room inside `shell`. (Walls, floors, stairs and doors are made by HouseBuilder.)
-- wallSpans (Furniture.wallSpans): what stands against each wall, so windows and sconces go around it.
function HouseDecor.decorate(shell: Instance, graph, origin: Vector3, segments, wallSpans)
	local function takenOn(seg, room)
		local dir = Geometry.faceDir(seg, room.id)
		local side = if seg.axisX then (if dir > 0 then "N" else "S") else (if dir > 0 then "W" else "E")
		local out = {}
		for _, span in (wallSpans and wallSpans[room.id .. side]) or {} do
			if span[2] > seg.lo and span[1] < seg.hi then
				table.insert(out, { span[1] - WINDOW_HALF, span[2] + WINDOW_HALF })
			end
		end
		return out
	end
	for _, room in graph.rooms do
		local theme = HouseDecor.THEMES[room.id]
		local m = Instance.new("Model")
		m.Name = "Room " .. theme.name
		local moon = true
		for _, seg in segments do
			if seg.a == room.id or seg.b == room.id then
				finishFace(m, origin, seg, room, theme)
				if seg.b == nil and seg.entrance then
					frontDoor(m, origin, seg)
				end
			end
		end
		beams(m, origin, room, theme, graph)
		cobwebs(m, origin, room)
		stains(m, origin, room)
		dust(m, origin, room)
		m.Parent = shell
	end
	lionGate(shell, origin)
	CollectionService:AddTag(shell, "NightHunterShell")
end

-- The pieces of the house a designer moves about: windows, ceiling lights and chandeliers, and the posts in the hall.
-- They are seeded into Furniture (Furniture.seed) like any other piece, so a rebuilt shell leaves them where you put
-- them. Returns { [roomId] = Folder of Models }.
function HouseDecor.fixtures(graph, origin: Vector3, segments, wallSpans)
	local out = {}
	for _, room in graph.rooms do
		local theme = HouseDecor.THEMES[room.id]
		local holder = Instance.new("Folder")
		local moon = true
		for _, seg in segments do
			if (seg.a == room.id or seg.b == room.id) and seg.b == nil and not seg.entrance and room.level >= 0 and seg.hi - seg.lo >= 12 then
				local dir = Geometry.faceDir(seg, room.id)
				local side = if seg.axisX then (if dir > 0 then "N" else "S") else (if dir > 0 then "W" else "E")
				local taken = {}
				for _, span in (wallSpans and wallSpans[room.id .. side]) or {} do
					if span[2] > seg.lo and span[1] < seg.hi then
						table.insert(taken, { span[1] - WINDOW_HALF, span[2] + WINDOW_HALF })
					end
				end
				windowsOn(holder, origin, seg, room, theme, moon, taken)
				moon = false
			end
		end
		if room.id ~= 1 then -- the hall is open to the roof: the landing's chandelier hangs over it
			ceilingLight(holder, origin, room)
		end
		if not theme.stone or room.level < 0 or room.id == 1 then
			-- candle sconces, clear of whatever stands against that wall
			sconces(holder, origin, room, segments, function(seg, r)
				local dir = Geometry.faceDir(seg, r.id)
				local side = if seg.axisX then (if dir > 0 then "N" else "S") else (if dir > 0 then "W" else "E")
				local out = {}
				for _, span in (wallSpans and wallSpans[r.id .. side]) or {} do
					if span[2] > seg.lo and span[1] < seg.hi then
						table.insert(out, { span[1] - 1, span[2] + 1 })
					end
				end
				return out
			end)
		end
		out[room.id] = holder
	end
	return out
end

-- The hunter's nest for tonight: candles in a ring, a pile of rags, a red glow.
function HouseDecor.lair(parent: Instance, origin: Vector3, room: number): Instance
	local m = Instance.new("Model")
	m.Name = "Lair"
	local c = origin + HouseGraph.roomCenter(room)
	local function at(x, y, z, yaw)
		return CFrame.new(c + V(x, y, z)) * CFrame.Angles(0, math.rad(yaw or 0), 0)
	end
	local rng = Random.new(room)
	for i = 1, 8 do
		local a = (i / 8) * math.pi * 2
		local x, z = math.cos(a) * 4.5, math.sin(a) * 4.5
		HouseKit.waxCandle(m, at(x, 0, z), 0.8, 0.3)
		HouseKit.flame(m, at(x, 0.8, z), 0.3, 6)
	end
	for _ = 1, 7 do
		box(m, "Rags", V(rng:NextNumber(1.5, 3), 0.5, rng:NextNumber(1.5, 3)), at(rng:NextNumber(-1.8, 1.8), 0.25, rng:NextNumber(-1.8, 1.8), rng:NextNumber(0, 180)), Color3.fromRGB(35, 28, 26), Enum.Material.Fabric, false)
	end
	for i = 1, 4 do
		box(m, "Scratch", V(0.15, 0.02, 3), at(-2.2 + i * 0.5, 0.07, -6, 15), Color3.fromRGB(90, 20, 20), Enum.Material.SmoothPlastic, false)
	end
	local glow = box(m, "Glow", V(0.5, 0.5, 0.5), at(0, 2, 0), Color3.fromRGB(255, 40, 40), Enum.Material.Neon, false)
	glow.Transparency = 1
	light(glow, Color3.fromRGB(255, 50, 40), 18, 1.2, true)
	m.Parent = parent
	return m
end

return HouseDecor
