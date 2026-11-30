local fs = require("@lune/fs")
local process = require("@lune/process")
local stdio = require("@lune/stdio")

local failed = 0
for _, name in fs.readDir("tests") do
	if name:match("%.luau$") and name ~= "run.luau" then
		local r = process.exec("lune", { "run", "tests/" .. name:gsub("%.luau$", "") })
		stdio.write(r.stdout)
		if not r.ok then
			failed += 1
			stdio.write(r.stderr)
			print(`FAIL {name}`)
		else
			print(`PASS {name}`)
		end
	end
end
if failed > 0 then
	process.exit(1)
end
