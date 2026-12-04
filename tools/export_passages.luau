-- Prints the house's doors and staircases as JSON (house-local x/y/z points), for the backend's
-- app/house_graph.json "passages" key, which the replay page draws.
--   lune run tools/export_passages > passages.json
local serde = require("@lune/serde")
local shim = require("../sim/shim")
local HouseGraph = shim.load("HouseGraph")

local out = {}
for _, p in HouseGraph.build().passages do
	local pts = {}
	for i, v in p.pts do
		pts[i] = { math.round(v.X * 10) / 10, math.round(v.Y * 10) / 10, math.round(v.Z * 10) / 10 }
	end
	table.insert(out, { kind = p.kind, a = p.a, b = p.b, pts = pts })
end
print(serde.encode("json", out))
