-- Every effect at every tier: plays through, cancels at any phase, stops within bounds, and leaves nothing behind.
local roblox = require("@lune/roblox")
local Host = require("../host")
local U = require("../util")
local CF = roblox.CFrame

return function(o)
	local mine = {} -- this process's share of the effects
	local names = {}
	for id in o.effects do
		table.insert(names, id)
	end
	table.sort(names)
	for i, id in names do
		if i % o.of == o.shard then
			table.insert(mine, id)
		end
	end
	local function fresh(options)
		local h = Host.new(options)
		local F = h.install(o.runtime, o.effects)
		local root = h.game:GetService("ReplicatedStorage").Flame
		return h, F, h.require(root.Motion.Rig)
	end
	local h, F, Rig = fresh({ editable = true })
	local function planOf(id, tier)
		return h.require(h.effects[id][tier or "high"])
	end

	-- 1. Every effect at every tier plays to its end, fires each marker once, warns about nothing and leaves nothing.
	for _, id in mine do
		for _, tier in { "high", "medium", "low", "emergency" } do
			local plan = planOf(id, tier)
			local seen = {}
			local cast = F.Play(id, {
				bindings = U.bindings(h, plan, Rig),
				quality = tier,
				camera = "cinematic",
				onMarker = function(m)
					seen[m] = (seen[m] or 0) + 1
				end,
			})
			U.check(cast.Status == "playing", `{id} {tier}: {cast.Error}`)
			if plan.loop then
				cast:Release()
			end
			h.run(plan.duration + 0.05, 24)
			U.check(cast.Reason == "completed", `{id} {tier}: ended as {cast.Reason or cast.Status}`)
			local told = {} -- without editable meshes a body is still cut in two, only plain inside, and it says so: that is meant
			for _, w in cast.Warnings do
				if not string.find(w, "the inside of the cut is drawn plain", 1, true) then
					table.insert(told, w)
				end
			end
			U.check(#told == 0, `{id} {tier}: {told[1]}`)
			for _, m in plan.markers do
				U.check(seen[m.id] == 1, `{id} {tier}: marker {m.id} fired {seen[m.id] or 0} times`)
			end
			U.clean(h, F, `{id} {tier}`)
			U.drop(h)
			U.check(h.camera.CameraType == roblox.Enum.CameraType.Custom and h.camera.FieldOfView == 70, `{id} {tier}: camera not restored`)
		end
	end

	-- 2. Cancelling at any phase, twice, and from inside a marker callback.
	for _, id in mine do
		local plan = planOf(id)
		for i = 0, 4 do
			local cast = F.Play(id, { bindings = U.bindings(h, plan, Rig), camera = "cinematic" })
			h.run(plan.duration * i / 4.5, 20)
			cast:Cancel()
			cast:Cancel()
			U.check(cast.Status == "cancelled", `{id}: cancel at phase {i} gave {cast.Status}`)
			U.clean(h, F, `{id} cancelled at phase {i}`)
			U.drop(h)
		end
		local cast
		cast = F.Prepare(id, { bindings = U.bindings(h, plan, Rig) })
		local after = 0
		cast.Marker:Connect(function()
			cast:Cancel()
			after += 1
		end)
		cast:Start()
		h.run(0.5)
		U.check(after == 1, `{id}: {after} markers after cancelling in the first`)
		U.clean(h, F, id .. " cancelled in a marker")
	end

	-- 3. A graceful stop is bounded and idempotent.
	for _, id in mine do
		local plan = planOf(id)
		local cast = F.Play(id, { bindings = U.bindings(h, plan, Rig) })
		h.run(plan.duration * 0.4, 30)
		cast:Stop(0.3)
		cast:Stop(2)
		h.run(3.2, 20)
		U.check(cast.Reason == "stopped", `{id}: stop ended as {cast.Reason or cast.Status}`)
		U.clean(h, F, id .. " stopped")
		U.drop(h)
	end
end
