-- Many solid pieces on authored paths: orbiting matter, loose debris and prepared fractures. They never collide, never
-- block rays and never touch the real map.
local Choreo = require(script.Parent.Parent.Core.Choreo)
local Curve = require(script.Parent.Parent.Core.Curve)
local Edges = require(script.Parent.Edges)
local Meshes = require(script.Parent.Meshes)
local Native = require(script.Parent.Parent.Core.Native)

local Pieces = {}
local HIDDEN = CFrame.new(0, -5000, 0)

local function v3(a: any): Vector3
	return Vector3.new(a[1], a[2], a[3])
end

-- How much of a loose stone is left this close to the camera.
local function near(at: CFrame, size: any, scale: number): number
	local camera = workspace.CurrentCamera
	if not camera then
		return 1
	end
	return Choreo.clear((at.Position - camera.CFrame.Position).Magnitude, math.max(size[1], size[2], size[3]) * scale)
end

-- Makes one part per piece and returns the list plus an apply(poses) that moves them in a single engine call.
local function group(cast: any, layer: any, live: any, count: number, dress: (any, number) -> ())
	local folder, meshes = cast:folder(), {}
	for i, asset in { layer.asset, table.unpack(layer.variants or {}) } do
		meshes[i] = Meshes.get(cast, asset) or false
	end
	local skin = cast:image(layer.skin)
	local material, clear = Native.material(layer.material)
	live.solid = 1 - clear
	local parts, poses = {}, {}
	for i = 1, count do
		local p
		local mesh = #meshes > 0 and meshes[(i - 1) % #meshes + 1]
		if mesh then
			p = Meshes.clone(mesh[1], live.scope, folder)
			Native.skin(p, skin)
		else
			p = Native.borrow(live.scope, "Part", folder)
			if layer.shape then
				p.Shape = (Enum.PartType :: any)[layer.shape]
			end
		end
		p.Material = material
		dress(p, i)
		parts[i], poses[i] = p, HIDDEN
	end
	local owners = {}
	local list = { layer.asset, table.unpack(layer.variants or {}) }
	for i, p in parts do
		owners[i] = { part = p, asset = list[(i - 1) % math.max(1, #list) + 1] }
	end
	return parts, poses, if #list > 0 then Edges.attach(cast, layer, live, owners) else nil
end

local function paint(cast: any, layer: any, q: any): Color3
	local tint = cast:tint(layer)
	if tint then
		return tint
	end
	local c = layer.tint and layer.tint[q.c + 1]
	return if c then Color3.new(c[1], c[2], c[3]) else Color3.new(0.5, 0.5, 0.5)
end

local function amount(cast: any, layer: any): number
	return math.clamp(math.round(#layer.pieces * math.min(1, cast.intensity)), 1, #layer.pieces)
end

function Pieces.orbit(cast: any, layer: any, live: any)
	local count = amount(cast, layer)
	local r = layer.rotation
	local plane = CFrame.new(0, 0, 0, r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9])
	local flat = plane:Inverse()
	local tr = layer.tracks
	-- The same effect cast twice should not look identical, so the whole arrangement turns by the seed.
	local roll = if cast.options.seed then (cast.options.seed % 360) * math.pi / 180 else 0
	local parts, poses, edges = group(cast, layer, live, count, function(p, i)
		p.Color = paint(cast, layer, layer.pieces[i])
		p.Transparency = 1
	end)
	return {
		update = function(t: number)
			local pose = cast:frame(layer, live)
			if not pose then
				return
			end
			local base = pose * flat -- the ground stays level; only the orbit plane tilts
			local opacity = Curve.value(tr.opacity, t) * cast.alpha
			local color = if tr.color then cast:color(layer, tr.color, t) else nil
			for i, p in parts do
				local q = layer.pieces[i]
				local at, scale = Choreo.orbit(q, layer, plane, t, roll)
				scale *= near(base * at, q.s, scale)
				if scale * opacity <= 0.02 then
					poses[i] = HIDDEN
				else
					poses[i] = base * at
					p.Size = v3(q.s) * scale
					p.Transparency = 1 - opacity * live.solid
					if color then
						p.Color = color
					end
				end
			end
			workspace:BulkMoveTo(parts, poses, Enum.BulkMoveMode.FireCFrameChanged)
			if edges then
				edges(t, opacity)
			end
		end,
	}
end

local function ballistic(cast: any, layer: any, live: any, count: number, parts: any, poses: any, early: ((any) -> CFrame)?, edges: any?)
	local tr = layer.tracks or {}
	live.base, live.scale = {}, {}
	return {
		update = function(t: number)
			local pose = cast:frame(layer, live)
			if not pose then
				return
			end
			local age = t - layer.start
			local color = if tr.color then cast:color(layer, tr.color, t) else nil
			for i = 1, count do
				local q, p = layer.pieces[i], parts[i]
				local at, fade, size = Choreo.piece(q, layer, age)
				if not at and early and age < q.d then
					at, fade, size = early(q), 1, Vector3.one
				end
				local k = cast.alpha
				if at and k > 0 and not early then
					k *= near(pose * at, q.s, k)
				end
				size *= k
				if not at or fade * k <= 0.02 then
					poses[i] = HIDDEN
					live.scale[i] = Vector3.zero
				else
					local offset = live.offsets and live.offsets[i]
					local world = pose * (if layer.normal then Choreo.half(q, layer, t) * at else at)
					live.base[i], live.scale[i] = world, size
					poses[i] = if offset then world * CFrame.new(offset * size) else world
					p.Size = (live.sizes and live.sizes[i] or v3(q.s)) * size
					p.Transparency = 1 - live.solid
					if color then
						p.Color = color
					end
				end
			end
			workspace:BulkMoveTo(parts, poses, Enum.BulkMoveMode.FireCFrameChanged)
			if edges then
				edges(t, cast.alpha)
			end
		end,
	}
end

function Pieces.debris(cast: any, layer: any, live: any)
	local count = amount(cast, layer)
	local parts, poses, edges = group(cast, layer, live, count, function(p, i)
		p.Color = paint(cast, layer, layer.pieces[i])
	end)
	return ballistic(cast, layer, live, count, parts, poses, nil, edges)
end

-- The pieces were cut ahead of time. Until each one's moment comes it holds its place in the whole, so the swap from
-- your intact object is invisible. Flame never edits that object: hide or move it from your own code on the marker.
function Pieces.fracture(cast: any, layer: any, live: any)
	local prepared = Meshes.get(cast, layer.asset)
	local by, inside = {}, {}
	for _, entry in prepared or {} do
		(if entry.seam then inside else by)[entry.name] = entry
	end
	local folder = cast:folder()
	local material, clear = Native.material(layer.material)
	live.solid = 1 - clear
	local seam = layer.tracks.seamColor
	local parts, poses, hot = {}, {}, {}
	local skin, seamSkin = cast:image(layer.skin), cast:image(layer.seamSkin)
	live.sizes, live.offsets = {}, {}
	for i, q in layer.pieces do
		local entry, inner = by[q.id], inside[q.id]
		if not entry and inner then -- a crumb from deep inside is all cut face
			entry, inner = inner, nil
		end
		local p
		if entry then
			p = Meshes.clone(entry, live.scope, folder)
			live.sizes[i] = entry.size * layer.scale
			-- Prepared pieces are centred on their own bounds; the plan's pose is the piece's centre of mass.
			live.offsets[i] = entry.offset.Position * layer.scale
		else
			p = Native.borrow(live.scope, "Part", folder)
		end
		p.Material = material
		p.Color = Color3.new(0.13, 0.13, 0.16)
		Native.skin(p, skin)
		if q.seam and (inner or not entry) then -- the inside of the cut glows: real cut faces when the mesh is ready, else a thin plate
			local face, size, offset
			if inner then
				face = Meshes.clone(inner, live.scope, folder)
				size, offset = inner.size * layer.scale, inner.offset.Position * layer.scale
			else
				face = Native.borrow(live.scope, "Part", folder)
				local s = v3(q.s)
				size = Vector3.new(s.X * 0.96, 0.08, s.Z * 0.96)
				offset = Vector3.new(0, (if q.o[2] >= 0 then -1 else 1) * s.Y / 2, 0)
			end
			face.Material = if clear > 0 then material else Enum.Material.Neon
			Native.skin(face, seamSkin)
			table.insert(hot, { part = face, index = i, size = size, offset = offset })
		end
		parts[i], poses[i] = p, HIDDEN
	end
	local owners = {}
	for i, q in layer.pieces do
		owners[i] = { part = parts[i], asset = layer.asset, name = q.id }
	end
	local object = ballistic(cast, layer, live, #layer.pieces, parts, poses, function(q: any): CFrame
		return CFrame.new(q.o[1], q.o[2], q.o[3])
	end, Edges.attach(cast, layer, live, owners))
	local move = object.update
	object.update = function(t: number, dt: number)
		move(t, dt)
		local color = cast:color(layer, seam, t)
		local glow = math.clamp(Curve.value(layer.tracks.seamGlow, t), 0, 1)
		color = Color3.new(color.R * glow, color.G * glow, color.B * glow)
		for _, h in hot do
			local k = live.scale and live.scale[h.index] or Vector3.zero
			h.part.Color = color
			h.part.CFrame = if k ~= Vector3.zero then live.base[h.index] * CFrame.new(h.offset * k) else HIDDEN
			h.part.Size = h.size * k:Max(Vector3.one * 0.01)
		end
	end
	return object
end

return Pieces
