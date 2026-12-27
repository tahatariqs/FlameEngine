--!native
-- Volumes: smoke, dust, fog and light that stands in it. A cloud is many pictures of simulated smoke that face the eye; each one is a
-- Beam. The pictures are lit from one side, and that side is turned to the light. How dark a piece is, is counted in a coarse grid of the
-- cloud itself. Twin of src/flame/volume.py; shared fixtures hold both equal.
local Lighting = game:GetService("Lighting")
local Curve = require(script.Parent.Parent.Core.Curve)
local Native = require(script.Parent.Parent.Core.Native)

local Volume = {}
local BITS = 8
local GRID = 10
local CELLS = 4
local TURNS = 3 -- the light on a piece is worked out anew every third frame
local TAU = math.pi * 2
local sin, cos, exp, floor, clamp, max, min = math.sin, math.cos, math.exp, math.floor, math.clamp, math.max, math.min

local function sign(c: number): number
	return if c > 92 then c - 36 else c - 35
end

local function unpack(text: string): { number }
	local out = table.create(#text // 2)
	for i = 1, #text, 2 do
		local a, b = string.byte(text, i, i + 1)
		out[(i + 1) // 2] = (sign(a) * 91 + sign(b)) / 8280
	end
	return out
end

local function vec(a: { number }): Vector3
	return Vector3.new(a[1], a[2], a[3])
end

local function smooth(a: number, b: number, x: number): number
	local q = clamp((x - a) / (b - a), 0, 1)
	return q * q * (3 - 2 * q)
end

local function curls(p: Vector3, t: number, grain: number, phase: number): Vector3
	local x, y, z = p.X * grain, p.Y * grain, p.Z * grain
	return Vector3.new(
		sin(y + 0.9 * t + phase) + 0.5 * sin(2.3 * z - 1.1 * t + 1),
		0.6 * (sin(z + 0.7 * t + 2 + phase) + 0.5 * sin(2.3 * x - t)),
		cos(x + 0.8 * t + 4 - phase) + 0.5 * sin(2.3 * y - 1.2 * t + 3)
	)
end

-- Two directions square to d and to each other.
local function across(d: Vector3): (Vector3, Vector3)
	local x = d:Cross(if math.abs(d.Y) < 0.9 then Vector3.yAxis else Vector3.xAxis).Unit
	return x, x:Cross(d)
end

-- Reads the packed text of a layer once.
function Volume.open(layer: any): any
	return { bits = unpack(layer.bits), way = if layer.flow then unpack(layer.flow.way) else nil }
end

-- A smooth line through the moments of a simulated flow; x runs from 0 to moments - 1.
local function through(way: { number }, count: number, moments: number, x: number, i: number, k: number): number
	local m = clamp(floor(x), 0, moments - 2)
	local f = clamp(x - m, 0, 1)
	local o = i * 4 + k
	local a = way[max(m - 1, 0) * count * 4 + o]
	local b, c = way[m * count * 4 + o], way[(m + 1) * count * 4 + o]
	local d = way[min(m + 2, moments - 1) * count * 4 + o]
	return b + 0.5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))
end

-- Every piece that is there at time t: { slot, place, size, op, heat, turn }. `frame(j, b)` is where the source stood when piece j was
-- born at time b; `places` are the lamps as { at, direction }.
function Volume.pieces(layer: any, data: any, t: number, frame: (number, number) -> CFrame?, eye: Vector3, places: { any }): { any }
	local n, tr, bits, out = layer.count, layer.tracks, data.bits, {}
	local big, whole = Curve.value(tr.size, t), Curve.value(tr.opacity, t)
	local s0, s1, wind = layer.sizes[1], layer.sizes[2], vec(layer.wind)
	local swell = layer.swell or 2.6
	local function put(slot: number, P: Vector3, size: number, op: number, heat: number, age: number)
		if layer.floor then
			P = Vector3.new(P.X, max(P.Y, layer.floor + 0.34 * size), P.Z)
		end
		op = clamp(op * clamp(((P - eye).Magnitude - 0.30 * size) / max(0.7 * size, 1e-6), 0, 1), 0, 1)
		table.insert(out, { slot, P, size, op, heat, (bits[slot * BITS + 8] - 0.5) * (1 + 0.3 * age) })
	end
	local age = t - layer.start
	if layer.mode == "fog" then
		local home = frame(0, t)
		if not home then
			return out
		end
		local A, mid = vec(layer.area), home.Position
		local c = if layer.follow then eye else mid
		local flat = Vector3.new(1, 0, 1)
		for i = 0, n - 1 do
			local b = i * BITS
			local P = Vector3.new(bits[b + 1] - 0.5, bits[b + 2], bits[b + 3] - 0.5) * A + wind * flat * age
			P += curls(P, t, layer.grain, TAU * 0.15 * bits[b + 8]) * layer.swirl
			local off = P - (c - mid) * flat
			local x, z = (off.X + A.X / 2) % A.X - A.X / 2, (off.Z + A.Z / 2) % A.Z - A.Z / 2
			local op = whole
				* (1 - smooth(0.55, 1, 2 * math.abs(x) / A.X))
				* (1 - smooth(0.55, 1, 2 * math.abs(z) / A.Z))
				* (1 - 0.65 * bits[b + 2])
			put(i, Vector3.new(x + c.X, mid.Y + P.Y, z + c.Z), (s0 + (s1 - s0) * bits[b + 4]) * big, op, 0, age)
		end
		return out
	elseif layer.mode == "beam" then
		local at, D, q = places[1][1], places[1][2], layer.lamps[1]
		local X, Y = across(D)
		local open = math.tan(math.rad(min(q.cone, 150) / 2))
		for i = 0, n - 1 do
			local b = i * BITS
			local u = (bits[b + 1] + 0.03 * age) % 1
			local far = q.range * u ^ 0.8
			local wide = far * open
			local r, a = 0.8 * wide * math.sqrt(bits[b + 2]), TAU * bits[b + 3] + 0.15 * age
			local P = at + D * far + X * (r * cos(a)) + Y * (r * sin(a))
			P += curls(P, t, layer.grain, TAU * 0.15 * bits[b + 8]) * layer.swirl
			put(i, P, (s0 + wide * s1) * (0.75 + 0.5 * bits[b + 4]) * big, whole * smooth(0, 0.08, u) * (1 - smooth(0.8, 1, u)), 0, age)
		end
		return out
	end
	local function grown(slot: number, P: Vector3, a: number, life: number, force: number, heat: number)
		local q, b = clamp(a / life, 0, 1), slot * BITS
		P += curls(P, t, layer.grain, TAU * 0.15 * bits[b + 8]) * (layer.swirl * (1 - exp(-0.9 * a)))
		local size = (s0 + (s1 - s0) * (1 - exp(-swell * q)) / (1 - exp(-swell))) * (0.75 + 0.5 * bits[b + 4]) * big
		put(slot, P, size, whole * force * (1 - smooth(layer.thins, 1, q)), heat, a)
	end
	if layer.mode == "trail" then
		local life, burst = layer.life, layer.burst
		local gap = (if burst then min(life, layer.stop - layer.start) else life) / n -- a burst throws all its pieces out while it lasts
		local launch = vec(layer.launch)
		local hard, k, rise = launch.Magnitude * layer.scatter, max(layer.drag, 1e-3), Vector3.new(0, layer.rise, 0) + wind
		for j = max(0, floor((t - life - layer.start) / gap)), max(0, floor((t - layer.start) / gap)) do
			local born = layer.start + j * gap
			local a = t - born
			if a < -1e-9 or a >= life or born >= layer.stop then
				continue
			end
			local force = Curve.value(tr.rate, born)
			local F = if force > 0.004 then frame(j, born) else nil
			if not F then
				continue
			end
			local slot = j % n
			local b = slot * BITS
			local v = launch * (if burst then 0.1 + 1.3 * bits[b + 4] else 0.6 + 0.8 * bits[b + 4])
				+ Vector3.new(2 * bits[b + 5] - 1, 2 * bits[b + 6] - 1, 2 * bits[b + 7] - 1)
					* (if burst then hard * (0.15 + 1.1 * bits[b + 4]) else hard) -- a burst opens like a cone
			local o = Vector3.new(2 * bits[b + 1] - 1, 2 * bits[b + 2] - 1, 2 * bits[b + 3] - 1) * layer.spread
			local g = (1 - exp(-k * a)) / k
			local P = F * o + F:VectorToWorldSpace(v) * g + rise * (a - g)
			local heat = if layer.heatSeconds > 0 then exp(-a / layer.heatSeconds) else 0
			grown(slot, P, a, life, force * min(1, if burst then (a + 1 / 120) / 0.02 else a / (0.05 * life + 0.02)), heat)
		end
		return out
	end
	local f, home = layer.flow, frame(0, layer.start)
	local T = max(layer.stop - layer.start, 1e-6)
	local x = age / T
	if not home or x >= 1 then
		return out
	end
	local low, span, way = vec(f.low), vec(f.span), data.way
	for i = 0, n - 1 do
		local born = f.born[i + 1] / f.seconds * T
		local a = x * T - born
		if a < 0 then
			continue
		end
		local at = x * (f.moments - 1)
		local function w(k: number): number
			return through(way, f.count, f.moments, at, i, k)
		end
		local P = home * ((Vector3.new(w(1), w(2), w(3)) * span + low) * layer.reach) + wind * a
		local heat = if layer.heatSeconds > 0 then clamp(w(4), 0, 1) ^ 1.3 else 0
		grown(i, P, a, max(T - born, 1e-3), min(1, a / 0.06), heat)
	end
	return out
end

-- How much of the cloud lies along a line, counted in a coarse grid of the cloud itself.
local function shade(cloud: { any }): ((Vector3, Vector3, number) -> number, number)
	local lo, hi = Vector3.one * math.huge, Vector3.one * -math.huge
	for _, q in cloud do
		local half = Vector3.one * (q[3] / 2)
		lo, hi = lo:Min(q[2] - half), hi:Max(q[2] + half)
	end
	local span = hi - lo
	local c = max(max(span.X, span.Y, span.Z) / GRID, 0.25)
	local nx, ny, nz = math.ceil(span.X / c) + 2, math.ceil(span.Y / c) + 2, math.ceil(span.Z / c) + 2
	local g = table.create(nx * ny * nz, 0)
	for _, q in cloud do
		local x = (q[2] - lo) / c
		local i, j, k = floor(x.X), floor(x.Y), floor(x.Z)
		local fx, fy, fz = x.X - i, x.Y - j, x.Z - k
		local mass = q[4] * q[3] * q[3] / (c * c)
		local at = (i * ny + j) * nz + k + 1
		local a, b = mass * (1 - fx), mass * fx
		g[at] += a * (1 - fy) * (1 - fz)
		g[at + 1] += a * (1 - fy) * fz
		g[at + nz] += a * fy * (1 - fz)
		g[at + nz + 1] += a * fy * fz
		at += ny * nz
		g[at] += b * (1 - fy) * (1 - fz)
		g[at + 1] += b * (1 - fy) * fz
		g[at + nz] += b * fy * (1 - fz)
		g[at + nz + 1] += b * fy * fz
	end
	local function cell(i: number, j: number, k: number): number
		return if i >= 0 and j >= 0 and k >= 0 and i < nx and j < ny and k < nz then g[(i * ny + j) * nz + k + 1] else 0
	end
	return function(P: Vector3, D: Vector3, steps: number): number
		local sum = 0
		for s = 0, steps - 1 do
			local x = (P - lo) / c + D * (s + 0.8)
			local i, j, k = floor(x.X), floor(x.Y), floor(x.Z)
			if i < -1 or j < -1 or k < -1 or i >= nx or j >= ny or k >= nz then
				continue
			end
			local fx, fy, fz = x.X - i, x.Y - j, x.Z - k
			sum += (1 - fx) * ((1 - fy) * ((1 - fz) * cell(i, j, k) + fz * cell(i, j, k + 1)) + fy * ((1 - fz) * cell(i, j + 1, k) + fz * cell(
				i,
				j + 1,
				k + 1
			))) + fx * ((1 - fy) * ((1 - fz) * cell(i + 1, j, k) + fz * cell(i + 1, j, k + 1)) + fy * ((1 - fz) * cell(i + 1, j + 1, k) + fz * cell(
				i + 1,
				j + 1,
				k + 1
			)))
		end
		return sum
	end,
		c
end

-- The pattern of a beam that comes through leaves or broken boards.
local function bars(a: number, b: number, count: number, t: number): number
	return smooth(
		-0.15,
		0.75,
		sin(a * count + 0.21 * t)
			+ 0.6 * sin(a * count * 2.3 + b * count * 0.7 - 0.13 * t + 1.7)
			+ 0.4 * sin(b * count * 1.9 + 0.17 * t + 4.1)
	)
end

-- The light on the pieces for which `mine` says so: calls put(piece, axis, dark end, bright end, glow at the dark end, glow at the bright
-- end). An end is how light it is, 0 to 1.3; a glow is a colour as a Vector3 that may be brighter than white.
function Volume.lit(
	layer: any,
	t: number,
	cloud: { any },
	eye: Vector3,
	right: Vector3,
	up: Vector3,
	sun: Vector3,
	places: { any },
	mine: (any) -> boolean,
	put: (any, Vector3, number, number, Vector3, Vector3) -> ()
)
	local along = shade(cloud)
	local s = sun + Vector3.new(0, 0.35, 0)
	local a, b = s:Dot(right), s:Dot(up)
	local k = math.sqrt(a * a + b * b)
	if k > 1e-3 then
		a, b = a / k, b / k
	else
		a, b = 0, 1
	end
	local tr, sigma = layer.tracks, layer.shadow
	local warm = Curve.value(tr.glow, t)
	local fire = Vector3.new(Curve.sample3(tr.glowColor, t))
	local pale = Vector3.one * max(fire.X, fire.Y, fire.Z) - fire
	local lamps = {}
	for i, q in layer.lamps do
		local power = Curve.value(q.power, t)
		if power > 1e-3 and places[i] then
			local half = math.rad(q.cone / 2)
			local X, Y = across(places[i][2])
			table.insert(lamps, { q, places[i][1], places[i][2], power * vec(q.color), cos(half), cos(half * 0.55), X, Y })
		end
	end
	for _, q in cloud do
		if not mine(q) then
			continue
		end
		local P, size = q[2], q[3]
		local ca, sa = cos(q[6]), sin(q[6])
		local axis = right * (a * ca - b * sa) + up * (a * sa + b * ca)
		local ahead = clamp((P - eye).Unit:Dot(sun), 0, 1) ^ 3
		local light, glow = {}, {}
		for e = 1, 2 do
			local E = P + axis * ((if e == 1 then -0.28 else 0.28) * size)
			local T = if sigma > 0 then exp(-sigma * along(E, sun, 5)) else 1
			local sky = if sigma > 0 then exp(-0.6 * sigma * along(E, Vector3.yAxis, 3)) else 1
			light[e] = clamp(0.40 * sky + (0.72 + 0.55 * ahead) * T, 0, 1.3)
			local G = (fire + pale * (0.62 * q[5] ^ 4)) * (warm * q[5] ^ 1.5) -- the hottest is nearly white
			for _, l in lamps do
				local lamp, D = l[1], l[3]
				local d = E - l[2]
				local r = max(d.Magnitude, 1e-3)
				local u = d / r
				local far = clamp(1 - r / lamp.range, 0, 1) ^ 1.5
				local ahead_ = u:Dot(D)
				if lamp.cone < 180 then
					far *= smooth(l[5], l[6], ahead_)
				end
				if far < 1e-4 then
					continue
				end
				if lamp.bars > 0 then
					local m = max(ahead_, 0.05)
					far *= bars(u:Dot(l[7]) / m, u:Dot(l[8]) / m, lamp.bars, t)
				end
				far *= exp(-0.5 * lamp.dims * along(E, -u, 2))
				G += l[4] * (far * (0.7 + 0.9 * clamp(-(E - eye).Unit:Dot(u), 0, 1) ^ 3))
			end
			glow[e] = G
		end
		put(q, axis, light[1], light[2], glow[1], glow[2])
	end
end

local function linear(c: Color3): Vector3
	return Vector3.new(c.R ^ 2.2, c.G ^ 2.2, c.B ^ 2.2)
end

function Volume.volume(cast: any, layer: any, live: any)
	local data, n, tr = Volume.open(layer), layer.count, layer.tracks
	local anchor, shown = cast:anchor(), {}
	local arts = {}
	for i = 1, CELLS do
		arts[i] = cast:image(`{layer.asset}-v{i}`) or cast:image(layer.asset)
	end
	local lights = #layer.lamps > 0 or layer.heatSeconds > 0
	local function beam(i: number, a0: any, a1: any, glows: boolean): any
		local b = Native.borrow(live.scope, "Beam", anchor)
		b.Attachment0, b.Attachment1 = a0, a1
		b.FaceCamera, b.Segments = true, 1
		local cell = i % (CELLS * CELLS)
		Native.texture(b, arts[cell // CELLS + 1])
		b.TextureLength = 1 / CELLS -- one picture out of a strip of four
		b:SetTextureOffset(cell % CELLS / CELLS)
		b.LightEmission, b.LightInfluence = if glows then 1 else 0, if glows then 0 else layer.sunlit
		b.ZOffset = if glows then 0.05 else 0
		b.Enabled = false
		return b
	end
	local function piece(i: number): any
		local a0, a1 = Native.borrow(live.scope, "Attachment", anchor), Native.borrow(live.scope, "Attachment", anchor)
		return {
			a0 = a0,
			a1 = a1,
			body = if layer.body > 0 then beam(i, a0, a1, false) else nil,
			glow = if lights then beam(i, a0, a1, true) else nil,
			here = false,
			seen = -1,
			op = 1,
			axis = Vector3.yAxis,
			power = 0,
		}
	end
	local laid: { [number]: { any } } = {} -- where the source stood when a piece was born, by slot
	local before: CFrame?, beforeAt, stopped = nil, layer.start, nil :: number?
	local count, turn = 0, 0
	local dark = linear(Color3.new(layer.shade[1], layer.shade[2], layer.shade[3]))
	return {
		update = function(t: number)
			local pose = cast:frame(layer, live)
			if not pose then
				return
			end
			if layer.mode == "trail" and not stopped then -- a fast car lays its smoke evenly, also between two frames
				local gap = layer.life / n
				local first = max(count, floor((t - layer.life - layer.start) / gap))
				for j = first, floor((t - layer.start) / gap) do
					local b = layer.start + j * gap
					local q = if before and t > beforeAt then clamp((b - beforeAt) / (t - beforeAt), 0, 1) else 1
					laid[j % n] = { j, if before then before:Lerp(pose, q) else pose }
					count = j + 1
				end
				before, beforeAt = pose, t
			end
			local first = live.first or pose
			live.first = first
			local places = {}
			for i, q in layer.lamps do
				local home = cast.bindings:get(q.binding)
				if home then
					local at = home * vec(q.offset)
					local D = home:VectorToWorldSpace(vec(q.toward))
					local goal = q.to and cast.bindings:get(q.to)
					if goal and (goal.Position - at).Magnitude > 1e-3 then
						D = (goal.Position - at).Unit
					end
					places[i] = { at, D }
				end
			end
			if layer.mode == "beam" and not places[1] then
				return
			end
			local cam = workspace.CurrentCamera.CFrame
			local sun = Lighting:GetSunDirection()
			if sun.Y < 0.05 then
				sun = Lighting:GetMoonDirection()
			end
			local cloud = Volume.pieces(layer, data, t, function(j: number): CFrame?
				if layer.mode == "trail" then
					local row = laid[j % n]
					return if row and row[1] == j then row[2] else nil
				end
				return if layer.mode == "flow" then first else pose
			end, cam.Position, places)
			turn = (turn + 1) % TURNS
			local tint = linear(cast:color(layer, tr.color, t))
			for _, x in shown do
				x.here = false
			end
			if #cloud > 0 then
				Volume.lit(layer, t, cloud, cam.Position, cam.RightVector, cam.UpVector, sun, places, function(q: any): boolean
					local x = shown[q[1]]
					if not x then
						x = piece(q[1])
						shown[q[1]] = x
					end
					local new = x.seen < 0 or q[4] < x.op * 0.25 -- a slot that was given to a new piece
					return new or q[1] % TURNS == turn
				end, function(q: any, axis: Vector3, l1: number, l2: number, g1: Vector3, g2: Vector3)
					local x = shown[q[1]]
					x.seen, x.axis = t, axis
					if x.body then
						local function paint(l: number): Color3
							local c = (dark + (Vector3.one - dark) * min(l, 1)) * max(l, 1) * tint
							return Color3.new(min(c.X, 1) ^ (1 / 2.2), min(c.Y, 1) ^ (1 / 2.2), min(c.Z, 1) ^ (1 / 2.2))
						end
						x.body.Color = ColorSequence.new(paint(l1), paint(l2))
					end
					if x.glow then
						local most = max(g1.X, g1.Y, g1.Z, g2.X, g2.Y, g2.Z)
						x.power = most
						if most > 0.01 then
							x.glow.Color = ColorSequence.new(
								Color3.new(g1.X / most, g1.Y / most, g1.Z / most),
								Color3.new(g2.X / most, g2.Y / most, g2.Z / most)
							)
							x.glow.Brightness = most
						end
					end
				end)
			end
			for _, q in cloud do
				local x, op = shown[q[1]], q[4] * cast.alpha
				if op < 0.004 then
					continue
				end
				x.here, x.op = true, q[4]
				local half, clear = x.axis * (q[3] / 2), Native.clear(op)
				cast:place(x.a0, CFrame.new(q[2] - half))
				cast:place(x.a1, CFrame.new(q[2] + half))
				for _, b in { x.body or false, x.glow or false } do
					if b then
						(b :: any).Width0, (b :: any).Width1 = q[3], q[3]
						local through_ = if b == x.body and layer.body < 1 then Native.clear(op * layer.body) else clear;
						(b :: any).Transparency = through_
					end
				end
			end
			for _, x in shown do
				if x.body then
					x.body.Enabled = x.here
				end
				if x.glow then
					x.glow.Enabled = x.here and x.power > 0.01
				end
			end
		end,
		stop = function()
			stopped = 0
		end,
	}
end

return Volume
