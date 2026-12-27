-- Something of the game burns out and breaks apart: a car, a barrel, a door. All of it happens to a copy; the real model is only
-- hidden on this client and is back, untouched, when the effect ends. Twin of `_wrecks` in src/flame/cinema.py.
local AssetService = game:GetService("AssetService")
local Bindings = require(script.Parent.Parent.Core.Bindings)
local Curve = require(script.Parent.Parent.Core.Curve)

local Wreck = {}
local BENT = 40 -- no more meshes than this are bent, the largest first

local function plain(name: string): string
	return (string.gsub(string.lower(name), "[_ %.%-]", ""))
end

local function named(part: Instance, top: Instance, words: { string }): boolean
	local at: Instance? = part
	while at and at ~= top do
		local n = plain(at.Name)
		for _, w in words do
			if string.find(n, w, 1, true) then
				return true
			end
		end
		at = at.Parent
	end
	return false
end

-- A copy that only shows: no scripts, no joints, no forces, nothing to bump into.
local function still(model: Instance): Instance?
	local before = model.Archivable
	model.Archivable = true
	local copy = model:Clone()
	model.Archivable = before
	if not copy then
		return nil
	end
	for _, d in copy:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored, d.CanCollide, d.CanTouch, d.CanQuery = true, false, false, false
			d.LocalTransparencyModifier = 0
		elseif
			d:IsA("LuaSourceContainer")
			or d:IsA("Constraint")
			or d:IsA("JointInstance")
			or d:IsA("WeldConstraint")
			or d:IsA("BodyMover")
			or d:IsA("Sound")
			or d:IsA("Light")
			or d:IsA("ParticleEmitter")
			or d:IsA("Humanoid")
		then
			d:Destroy()
		end
	end
	return copy
end

local function glass(part: any): boolean
	return part.Material == Enum.Material.Glass
		or part.Transparency > 0.15 and part.Transparency < 1
		or string.find(string.lower(part.Name), "glass") ~= nil
		or string.find(string.lower(part.Name), "window") ~= nil
end

-- Sheet metal after a blast from inside, the same swellings and creases for a place whichever part it belongs to.
local function dent(at: Vector3, size: Vector3, seed: number): Vector3
	local q = at / size.Y
	local d = Vector3.zero
	for i = 1, 8 do
		local r = Random.new(seed * 31 + i)
		local way = r:NextUnitVector()
		local a = q:Dot(way) * (1.6 + 0.42 * i) * 1.3 + r:NextNumber() * 6.3
		local w = if i < 4 then math.sin(a) else 1 - 2 * math.abs((a / math.pi) % 2 - 1)
		d += r:NextUnitVector() * w * (if i < 4 then 0.035 else 0.055 / (1 + 0.4 * (i - 3)))
	end
	local x, y, z = at.X / size.X * 2, math.clamp(at.Y / size.Y + 0.5, 0, 1), at.Z / size.Z * 2
	local top = math.clamp((y - 0.72) / 0.22, 0, 1) -- the pillars hold: only the sheet between them hangs
	return d * size.Y * (0.35 + 0.65 * math.clamp(y * 2.2, 0, 1))
		- Vector3.yAxis * size.Y * top * (0.015 + 0.1 * math.exp(-((z - 0.1) / 0.26) ^ 2) * math.clamp(1.15 - (x / 0.72) ^ 2, 0, 1))
end

-- It ran into something: the side that struck is pushed in and folds, past that zone nothing moves. Twin of `crushed` in src/flame/model.py.
local function crush(at: Vector3, size: Vector3, c: { number }): Vector3
	local way = Vector3.new(c[1], 0, c[3]).Unit
	local side = Vector3.new(-way.Z, 0, way.X)
	local long, wide = way:Abs():Dot(size), side:Abs():Dot(size)
	local x, y = at:Dot(side) / wide * 2, math.clamp(at.Y / size.Y + 0.5, 0, 1)
	local d = c[4] * math.clamp(1 + (c[5] or 0) * x, 0.15, 2)
	local zone = math.min(0.9, 2.7 * d)
	local u = math.clamp((at:Dot(way) / long + 0.5) / zone, 0, 1)
	local near = 1 - u
	local fold = math.sin(u * 15 + 1.3 * x) * math.min(1, 4 * u) * near
	local bulge = if u < 0.87 then math.sin(math.pi * math.min(1, u * 1.15)) ^ 2 else 0
	local up = bulge * math.clamp((y - 0.32) / 0.3, 0, 1) * (0.55 + 0.45 * math.cos(2.2 * x)) * c[4] * 0.85
		+ fold * 0.1 * c[4] * math.clamp(y * 2, 0, 1)
	local out = math.sign(x) * math.abs(x) ^ 1.5 * (bulge * 0.42 + fold * 0.16) * c[4]
	return way * (d * near ^ 1.5 * long + fold * 0.06 * c[4] * long) + side * (out * long * 0.5) + Vector3.yAxis * (up * long * 0.42)
end

-- Works only where the game owns the mesh and may edit meshes. Everywhere else the part keeps its shape and is only burnt.
local function bend(part: any, frame: CFrame, size: Vector3, seed: number, much: number, into: { number }?)
	local mesh = AssetService:CreateEditableMeshAsync(part.MeshContent)
	local k = part.Size / part.MeshSize
	for _, id in mesh:GetVertices() do
		local at = frame * (mesh:GetPosition(id) * k)
		if into then
			at += crush(at, size, into)
		end
		mesh:SetPosition(id, frame:PointToObjectSpace(at + dent(at, size, seed) * much) / k)
	end
	local new = AssetService:CreateMeshPartAsync(Content.fromObject(mesh), { CollisionFidelity = Enum.CollisionFidelity.Box })
	part:ApplyMesh(new)
	new:Destroy()
end

-- The real one is hidden here, on this client only, until the scope is cleaned.
local function stepAside(target: Instance, scope: any)
	local hidden: { [any]: number } = {}
	local real = target:GetDescendants()
	table.insert(real, target)
	for _, part in real do
		if part:IsA("BasePart") or part:IsA("Decal") then
			hidden[part] = part.LocalTransparencyModifier or 0
			part.LocalTransparencyModifier = 1
		end
	end
	scope:add(function()
		for part, was in hidden do
			part.LocalTransparencyModifier = was
		end
	end)
end

function Wreck.wreck(cast: any, layer: any, live: any)
	local value = cast.bindings.values[layer.binding]
	local target = Bindings.model(value) or (typeof(value) == "Instance" and value:IsA("BasePart") and value or nil)
	if not target then
		return {} -- a plain position: there is nothing to wreck
	end
	if layer.gone then -- used up: a charge that has gone off
		stepAside(target, live.scope)
		return {}
	end
	local top = Instance.new("Model")
	live.scope:add(top)
	local copy = still(target)
	if not copy then
		return {}
	end
	copy.Parent = top
	local base = cast:frame(layer, live) or CFrame.identity

	-- which part belongs to what, and where the whole thing stands on the floor
	local lots: { any } = {}
	for i, q in layer.loose do
		local words = {}
		for _, w in q.names do
			table.insert(words, plain(w))
		end
		lots[i] =
			{ words = words, tracks = q.tracks, gone = q.gone, parts = {}, lo = Vector3.one * math.huge, hi = Vector3.one * -math.huge }
	end
	local body: any = { tracks = layer.tracks, parts = {}, lo = Vector3.one * math.huge, hi = Vector3.one * -math.huge }
	local all = copy:GetDescendants()
	table.insert(all, copy)
	for _, part in all do
		if not part:IsA("BasePart") then
			continue
		end
		if layer.shatter and glass(part) then
			part.Transparency = 1
			continue
		end
		local lot = body
		for _, q in lots do
			if named(part, copy, q.words) then
				lot = q
				break
			end
		end
		local rel = base:ToObjectSpace(part.CFrame)
		local x, y, z = rel.XVector * part.Size.X / 2, rel.YVector * part.Size.Y / 2, rel.ZVector * part.Size.Z / 2
		local half = x:Abs() + y:Abs() + z:Abs()
		lot.lo, lot.hi = lot.lo:Min(rel.Position - half), lot.hi:Max(rel.Position + half)
		if lot.gone then
			part.Transparency = 1
		end
		table.insert(lot.parts, { part = part, rel = rel, color = part.Color, soot = layer.soot[#lot.parts % #layer.soot + 1] })
	end
	local floor = body.lo.Y
	for _, q in lots do
		floor = math.min(floor, q.lo.Y)
	end

	-- the game's own wreck in place of the body
	local own = layer.swap and cast.bindings.values[layer.swap]
	if typeof(own) == "Instance" then
		local other = still(own)
		if other then
			other.Parent = top
			for _, p in body.parts do
				p.part.Transparency = 1
			end
			body.parts = {}
			local pivot = if other:IsA("PVInstance") then other:GetPivot() else CFrame.identity
			local list = other:GetDescendants()
			table.insert(list, other)
			for _, part in list do
				if part:IsA("BasePart") then
					table.insert(body.parts, { part = part, rel = pivot:ToObjectSpace(part.CFrame), color = part.Color, done = true })
				end
			end
		end
	elseif (layer.dent > 0 or layer.crush) and body.lo.X < math.huge then
		local size, mid = body.hi - body.lo, (body.lo + body.hi) / 2
		local meshes = {}
		for _, p in body.parts do
			if p.part:IsA("MeshPart") then
				table.insert(meshes, p)
			end
		end
		table.sort(meshes, function(a, b)
			return a.part.Size.Magnitude > b.part.Size.Magnitude
		end)
		task.spawn(function()
			for i = 1, math.min(BENT, #meshes) do
				if live.scope.dead then
					return
				end
				local p = meshes[i]
				if not pcall(bend, p.part, CFrame.new(-mid) * p.rel, size, layer.seed, layer.dent, layer.crush) then
					return -- this game may not edit its meshes, or does not own them: burnt is all it gets
				end
			end
		end)
	end

	stepAside(target, live.scope)
	top.Parent = cast:folder()

	local ember = live.scope:add(Instance.new("Highlight"))
	ember.DepthMode = Enum.HighlightDepthMode.Occluded
	ember.OutlineTransparency = 1
	ember.FillColor = Color3.fromRGB(255, 84, 16)
	ember.FillTransparency = 1
	ember.Adornee = top
	ember.Parent = top

	local function turned(tracks: any, t: number): (Vector3, CFrame)
		local rx, ry, rz = Curve.sample3(tracks.turn, t)
		return Vector3.new(Curve.sample3(tracks.move, t)), CFrame.fromEulerAnglesYXZ(math.rad(rx), math.rad(ry), math.rad(rz))
	end
	local charred = false
	return {
		update = function(t: number)
			local burnt = Curve.value(layer.tracks.burnt, t)
			local move, turn = turned(body.tracks, t)
			local here = base * CFrame.new(move) * turn
			for _, p in body.parts do
				p.part.CFrame = here * p.rel
			end
			for _, q in lots do
				if #q.parts == 0 or q.gone then
					continue
				end
				local at, spin = turned(q.tracks, t)
				local mid, half = (q.lo + q.hi) / 2, (q.hi - q.lo) / 2
				local reach = math.abs(spin.XVector.Y) * half.X + math.abs(spin.YVector.Y) * half.Y + math.abs(spin.ZVector.Y) * half.Z
				local low = mid.Y + at.Y - reach
				at += Vector3.new(0, math.max(0, floor - low), 0) -- nothing sinks into the ground it stands on
				local place = base * CFrame.new(mid + at) * spin * CFrame.new(-mid)
				for _, p in q.parts do
					p.part.CFrame = place * p.rel
				end
			end
			local groups = { body }
			for _, q in lots do
				table.insert(groups, q)
			end
			for _, g in groups do
				for _, p in g.parts do
					if not p.done then
						p.part.Color = p.color:Lerp(Color3.new(p.soot[1], p.soot[2], p.soot[3]), burnt)
					end
				end
			end
			if not charred and burnt > 0.5 then -- a picture of clean paint would show through the soot
				charred = true
				for _, d in copy:GetDescendants() do
					if d:IsA("SurfaceAppearance") or d:IsA("Decal") then
						d:Destroy()
					elseif d:IsA("BasePart") then
						d.Material = Enum.Material.CorrodedMetal
						d.Reflectance = 0
						if d:IsA("MeshPart") then
							d.TextureID = ""
						end
					end
				end
			end
			ember.FillTransparency = 1 - math.clamp(Curve.value(layer.tracks.heat, t) * 0.05, 0, 0.4) * cast.alpha
		end,
	}
end

return Wreck
