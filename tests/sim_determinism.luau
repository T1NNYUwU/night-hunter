local shim = require("../sim/shim")
local Sim = shim.load("Sim")

local function run()
	return Sim.runEpisode({ seed = 1, brain = "pomcp", players = 2, policy = "hider" })
end

local a, b = run(), run()
assert(a.players == 2, "expected 2 players")
for _, k in { "caught", "firstCatch", "allCaught", "beliefTruth" } do
	assert(a[k] == b[k], `episodes differ on {k}: {a[k]} vs {b[k]}`)
end
-- Rng makes the stream identical in Studio and Lune. (21 until the 2026-12-13 hearing and hiding changes; before Rng, shim Random gave caught=1 firstCatch=136; xor-seeded Rng gave 1/77.)
assert(a.caught == 2 and a.firstCatch == 80, `pinned seed-1 outcome changed: caught={a.caught} firstCatch={a.firstCatch}`)
print(`ok: caught={a.caught} firstCatch={a.firstCatch}`)
