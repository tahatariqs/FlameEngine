-- lune run tests/luau/run.luau <suite> <runtime folder> <build folder> [golden.json]
local fs = require("@lune/fs")
local process = require("@lune/process")
local Util = require("./util")
local suite, runtime, build, golden = table.unpack(process.args)
-- A suite may be split over processes as name:shard:of.
local name, shard, of = table.unpack(string.split(suite, ":"))
local effects = {}
for _, id in fs.readDir(build) do
	if fs.isDir(`{build}/{id}/effect`) then
		effects[id] = `{build}/{id}/effect`
	end
end
require("./suites/" .. name)({ runtime = runtime, effects = effects, golden = golden, shard = tonumber(shard) or 0, of = tonumber(of) or 1 })
Util.report()
