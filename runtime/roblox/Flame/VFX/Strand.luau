-- Textures that run along something: `strand` is a living thread between two places, `river` is fire or water that lies where
-- something went. Both are chains of beams that face the camera; a beam is a cubic, so few of them make a smooth line.
local Choreo = require(script.Parent.Parent.Core.Choreo)
local Curve = require(script.Parent.Parent.Core.Curve)
local Native = require(script.Parent.Parent.Core.Native)

local Strand = {}

type Chain = { joints: { any }, beams: { any }, shown: { any } }

local function chain(cast: any, layer: any, live: any, count: number, image: any): Chain
	local anchor = cast:anchor()
	local joints, beams = {}, {}
	for i = 1, count + 1 do
		joints[i] = Native.borrow(live.scope, "Attachment", anchor)
	end
	for i = 1, count do
		local b = Native.borrow(live.scope, "Beam", anchor)
		b.Attachment0, b.Attachment1 = joints[i], joints[i + 1]
		b.FaceCamera, b.Segments = true, 5
		b.LightEmission = if layer.blend == "additive" then 1 else 0
		b.LightInfluence = layer.lit
		b.Brightness, b.ZOffset = layer.brightness, layer.zOffset
		b.Enabled = false
		Native.texture(b, image)
		beams[i] = b
	end
	return { joints = joints, beams = beams, shown = {} }
end

local function fade(o0: number, o1: number): NumberSequence
	return if math.abs(o0 - o1) < 0.004 then Native.clear(o0) else NumberSequence.new(1 - math.clamp(o0, 0, 1), 1 - math.clamp(o1, 0, 1))
end

-- Lays nodes first..last of a run on the chain, from beam `from` on. s = how far along the picture each node is, in pictures.
local function lay(cast: any, c: Chain, p: { Vector3 }, first: number, last: number, from: number, w: { number }, s: { number })
	for i = first, last do
		local j = from + i - first
		local m = Choreo.tangent(p, i, first, last)
		local along = if m.Magnitude > 1e-6 then m.Unit else Vector3.xAxis
		local side = along:Cross(if math.abs(along.Y) < 0.95 then Vector3.yAxis else Vector3.xAxis).Unit
		cast:place(c.joints[j], CFrame.fromMatrix(p[i], along, side))
		local reach = m.Magnitude / 3
		local before, after = if i > first then c.beams[j - 1] else nil, if i < last then c.beams[j] else nil
		if before then
			before.CurveSize1, before.Width1 = reach, w[i]
		end
		if after then
			after.CurveSize0, after.Width0, after.Enabled = reach, w[i], true
			after.TextureLength = math.max(0.01, s[i + 1] - s[i])
			after:SetTextureOffset(s[i] % 1)
		end
	end
end

local function hide(c: Chain, from: number)
	for j = from, #c.beams do
		c.beams[j].Enabled = false
	end
end

function Strand.strand(cast: any, layer: any, live: any)
	local tr, n = layer.tracks, layer.pieces
	local two = #tr.loose.t > 1 -- it is cut one day, and then there are two
	local image = cast:image(layer.asset)
	local runs = { chain(cast, layer, live, n, image), if two then chain(cast, layer, live, n, image) else nil }
	local out = { p = {}, w = {}, o = {}, u = {} }
	local s = {}
	local shown
	return {
		update = function(t: number)
			local pose = cast:frame(layer, live)
			if not pose then
				return
			end
			local to = cast:target(layer, pose)
			local opacity = Curve.value(tr.opacity, t) * cast.alpha
			local count = if opacity < 0.01 then 0 else Choreo.strand(layer, t, pose.Position, to, out)
			local far = (to - pose.Position).Magnitude
			for i, u in out.u do
				s[i] = (u * far - layer.flow * (t - layer.start)) / layer.tile + layer.phase
			end
			local color = cast:color(layer, tr.color, t)
			local paint = if color ~= shown then ColorSequence.new(color) else nil
			shown = color
			for k, c in runs do
				if paint then
					for _, b in c.beams do
						b.Color = paint
					end
				end
				if k > count then
					hide(c, 1)
					continue
				end
				local first = (k - 1) * (n + 1) + 1
				if k == 2 then -- laid from the far end back, so its picture runs the other way
					for i = first, first + n do
						s[i] = -s[i]
					end
				end
				lay(cast, c, out.p, first, first + n, 1, out.w, s)
				local clear = Native.clear(opacity * out.o[first])
				for _, b in c.beams do
					b.Transparency = clear
				end
			end
		end,
	}
end

local function at(keys: { any }, q: number): any
	local a = keys[1]
	for _, k in keys do
		if k[1] >= q then
			local x = if k[1] - a[1] > 1e-6 then (q - a[1]) / (k[1] - a[1]) else 1
			if type(k[2]) == "table" then
				return Color3.new(a[2][1] + (k[2][1] - a[2][1]) * x, a[2][2] + (k[2][2] - a[2][2]) * x, a[2][3] + (k[2][3] - a[2][3]) * x)
			end
			return a[2] + (k[2] - a[2]) * x
		end
		a = k
	end
	return if type(a[2]) == "table" then Color3.new(a[2][1], a[2][2], a[2][3]) else a[2]
end

function Strand.river(cast: any, layer: any, live: any)
	local n = layer.pieces
	local arts = {}
	for i, name in layer.wear do
		arts[i] = cast:image(name)
	end
	local c = chain(cast, layer, live, n + 2, arts[1])
	local step = Choreo.riverStep(layer)
	local even = step * n / layer.life -- neighbours sway together, however close they lie
	local was: Vector3?, wasAge = nil, 0 -- where it was a frame ago: places in between are on the way
	local laid: { any } = {} -- { place, distance, number }, oldest first
	local count, tint, worn = 0, cast:tint(layer), {}
	local p, w, s, o, hue = {}, {}, {}, {}, {}
	local stopped = false
	return {
		update = function(t: number)
			local pose = cast:frame(layer, live)
			local age0 = math.min(t, layer.stop) - layer.start
			if pose and not stopped then
				while count * step <= age0 + 1e-6 do -- places are laid at fixed moments, so the picture stays where it was laid
					local last, here = laid[#laid], pose.Position
					if was and age0 > wasAge then
						here = was:Lerp(here, math.clamp((count * step - wasAge) / (age0 - wasAge), 0, 1))
					end
					table.insert(laid, { here, if last then last[2] + (here - last[1]).Magnitude else 0, count })
					count += 1
				end
				was, wasAge = pose.Position, age0
			end
			while laid[1] and t - layer.start - laid[1][3] * step > layer.life do
				table.remove(laid, 1)
			end
			local wide, m = Curve.value(layer.tracks.width, t), 0
			local function node(place: Vector3, far: number, k: number, born: number)
				local age = t - born
				local q = math.clamp(age / layer.life, 0, 1)
				m += 1
				p[m] = place + Choreo.riverDrift(layer, k * even, age)
				w[m] = wide
					* at(layer.widthScale, q)
					* (0.08 + 0.92 * math.clamp(far / math.max(1.2 * wide, 1e-6), 0, 1))
					* Choreo.riverTip(layer, born)
				s[m] = (far - layer.flow * (t - layer.start)) / layer.tile + layer.phase
				o[m], hue[m], worn[m] = at(layer.opacity, q) * cast.alpha, tint or at(layer.color, q), q
			end
			for _, l in laid do
				node(l[1], l[2], l[3], layer.start + l[3] * step)
			end
			local last = laid[#laid]
			if last and pose and t < layer.stop and (pose.Position - last[1]).Magnitude > 1e-3 then
				node(pose.Position, last[2] + (pose.Position - last[1]).Magnitude, last[3] + 1, t)
			end
			if m < 2 then
				hide(c, 1)
				return
			end
			m = math.min(m, #c.joints)
			lay(cast, c, p, 1, m, 1, w, s)
			for i = 1, m - 1 do
				local b = c.beams[i]
				b.Transparency = fade(o[i], o[i + 1])
				b.Color = ColorSequence.new(hue[i], hue[i + 1])
				local art = math.min(#arts, (worn[i] + worn[i + 1]) / 2 * #arts // 1 + 1)
				if c.shown[i] ~= art then -- every stretch of it wears the picture of its age
					c.shown[i] = art
					Native.texture(b, arts[art])
				end
			end
			hide(c, m)
		end,
		stop = function()
			stopped = true
		end,
	}
end

return Strand
