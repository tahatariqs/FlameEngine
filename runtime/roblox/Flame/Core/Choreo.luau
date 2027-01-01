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

-- A layer's own clock at scene time t. While a layer is held (scene time, seconds) its clock stands still.
function Choreo.own(layer: any, t: number): (number, boolean)
	local late, held = 0, false
	if layer.hold then
		for _, h in layer.hold do
			late += math.min(math.max(t - h[1], 0), h[2])
			held = held or (t >= h[1] and t < h[1] + h[2])
		end
	end
	return t - late, held
end

-- Which picture of a flipbook a surface shows at time t: share of the sheet, left, top. Nothing for a picture that stands still.
function Choreo.cell(layer: any, t: number): (number?, number, number)
	local g = layer.cells
	if not g then
		return nil, 0, 0
	end
	local n, q = g * g, value(layer.tracks.play, t)
	local k = if q <= 1 then math.clamp((q * n + 1e-6) // 1, 0, n - 1) else (q * n + 1e-6) // 1 % n
	return 1 / g, k % g / g, k // g / g
end

-- How large a loose stone may be this close to the lens: one that would bury the camera shrinks away before it does.
function Choreo.clear(far: number, size: number): number
	return math.clamp((far / math.max(size, 1e-6) - 0.9) / 2, 0, 1)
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

-- How a piece goes: its size along its own three axes and how far it sinks, when a share k of its last moment is left.
-- In the air it shrinks away. On the ground ice melts and runs out wide, stone sinks in, the rest shrinks down onto it.
function Choreo.leave(p: any, ending: string, k: number): (Vector3, number)
	local e = p.e
	if k >= 1 or not e then
		return Vector3.one * math.min(k, 1), 0
	end
	local u = 1 - k
	if ending == "melt" then
		local wide, high = (1 + 0.45 * u) * math.min(1, k / 0.25), math.max(0.02, k ^ 1.7)
		local size = if e[1] == 0
			then Vector3.new(high, wide, wide)
			elseif e[1] == 1 then Vector3.new(wide, high, wide)
			else Vector3.new(wide, wide, high)
		return size, e[2] * (1 - k ^ 1.7)
	elseif ending == "sink" then
		return Vector3.one * (1 - 0.25 * u), u * u * (e[2] + 0.7 * math.max(p.s[1], p.s[2], p.s[3]))
	end
	return Vector3.one * k, e[2] * u
end

-- Pose of one ballistic piece, what is left of its time to go and its size, or nil while it waits or after it is done.
function Choreo.piece(p: any, layer: any, age: number): (CFrame?, number, Vector3)
	local t = age - p.d
	if t < 0 or t >= p.l then
		return nil, 0, Vector3.zero
	end
	local up = if layer.up then v3(layer.up) else Vector3.yAxis
	local pull = layer.gravity * (p.g or 1)
	local pos = v3(p.o) + Choreo.ballistic(v3(p.v), up * pull, layer.drag, t)
	local angle, b = p.w * t, p.b
	if b and t >= b[1][1] then -- hops and rest after the first landing, worked out at compile time
		local s = b[1]
		for i = #b, 1, -1 do
			if b[i][1] <= t then
				s = b[i]
				break
			end
		end
		local u = t - s[1]
		pos = Vector3.new(s[2] + s[5] * u, s[3] + s[6] * u, s[4] + s[7] * u) + up * (0.5 * pull * s[10] * u * u)
		angle = s[8] + s[9] * u
	elseif layer.floor and pos.Y < layer.floor then
		pos = Vector3.new(pos.X, layer.floor, pos.Z)
	end
	local f = layer.fade * p.l
	local k = if f > 0 then math.min(1, (p.l - t) / f) else 1
	local size, low = Choreo.leave(p, layer.ending or "shrink", k)
	return CFrame.fromAxisAngle(v3(p.a), angle) + (pos - up * low), k, size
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

-- The glow round a bolt runs out to nothing at both ends, or it stops in the air like a cut-off strip. `k` from 1.
function Choreo.haloEnd(k: number, n: number): number
	return if n < 3 then 1 else math.min(1, 6 * math.min(k - 1, n - k) / (n - 1))
end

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

-- Strands and rivers ------------------------------------------------------------------------------------------------
-- A living thread between two places. Fills out.p, out.w, out.o and out.u with its nodes (places, widths, opacities, shares of
-- the way) and returns how many runs there are: one while it is whole, two once it is cut and each half whips back to its own
-- end. The nodes of the second run follow those of the first.
function Choreo.strand(layer: any, t: number, a: Vector3, b: Vector3, out: any): number
	local f = Choreo.boltFrame(a, b)
	local c, n = layer.tracks, layer.pieces
	local grown, loose, wide = value(c.reveal, t), value(c.loose, t), value(c.width, t)
	if not f or grown <= 0 or loose >= 1 then
		return 0
	end
	local sag, pluck, away, age = value(c.sag, t), value(c.pluck, t), layer.phase * TAU, t - layer.start
	local r, turns, speed = layer.spiral[1], layer.spiral[2], layer.spiral[3]
	local w0, w1, p0, p1 = layer.taper[1], layer.taper[2], layer.point[1], layer.point[2]
	local beat = age * layer.swayRate * TAU + away
	local shiver, shiver2 = pluck * math.sin(age * 138), pluck * 0.6 * math.sin(age * 171 + 1)
	local function at(u: number): Vector3
		local s, e = math.sin(math.pi * u), math.min(1, 6 * u, 6 * (1 - u)) * r
		local g = TAU * (turns * u + speed * age) + away
		local ox = layer.sway * s * math.sin(beat + 3.1 * u) + layer.bow * s + shiver * math.sin(TAU * u) + e * math.cos(g)
		local oy = layer.sway * 0.7 * s * math.sin(1.37 * beat + 2 + 4.3 * u) + shiver2 * math.sin(1.5 * TAU * u) + e * math.sin(g)
		return f.a + f.d * (u * f.l) + f.x * ox + f.y * oy - Vector3.yAxis * (sag * 4 * u * (1 - u))
	end
	local function thick(u: number): number
		local tip = 1
		if p0 > 0 or p1 > 0 then
			tip = math.sqrt(math.clamp(u / math.max(p0, 1e-6), 0, 1) * math.clamp((1 - u) / math.max(p1, 1e-6), 0, 1))
		end
		return tip * wide * (w0 + (w1 - w0) * u) * (1 + layer.flare * (math.exp(-9 * u) + math.exp(-9 * (1 - u))))
	end
	if loose <= 0 then
		for i = 0, n do
			local u = i / n * math.min(1, grown)
			out.p[i + 1], out.w[i + 1], out.o[i + 1], out.u[i + 1] = at(u), thick(u), 1, u
		end
		return 1
	end
	for k = 0, 1 do
		local home = if k == 0 then f.a else f.a + f.d * f.l
		local long = (if k == 0 then layer.cutAt else 1 - layer.cutAt) * f.l
		for i = 0, n do
			local q = i / n
			local u, far = k + (layer.cutAt - k) * q, q ^ 1.5
			local whip, g = long * loose * (1 - loose) * far, 5 * q - 9 * loose + away + 2 * k
			local j = k * (n + 1) + i + 1
			out.p[j] = home
				+ (at(u) - home) * (1 - 0.82 * loose)
				+ f.x * (whip * math.sin(g))
				+ f.y * (whip * math.cos(g))
				- Vector3.yAxis * (0.5 * long * loose * loose * far)
			out.w[j], out.o[j], out.u[j] = thick(u) * (1 - 0.6 * loose * q), 1 - loose ^ 3, u
		end
	end
	return 2
end

-- Seconds between two places a river is laid at. What is painted quickly and burns long gets its places close together, or its bends
-- would be a few straight slabs.
function Choreo.riverStep(layer: any): number
	return math.max(0.006, math.min(layer.life, layer.stop - layer.start) / layer.pieces)
end

-- How far place number k of a river has wandered from where it was laid, `age` seconds after.
function Choreo.riverDrift(layer: any, k: number, age: number): Vector3
	local s, d = layer.sway * math.clamp(age / layer.life, 0, 1), layer.drift
	return Vector3.new(
		d[1] * age + s * math.sin(1.7 * k + 7 * age),
		d[2] * age + 0.6 * s * math.sin(2.3 * k + 1 + 6 * age),
		d[3] * age + s * math.cos(1.9 * k + 8 * age)
	)
end

-- How wide a river is at a place laid at moment `born`: with a `tip` it runs out to a point where it stopped.
function Choreo.riverTip(layer: any, born: number): number
	if (layer.tip or 0) <= 0 then
		return 1
	end
	local x = math.clamp((layer.stop - born) / layer.tip, 0, 1)
	return 0.03 + 0.97 * x * (2 - x)
end

-- Which way a curve through the nodes first..last leaves node i, never longer than the shorter neighbour, so that it cannot loop.
function Choreo.tangent(p: { Vector3 }, i: number, first: number, last: number): Vector3
	if first == last then
		return Vector3.zero
	elseif i == first then
		return p[i + 1] - p[i]
	elseif i == last then
		return p[i] - p[i - 1]
	end
	local m = (p[i + 1] - p[i - 1]) / 2
	local most = math.min((p[i] - p[i - 1]).Magnitude, (p[i + 1] - p[i]).Magnitude)
	return m * math.min(1, most / math.max(m.Magnitude, 1e-9))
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

-- Surface -------------------------------------------------------------------------------------------------------------
-- A sheet with real width and length. SHAPE moves the points, PAINT stays pinned to rest coordinates and only the accent
-- travels, SEPARATION moves prepared patches. A patch is the same moving sheet plus an offset that starts at zero with
-- zero speed, so nothing jumps when it lets go.
local SEAM = { { 23, 7, 1 }, { 41, -19, 0.6 }, { 5, 67, 0.45 }, { 97, 31, 0.28 }, { -61, 113, 0.2 } }

local function smooth(x: number): number
	return x * x * (3 - 2 * x)
end

local function rail(x: number, n: number): { number }
	local q = math.clamp(x, 0, 1) * (n - 1)
	local i = math.min(n - 2, q // 1)
	local f = q - i
	local w = table.create(n + 2, 0)
	w[i + 1] += (-f + 2 * f ^ 2 - f ^ 3) / 2
	w[i + 2] += (2 - 5 * f ^ 2 + 3 * f ^ 3) / 2
	w[i + 3] += (f + 4 * f ^ 2 - 3 * f ^ 3) / 2
	w[i + 4] += (-f ^ 2 + f ^ 3) / 2
	local out = table.create(n, 0)
	for k = 1, n do
		out[k] = w[k + 1]
	end
	out[1] += 2 * w[1]
	out[2] -= w[1]
	out[n] += 2 * w[n + 2]
	out[n - 1] -= w[n + 2]
	return out
end

-- How far inside each patch's torn outline a rest coordinate lies. Exactly one patch is positive anywhere.
function Choreo.seams(layer: any, u: number, v: number): { number }
	local s = layer.seams
	local function noise(a: number, b: number, from: number): number
		local sum = 0
		for i, w in SEAM do
			sum += w[3] * math.sin(w[1] * a + w[2] * b + s.phases[from + i])
		end
		return sum / 2.5
	end
	local uu, vv = u + s.roughness * noise(u, v, 0), v + s.roughness * noise(v, u, 5)
	local d, first, second = {}, math.huge, math.huge
	for i, p in layer.patches do
		local x = math.sqrt(((uu - p.at[1]) * s.stretch[1]) ^ 2 + ((vv - p.at[2]) * s.stretch[2]) ^ 2)
		d[i] = x
		if x < first then
			first, second = x, first
		elseif x < second then
			second = x
		end
	end
	for i, x in d do
		d[i] = if #d == 1 then 1 else ((if x == first then second else first) - x) / 2
	end
	return d
end

-- Everything about a set of points that never changes. points: { { u, v, patch? }, ... }
function Choreo.sheet(layer: any, points: { any }): any
	local rows, cols = layer.rails[1], layer.rails[2]
	local list = {}
	local function add(u: number, v: number, patch: number?)
		local a, b, pick, share = rail(u, cols), rail(v, rows), {}, {}
		for r = 1, rows do
			for c = 1, cols do
				local w = a[c] * b[r]
				if w ~= 0 then
					table.insert(pick, ((r - 1) * cols + c - 1) * 3)
					table.insert(share, w)
				end
			end
		end
		local pin = 1
		for _, q in layer.pins do
			pin *= 1 - math.exp(-((u - q[1]) ^ 2 + (v - q[2]) ^ 2) / (q[3] * q[3]))
		end
		local p = { u = u, v = v, patch = patch, pick = pick, share = share, pin = pin, a = a }
		if patch then
			local q = layer.patches[patch]
			p.wait = q.release + q.delay * math.sqrt((u - q.from[1]) ^ 2 + (v - q.from[2]) ^ 2)
			p.far = math.sqrt((u - q.at[1]) ^ 2 + (v - q.at[2]) ^ 2)
		end
		table.insert(list, p)
	end
	for _, p in points do
		add(p[1], p[2], p[3])
	end
	local n = #list
	for _, p in layer.patches do
		add(p.at[1], p.at[2])
	end
	local folds = {}
	for _, f in layer.folds do
		table.insert(folds, { f, v3(f.direction) })
	end
	return { list = list, count = n, middle = rail(0.5, rows), folds = folds, pose = {}, at = {} }
end

-- Writes the local position of every point into `out` and the 0..1 strain into `strains`.
function Choreo.surface(layer: any, t: number, sheet: any, out: { Vector3 }, strains: { number }?)
	local c, L, at = layer.tracks, sheet.pose, sheet.at
	Curve.fill(c.pose, t, L)
	local rows, cols = layer.rails[1], layer.rails[2]
	local spread, ph, tension = value(c.spread, t), value(c.shapePhase, t), value(c.tension, t)
	local env0 = (0.15 + 0.85 * math.min(1, spread)) * (1 - 0.55 * math.min(1, tension))
	local s = layer.strain
	local a, d, len2, lift
	if s and tension > 0 then
		a, d = s.from, { s.to[1] - s.from[1], s.to[2] - s.from[2] }
		len2, lift = d[1] ^ 2 + d[2] ^ 2, v3(s.lift)
	end
	for i, p in sheet.list do
		local x, y, z = 0, 0, 0
		for k, j in p.pick do
			local w = p.share[k]
			x += w * L[j + 1]
			y += w * L[j + 2]
			z += w * L[j + 3]
		end
		local P = Vector3.new(x, y, z)
		if spread < 1 then
			local mx, my, mz = 0, 0, 0
			for r = 1, rows do
				for q = 1, cols do
					local w = p.a[q] * sheet.middle[r]
					if w ~= 0 then
						local j = ((r - 1) * cols + q - 1) * 3
						mx += w * L[j + 1]
						my += w * L[j + 2]
						mz += w * L[j + 3]
					end
				end
			end
			local mid = Vector3.new(mx, my, mz)
			P = mid + (P - mid) * spread ^ (1 + 0.9 * math.sin(math.pi * (1.3 * p.u + 0.2)) ^ 2)
		end
		local env = env0 * p.pin
		for _, f in sheet.folds do
			local g = f[1]
			local q = TAU * (g.along * p.u + g.across * p.v + g.skew * p.u * p.v - g.speed * ph + g.phase)
			P += f[2] * (g.amount * env * math.sin(q + g.sharp * math.sin(q)))
		end
		local strain = 0
		if a then
			local du, dv = p.u - a[1], p.v - a[2]
			local along = (du * d[1] + dv * d[2]) / len2
			local side = (du * d[2] - dv * d[1]) / math.sqrt(len2) + 0.035 * math.sin(17 * along + 1.3) + 0.02 * math.sin(43 * along)
			strain = math.exp(-((side / s.width) ^ 2)) * smooth(math.clamp(tension * 1.35 - math.clamp(along, 0, 1), 0, 0.35) / 0.35)
			P += lift * strain
		end
		at[i] = P
		if strains then
			strains[i] = strain
		end
	end
	for i = 1, sheet.count do
		local p, P = sheet.list[i], at[i]
		local q = p.patch and layer.patches[p.patch]
		local tau = if q then math.max(0, t - p.wait) else 0
		if tau > 0 then
			if q.settle > 0 then
				tau = q.settle * (1 - math.exp(-tau / q.settle))
			end
			local go = tau * tau / (tau + 0.22)
			local centre = at[sheet.count + p.patch]
			local turn = CFrame.fromAxisAngle(v3(q.axis), math.rad(q.spin) * go * (1 + q.peel * p.far))
			P = centre + turn * (P - centre) + v3(q.drift) * go
			if q.pull then
				P += (v3(q.pull.to) - P) * (smooth(math.clamp((tau - q.pull.after) / q.pull.seconds, 0, 1)) * 0.985)
			end
		end
		out[i] = P
	end
end

-- (erosion of the torn outline 0..1, opacity) of one patch.
function Choreo.wear(p: any, t: number): (number, number)
	local x = math.clamp((t - p.release - p.fade[1]) / math.max(1e-3, p.fade[2] - p.fade[1]), 0, 1)
	return x, 1 - math.max(0, (x - 0.7) / 0.3)
end

-- A place riding on the uncut sheet: offset is (U, V, height above it).
function Choreo.onSurface(layer: any, t: number, offset: { number }): CFrame
	local u, v = offset[1], offset[2]
	local du, dv = if u < 0.99 then 0.01 else -0.01, if v < 0.99 then 0.01 else -0.01
	local sheet = Choreo.sheet(layer, { { u, v }, { u + du, v }, { u, v + dv } })
	local p = {}
	Choreo.surface(layer, t, sheet, p)
	local x = unit((p[2] - p[1]) * math.sign(du))
	local y = unit(((p[3] - p[1]) * math.sign(dv)):Cross(x))
	return CFrame.fromMatrix(p[1] + y * offset[3], x, y, x:Cross(y))
end

-- Spine ---------------------------------------------------------------------------------------------------------------
-- Frame of a long body at distance d behind its head. The body follows its own path, so it never stretches.
-- Position, direction and right side at an arc length on one prepared curve.
local function along(b: any, s: number): (Vector3, Vector3, Vector3)
	local n = b.count
	local q = s / b.step
	local i = math.clamp(q // 1, 0, n - 2)
	local f = math.clamp(q - i, 0, 1)
	local function at(list: { number }): Vector3
		local j = i * 3
		return Vector3.new(
			list[j + 1] + (list[j + 4] - list[j + 1]) * f,
			list[j + 2] + (list[j + 5] - list[j + 2]) * f,
			list[j + 3] + (list[j + 6] - list[j + 3]) * f
		)
	end
	local T, x = at(b.f).Unit, at(b.x)
	x = (x - T * x:Dot(T)).Unit
	return at(b.p) + T * (if q < 0 then s elseif q > n - 1 then s - (n - 1) * b.step else 0), T, x
end

Choreo.along = along

function Choreo.spine(layer: any, t: number, d: number): CFrame
	local c = layer.tracks
	local s = value(c.travel, t) - d
	local p, T, x = along(layer.table, s)
	if layer.tables then -- the route itself changes shape: blend the same place on each prepared curve
		local k: { number } = {}
		Curve.fill(c.shape, t, k)
		p, T, x = Vector3.zero, Vector3.zero, Vector3.zero
		for i, b in layer.tables do
			if math.abs(k[i]) > 1e-6 then
				local a, f, side = along(b, s)
				p, T, x = p + a * k[i], T + f * k[i], x + side * k[i]
			end
		end
		T = T.Unit
		x = (x - T * x:Dot(T)).Unit
	end
	local w = math.clamp(d / layer.length, 0, 1)
	local ph = value(c.sway, t)
	if layer.heaveAmount and layer.heaveAmount > 0 then -- a second wave, up and down, that dies away at the head
		p += x:Cross(T) * (layer.heaveAmount * math.min(1, 5 * w) * math.sin(TAU * (layer.heaveWaves * w - 1.3 * ph) + 0.8))
	end
	p += x * (layer.swayAmount * w * math.sin(TAU * (layer.swayWaves * w - ph)))
	local roll = math.rad(value(c.roll, t) * math.exp(-d / (0.5 * layer.length)))
	return CFrame.fromMatrix(p, x, x:Cross(T), -T) * CFrame.fromAxisAngle(Vector3.zAxis, roll)
end

function Choreo.head(layer: any, t: number): CFrame
	return Choreo.spine(layer, t, 0) * Choreo.turn(layer.tracks.headTurn, t)
end

-- A place riding on the creature: z <= 0 is in the head, z > 0 is that far down the body.
function Choreo.onSpine(layer: any, t: number, o: { number }): CFrame
	local at = if o[3] <= 0 then Choreo.head(layer, t) else Choreo.spine(layer, t, o[3])
	return at * CFrame.new(o[1], o[2], math.min(0, o[3]))
end

-- A whole half of a cut solid opens like a hinge; its pieces ride along before and after they break off.
function Choreo.half(p: any, layer: any, t: number): CFrame
	local c, h = layer.tracks, p.h or 1
	return CFrame.fromAxisAngle(v3(layer.hingeAxis), math.rad(h * value(c.hinge, t))) + v3(layer.normal) * (h * value(c.open, t))
end

-- Camera and paths ----------------------------------------------------------------------------------------------------
function Choreo.turn(curve: any, t: number): CFrame
	local x, y, z = sample3(curve, t)
	return CFrame.fromEulerAnglesYXZ(math.rad(x), math.rad(y), math.rad(z))
end

-- A weightless drift: three slow waves that never line up. Studs, then degrees.
local SLOW, FAST = { 1, 0.73, 1.31 }, { 2.3, 2.9, 1.9 }
function Choreo.hover(q: any, t: number, amount: number): CFrame
	local function w(k: number, j: number): number
		return math.sin(TAU * t / q.seconds * SLOW[k] + q.phase * (j + 1) + 2.1 * (k - 1)) * 0.75
			+ 0.25 * math.sin(TAU * t / q.seconds * FAST[k] + q.phase + (k - 1))
	end
	local m, r = q.move, q.turn
	return CFrame.new(m[1] * w(1, 0) * amount, m[2] * w(2, 0) * amount, m[3] * w(3, 0) * amount)
		* CFrame.fromEulerAnglesYXZ(math.rad(r[1] * w(1, 1) * amount), math.rad(r[2] * w(2, 1) * amount), math.rad(r[3] * w(3, 1) * amount))
end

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

-- Pitch and yaw in degrees. A hit that turns the lens is felt at any distance.
function Choreo.shakeTurn(t: number, amp: number): (number, number)
	local function s(k: number): number
		local sum = 0
		for _, w in SHAKE do
			sum += w[3] * math.sin(1.35 * w[1] * t * TAU / 3 + 1.7 * w[2] + k * 2.4)
		end
		return sum
	end
	return amp * s(3), amp * s(4)
end

-- Slow drift in degrees (pitch, yaw, roll), so no shot is ever dead still.
function Choreo.handheld(t: number, amp: number): (number, number, number)
	return amp * (0.55 * math.sin(TAU * 0.31 * t + 0.4) + 0.30 * math.sin(TAU * 0.83 * t + 1.7)),
		amp * (0.60 * math.sin(TAU * 0.23 * t + 2.1) + 0.28 * math.sin(TAU * 0.71 * t + 0.3)),
		amp * (0.50 * math.sin(TAU * 0.19 * t + 4.0) + 0.20 * math.sin(TAU * 0.57 * t + 1.1))
end

-- Position on a drive path, facing travel and banking into turns. When the path is done its end stays, but someone who hovers
-- keeps hovering.
function Choreo.path(layer: any, now: number): CFrame
	local c, h, t = layer.tracks.keys, 1 / 60, math.min(now, layer.finish)
	local function at(x: number): Vector3
		return Vector3.new(sample3(c, x))
	end
	local p = at(t)
	local v = at(t + h) - at(t - h)
	local drift = if layer.hover then Choreo.hover(layer.hover, now, value(layer.tracks.hoverAmount, t)) else CFrame.identity
	local turn = Choreo.turn(layer.tracks.turn, t) * drift.Rotation
	if not layer.face or v.Magnitude < 1e-5 then
		return CFrame.new(p + drift.Position) * turn
	end
	local a = at(t + 6 * h) + at(t - 6 * h) - p * 2
	local look = CFrame.lookAt(Vector3.zero, v)
	local sideways = a:Dot(look.XVector) / (6 * h) ^ 2
	return CFrame.new(p + drift.Position)
		* look
		* CFrame.fromAxisAngle(Vector3.zAxis, -math.clamp(sideways * 0.01 * layer.bank, -0.7, 0.7))
		* turn
end

return Choreo
