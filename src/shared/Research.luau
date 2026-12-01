--!strict
-- Pure rules of the research playtest (closed mode) so they run under Lune (tests/research_mode.luau):
-- the anonymous survey code, who is logged, and what a consent answer may be.
-- Closed = a supervised playtest: nothing about a player is recorded until they press Accept.
-- Public = anyone on the live game: logged anonymously, with a one-line notice, unless NoLog is set.
local Research = {}

-- A-Z and 2-9 without the look-alikes I, O, 0, 1: easy to read out and type from a phone.
Research.ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
Research.CODE_LENGTH = 6

-- rng: a Random (Roblox) or anything with NextInteger(min, max)
function Research.surveyCode(rng: any): string
	local n = #Research.ALPHABET
	local out = table.create(Research.CODE_LENGTH)
	for i = 1, Research.CODE_LENGTH do
		local k = rng:NextInteger(1, n)
		out[i] = string.sub(Research.ALPHABET, k, k)
	end
	return table.concat(out)
end

-- source: "closed" | "public"; noLog: the player's NoLog attribute (true = declined, false = accepted, nil = unanswered)
function Research.shouldLog(source: string, noLog: any): boolean
	if source == "closed" then
		return noLog == false -- no answer yet is the same as a no
	end
	return noLog ~= true
end

-- What the client sent: a boolean (true = accept) or nil for anything else.
function Research.parseConsent(value: any): boolean?
	if type(value) == "boolean" then
		return value
	end
	return nil
end

-- previous: the player's NoLog now; runStarted: a night of this run has begun.
-- Once data may have been taken, a first answer is still allowed (a late joiner) but never a change.
function Research.mayAnswer(previous: boolean?, runStarted: boolean): boolean
	return previous == nil or not runStarted
end

return Research
