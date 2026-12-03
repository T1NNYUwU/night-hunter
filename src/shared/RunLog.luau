-- Builds one night's research log (schema v2). Pure Luau: no Roblox APIs, runs in the game and in Lune.
-- Sections are flat arrays of plain-table rows: hunter, players, events (+ run header, outcome).
local RunLog = {}
RunLog.__index = RunLog

local SCHEMA = 2
local BASE_HZ = 10

local function r1(x: number): number
	return math.round(x * 10) / 10
end

function RunLog.new(header: { [string]: any })
	local run = {}
	for k, v in header do
		run[k] = v
	end
	run.schema = SCHEMA
	run.playerHz = BASE_HZ
	return setmetatable({ run = run, hunterRows = {}, playerRows = {}, eventRows = {}, done = false }, RunLog)
end

-- x, z: house-local position (the game only; the simulator's hunter lives on the graph and has none).
function RunLog:hunter(t: number, node: number, trace: any, x: number?, z: number?)
	table.insert(self.hunterRows, {
		t = t, node = node, x = x and r1(x), z = z and r1(z), obs = trace.obs, belief = trace.belief, decision = trace.decision,
	})
end

function RunLog:player(t: number, slot: string, x: number, z: number, floor: number, yaw: number, node: number, state: string, light: boolean)
	table.insert(self.playerRows, {
		t = t, slot = slot, x = r1(x), z = r1(z), floor = floor, yaw = math.round(yaw), node = node, state = state, light = light,
	})
end

function RunLog:event(t: number, kind: string, who: string?, node: number?, extra: { [string]: any }?)
	table.insert(self.eventRows, { t = t, kind = kind, who = who, node = node, extra = extra })
end

function RunLog:finish(outcome: any): { [string]: any }
	assert(not self.done, "RunLog:finish called twice")
	self.done = true
	return { run = self.run, hunter = self.hunterRows, players = self.playerRows, events = self.eventRows, outcome = outcome }
end

-- Halve player rows per slot (keep the first, then every other) until the encoded table fits maxBytes
-- or no slot has more than one row left. Mutates tbl; returns it.
function RunLog.thin(tbl: { [string]: any }, maxBytes: number, encode: (any) -> string): { [string]: any }
	while #encode(tbl) > maxBytes do
		local counts, reducible = {}, false
		for _, row in tbl.players do
			counts[row.slot] = (counts[row.slot] or 0) + 1
			if counts[row.slot] > 1 then
				reducible = true
			end
		end
		if not reducible then
			break
		end
		local seen, kept = {}, {}
		for _, row in tbl.players do
			local n = (seen[row.slot] or 0) + 1
			seen[row.slot] = n
			if n % 2 == 1 then
				table.insert(kept, row)
			end
		end
		tbl.players = kept
		tbl.run.playerHz = tbl.run.playerHz / 2
	end
	return tbl
end

return RunLog
