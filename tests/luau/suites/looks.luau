-- Glowing edges ride their stones, a crater opens the floor it was given and gives it back, burning cloth goes away.
local roblox = require("@lune/roblox")
local Host = require("../host")
local U = require("../util")
local CF, V3 = roblox.CFrame, roblox.Vector3

return function(o)
	local function play(options, extra)
		local h = Host.new(options)
		local F = h.install(o.runtime, o.effects)
		local root = h.game:GetService("ReplicatedStorage").Flame
		local plan = h.require(h.effects.looks[(extra or {}).quality or "high"])
		F.Preload({ "looks" })
		local given = { bindings = U.bindings(h, plan, h.require(root.Motion.Rig)), quality = "high" }
		for k, v in extra or {} do
			given[k] = v
		end
		local cast = F.Prepare("looks", given)
		return h, F, cast, plan, root
	end
	local function find(plan, test)
		for _, l in plan.layers do
			if test(l) then
				return l
			end
		end
		return nil
	end

	-- 1. Strips exist, sit on the part they belong to, and are gone at the end.
	local h, F, cast, plan = play({ editable = true })
	cast:Start(0)
	h.run(0.8, 30)
	local neon, lit = 0, 0
	for _, d in cast.root:GetDescendants() do
		if d:IsA("MeshPart") and d.Material == roblox.Enum.Material.Neon then
			neon += 1
			if d.Transparency < 1 then
				lit += 1
			end
			U.check(d.CFrame.X == d.CFrame.X and d.Size.X >= 0, "a strip has a bad place or size")
		end
	end
	U.check(neon >= 8 and lit >= 4, `strips: {neon} made, {lit} lit`)
	U.check(not cast.opened, "the floor was opened without being asked")
	local top = find(plan, function(l)
		return l.opens
	end)
	local raised = cast:frame(top, {})
	U.near(
		raised.Y - cast.bindings:get(top.binding).Y,
		top.offset[2] + top.raise[1],
		1e-3,
		"a crater without a floor stands above the ground"
	)
	h.run(3, 30)
	U.check(#cast.Warnings == 0, `warned: {cast.Warnings[1]}`)
	U.clean(h, F, "looks")
	U.check(h.meshes >= 0, "editable meshes were destroyed twice")

	-- 2. With a floor: a copy with the hole is shown, the original only hidden here, and everything comes back.
	h, F, cast, plan = play({ editable = true })
	local floor = roblox.Instance.new("Part")
	floor.Size, floor.CFrame, floor.Name = V3.new(200, 4, 200), CF.new(0, -2, 0), "Floor"
	floor.LocalTransparencyModifier = 0 -- the simulated host has no default for it
	floor.Parent = h.workspace
	cast.options.ground = floor
	cast:Start(0)
	h.run(0.3, 30)
	U.check(floor.LocalTransparencyModifier == 0, "the floor vanished before the hit")
	h.run(0.4, 30)
	U.check(cast.opened and floor.LocalTransparencyModifier == 1, "the floor did not open")
	U.check(#h.cuts == 2 and h.cuts[1].part == floor and floor.Parent == h.workspace, "the original floor was touched")
	U.near(
		cast:frame(top, {}).Y - cast.bindings:get(top.binding).Y,
		top.offset[2],
		1e-3,
		"in an open floor the crater lies where it was drawn"
	)
	local tear = find(plan, function(l)
		return l.opensLength
	end)
	for _, c in h.cuts do
		if c.count > 1 then
			local from = cast.bindings:get(tear.binding)
			U.check(c.count == 7 and c.last.X < tear.opens * 2, "a tear is cut out by a row of boxes")
			U.near(
				(from:PointToObjectSpace(c.last.Position) - V3.new(0, -25, tear.opensLength * 0.894)).Magnitude,
				0,
				0.2,
				"the last box lies near the end of the tear"
			)
		else
			U.near(c.cutter.Y, cast.bindings:get(top.binding).Y - 25, 0.2, "the round hole is where the crater is")
		end
	end
	cast:Cancel()
	U.check(floor.LocalTransparencyModifier == 0 and floor.Parent == h.workspace, "the floor was not given back")
	floor.Parent = nil
	U.clean(h, F, "opened floor")

	-- 3. A floor that cannot be cut leaves the raised crater and says so.
	h, F, cast = play({ editable = true, cut = false })
	floor.Parent = h.workspace
	cast.options.ground = { floor }
	cast:Start(0)
	h.run(3, 30)
	U.check(cast.Reason == "completed" and #cast.Warnings == 2 and floor.LocalTransparencyModifier == 0, "a floor that cannot be cut")
	floor.Parent = nil

	-- 4. With pictures: paintings on meshes are decals that shine, slide and fade, and the part under them is clear.
	do
		local h3 = Host.new({ editable = true })
		local F3 = h3.install(o.runtime, o.effects)
		local assets = h3.require(h3.effects.looks.Assets)
		for _, row in assets do
			if row.kind == "texture" or row.kind == "image" or row.kind == "flipbook" then
				row.images = { high = "rbxassetid://1" }
			end
		end
		local plan3 = h3.require(h3.effects.looks.high)
		F3.Preload({ "looks" })
		local cast3 = F3.Prepare(
			"looks",
			{ bindings = U.bindings(h3, plan3, h3.require(h3.game:GetService("ReplicatedStorage").Flame.Motion.Rig)), quality = "high" }
		)
		cast3:Start(0)
		h3.run(0.8, 30)
		local shining = 0
		for _, d in cast3.root:GetDescendants() do
			if d:IsA("Decal") and d.Parent:IsA("MeshPart") then
				U.check(d.Transparency >= 0 and d.Transparency <= 1 and d.UVOffset.X == d.UVOffset.X, "a painting has a bad value")
				if d.EmissiveStrength > 0 then
					shining += 1
				end
			end
		end
		U.check(shining > 0, "no painting shines")
		h3.run(3, 30)
		U.check(#cast3.Warnings == 0, `with pictures: {cast3.Warnings[1]}`)
	end

	-- 5. Burning cloth: whole at first, gone behind the front.
	local h2 = Host.new()
	h2.install(o.runtime, o.effects)
	local Sheet = h2.require(h2.game:GetService("ReplicatedStorage").Flame.VFX.Sheet)
	local whole = Sheet.burnt({ burnFrom = { 0.5, 0.5 } }, 0, 0.5, 0.5, 1)
	local gone = Sheet.burnt({ burnFrom = { 0.5, 0.5 } }, 2, 0.1, 0.9, 1)
	local near = Sheet.burnt({ burnFrom = { 0.5, 0.5 } }, 0.6, 0.5, 0.5, 1)
	local far = Sheet.burnt({ burnFrom = { 0.5, 0.5 } }, 0.6, 0, 0, 1)
	U.check(whole == 1 and gone == 0 and near < far, "the fire front does not run outward")

	-- 6. Calm picture and low quality still play without strips.
	h, F, cast = play({ editable = true }, { quality = "low" })
	cast:Start(0)
	h.run(3, 30)
	U.check(cast.Reason == "completed" and #cast.Warnings == 0, `low: {cast.Warnings[1]}`)
end
