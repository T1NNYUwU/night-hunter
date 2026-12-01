local Experiment = require("../sim/experiment")

local function row(i)
	return { experiment = "e", seed = i, brain = "pomcp" }
end
local function log(i, pad)
	return { run = { runId = "r" .. i, pad = string.rep("x", pad) }, hunter = {}, players = {}, events = {} }
end

-- Everything fits in one request.
do
	local b = Experiment.batches({ row(1), row(2) }, { log(1, 10) }, 1500000)
	assert(#b == 1 and #b[1].rows == 2 and #b[1].logs == 1, "one batch")
end
-- Nothing at all: no requests.
assert(#Experiment.batches({}, {}, 1000) == 0, "empty")

-- Splits keep order, lose nothing and every body stays under the limit.
do
	local rows, logs = {}, {}
	for i = 1, 50 do
		table.insert(rows, row(i))
	end
	for i = 1, 20 do
		table.insert(logs, log(i, 300))
	end
	local limit = 2000
	local b = Experiment.batches(rows, logs, limit)
	assert(#b > 2, "expected several batches, got " .. #b)
	local nRows, nLogs, nextRow, nextLog = 0, 0, 1, 1
	for _, batch in b do
		local body = Experiment.encode({ rows = batch.rows, logs = batch.logs })
		assert(#body <= limit, `body {#body} > {limit}`)
		assert(#body <= batch.bytes, "bytes estimate is an upper bound")
		for _, r in batch.rows do
			assert(r.seed == nextRow, "row order")
			nextRow += 1
		end
		for _, l in batch.logs do
			assert(l.run.runId == "r" .. nextLog, "log order")
			nextLog += 1
		end
	end
	assert(nextRow == 51 and nextLog == 21, "nothing lost")
end

-- A log bigger than the limit is sent alone.
do
	local b = Experiment.batches({ row(1) }, { log(1, 10), log(2, 5000), log(3, 10) }, 1000)
	local alone = nil
	for _, batch in b do
		for _, l in batch.logs do
			if l.run.runId == "r2" then
				alone = batch
			end
		end
	end
	assert(alone and #alone.logs == 1 and #alone.rows == 0, "oversized log alone")
	assert(#b == 3, "row+small log / big log / small log, got " .. #b)
end
print("ok: sim batches")

-- Item counts are capped per request even when the bytes are tiny.
do
	local rows = {}
	for i = 1, 4500 do
		table.insert(rows, row(i))
	end
	local b = Experiment.batches(rows, {}, 1500000)
	assert(#b == 3, "4500 rows -> 3 batches, got " .. #b)
	for _, batch in b do
		assert(#batch.rows <= 2000, "row cap")
	end
end
print("ok: sim batch caps")
