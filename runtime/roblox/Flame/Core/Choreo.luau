-- Closed-form choreography: the same plan and time always give the same pose, at any frame rate.
-- Twin of src/flame/choreo.py; shared golden fixtures hold both sides equal.
local Curve = require(script.Parent.Curve)

local Choreo = {}
local LN2, TAU = math.log(2), math.pi * 2
local value, sample3 = Curve.value, Curve.sample3

local function v3(a: any): Vector3
	return Vector3.new(a[1], a[2], a[3])
end

local function unit(v: Vector3): Vector3
	return if v.Magnitude > 1e-9 then v.Unit else Vector3.yAxis
end

-- Offset under constant acceleration and Roblox-style drag, where speed halves every 1/drag seconds.
function Choreo.ballistic(velocity: Vector3, accel: Vector3, drag: number, t: number): Vector3
	local k = drag * LN2
	if k < 1e-6 then
		return velocity * t + accel * (0.5 * t * t)
	end
	local e = (1 - math.exp(-k * t)) / k
	return velocity * e + accel * ((t - e) / k)
end

-- Pose and fade of one ballistic piece, or nil while it waits or after it is done.
function Choreo.piece(p: any, layer: any, age: number): (CFrame?, number)
	local t = age - p.d
	if t < 0 or t >= p.l then
		return nil, 0
	end
	local pos = v3(p.o) + Choreo.ballistic(v3(p.v), Vector3.new(0, layer.gravity * (p.g or 1), 0), layer.drag, t)
	if layer.floor and pos.Y < layer.floor then
		pos = Vector3.new(pos.X, layer.floor, pos.Z)
	end
	local f = layer.fade * p.l
	return CFrame.fromAxisAngle(v3(p.a), p.w * t) + pos, if f > 0 then math.min(1, (p.l - t) / f) else 1
end

-- Lift from the ground, orbit in the tilted plane, fall inward. `plane` is the disk's tilt.
function Choreo.orbit(p: any, layer: any, plane: CFrame, t: number, roll: number): (CFrame, number)
	local c = layer.tracks
	local te = t - p.d * value(c.lag, t)
	local lift, rad, ang = value(c.lift, te), value(c.radius, te), math.rad(value(c.angle, te))
	local r, th = p.r * rad, p.a + roll + ang * p.w
	local orbit = plane:VectorToWorldSpace(Vector3.new(r * math.cos(th), p.h * math.min(1, rad), r * math.sin(th)))
	local cr, sr, g = math.cos(roll), math.sin(roll), p.g
	local ground = Vector3.new(g[1] * cr - g[3] * sr, g[2], g[1] * sr + g[3] * cr)
	local pos = ground + (orbit - ground) * lift
	local v = layer.vanish
	local scale = if v <= 0 then 1 else math.clamp((pos.Magnitude - v * 0.6) / (v * 0.6), 0, 1)
	return CFrame.fromAxisAngle(v3(p.x), p.t * (te - layer.start) * math.min(1, lift * 2)) + pos, scale
end

-- Lightning ---------------------------------------------------------------------------------------------------------
export type Frame = { a: Vector3, d: Vector3, x: Vector3, y: Vector3, l: number }

function Choreo.boltFrame(a: Vector3, b: Vector3): Frame?
	local d = b - a
	local l = d.Magnitude
	if l < 1e-4 then
		return nil
	end
	d /= l
	local x = unit(d:Cross(if math.abs(d.Y) < 0.95 then Vector3.yAxis else Vector3.xAxis))
	return { a = a, d = d, x = x, y = d:Cross(x), l = l }
end

-- Writes world points and widths of one line into `points` and `widths`; returns how much of it has grown.
function Choreo.bolt(line: any, f: Frame, roll: number, reveal: number, points: { Vector3 }, widths: { number }): number
	local c, s, p = math.cos(roll), math.sin(roll), line.p
	local n = #p // 3
	local grow = if reveal >= 1 then 1 else math.clamp((reveal - line.f) / math.max(0.05, 1 - line.f), 0, 1)
	local last = grow * (n - 1)
	for i = 0, n - 1 do
		local q = math.min(i, last)
		local j = math.min(n - 2, q // 1)
		local k, at = q - j, j * 3
		local u = p[at + 1] + (p[at + 4] - p[at + 1]) * k
		local ox = p[at + 2] + (p[at + 5] - p[at + 2]) * k
		local oy = p[at + 3] + (p[at + 6] - p[at + 3]) * k
		points[i + 1] = f.a + f.d * (u * f.l) + (f.x * (ox * c - oy * s) + f.y * (ox * s + oy * c)) * f.l
		widths[i + 1] = line.w0 + (line.w1 - line.w0) * (q / (n - 1))
	end
	return grow
end

function Choreo.boltStart(layer: any, strand: number, t: number, frame: CFrame): (Vector3, number)
	local a = math.rad(layer.strandSpread * strand / layer.strands + value(layer.tracks.sweep, t)) + 0.6 * math.sin(strand * 2.4)
	if layer.fromRadius <= 0 then
		return frame.Position, a
	end
	return frame * Vector3.new(math.cos(a) * layer.fromRadius, 0, math.sin(a) * layer.fromRadius), a
end

-- Ribbon ------------------------------------------------------------------------------------------------------------
-- Fills out.p[strip][i * (across + 1) + j + 1] with local positions and out.u[i + 1] with the along-length texture
-- coordinate. Both halves share the middle line exactly until the tear opens, so the first torn frame matches the last
-- whole one, and each half keeps its own part of the original picture.
function Choreo.ribbon(layer: any, t: number, segments: number, across: number, out: any)
	local c = layer.tracks
	local ph, length = value(c.shapePhase, t), layer.length * math.max(1e-3, value(c.reveal, t))
	local curl, roll, twist = math.rad(value(c.curl, t)), math.rad(value(c.roll, t)), math.rad(value(c.twist, t))
	local width, flow, tear = value(c.width, t), value(c.flow, t), value(c.tear, t)
	local drift = Vector3.new(sample3(c.drift, t))
	local wave, sway = math.rad(layer.wave), math.rad(layer.sway)
	local k, ds = TAU * layer.waves, length / segments
	local tangent = unit(v3(layer.heading))
	local side = tangent:Cross(Vector3.yAxis)
	side = if side.Magnitude > 1e-3 then side.Unit else Vector3.xAxis
	local rot = CFrame.fromAxisAngle(tangent, roll) * CFrame.fromMatrix(Vector3.zero, side, side:Cross(tangent), tangent)
	local pos = Vector3.zero
	local lastPitch, lastYaw = 0, 0
	local tearTwist, gap = math.rad(layer.tearTwist), layer.tearGap
	for i = 0, segments do
		local u = i / segments
		local env = math.min(1, u * 3)
		local pitch = curl * u ^ (1 + layer.curlBias)
			+ wave * env * math.sin(k * u - ph)
			+ 0.35 * wave * env * math.sin(1.7 * k * u - 1.4 * ph + 1.1)
		local yaw = sway * env * math.sin(0.6 * k * u - 0.7 * ph + 0.6)
		if i > 0 then
			rot = rot * CFrame.fromAxisAngle(Vector3.xAxis, pitch - lastPitch) * CFrame.fromAxisAngle(Vector3.yAxis, yaw - lastYaw)
			pos += rot.ZVector * ds
		end
		lastPitch, lastYaw = pitch, yaw
		local frame = rot * CFrame.fromAxisAngle(Vector3.zAxis, twist * u)
		local w = width * (1 - layer.taper * u * u) * math.min(1, 0.35 + 3.2 * u)
		local open = if tear < 1 then math.clamp((u - (1 - tear)) / 0.35, 0, 1) else math.min(1, 0.25 + u) * math.min(1, tear)
		open = if open < 1 then open * open * (3 - 2 * open) else 1
		if tear > 1 then
			open *= 1 + (tear - 1)
		end
		out.u[i + 1] = u * layer.tiles + flow
		for s = 0, 1 do
			local sg = if s == 0 then -1 else 1
			local tw = CFrame.fromAxisAngle(Vector3.zAxis, sg * tearTwist * open * u)
			local pivot = Vector3.new(sg * 0.25 * w, 0, 0)
			local off = Vector3.new(sg * gap * open * (0.4 + u), sg * gap * 0.45 * open * u, 0)
			local strip = out.p[s + 1]
			for j = 0, across do
				local v = (j / across) * 0.5 + 0.5 * s
				local rip = layer.ripple * env * math.sin(TAU * (layer.ripples * u + 1.5 * v) - 2.3 * ph) * math.abs(2 * v - 1)
				local q = pivot + tw * (Vector3.new((v - 0.5) * w, rip, 0) - pivot) + off
				strip[i * (across + 1) + j + 1] = pos + drift * u + frame * q
			end
		end
	end
end

-- Chain ---------------------------------------------------------------------------------------------------------------
-- Calls put(i, position, tangent, roll) for each link, from the source to a ring around the target.
function Choreo.chain(layer: any, t: number, a: Vector3, b: Vector3, put: (number, Vector3, Vector3, number) -> ())
	local c, n = layer.tracks, layer.links
	local reveal, slack, scatter = value(c.reveal, t), value(c.slack, t), value(c.scatter, t)
	local radius = layer.ringRadius * value(c.tighten, t)
	local back = Vector3.new(a.X - b.X, 0, a.Z - b.Z)
	back = if back.Magnitude > 1e-3 then back.Unit else Vector3.zAxis
	local side = Vector3.yAxis:Cross(back)
	local entry = b + back * radius
	local share = layer.ringShare
	local length = (entry - a).Magnitude
	local function at(s: number): Vector3
		if s <= 1 - share then
			local q = s / (1 - share)
			local bow = math.sin(math.pi * q)
			return a + (entry - a) * q + side * (layer.arc * bow * math.min(1, slack)) - Vector3.new(0, 0.12 * length * slack * bow, 0)
		end
		local q = (s - 1 + share) / share
		local th = TAU * layer.ringTurns * q
		return b + (back * math.cos(th) + side * math.sin(th)) * radius + Vector3.new(0, 0.25 * radius * (q - 0.5), 0)
	end
	local head = math.min(1, reveal)
	for i = 0, n - 1 do
		local x = (i + 0.5) / n * head
		local p, q = at(x), at(math.min(1, x + 0.4 / n))
		local tangent = if (q - p).Magnitude > 1e-6 then (q - p).Unit else back
		local k = layer.scatterDirs[i + 1]
		p += Vector3.new(k[1], k[2], k[3]) * (scatter * k[4]) - Vector3.new(0, 9 * scatter * scatter * k[4], 0)
		put(i + 1, p, tangent, (i % 2) * math.pi / 2 + k[4] * scatter * 4)
	end
end

-- Camera and paths ----------------------------------------------------------------------------------------------------
local SHAKE = { { 13.1, 0, 0.55 }, { 21.7, 1.9, 0.30 }, { 34.3, 4.1, 0.15 } }
-- Deterministic, continuous and centred on zero. x and y are studs, roll is degrees.
function Choreo.shake(t: number, amp: number): (number, number, number)
	local function s(k: number): number
		local sum = 0
		for _, w in SHAKE do
			sum += w[3] * math.sin(w[1] * t * TAU / 3 + w[2] + k * 2.4)
		end
		return sum
	end
	return amp * s(0), amp * s(1), amp * 0.8 * s(2)
end

-- Position on a drive path, facing travel and banking into turns.
function Choreo.path(layer: any, t: number): CFrame
	local c, h = layer.tracks.keys, 1 / 60
	local function at(x: number): Vector3
		return Vector3.new(sample3(c, x))
	end
	local p = at(t)
	local v = at(t + h) - at(t - h)
	if not layer.face or v.Magnitude < 1e-5 then
		return CFrame.new(p)
	end
	local a = at(t + 6 * h) + at(t - 6 * h) - p * 2
	local look = CFrame.lookAt(Vector3.zero, v)
	local sideways = a:Dot(look.XVector) / (6 * h) ^ 2
	return CFrame.new(p) * look * CFrame.fromAxisAngle(Vector3.zAxis, -math.clamp(sideways * 0.01 * layer.bank, -0.7, 0.7))
end

return Choreo
