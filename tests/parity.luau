-- Studio <-> Lune parity: the same seeded episode must give the same hunter log in both.
-- Fixture: tests/fixtures/parity_seed1.json, captured in Studio with sim/studio_capture.luau.
local fs = require("@lune/fs")
local serde = require("@lune/serde")
local shim = require("../sim/shim")
local Sim = shim.load("Sim")

local FIXTURE = "tests/fixtures/parity_seed1.json"
local OPTS = { seed = 1, brain = "pomcp", players = 2, policy = "hider", keepLog = true }

local r = Sim.runEpisode(OPTS)
local rows = r.log.hunter
assert(#rows > 0, "episode produced no hunter rows")
local again = Sim.runEpisode(OPTS).log.hunter
assert(#again == #rows, "same seed, same row count")
for i, row in rows do
	assert(row.node == again[i].node, `row {i}: node differs between two Lune runs`)
end

if not fs.isFile(FIXTURE) then
	print("PENDING parity: tests/fixtures/parity_seed1.json not captured yet (see sim/studio_capture.luau)")
	return
end

local fixture = serde.decode("json", fs.readFile(FIXTURE))
assert(#fixture == #rows, `row count: fixture {#fixture} vs lune {#rows}`)
for i, want in fixture do
	local got = rows[i]
	assert(got.node == want.node, `row {i}: node {got.node} ~= {want.node}`)
	assert(got.decision.target == want.target, `row {i}: target {got.decision.target} ~= {want.target}`)
	local gt, wt = got.belief and got.belief.top or {}, want.top or {}
	assert(#gt == #wt, `row {i}: belief.top length`)
	for j, w in wt do
		assert(gt[j][1] == w[1], `row {i} top {j}: node`)
		assert(math.abs(gt[j][2] - w[2]) < 1e-9, `row {i} top {j}: p {gt[j][2]} ~= {w[2]}`)
	end
end
print(`ok: parity with Studio fixture ({#rows} rows)`)
