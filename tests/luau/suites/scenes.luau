-- The large scenes: carried places match the toolkit, live cloth tears without a jump, a repeat looks the same, and an
-- interrupted scene gives everything back.
local fs = require("@lune/fs")
local serde = require("@lune/serde")
local roblox = require("@lune/roblox")
local Host = require("../host")
local U = require("../util")
local CF, V3 = roblox.CFrame, roblox.Vector3

return function(o)
	local function fresh(options)
		local h = Host.new(options)
		local F = h.install(o.runtime, o.effects)
		local root = h.game:GetService("ReplicatedStorage").Flame
		return h, F, h.require(root.Motion.Rig), root
	end
	local g = serde.decode("json", fs.readFile(o.golden))
	local ids = {}
	for id in g do
		table.insert(ids, id)
	end
	table.sort(ids)

	local function snapshot(c)
		local out = {}
		for _, d in c.root:GetDescendants() do
			if d:IsA("Part") or d:IsA("MeshPart") or d:IsA("Attachment") then
				table.insert(out, string.format("%s %.3f %.3f %.3f", d.ClassName, d.CFrame.X, d.CFrame.Y, d.CFrame.Z))
			end
		end
		table.sort(out)
		return table.concat(out, "\n")
	end

	for i, id in ids do
		if i % o.of ~= o.shard then
			continue
		end
		local want = g[id]
		local h, F, Rig = fresh()
		local plan = h.require(h.effects[id].high)

		-- 1. Every carried place is where the preview says it is, while the hands and targets that carry it move.
		local now, given = 1, {}
		for name, list in want.given do
			given[name] = function()
				return CF.new(table.unpack(list[now], 1, 12))
			end
		end
		local cast = F.Prepare(id, { bindings = given, quality = "high" })
		cast:Start(0)
		F.Dev.Pause(cast)
		local worst = 0
		for k, t in want.times do
			now = k
			F.Dev.Step(cast, t - cast.clock.time)
			for name, list in want.carried do
				local at, w = cast.bindings:get(name), list[k]
				local far = if at then (at.Position - V3.new(w[1], w[2], w[3])).Magnitude else math.huge
				worst = math.max(worst, far)
				U.check(far < 0.05, `{id}: '{name}' is {far} studs off at {t}`)
			end
		end
		cast:Cancel()
		U.clean(h, F, id .. " carried places")

		-- 2. Casting again with the same seed, over the top of the first, repeats the scene exactly and shares nothing.
		local b = U.bindings(h, plan, Rig)
		local function pose(options)
			local c = F.Prepare(id, options)
			c:Start()
			F.Dev.Pause(c)
			F.Dev.Step(c, plan.duration * 0.3)
			F.Dev.Step(c, plan.duration * 0.25)
			return c
		end
		local one = pose({ bindings = b, seed = 11, quality = "high" })
		local two = pose({ bindings = b, seed = 11, quality = "high" })
		U.check(#snapshot(one) > 0 and snapshot(one) == snapshot(two), `{id}: a replay with the same seed looks different`)
		one:Cancel()
		F.Dev.Step(two, 0.1)
		U.check(two.Status == "playing" and #two.Warnings == 0, `{id}: cancelling one cast disturbed the other: {two.Warnings[1]}`)
		two:Cancel()
		U.clean(h, F, id .. " replayed")

		-- 3. The thing it depends on is destroyed mid-scene: it ends by itself and hands the camera and lights back.
		local lighting = h.game:GetService("Lighting")
		local extra = #lighting:GetChildren()
		local part = roblox.Instance.new("Part")
		part.Parent = h.workspace
		b[plan.anchor] = part
		cast = F.Play(id, { bindings = b, camera = "cinematic", quality = "high" })
		h.run(plan.duration * 0.5, 30)
		U.check(h.camera.CameraType ~= roblox.Enum.CameraType.Custom, `{id}: the directed camera never took over`)
		part.Parent = nil
		h.run(3.5, 30)
		U.check(cast.Reason == "cancelled" or cast.Reason == "stopped", `{id}: losing its anchor ended as {cast.Reason or cast.Status}`)
		U.check(h.camera.CameraType == roblox.Enum.CameraType.Custom and h.camera.FieldOfView == 70, id .. ": camera not restored")
		U.check(#lighting:GetChildren() == extra, id .. ": screen effects left in Lighting")
		U.clean(h, F, id .. " after losing its anchor")
		U.drop(h)

		-- 4. With live meshes allowed, the same scene still runs clean, and a cloth that lets go does not jump.
		local h2, F2, Rig2, root = fresh({ editable = true })
		F2.Settings.dynamicSurfaces = true
		F2.Preload({ id }, 1)
		local keep = h2.meshes
		cast = F2.Prepare(id, { bindings = U.bindings(h2, plan, Rig2), quality = "high" })
		cast:Start()
		F2.Dev.Pause(cast)
		local cloth
		for _, l in plan.layers do
			cloth = cloth or (l.kind == "surface" and #l.patches > 0 and l) or nil
		end
		if cloth then
			local Choreo, Sheet = h2.require(root.Core.Choreo), h2.require(root.VFX.Sheet)
			local first = math.huge
			for _, p in cloth.patches do
				first = math.min(first, p.release)
			end
			F2.Dev.Step(cast, first + 0.05)
			U.check(h2.meshes >= keep + 1, `{id}: the cloth is not a live mesh: {h2.require(root.VFX.Surfaces).lastError}`)
			local points, faces = Sheet.cut(cloth)
			U.check(#faces > 0 and #faces // 3 < 20000 and #points < 60000, `{id}: {#faces // 3} triangles`)
			local area = 0
			for k = 1, #faces, 3 do
				local a, c, d = points[faces[k]], points[faces[k + 1]], points[faces[k + 2]]
				area += math.abs((c[1] - a[1]) * (d[2] - a[2]) - (d[1] - a[1]) * (c[2] - a[2])) / 2
			end
			U.near(area, 1, 0.02, `{id}: the torn pieces together cover`)
			local sheet, step = Choreo.sheet(cloth, points), 1 / 240
			local a, b_, c = {}, {}, {}
			Choreo.surface(cloth, first - step, sheet, a)
			Choreo.surface(cloth, first, sheet, b_)
			Choreo.surface(cloth, first + step, sheet, c)
			local jump = 0
			for k = 1, #points do
				jump = math.max(jump, (c[k] - b_[k] - (b_[k] - a[k])).Magnitude)
			end
			U.check(jump < 0.02, `{id}: a point changed speed by {jump / step} studs a second at the break`)
		end
		while cast.clock.time < plan.duration * 0.9 do
			F2.Dev.Step(cast, plan.duration / 12)
		end
		U.check(#cast.Warnings == 0, `{id} with live meshes: {cast.Warnings[1]}`)
		cast:Cancel()
		U.check(h2.meshes == keep, `{id}: {h2.meshes - keep} live meshes leaked`)
		U.clean(h2, F2, id .. " with live meshes")
	end
end
