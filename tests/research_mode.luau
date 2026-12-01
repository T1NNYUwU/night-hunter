-- Closed/public playtest rules: the survey code, who gets logged, consent input, header code.
local shim = require("../sim/shim")
local Research = shim.load("Research")
local TelemetryRows = shim.load("TelemetryRows")

-- survey code: 6 chars, only the allowed alphabet, deterministic per seed, varies across seeds
assert(Research.ALPHABET == "ABCDEFGHJKLMNPQRSTUVWXYZ23456789", "alphabet")
assert(#Research.ALPHABET == 32)
local seen = {}
for seed = 1, 200 do
	local code = Research.surveyCode(shim.Random.new(seed))
	assert(#code == 6, "length 6")
	assert(code:match("^[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]+$"), "allowed chars only: " .. code)
	assert(not code:find("[IO01]"), "no ambiguous chars")
	assert(code == Research.surveyCode(shim.Random.new(seed)), "same seed, same code")
	seen[code] = true
end
local n = 0
for _ in seen do
	n += 1
end
assert(n > 150, "codes differ across seeds")
local r = shim.Random.new(7)
assert(Research.surveyCode(r) ~= Research.surveyCode(r), "one Random gives successive codes")

-- shouldLog: public logs everyone (a notice, no consent); closed logs only an explicit accept
assert(Research.shouldLog("public", nil) == true)
assert(Research.shouldLog("public", false) == true)
assert(Research.shouldLog("public", true) == false, "NoLog wins in public too")
assert(Research.shouldLog("closed", false) == true, "accepted")
assert(Research.shouldLog("closed", true) == false, "declined")
assert(Research.shouldLog("closed", nil) == false, "unanswered = not logged")
assert(Research.shouldLog("closed", "yes") == false, "junk = not logged")

-- consent input from the client: only booleans count
assert(Research.parseConsent(true) == true and Research.parseConsent(false) == false)
for _, bad in { 1, 0, "true", "yes", {}, 1.5 } do
	assert(Research.parseConsent(bad) == nil, "non-boolean ignored")
end
assert(Research.parseConsent(nil) == nil)

-- may a player's answer be (re)written: not once a night of this run has begun, unless unanswered
assert(Research.mayAnswer(nil, true) == true, "late joiner can answer")
assert(Research.mayAnswer(nil, false) == true)
assert(Research.mayAnswer(true, false) == true, "may change before the run starts")
assert(Research.mayAnswer(true, true) == false, "no flipping mid-run")
assert(Research.mayAnswer(false, true) == false)

-- header: surveyCode only when given
local base = { runId = "r", source = "closed", mode = "story", condition = "rule", night = 1, players = 1, startedAt = 0 }
assert(TelemetryRows.header(base).surveyCode == nil, "no code by default")
base.surveyCode = "AB23CD"
assert(TelemetryRows.header(base).surveyCode == "AB23CD")
base.surveyCode = ""
assert(TelemetryRows.header(base).surveyCode == nil, "empty = none")
base.surveyCode = 12
assert(TelemetryRows.header(base).surveyCode == nil, "non-string = none")
print("research_mode ok")
