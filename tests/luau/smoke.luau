local process = require("@lune/process")
local Host = require("./host")
local h = Host.new()
local F = h.install(process.args[1], { ["impact-spray"] = process.args[2] })
print("effects", table.concat(F.List(), ","))
local got = {}
local c = F.Play("impact-spray", {
	bindings = { contact = require("@lune/roblox").CFrame.new(1, 2, 3) },
	onMarker = function(id)
		table.insert(got, id)
	end,
	quality = "high",
})
print(c.Status, c.Error, #c.Warnings, table.concat(c.Warnings, "\n"))
for _, t in { 0.05, 0.08, 0.35, 0.6, 0.2 } do
	h.run(t)
	local s = F.Stats()
	print(string.format("t=%.2f casts=%d res=%d inst=%d idle=%d %s", h.time, s.casts, s.resources, s.instances, s.idle, c.Status))
end
for _, e in h.emits do
	print("emit", e.name, e.count, e.time)
end
print("markers", table.concat(got, ","), c.Reason, #h.errors, h.errors[1], h.warnings[1])
