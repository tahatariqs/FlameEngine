-- A long creature swimming along an authored path: a rigid head with a hinged jaw, and a body that bends.
-- The head uses the prepared mesh. The body is a chain of overlapping solids by default; with
-- Flame.Settings.dynamicSurfaces the real body, fins and tail are bent live.
local Choreo = require(script.Parent.Parent.Core.Choreo)
local Curve = require(script.Parent.Parent.Core.Curve)
local Meshes = require(script.Parent.Meshes)
local Native = require(script.Parent.Parent.Core.Native)
local Surfaces = require(script.Parent.Surfaces)

local Spine = {}
local TAU = math.pi * 2
local WHITE = Color3.new(1, 1, 1)
-- How much of the light travelling inside shows through each part.
local SHARE = {
	["body-belly"] = 1,
	["body-back"] = 0.3,
	["body-plate"] = 0.34,
	["jaw-hide"] = 0.55,
	["head-throat"] = 1,
	["head-plate"] = 0.1,
	["glow-body-line"] = 1.4,
}

-- The dark parts take the creature's own colour when it was given one; bone, teeth and light keep theirs.
local HIDE = { ["body-back"] = 1, ["head-hide"] = 1, ["head-horn-top"] = 1.6 }

local function hide(layer: any, name: string): Color3?
	local k = HIDE[name]
	local c = k and layer.hide
	return if c then Color3.new(math.min(1, c[1] * k), math.min(1, c[2] * k), math.min(1, c[3] * k)) else nil
end

local function role(name: string): string?
	return if string.find(name, "fin", 1, true) or string.find(name, "tail", 1, true)
		then "finSkin"
		elseif name == "body-belly" or name == "jaw-hide" or name == "head-throat" then "bellySkin"
		elseif name == "head-palate" or name == "jaw-inner" then "mouthSkin"
		elseif string.find(name, "plate", 1, true) then "skin"
		else nil
end

-- Half width, top and bottom of the body around distance z, read from the packaged vertices.
local function profile(data: any, length: number, count: number): { any }
	local out = {}
	for i = 1, count do
		out[i] = { x = 0.2, top = 0.2, low = -0.2 }
	end
	for _, name in { "body-back", "body-belly" } do
		local v = data and data[name] and data[name].v or {}
		for k = 1, #v, 3 do
			local p = out[math.clamp(v[k + 2] / length * count // 1 + 1, 1, count)]
			p.x, p.top, p.low = math.max(p.x, math.abs(v[k])), math.max(p.top, v[k + 1]), math.min(p.low, v[k + 1])
		end
	end
	return out
end

local function chain(cast: any, layer: any, live: any, data: any): any
	local count, folder = layer.segments, cast:folder()
	local shape, parts, poses = profile(data, layer.length, count), {}, {}
	local step = layer.length / count
	local function colour(name: string): Color3
		local c = data and data[name] and data[name].color or { 0.12, 0.16, 0.22 }
		return hide(layer, name) or Color3.new(c[1], c[2], c[3])
	end
	local back, belly = colour("body-back"), colour("body-belly")
	for i, p in shape do
		for low = 0, 1 do -- a dark back and a pale belly, so the light inside still has somewhere to show
			local part = Native.borrow(live.scope, "Part", folder)
			local round = live.scope:add(Instance.new("SpecialMesh"))
			round.MeshType = Enum.MeshType.Sphere
			round.Parent = part
			local tall = p.top - p.low
			part.Size = Vector3.new(p.x * (if low == 1 then 1.84 else 2), tall * (if low == 1 then 0.7 else 0.86), step * 2.1)
			part.Color = if low == 1 then belly else back
			table.insert(
				parts,
				{ part = part, z = (i - 0.5) * step, y = if low == 1 then p.low + tall * 0.34 else p.top - tall * 0.43, low = low == 1 }
			)
		end
	end
	local list = {}
	for i, p in parts do
		list[i] = p.part
	end
	return function(t: number, pose: CFrame, opacity: number, light: (string, number) -> number, glow: Color3)
		for i, p in parts do
			poses[i] = pose * Choreo.spine(layer, t, p.z) * CFrame.new(0, p.y, 0)
			local k = light(if p.low then "body-belly" else "body-back", p.z)
			p.part.Color = (if p.low then belly else back):Lerp(glow, math.min(1, k))
			p.part.Material = if k > 0.5 then Enum.Material.Neon else Enum.Material.SmoothPlastic
			p.part.Transparency = 1 - opacity
		end
		workspace:BulkMoveTo(list, poses, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

local function bent(cast: any, layer: any, live: any, data: any): any
	local parts = {}
	for name, d in data do
		if not string.find(name, "body", 1, true) then
			continue
		end
		-- One vertex per corner, so each keeps its own texture coordinate.
		local pairs_, points, uvs, faces, rest = {}, {}, {}, {}, {}
		for i = 1, #d.t, 2 do
			local v, c = d.t[i], d.t[i + 1]
			local key = v * 100000 + c
			local id = pairs_[key]
			if not id then
				local a, b = v * 3 - 2, c * 5 - 4
				table.insert(points, Vector3.new(d.v[a], d.v[a + 1], d.v[a + 2]))
				table.insert(uvs, Vector2.new(d.c[b + 3], d.c[b + 4]))
				id = #points
				pairs_[key] = id
			end
			table.insert(faces, id)
		end
		for i, p in points do
			rest[i] = p
		end
		local paint = role(name)
		local made = Surfaces.free(live.scope, points, uvs, faces, if paint then cast:image(layer[paint]) else nil, true)
		if not made then
			return nil
		end
		made.part.Parent = cast:folder()
		if string.find(name, "glow", 1, true) then
			made.part.Material = Enum.Material.Neon
		end
		table.insert(parts, { name = name, live = made, rest = rest, out = points, uv = uvs, loose = paint == "finSkin" })
	end
	return function(t: number, pose: CFrame, opacity: number, light: (string, number) -> number, glow: Color3, tint: (string) -> Color3)
		local frames, before = {}, {}
		local drag = layer.drag or 0
		local sway = Curve.value(layer.tracks.sway, t)
		local function was(k: number): CFrame -- where this place on the body was a moment ago
			local f = before[k]
			if not f then
				f = Choreo.spine(layer, t - drag, k)
				before[k] = f
			end
			return f
		end
		local function at(k: number): CFrame
			local f = frames[k]
			if not f then
				f = Choreo.spine(layer, t, k)
				frames[k] = f
			end
			return f
		end
		local swell = (layer.pulseSwell or 0) * math.min(1, Curve.value(layer.tracks.pulseStrength, t))
		local where = Curve.value(layer.tracks.pulse, t)
		for _, p in parts do
			for i, r in p.rest do
				local k = r.Z // 1
				-- Whatever it swallowed pushes the body outward as it goes down.
				local fat = if swell > 0 then 1 + swell * math.exp(-(((r.Z - where) / layer.pulseWidth) ^ 2)) else 1
				local x = r.X * fat
				if p.loose then
					x += layer.finLag * 0.35 * math.sqrt(r.X * r.X + r.Y * r.Y) * math.sin(TAU * (r.Z / 16 - 1.5 * sway))
				end
				local o = Vector3.new(x, r.Y * fat, 0)
				local a, b = at(k) * o, at(k + 1) * o
				local here = a + (b - a) * (r.Z - k)
				if p.loose and drag > 0 then -- the tip of a fin trails behind its root
					local tip = math.clamp(p.uv[i].X, 0, 1)
					local late = (was(k) * o - a) * tip ^ 1.3
					local far, cap = late.Magnitude, layer.dragLimit * tip
					if far > 1e-4 and cap > 1e-4 then
						here += late * (cap * math.tanh(far / cap) / far)
					end
				end
				p.out[i] = here
			end
			Surfaces.move(p.live, p.out)
			p.live.part.CFrame, p.live.part.Transparency = pose, 1 - opacity
			-- One part has one colour, so the travelling light is shown by its strongest point.
			local lit = light(p.name, -1)
			local color = tint(p.name):Lerp(glow, math.min(0.6, lit * 0.5))
			p.live.part.Color = color
			p.live.look(if p.loose then layer.finGlow or 0 else lit * 0.4, color, opacity, Vector2.zero)
		end
	end
end

function Spine.spine(cast: any, layer: any, live: any)
	local tr = layer.tracks
	local source = cast.def.folder:FindFirstChild("Mesh_" .. layer.asset)
	local data: any = source and require(source)
	local built = Meshes.get(cast, layer.asset)
	local folder, solid = cast:folder(), {}
	if built then
		for _, entry in built do
			if not string.find(entry.name, "body", 1, true) then
				local p = Meshes.clone(entry, live.scope, folder)
				local paint = role(entry.name)
				if paint then
					Native.skin(p, cast:image(layer[paint]))
				end
				if string.find(entry.name, "glow", 1, true) then
					p.Material = Enum.Material.Neon
				end
				table.insert(solid, {
					part = p,
					offset = entry.offset,
					name = entry.name,
					jaw = string.sub(entry.name, 1, 3) == "jaw",
					own = hide(layer, entry.name) or entry.color,
				})
			end
		end
	else -- a wedge of a skull and a lower jaw, sized from the packaged head when there is one
		for i, name in { "head-hide", "jaw-hide" } do
			local d = data and data[name]
			local size, center = d and d.size or { 6, 4, 14 }, d and d.center or { 0, if i == 1 then 1.5 else -1.5, -6 }
			local p = Native.borrow(live.scope, "Part", folder)
			p.Size = Vector3.new(size[1], size[2], size[3])
			local c = d and d.color or { 0.12, 0.16, 0.22 }
			local own = hide(layer, name) or Color3.new(c[1], c[2], c[3])
			table.insert(solid, { part = p, offset = CFrame.new(center[1], center[2], center[3]), name = name, jaw = i == 2, own = own })
		end
	end
	local body = if cast.deps.settings.dynamicSurfaces and data then bent(cast, layer, live, data) else nil
	if not body and data and cast.deps.settings.dynamicSurfaces then
		cast:warn(`body '{layer.id}' is using rigid pieces: {Surfaces.lastError or "no surface was free"}`)
	end
	if live.scope.dead then
		return nil
	end
	body = body or chain(cast, layer, live, data)
	local row = cast.def.assets and (require(cast.def.assets) :: any)[layer.asset]
	local s = row and row.sockets and row.sockets.jaw or { 0, 0, 0 }
	local hinge = CFrame.new(s[1], s[2], s[3])
	local feelers = {}
	for i, q in layer.whiskers or {} do
		local from, to = Native.borrow(live.scope, "Attachment", cast:anchor()), Native.borrow(live.scope, "Attachment", cast:anchor())
		local beam = Native.borrow(live.scope, "Beam", folder)
		beam.Attachment0, beam.Attachment1 = from, to
		beam.Width0, beam.Width1, beam.Segments = q.width * 1.6, q.width * 0.3, 16
		beam.CurveSize0, beam.CurveSize1 = q.length * 0.35, -q.length * 0.2
		beam.FaceCamera, beam.LightEmission, beam.LightInfluence = true, 1, 0
		feelers[i] = { from = from, to = to, beam = beam }
	end
	return {
		update = function(t: number)
			local pose = cast:frame(layer, live)
			if not pose then
				return
			end
			local opacity = Curve.value(tr.opacity, t) * cast.alpha
			local where, strength = Curve.value(tr.pulse, t), Curve.value(tr.pulseStrength, t)
			local glow, tint = cast:color(layer, tr.pulseColor, t), cast:color(layer, tr.color, t)
			local function light(name: string, z: number): number
				local near = if z < 0 then 1 else math.exp(-(((z - where) / layer.pulseWidth) ^ 2))
				return strength * (SHARE[name] or 0) * near
			end
			-- Neon cannot get brighter than itself, so stronger marks go toward white.
			local marks = cast:color(layer, tr.markColor, t):Lerp(WHITE, math.clamp((Curve.value(tr.markGlow, t) - 1.5) / 8, 0, 0.6))
			local inside: Color3? = if Curve.value(tr.mouthGlow, t) > 0.01 then cast:color(layer, tr.mouthColor, t) else nil
			local function own(c: Color3): Color3
				return Color3.new(c.R * tint.R, c.G * tint.G, c.B * tint.B)
			end
			local head = pose * Choreo.head(layer, t)
			local jaw = head * hinge * CFrame.Angles(-math.rad(Curve.value(tr.jaw, t)), 0, 0) * hinge:Inverse()
			for _, p in solid do
				p.part.CFrame = (if p.jaw then jaw else head) * p.offset
				p.part.Transparency = 1 - opacity
				local lit = if string.find(p.name, "glow", 1, true)
					then marks
					elseif inside and (p.name == "head-palate" or string.sub(p.name, 1, 8) == "jaw-inne" or p.name == "jaw-tongue") then (
						if p.name == "jaw-tongue" then inside:Lerp(Color3.new(), 0.6) else inside
					) -- the tongue lies in front of the light
					else own(p.own)
				p.part.Color = lit:Lerp(glow, math.min(0.8, light(p.name, 0)))
			end
			for i, q in layer.whiskers or {} do -- a feeler is a beam whose far end is where the head was a moment ago
				local b = feelers[i]
				local late = (pose * Choreo.head(layer, t - q.lag)) * CFrame.new(q.at[1], q.at[2], q.at[3])
				b.from.WorldCFrame = (if q.jaw then jaw else head) * CFrame.new(q.at[1], q.at[2], q.at[3])
				b.to.WorldPosition = late
					* Vector3.new(
						q.dir[1] * q.length + q.bend[1] * q.length,
						q.dir[2] * q.length + q.bend[2] * q.length + math.sin(TAU * q.speed * t + q.phase) * q.curl * q.length,
						q.dir[3] * q.length + q.bend[3] * q.length
					)
				b.beam.Color, b.beam.Transparency = ColorSequence.new(marks), NumberSequence.new(1 - opacity)
			end
			body(t, pose, opacity, light, glow, function(name: string): Color3
				local c = data[name].color or { 0.5, 0.5, 0.5 }
				return own(hide(layer, name) or Color3.new(c[1], c[2], c[3]))
			end)
		end,
	}
end

return Spine
