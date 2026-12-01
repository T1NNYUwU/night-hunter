-- Usage: lune run sim/run [seed] [brain] [players]
local process = require("@lune/process")
local Sim = require("./shim").load("Sim")

local args = process.args
local r = Sim.runEpisode({ seed = tonumber(args[1]) or 1, brain = args[2] or "pomcp", players = tonumber(args[3]) or 2, policy = "hider" })
print(`caught={r.caught}/{r.players} firstCatch={r.firstCatch} allCaught={r.allCaught} beliefTruth={r.beliefTruth}`)
