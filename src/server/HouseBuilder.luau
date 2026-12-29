--!nonstrict
-- Builds the playable mansion from the HouseGraph. It has THREE separate layers:
--
--   Shell      floors and ceilings (with stairwells cut out), walls with doorways, door frames + doors,
--              the two hall staircases and the two service stairs, railings, wallpaper, windows, ceiling
--              lights, the front door and the hall's lion (HouseDecor). Generated from code; rebuilt
--              whenever the graph changes.
--   Furniture  every piece an independent Model you can move in Studio (Furniture.lua). Seeded once,
--              then it is YOURS: rebuilding the shell never touches it.
--   (root)     the spawn pad, one belief marker per node, and runtime things (lair, objectives).
--
-- The house is saved in the place (so it shows in Edit mode). Build or rebuild it from the command bar:
--   local HB = require(game.ServerScriptService.NightHunter.HouseBuilder)
--   local graph = require(game.ReplicatedStorage.NightHunter.HouseGraph).build()
--   HB.build(graph)                                 -- rebuild walls/doors/lights, KEEP the furniture
--   HB.build(graph, { furniture = "reseed" })       -- also put the furniture back to the default layout
--   HB.build(graph, { furniture = "reseed", style = "assets" })  -- default layout with library models
-- (In Edit mode, clone the folders before require so an old cached module is not used; see handoff.md.)
-- At runtime ensure() reuses the saved house, or rebuilds the shell if the graph has changed since.

local CollectionService = game:GetService("CollectionService")
local Lighting = game:GetService("Lighting")
local ServerStorage = game:GetService("ServerStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local HouseGraph = require(game:GetService("ReplicatedStorage"):WaitForChild("NightHunter"):WaitForChild("HouseGraph"))
local HouseDecor = require(script.Parent.HouseDecor)
local HouseKit = require(script.Parent.HouseKit)
local HouseGeometry = require(script.Parent.HouseGeometry)
local Furniture = require(script.Parent.Furniture)

local HOUSE_NAME = "NightHunterHouse"
local LAYOUT = 6 -- house structure version (a new number throws the furniture away too): 6 = 16-wide corridors and real doors (older houses are rebuilt whole)
local ORIGIN = Vector3.new(0, 50, 0)
local LEVEL = HouseGraph.LEVEL_HEIGHT
local CLEAR = HouseGraph.CLEAR
local STEP = HouseGraph.STEP_RISE
local THICK = HouseGeometry.WALL_THICK

local WALL_COLOR = Color3.fromRGB(62, 46, 38) -- shows only as door jambs and lintels
local TRIM_COLOR = Color3.fromRGB(44, 31, 24)
local CEILING_COLOR = Color3.fromRGB(40, 36, 34)
local STAIR_COLOR = Color3.fromRGB(70, 52, 42)
local V = Vector3.new

-- Railings around stairwells: { x1, z1, x2, z2, floorY } (house-local). The openings stay open where
-- the stairs arrive.
local RAILS = {
	-- the rear balcony, open between the flights where the bowed landing joins it
	{ -27, 12, -7.3, 12, LEVEL },
	{ 7.3, 12, 27, 12, LEVEL },
	-- the galleries round the hall: both sides and across the front
	{ -27, 12, -27, 84, LEVEL },
	{ 27, 12, 27, 84, LEVEL },
	{ -27, 84, 27, 84, LEVEL },
	-- the servants' back stair: the hole in the servants' hall (top reached from the north end) ...
	{ 62, -45, 62, -25, 0 },
	{ 62, -25, 71, -25, 0 },
	-- ... and the hole in the maid's room (top reached from the south end)
	{ 53, -45, 53, -25, LEVEL },
	{ 62, -45, 62, -25, LEVEL },
	{ 53, -45, 62, -45, LEVEL },
	-- the secret stair in the library (reached from the west end, by the bookcases)
	{ -64, 29, -44, 29, 0 },
	{ -44, 21, -44, 29, 0 },
}

local HouseBuilder = {}

local function part(parent, name, size, position, color, material, transparency)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = size
	p.Position = position
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	p.Transparency = transparency or 0
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

-- A doorway's frame and its door, shut; a wide or open doorway is a marble archway without a door instead.
-- The frames are made for the two widths HouseGraph.DOORS uses, 6 and 12, and stretched to any other.
-- wallCF: the doorway's floor centre, local X along the wall, local Z through it.
local function doorway(parent, wallCF: CFrame, seed: number, width: number, height: number, arch: boolean, jamb: number?)
	local m = Instance.new("Model")
	m.Name = if arch then "Archway" else "Doorway"
	if arch then
		local made = if width >= 9 then 12 else 6
		HouseKit.structure(m, if made == 12 then "Archway" else "ArchwayNarrow", wallCF, V(width / made, height / 9.6, 1))
		m.Parent = parent
		return m
	end
	HouseKit.structure(m, "Doorway", wallCF, V(width / 6, height / 8.2, 1))

	-- The door itself: a Model "Leaf", shut in the middle of its frame and pivoting on the jamb. It swings either
	-- way (DoorService, tag NightHunterDoor), always within the width of its own doorway.
	local rng = Random.new(seed)
	local side = jamb or if rng:NextNumber() < 0.5 then -1 else 1 -- which jamb
	local leafW, leafH = width - 0.96, height - 0.52 -- a hair into the frame all round: no slit of light
	local THICK_LEAF = 0.4
	local hinge = wallCF * CFrame.new(side * (width / 2 - 0.48), 0, 0)
	local leaf = Instance.new("Model")
	leaf.Name = "Leaf"
	-- the slab is what stops you; the panelled door you see hangs on the same hinge
	local slab = part(leaf, "Slab", V(leafW, leafH, THICK_LEAF), Vector3.zero, HouseKit.WOOD, Enum.Material.Wood)
	slab.CFrame = hinge * CFrame.new(-side * leafW / 2, leafH / 2 + 0.05, 0)
	-- (the model reaches out along -X from its hinge: turned half round for the other jamb)
	local hung = hinge * CFrame.new(0, 0.05, 0) * CFrame.Angles(0, if side > 0 then 0 else math.pi, 0)
	if HouseKit.structure(leaf, "DoorLeaf", hung, V(leafW / 5.04, leafH / 7.68, 1)) then
		slab.Transparency = 1
	end
	leaf.WorldPivot = hinge
	leaf:SetAttribute("Side", side)
	leaf.Parent = m
	CollectionService:AddTag(leaf, "NightHunterDoor")
	local prompt = part(m, "DoorPrompt", V(0.4, 0.4, 0.4), Vector3.zero, TRIM_COLOR, Enum.Material.SmoothPlastic, 1)
	prompt.CFrame = wallCF * CFrame.new(0, 4, 0)
	prompt.CanCollide = false
	prompt.CanQuery = false
	prompt.CanTouch = false
	m.Parent = parent
	return m
end

-- One wall segment (HouseGeometry): solid, or with a doorway / the front door gap.
local function buildWall(walls, doors, seg, seed: number)
	-- (a hair short of the floors above and below: two faces in one plane flicker)
	local bottom, top = seg.floorY - 0.94, seg.floorY + LEVEL - 0.06
	local function piece(name, from, to, y0, y1)
		if to - from <= 0.05 or y1 - y0 <= 0.05 then
			return
		end
		local mid, cy = (from + to) / 2, (y0 + y1) / 2
		local size = if seg.axisX then V(to - from, y1 - y0, THICK) else V(THICK, y1 - y0, to - from)
		local pos = if seg.axisX then V(mid, cy, seg.line) else V(seg.line, cy, mid)
		part(walls, "Wall", size, ORIGIN + pos, WALL_COLOR, Enum.Material.Wood)
	end
	if not seg.doorAt then
		piece("Wall", seg.lo, seg.hi, bottom, top)
		return
	end
	local width, height = HouseGeometry.doorSize(seg)
	piece("Wall", seg.lo, seg.doorAt - width / 2, bottom, top)
	piece("Wall", seg.doorAt + width / 2, seg.hi, bottom, top)
	piece("Lintel", seg.doorAt - width / 2, seg.doorAt + width / 2, seg.floorY + height, top)
	if not seg.entrance then
		local at = if seg.axisX then V(seg.doorAt, seg.floorY, seg.line) else V(seg.line, seg.floorY, seg.doorAt)
		local wallCF = CFrame.new(ORIGIN + at) * (if seg.axisX then CFrame.new() else CFrame.Angles(0, math.pi / 2, 0))
		-- doors open into the room, not into the corridor
		local into = HouseGraph.ROOMS[seg.a]
		local dir = seg.aDir
		if into.kind == "passage" then
			into, dir = HouseGraph.ROOMS[seg.b], -dir
		end
		if dir < 0 then
			wallCF *= CFrame.Angles(0, math.pi, 0)
		end
		-- hung on the jamb nearest the corner, so an open leaf stands out of the way
		local before = seg.doorAt - (if seg.axisX then into.x0 else into.z0)
		local after = (if seg.axisX then into.x1 else into.z1) - seg.doorAt
		local along = wallCF.RightVector:Dot(if seg.axisX then V(1, 0, 0) else V(0, 0, 1))
		local jamb = if math.abs(before - after) < 2 then nil elseif (after > before) == (along > 0) then -1 else 1
		doorway(doors, wallCF, seed, width, height, HouseGeometry.isArch(seg), jamb)
	end
end

-- Floors (with the stairwell holes) and ceilings. A room's ceiling is the floor of the room above;
-- a room with nothing above gets a roof.
local function buildSlabs(floors, graph)
	for _, room in graph.rooms do
		local theme = HouseDecor.THEMES[room.id]
		for _, r in HouseGeometry.floorPieces(room) do
			local w, d = r.x1 - r.x0, r.z1 - r.z0
			local cx, cz = (r.x0 + r.x1) / 2, (r.z0 + r.z1) / 2
			part(floors, "Floor" .. room.id, V(w, 0.5, d), ORIGIN + V(cx, room.floorY - 0.25, cz), theme.floor, theme.floorMat)
			part(floors, "FloorUnder", V(w, 0.5, d), ORIGIN + V(cx, room.floorY - 0.75, cz), CEILING_COLOR, Enum.Material.Plaster)
		end
		if not HouseGeometry.hasRoomAbove(graph, room) then
			local w, d = room.x1 - room.x0, room.z1 - room.z0
			local cx, cz = (room.x0 + room.x1) / 2, (room.z0 + room.z1) / 2
			part(floors, "Ceiling" .. room.id, V(w, 1, d), ORIGIN + V(cx, room.floorY + CLEAR + 0.5, cz), CEILING_COLOR, Enum.Material.Plaster)
		end
	end
end

local RAIL_WOOD = Color3.fromRGB(58, 28, 18)
-- The great hall is an old gothic hall of dark carved wood with tarnished brass; the rest of the house has plain
-- turned rails.
local CASTLE_STONE = Color3.fromRGB(62, 38, 26) -- (the hall's polished dark wood)
local GUARD_H = 5.2 -- the invisible panel behind a railing
local RAIL_H = 3 -- top of every handrail: below the eye, so you see over it
local RAIL = { color = RAIL_WOOD, stone = false, iron = false }
-- iron: the hall's galleries get wrought-iron panels (AssetLibrary.Asset_IronPanel) under a dark wooden handrail
local function railStyle(stone: boolean, iron: boolean?)
	RAIL.stone = stone
	RAIL.iron = iron == true
	RAIL.color = if stone then CASTLE_STONE else RAIL_WOOD
end

-- The moulded handrail, laid in lengths of about 4 studs so its grain is not smeared along a long gallery.
local function handrail(parent, cf: CFrame, length: number)
	local count = math.max(1, math.floor(length / 4 + 0.5))
	local each = length / count
	for i = 1, count do
		HouseKit.structure(parent, "Handrail", cf * CFrame.new(0, 0, length / 2 - (i - 0.5) * each) * CFrame.Angles(0, math.pi / 2, 0), V(each / 4, 1, 1))
	end
end

-- A turned post from the library (one solid piece each), or a plain one if the library is missing.
local function turnedPost(parent, newel: boolean, foot: Vector3, height: number)
	local template = HouseKit.libraryModel(if newel then "Asset_Newel" else "Asset_Baluster")
	local natural = template and template:GetAttribute("Size") or V(if newel then 1.5 else 0.6, height, if newel then 1.5 else 0.6)
	local k = height / natural.Y -- (as slim as it is short)
	local size = natural * k
	local post
	if template then
		post = template:FindFirstChildWhichIsA("BasePart"):Clone()
		post.Size = size
		post.Parent = parent
	else
		post = part(parent, if newel then "Newel" else "Baluster", size, Vector3.zero, HouseKit.WOOD, Enum.Material.Wood)
	end
	post.Name = if newel then "Newel" else "Baluster"
	if RAIL.stone then
		post.Color = CASTLE_STONE
		post.Material = Enum.Material.Wood
	end
	post.CFrame = CFrame.new(foot + V(0, height / 2, 0))
	post.CanCollide = false
end

-- A balustrade between two points (house-local), `y` = the lower end's floor, tilted if the ends differ in
-- height: a round moulded handrail on turned posts, with carved newels at the ends.
-- continuing: part of a longer curved rail. noPost: this short piece carries no post of its own.
local function balustrade(parent, a: Vector3, b: Vector3, height: number, newelStart: boolean?, newelEnd: boolean?, noPost: boolean?)
	local mid = (a + b) / 2
	local length = (b - a).Magnitude
	local cf = if length < 0.01 then CFrame.new(ORIGIN + mid) else CFrame.lookAt(ORIGIN + mid, ORIGIN + b)
	-- an invisible panel stops anyone falling; what you see is an open row of turned posts
	local guard = part(parent, "RailGuard", V(0.4, GUARD_H, length), Vector3.zero, WALL_COLOR, Enum.Material.Wood, 1)
	guard.CFrame = cf + V(0, GUARD_H / 2, 0) -- (straight up: on a slope the part's own up axis leans back)
	guard.CastShadow = false
	handrail(parent, cf + V(0, height - 0.07, 0), length + 0.14)
	if noPost then
		return -- (a piece of a curved rail: its posts stand on the treads, one a step)
	end
	local ironPanel = RAIL.iron and HouseKit.libraryModel("Asset_IronPanel")
	if ironPanel then
		-- wrought-iron panels, one every ~5 studs, stretched to fill the run exactly, with an iron post at each joint
		local panelPart = ironPanel:FindFirstChildWhichIsA("BasePart", true)
		local count = math.max(1, math.floor(length / 5 + 0.5))
		local each = length / count
		for i = 1, count do
			local t = length / 2 - (i - 0.5) * each
			local panel = panelPart:Clone()
			panel.Size = V(each - 0.12, height + 0.1, 0.3)
			panel.CFrame = (cf * CFrame.new(0, 0, t)) * CFrame.Angles(0, math.pi / 2, 0) + V(0, (height + 0.1) / 2, 0)
			panel.Name = "IronPanel"
			panel.Parent = parent
		end
		for i = 0, count do
			local t = length / 2 - i * each
			local endPost = (i == 0 and newelStart ~= false) or (i == count and newelEnd ~= false)
			if endPost then
				turnedPost(parent, true, (cf * CFrame.new(0, 0, t)).Position, height + 1)
			else
				local bar = part(parent, "IronPost", V(0.22, height + 0.2, 0.22), (cf * CFrame.new(0, 0, t)).Position + V(0, (height + 0.2) / 2, 0), Color3.fromRGB(26, 26, 28), Enum.Material.Metal)
				bar.CanCollide = false
			end
		end
		return
	end
	local base = part(parent, "RailBase", V(length + 0.14, 0.42, 0.42), Vector3.zero, RAIL.color, Enum.Material.Wood)
	base.Shape = Enum.PartType.Cylinder
	base.CFrame = (cf + V(0, 0.18, 0)) * CFrame.Angles(0, math.pi / 2, 0)
	base.CanCollide = false
	local count = math.max(1, math.floor(length / 1.4))
	for i = if newelStart == false then 1 else 0, count do -- (a continuing rail: the last post of the previous piece stands here)
		local t = length / 2 - i * length / count -- (i = 0 is end a; a CFrame looks along -Z)
		local newel = (i == 0 and newelStart ~= false) or (i == count and newelEnd ~= false)
		-- upright even on a sloping rail: place by position along the rail, then stand it straight
		turnedPost(parent, newel, (cf * CFrame.new(0, 0, t)).Position, if newel then height + 1 else height)
	end
end

-- A right-triangle prism standing upright (WedgePart: right angle at local -Y/+Z, legs along +Y and -Z, extruded along X).
local function wedgeColumn(parent, name, corner: Vector3, along: Vector3, lengthAlong: number, out: Vector3, lengthOut: number, y0: number, y1: number, color, material)
	local w = Instance.new("WedgePart")
	w.Name = name
	w.Anchored = true
	w.Size = V(y1 - y0, lengthAlong, lengthOut)
	w.CFrame = CFrame.fromMatrix(corner + along * lengthAlong / 2 - out * lengthOut / 2 + V(0, (y0 + y1) / 2, 0), along:Cross(out), along, out)
	w.Color = color
	w.Material = material
	w.TopSurface = Enum.SurfaceType.Smooth
	w.BottomSurface = Enum.SurfaceType.Smooth
	w.Parent = parent
	return w
end

-- One fan-shaped slice of a ring between radii ri and ro, across `halfAngle` either side of angle `a`, y0..y1.
local function fanSlice(parent, name, centre: Vector3, a: number, halfAngle: number, ri: number, ro: number, y0: number, y1: number, color, material)
	local u, t = V(math.cos(a), 0, math.sin(a)), V(-math.sin(a), 0, math.cos(a))
	local sh, ch = math.sin(halfAngle), math.cos(halfAngle)
	local hi, ho, ra, rb = ri * sh, ro * sh, ri * ch, ro * ch
	local mid = centre + u * (ra + rb) / 2 + V(0, (y0 + y1) / 2, 0)
	part(parent, name, V(hi * 2, y1 - y0, rb - ra), Vector3.zero, color, material).CFrame = CFrame.lookAt(mid, mid + u)
	for _, s in { -1, 1 } do
		wedgeColumn(parent, name, centre + u * rb + t * s * hi, t * s, ho - hi, u, rb - ra, y0, y1, color, material)
	end
end

-- Once a sculpted flight is in place, the plain steps in it only carry your feet (everything made since `from`).
local function hidePlain(parent, from: number)
	for i, p in parent:GetChildren() do
		if i > from and (p:IsA("Part") or p:IsA("WedgePart")) then -- (never the sculpted MeshParts)
			p.Transparency = 1
			p.CastShadow = false
		end
	end
end

-- One flight of the imperial stair: a short straight run, then fan-shaped treads round a quarter circle, wood with a
-- red carpet, solid down to the floor (panelled walls: House_StairWalls), and one turned baluster per step.
local function buildArcStairs(parent, s, yLow: number, yHigh: number, n: number)
	local centre, radius, a0, a1 = HouseGraph.stairArc(s)
	centre += ORIGIN
	local half = s.width / 2
	local ri, ro = radius - half, radius + half
	local arcSteps = n - s.footSteps
	local da = (a1 - a0) / arcSteps
	railStyle(true)
	local function edge(o, t)
		return HouseGraph.arcEdge(s, o, t)
	end
	local before = #parent:GetChildren()
	for i = 1, n do
		local top = yLow + i - (if i == n then 0.03 else 0)
		if i <= s.footSteps then
			local p, q = edge(0, i - 1), edge(0, i)
			part(parent, "Step", V(s.width, top - yLow, (q - p).Magnitude + 0.02), ORIGIN + (p + q) / 2 + V(0, (top + yLow) / 2, 0), CASTLE_STONE, Enum.Material.Wood)
		else
			fanSlice(parent, "Step", centre, a0 + (i - s.footSteps - 0.5) * da, math.abs(da) / 2, ri, ro, yLow, top, CASTLE_STONE, Enum.Material.Wood)
		end
	end
	if HouseKit.libraryModel("House_StairCurved") then -- (both flights are one model: buildBowLanding)
		hidePlain(parent, before)
	end
	local samples = n * 2
	for _, o in { -half + 0.3, half - 0.3 } do
		for k = 1, samples do
			balustrade(parent, edge(o, (k - 1) / 2) + V(0, yLow + (k - 1) / 2, 0), edge(o, k / 2) + V(0, yLow + k / 2, 0), RAIL_H, false, false, true)
		end
		for i = 1, n do
			turnedPost(parent, false, ORIGIN + edge(o, i - 0.5) + V(0, yLow + i, 0), RAIL_H - 0.2)
		end
		turnedPost(parent, true, ORIGIN + edge(o, 0) + V(0, yLow, 0), RAIL_H + 1)
		turnedPost(parent, true, ORIGIN + edge(o, n) + V(0, yHigh, 0), RAIL_H + 1)
	end
	railStyle(false)
end

-- The bowed landing where the two flights meet: a square bay off the rear balcony and a half-round front, walled in
-- below: from the corridor you go round the stairs.
local function buildBowLanding(parent)
	local top = LEVEL - 0.03
	local before = #parent:GetChildren()
	local round = part(parent, "Landing", V(top, 14, 14), Vector3.zero, CASTLE_STONE, Enum.Material.Wood)
	round.Shape = Enum.PartType.Cylinder
	round.CFrame = CFrame.new(ORIGIN + V(0, top / 2 - 0.02, 20)) * CFrame.Angles(0, 0, math.pi / 2)
	part(parent, "Landing", V(14, top, 8), ORIGIN + V(0, top / 2, 16), CASTLE_STONE, Enum.Material.Wood)
	local made = CFrame.new(ORIGIN) -- (these models keep the house's own origin)
	if HouseKit.structure(parent, "StairLanding", made) and HouseKit.structure(parent, "StairCurved", made) and HouseKit.structure(parent, "StairWalls", made) then
		hidePlain(parent, before)
	end
	railStyle(true, true)
	local r, pieces = 6.7, 7
	for j = 1, pieces do
		local a0, a1 = math.pi * (j - 1) / pieces, math.pi * j / pieces
		local p = V(math.cos(a0) * r, LEVEL, 20 + math.sin(a0) * r)
		local q = V(math.cos(a1) * r, LEVEL, 20 + math.sin(a1) * r)
		balustrade(parent, p, q, RAIL_H, false, false)
	end
	railStyle(false)
end

-- One staircase: steps (1 stud rise each) along its centre line from the foot up to the top, and
-- balustrades on the open sides. The grand flights are arcs (buildArcStairs).
local function buildStairs(parent, graph, s)
	local low, high = graph.rooms[s.low], graph.rooms[s.high]
	local yLow, yHigh = low.floorY, high.floorY
	local n = math.floor((yHigh - yLow) / STEP + 0.5)
	if s.arc then
		buildArcStairs(parent, s, yLow, yHigh, n)
		return
	end
	-- A closed-string flight: treads between two deep side boards (the strings), a boarded soffit beneath, and a
	-- balustrade standing on each string. Nothing solid under it: the room stays open below the stair.
	local path = HouseGraph.stairPath(s, n)
	local first, last = V(path[1].X, 0, path[1].Z), V(path[#path].X, 0, path[#path].Z)
	local run = (last - first).Magnitude
	local runDir = (last - first).Unit
	local perp = V(-runDir.Z, 0, runDir.X)
	local tread = run / n
	local cos = tread / math.sqrt(tread * tread + STEP * STEP)
	local slope = (runDir * tread + V(0, STEP, 0)).Unit
	local before = #parent:GetChildren()
	for i = 1, n do
		local mid = first + runDir * ((i - 0.5) * tread)
		local centre = ORIGIN + V(mid.X, yLow + i * STEP - 0.55, mid.Z)
		local step = part(parent, "Step", V(s.width, 1.1, tread + 0.02), Vector3.zero, STAIR_COLOR, Enum.Material.Wood)
		step.CFrame = CFrame.lookAt(centre, centre + runDir)
	end
	-- A board along the flight. `top`, `bottom`: how far below the line of the steps' nosings it reaches (straight
	-- down); `across`: its offset from the centre line; it starts `x0` along the run (clear of the floor at the foot).
	local dark = STAIR_COLOR:Lerp(Color3.new(0, 0, 0), 0.3)
	local function board(name, across, thick, top, bottom, x0, collide)
		local xm = (x0 + run) / 2
		local centre = ORIGIN + first + runDir * xm + perp * across + V(0, yLow + (xm / tread + 1) * STEP - (top + bottom) / 2, 0)
		local p = part(parent, name, V(thick, (bottom - top) * cos, (run - x0) / cos), Vector3.zero, dark, Enum.Material.Wood)
		p.CFrame = CFrame.lookAt(centre, centre + slope)
		p.CanCollide = collide
	end
	board("Soffit", 0, s.width - 0.5, 1.05, 2.2, 0.3 * tread, false)
	for _, side in { -1, 1 } do
		board("Stringer", side * (s.width / 2 + 0.1), 0.4, -0.2, 2.3, 0.25 * tread, true)
	end
	-- (made 9 wide, 20 long, 14 high, climbing toward its own +Z)
	local foot = ORIGIN + first + V(0, yLow, 0)
	if HouseKit.structure(parent, "StairStraight", CFrame.lookAt(foot, foot - runDir), V(s.width / 9, (yHigh - yLow) / 14, run / 20)) then
		hidePlain(parent, before)
	end
	local segments = 4
	local railPath = HouseGraph.stairPath(s, segments)
	local upTo = math.max(1, math.floor(segments * (s.railTo or 1) + 0.5))
	for _, side in { -1, 1 } do
		local out = perp * side * (s.width / 2 + 0.1)
		local base = part(parent, "NewelBase", V(1.2, STEP + 0.3, 1.2), ORIGIN + first + out + V(0, yLow + (STEP + 0.3) / 2, 0), RAIL_WOOD, Enum.Material.Wood)
		base.CanCollide = false
		for k = 1, upTo do
			local ya = yLow + (yHigh - yLow) * (k - 1) / segments + STEP + 0.2 -- (on top of the string)
			local yb = yLow + (yHigh - yLow) * k / segments + STEP + 0.2
			local a, b = railPath[k], railPath[k + 1]
			balustrade(parent, V(a.X, ya, a.Z) + out, V(b.X, yb, b.Z) + out, RAIL_H, k == 1, k == upTo)
		end
	end
end

local function effect(className, name, props)
	local e = Lighting:FindFirstChild(name) or Instance.new(className)
	e.Name = name
	for k, v in props do
		e[k] = v
	end
	e.Parent = Lighting
end

-- An old mansion at night: pools of amber lamp light, deep brown shadow between them, a faint film over
-- everything. You can make out the room, but the corners belong to the dark.
local function applyLighting()
	local atmosphere = Lighting:FindFirstChildOfClass("Atmosphere") or Instance.new("Atmosphere")
	atmosphere.Density = 0.26 -- (thin enough that a lit doorway at the far end of a corridor still shows: lights are landmarks)
	atmosphere.Offset = 0
	atmosphere.Color = Color3.fromRGB(26, 32, 40) -- a cold blue-grey haze, the candles the only warm light
	atmosphere.Decay = Color3.fromRGB(10, 12, 16)
	atmosphere.Glare = 0
	atmosphere.Haze = 0.6
	atmosphere.Parent = Lighting
	Lighting.ClockTime = 0
	-- Lighting.LightingStyle = Realistic and PrioritizeLightingQuality = true (Future lighting) are saved in the place:
	-- game scripts may not write them (Plugin capability). See docs/lighting.md.
	Lighting.GlobalShadows = true
	Lighting.ShadowSoftness = 0.2
	Lighting.EnvironmentDiffuseScale = 0.15
	Lighting.EnvironmentSpecularScale = 0.2
	-- The place template's own "Bloom" (intensity 1, size 24) ran on top of ours: every bulb became a ball of fog.
	for _, child in Lighting:GetChildren() do
		if child:IsA("PostEffect") and not child.Name:match("^NightHunter") then
			child.Enabled = false
		end
	end
	effect("ColorCorrectionEffect", "NightHunterGrade", { Saturation = -0.12, Contrast = 0.1, Brightness = 0, TintColor = Color3.fromRGB(226, 234, 255) })
	-- (Contrast was 0.22: it crushed every shadow to pure black. Dark should still show the shape of the room.)
	-- Bloom: a small tight glow on flames and bulbs only. A wide one turned each lamp into a ball of fog.
	effect("BloomEffect", "NightHunterBloom", { Intensity = 0.25, Size = 10, Threshold = 1.3 })
end

-- Turns a house folder (freshly built or saved in the place) into the table the game uses.
local function wrap(root: Folder, graph)
	local markers = {}
	for _, node in graph.nodes do
		markers[node.id] = root:FindFirstChild("Belief" .. node.id)
	end

	local function ping(room: number, color: Color3)
		local p = part(root, "Ping", V(2, 2, 2), ORIGIN + HouseGraph.roomCenter(room) + V(0, 7, 0), color, Enum.Material.Neon, 0.3)
		p.Shape = Enum.PartType.Ball
		p.CanCollide = false
		p.CanQuery = false
		local tween = TweenService:Create(p, TweenInfo.new(0.8), { Size = V(10, 10, 10), Transparency = 1 })
		tween.Completed:Once(function()
			p:Destroy()
		end)
		tween:Play()
	end

	-- Where the hunter sleeps tonight (nil clears it). Visible during the day, so players can plan.
	local function setLair(room: number?)
		local old = root:FindFirstChild("Lair")
		if old then
			old:Destroy()
		end
		if room then
			HouseDecor.lair(root, ORIGIN, room)
		end
	end

	return {
		origin = ORIGIN,
		root = root,
		spawn = root:FindFirstChild("NightHunterSpawn"),
		markers = markers,
		ping = ping,
		setLair = setLair,
		segments = HouseGeometry.segments(graph),
	}
end

local function folder(parent, name)
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

-- Creates (or rebuilds) the house in Workspace. Works in Edit mode and at runtime.
-- opts.furniture = "reseed" puts the furniture back to the default layout; opts.style = "blocks" | "assets".
function HouseBuilder.build(graph, opts)
	opts = opts or {}
	local root = Workspace:FindFirstChild(HOUSE_NAME)
	if root and not (root:GetAttribute("Layout") == LAYOUT and root:FindFirstChild("Furniture")) then
		root:Destroy() -- an older house (another floor plan): start over
		root = nil
	end
	if root then
		for _, child in root:GetChildren() do
			if child.Name ~= "Furniture" then
				child:Destroy() -- the shell, markers and spawn: rebuilt below. Furniture stays.
			end
		end
	else
		root = Instance.new("Folder")
		root.Name = HOUSE_NAME
	end
	root:SetAttribute("Layout", LAYOUT)
	root:SetAttribute("Signature", HouseGraph.signature(graph))
	root:SetAttribute("ShellVersion", HouseDecor.VERSION)
	root:SetAttribute("Origin", ORIGIN) -- the HUD works out which floor/room you are in from this
	-- No applyLighting() here: building in Edit mode must not darken the editor.
	-- ensure() applies the night look when the game actually runs.

	local shell = folder(root, "Shell")
	local floors, walls, doors, stairs = folder(shell, "Floors"), folder(shell, "Walls"), folder(shell, "Doors"), folder(shell, "Stairs")

	buildSlabs(floors, graph)

	local segments = HouseGeometry.segments(graph)
	for i, seg in segments do
		buildWall(walls, doors, seg, i)
	end

	for _, s in HouseGraph.STAIRS do
		buildStairs(stairs, graph, s)
	end
	buildBowLanding(stairs)
	for _, r in RAILS do
		local hallGallery = r[5] == LEVEL and math.max(math.abs(r[1]), math.abs(r[3])) <= 44 and math.min(r[2], r[4]) >= 0
		railStyle(hallGallery, hallGallery) -- the hall's galleries: wrought iron
		balustrade(stairs, V(r[1], r[5], r[2]), V(r[3], r[5], r[4]), RAIL_H)
	end

	railStyle(false)
	for _, node in graph.nodes do
		local marker = part(root, "Belief" .. node.id, V(1, 1, 1), ORIGIN + node.pos + V(0, 0.6, 0), Color3.fromRGB(255, 40, 60), Enum.Material.Neon, 1)
		marker.Shape = Enum.PartType.Ball
		marker.CanCollide = false
		marker.CanQuery = false
		marker.CanTouch = false
		marker.CastShadow = false
	end

	HouseDecor.decorate(folder(shell, "Rooms"), graph, ORIGIN, segments, Furniture.wallSpans(graph))

	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "NightHunterSpawn"
	spawn.Anchored = true
	spawn.Neutral = true
	spawn.Duration = 0
	spawn.Size = V(5, 0.4, 5)
	spawn.Position = ORIGIN + V(0, 0.2, 84) -- in the open front of the hall, inside the front door
	spawn.Color = Color3.fromRGB(70, 110, 160)
	spawn.Transparency = 0.6
	spawn.Parent = root

	root.Parent = Workspace
	if opts.furniture == "reseed" or not root:FindFirstChild("Furniture") then
		Furniture.seed(root, graph, ORIGIN, opts.style or ServerStorage:GetAttribute("FurnitureStyle"))
	end
	return wrap(root, graph)
end

-- Hiding spots must match the graph's hide nodes (each hide node needs exactly one tagged spot).
local function missingHideSpots(root, graph): { number }
	local have = {}
	for _, spot in game:GetService("CollectionService"):GetTagged(Furniture.HIDE_TAG) do
		if spot:IsDescendantOf(root) then
			have[spot:GetAttribute("Node")] = true
		end
	end
	local missing = {}
	for _, node in graph.nodes do
		if node.kind == "hide" and not have[node.id] then
			table.insert(missing, node.id)
		end
	end
	return missing
end

-- Runtime entry: reuse the house saved in the place, or rebuild its shell if it no longer matches.
-- The furniture in the place is never touched here: it is whatever the team left there.
function HouseBuilder.ensure(graph)
	applyLighting()
	local root = Workspace:FindFirstChild(HOUSE_NAME)
	local fresh = root
		and root:GetAttribute("Layout") == LAYOUT
		and root:FindFirstChild("Shell")
		and root:FindFirstChild("Furniture")
		and root:GetAttribute("Signature") == HouseGraph.signature(graph)
		and root:GetAttribute("ShellVersion") == HouseDecor.VERSION
	local house
	if fresh then
		house = wrap(root, graph)
	else
		if root then
			warn("[NightHunter] The house saved in this place does not match HouseGraph/HouseDecor; rebuilt the shell for this session. Rebuild it in Edit mode to update the saved copy.")
		end
		house = HouseBuilder.build(graph)
	end
	local furnitureRoot = house.root:FindFirstChild("Furniture")
	HouseKit.applyTints(furnitureRoot)
	HouseKit.relight(house.root)
	HouseKit.ignite(house.root)
	if furnitureRoot:GetAttribute("Version") ~= Furniture.VERSION then
		print(("[NightHunter] Furniture in this place is layout v%s, the code's default is v%s. Yours is kept; reseed it only if you want the new default."):format(tostring(furnitureRoot:GetAttribute("Version")), tostring(Furniture.VERSION)))
	end
	Furniture.stockShelves(furnitureRoot) -- other things on the store-room shelves every game
	local missing = missingHideSpots(house.root, graph)
	if #missing > 0 then
		warn("[NightHunter] Hide nodes without a hiding spot in Furniture (they cannot be used): " .. table.concat(missing, ", ") .. ". Reseed the furniture, or put a hiding wardrobe/table back in that room.")
	end
	for _, other in Workspace:GetDescendants() do
		if other:IsA("SpawnLocation") and other ~= house.spawn then
			other.Enabled = false -- players must spawn inside the house
		end
	end
	return house
end

return HouseBuilder
