-- Development tools, preloading, optional live surfaces, and running with parts of the runtime missing.
local roblox = require("@lune/roblox")
local Host = require("../host")
local U = require("../util")
local CF = roblox.CFrame

return function(o)
	local h = Host.new()
	local F = h.install(o.runtime, o.effects)
	local RS = h.game:GetService("ReplicatedStorage")
	local Rig = h.require(RS.Flame.Motion.Rig)
	local function bind(id)
		return U.bindings(h, h.require(h.effects[id].high), Rig)
	end
	local b = bind("black-hole")
	local cast = F.Play("black-hole", { bindings = b, quality = "high" })
	h.run(1)
	F.Dev.Pause(cast)
	local t = cast.clock.time
	h.run(1)
	U.check(cast.clock.time == t, "pause must hold the clock")
	F.Dev.Step(cast, 0.1)
	U.near(cast.clock.time, t + 0.1, 1e-6, "step")
	F.Dev.Pause(cast, false)
	F.Dev.Rate(cast, 0.5)
	h.run(1)
	U.near(cast.clock.time, t + 0.6, 0.02, "half speed")
	local again, approximate = F.Dev.Seek(F, cast, 5)
	U.near(again.clock.time, 5, 1e-6, "seek")
	U.check(approximate and again.paused and cast.Status == "cancelled", "seek must report approximate particles")
	-- Seeking and playing through agree for everything that is not a particle.
	local function snapshot(c)
		local out = {}
		for _, d in c.root:GetDescendants() do
			if d:IsA("Part") or d:IsA("MeshPart") then
				table.insert(out, string.format("%s %.2f %.2f %.2f %.2f", d.ClassName, d.CFrame.X, d.CFrame.Y, d.CFrame.Z, d.Size.X))
			end
		end
		table.sort(out)
		return table.concat(out, "\n")
	end
	local sought = snapshot(again)
	again:Cancel()
	local played = F.Prepare("black-hole", { bindings = b, quality = "high" })
	played:Start()
	F.Dev.Pause(played)
	for _ = 1, 50 do
		F.Dev.Step(played, 0.1)
	end
	U.check(snapshot(played) == sought, "seeking to 5 s shows a different scene than playing to 5 s")
	F.StopAll()
	local off = F.Dev.Loop(F, "impact-spray", { bindings = { contact = CF.new() } }, 0.1)
	h.run(4)
	off()
	h.run(1)
	U.clean(h, F, "dev tools")
	U.check(buffer.tostring(F.Dev.decode("Rmxhb" .. "WUh")) == "Flame!", "base64")

	-- Preload: slow assets hit the timeout, failures are reported, and nothing resumes twice.
	for id in o.effects do
		for _, row in h.require(h.effects[id].Assets) do
			row.images = { high = "rbxassetid://1" }
		end
	end
	local result
	h.preload = function() end
	h.spawn(function()
		result = { F.Preload({ "black-hole" }, 1) }
	end)
	U.check(result and result[1], `instant preload: {result and result[2][1]}`)
	h.preload = function(list, fn)
		fn(list[1], roblox.Enum.AssetFetchStatus.Failure)
	end
	h.spawn(function()
		result = { F.Preload({ "black-hole", "nope" }, 1) }
	end)
	U.check(result[1] == false and #result[2] == 2, "a failed download and an unknown effect are both reported")
	h.run(2)
	U.check(#h.errors == 0, `preload: {h.errors[1]}`)

	-- Runtime with only VFX core: motion and camera layers are skipped with a clear warning, not an error.
	local h2 = Host.new()
	local F2 = h2.install(o.runtime, o.effects, { Motion = true, Camera = true, Net = true, Dev = true })
	cast = F2.Play("impact-spray", { bindings = { contact = CF.new() } })
	h2.run(1.3)
	U.check(cast.Reason == "completed" and #cast.Warnings == 0, "impact-spray must not need Motion, Camera, Net or Dev")
	cast = F2.Play("downhill-crash", { bindings = { contact = CF.new() }, camera = "accent" })
	h2.run(2.5)
	U.check(cast.Reason == "completed" and string.find(cast.Warnings[1] or "", "not installed"), "a missing module must be named")
	U.clean(h2, F2, "partial install")

	-- Live surfaces and built meshes, with memory available: made, updated, and freed.
	local h3 = Host.new({ editable = true })
	local F3 = h3.install(o.runtime, o.effects)
	F3.Settings.dynamicSurfaces = true
	local Rig3 = h3.require(h3.game:GetService("ReplicatedStorage").Flame.Motion.Rig)
	for _, id in { "painted-ribbon", "black-hole", "basalt-cut", "spectral-sword", "frost-chain" } do
		F3.Preload({ id }, 1)
		local plan = h3.require(h3.effects[id].high)
		cast = F3.Play(id, { bindings = U.bindings(h3, plan, Rig3), quality = "high" })
		h3.run(plan.duration * 0.6, 30)
		U.check(#cast.Warnings == 0, `{id} with live meshes: {cast.Warnings[1]}`)
		cast:Cancel()
		U.clean(h3, F3, id .. " with live meshes")
	end
	local keep = h3.meshes
	cast = F3.Play("painted-ribbon", { bindings = { root = CF.new() }, quality = "high" })
	h3.run(1)
	U.check(
		h3.meshes >= keep + 2,
		`the ribbon did not use live surfaces: {h3.require(h3.game:GetService("ReplicatedStorage").Flame.VFX.Surfaces).lastError}`
	)
	cast:Cancel()
	U.check(h3.meshes == keep, `{h3.meshes - keep} live meshes leaked`)
end
