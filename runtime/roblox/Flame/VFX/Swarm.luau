--!native
-- Thousands of small neon parts that hold a shape, fly apart, wind into ropes and become the next shape. All of them are
-- moved with one engine call a frame. Twin of eval_swarm in src/flame/choreo.py; shared fixtures hold both sides equal.
local Bindings = require(script.Parent.Parent.Core.Bindings)
local Choreo = require(script.Parent.Parent.Core.Choreo)
local Curve = require(script.Parent.Parent.Core.Curve)
local Native = require(script.Parent.Parent.Core.Native)

local Swarm = {}
local TAU = math.pi * 2
local HIDDEN = CFrame.new(0, -5000, 0)
local BATCH = 240 -- how many parts are made in one frame, so that a big swarm does not cost a hitch
local BITS = 7
local sin, cos, clamp = math.sin, math.cos, math.clamp

-- What each fleck of a body sits on: the R15 part, the R6 part, where it is on somebody who stands still, and its size.
local BODY = {
	{ "Head", "Head", Vector3.new(0, 1.5, 0), Vector3.new(1.2, 1.2, 1.2), 1.5 },
	{ "UpperTorso", "Torso", Vector3.new(0, 0.2, 0), Vector3.new(2, 1.6, 1), 0 },
	{ "LowerTorso", "Torso", Vector3.new(0, -0.8, 0), Vector3.new(2, 0.4, 1), 0 },
	{ "LeftUpperArm", "Left Arm", Vector3.new(-1.5, 0.369, 0), Vector3.new(1, 1.17, 1), 0 },
	{ "LeftLowerArm", "Left Arm", Vector3.new(-1.5, -0.224, 0), Vector3.new(1, 1.05, 1), 0 },
	{ "LeftHand", "Left Arm", Vector3.new(-1.5, -0.849, 0), Vector3.new(1, 0.3, 1), 0 },
	{ "RightUpperArm", "Right Arm", Vector3.new(1.5, 0.369, 0), Vector3.new(1, 1.17, 1), 0 },
	{ "RightLowerArm", "Right Arm", Vector3.new(1.5, -0.224, 0), Vector3.new(1, 1.05, 1), 0 },
	{ "RightHand", "Right Arm", Vector3.new(1.5, -0.849, 0), Vector3.new(1, 0.3, 1), 0 },
	{ "LeftUpperLeg", "Left Leg", Vector3.new(-0.5, -1.421, 0), Vector3.new(1, 1.22, 1), -2 },
	{ "LeftLowerLeg", "Left Leg", Vector3.new(-0.5, -2.201, 0), Vector3.new(1, 1.19, 1), -2 },
	{ "LeftFoot", "Left Leg", Vector3.new(-0.5, -2.851, 0), Vector3.new(1, 0.3, 1), -2 },
	{ "RightUpperLeg", "Right Leg", Vector3.new(0.5, -1.421, 0), Vector3.new(1, 1.22, 1), -2 },
	{ "RightLowerLeg", "Right Leg", Vector3.new(0.5, -2.201, 0), Vector3.new(1, 1.19, 1), -2 },
	{ "RightFoot", "Right Leg", Vector3.new(0.5, -2.851, 0), Vector3.new(1, 0.3, 1), -2 },
}
Swarm.BODY = BODY

local function sign(c: number): number
	return if c > 92 then c - 36 else c - 35
end

-- Two signs hold one number from 0 to 1.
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

local function unit(v: Vector3): Vector3
	return if v.Magnitude > 1e-9 then v.Unit else Vector3.yAxis
end

-- Reads the packed text of a layer once.
function Swarm.open(layer: any): any
	local forms, turns = {}, {}
	for i, f in layer.forms do
		local places: { Vector3 }? = nil
		if f.pts then
			local q, low, span = unpack(f.pts), vec(f.low), vec(f.span)
			local list = table.create(layer.count)
			for k = 1, layer.count do
				list[k] = low + Vector3.new(q[3 * k - 2], q[3 * k - 1], q[3 * k]) * span
			end
			places = list
		end
		local part: { number }? = nil
		if f.part then
			local list = table.create(layer.count)
			for k = 1, layer.count do
				list[k] = sign(string.byte(f.part, k)) + 1
			end
			part = list
		end
		forms[i] = { spec = f, places = places, part = part }
	end
	for i, k in layer.keys do
		turns[i] = if k.turn then unpack(k.turn) else false
	end
	return { forms = forms, turns = turns, bits = unpack(layer.bits) }
end

-- Where the flecks of stop k sit at time t: a function of the fleck's number, and the middle of the shape.
local function held(layer: any, data: any, k: number, t: number, frame: CFrame, figure: (string) -> any): ((number) -> Vector3, Vector3)
	local at = layer.keys[k]
	local form = data.forms[at.form + 1]
	local f, places, age = form.spec, form.places, t - at.t
	if f.kind == "scatter" then
		local before, mid
		if k > 1 then
			before, mid = held(layer, data, k - 1, t, frame, figure)
		else
			mid = frame.Position
			before = function()
				return mid
			end
		end
		local bits, sink = data.bits, f.lift - 0.5 * f.fall * math.max(0, age) ^ 2
		return function(i: number): Vector3
			local p, b = before(i), (i - 1) * BITS
			local away = p - mid
			local d = Vector3.new(2 * bits[b + 5] - 1, 2 * bits[b + 6] - 1, 2 * bits[b + 7] - 1)
				+ away * (f.out / math.max(away.Magnitude, 1e-6))
			return p + d * (f.reach * (0.15 + 0.85 * bits[b + 4]) / math.max(d.Magnitude, 1e-6)) + Vector3.new(0, sink, 0)
		end,
			mid
	elseif f.kind == "body" then
		local rig, part = figure(f.binding), form.part
		return function(i: number): Vector3
			local limb = rig[part[i]]
			return limb[1] * (places[i] * limb[2])
		end, rig[2][1].Position
	elseif f.kind == "along" then
		local L = f.table.step * (f.table.count - 1)
		local travel, long = Curve.value(layer.tracks.travel, t), math.max(f.length, 1e-6)
		local middle = Choreo.along(f.table, if f.wrap then L / 2 else travel - f.length / 2)
		return function(i: number): Vector3
			local q = places[i]
			local s = travel - q.X
			if f.wrap then
				s %= L
			end
			local p, T, x = Choreo.along(f.table, s)
			local wag = f.sway * clamp(q.X / long, 0, 1) * sin(TAU * (f.waves * q.X / long - f.speed * age))
			return frame * (p + x * (q.Y + wag) + x:Cross(T) * q.Z)
		end,
			frame * middle
	end
	local mid = vec(f.mid)
	if f.spin ~= 0 then
		local turned = frame * CFrame.new(mid) * CFrame.fromAxisAngle(unit(vec(f.axis)), math.rad(f.spin * age)) * CFrame.new(-mid)
		return function(i: number): Vector3
			return turned * places[i]
		end, frame * mid
	end
	return function(i: number): Vector3
		return frame * places[i]
	end, frame * mid
end

-- Calls put(i, place, how big 0..1) for every fleck from `first` to `last` at time t.
function Swarm.places(
	layer: any,
	data: any,
	t: number,
	frame: CFrame,
	figure: (string) -> any,
	last: number,
	put: (number, Vector3, number) -> ()
)
	local keys, bits = layer.keys, data.bits
	local k = 1
	for i, q in keys do
		if q.t <= t then
			k = i
		end
	end
	local at = keys[k]
	local age = math.max(0, t - at.t)
	local B, mb = held(layer, data, k, t, frame, figure)
	local A, ma = nil, mb
	local d, x, y = Vector3.yAxis, Vector3.xAxis, Vector3.zAxis
	if k > 1 then
		A, ma = held(layer, data, k - 1, t, frame, figure)
		local axis = mb - ma
		if axis.Magnitude > 0.5 then
			d = axis.Unit
		end
		x = unit(d:Cross(if math.abs(d.Y) < 0.9 then Vector3.yAxis else Vector3.xAxis))
		y = x:Cross(d)
	end
	local turns, seconds = data.turns[k], math.max(at.seconds, 1e-6)
	local g, alive = layer.grain, layer.alive
	for i = 1, last do
		local b = (i - 1) * BITS
		local turn, phase = if turns then turns[i] else bits[b + 1], bits[b + 2]
		local P, h = B(i), 0
		if A then
			local q = clamp((age / seconds - turn * at.stagger) / math.max(1e-6, 1 - at.stagger), 0, 1)
			local e = Curve.ease(at.ease, q)
			h = sin(math.pi * clamp(e, 0, 1))
			local from = A(i)
			P = from + (P - from) * e
			if at.bundle > 0 or at.coil > 0 then
				local a = TAU * (math.floor(phase * at.ropes * 0.9999) / at.ropes + at.turns * e)
				local wind = (x * cos(a) + y * sin(a)) * (at.coil * h)
				if at.bundle > 0 then
					P += (ma + (mb - ma) * e + wind - P) * (at.bundle * h ^ 0.6)
				else
					P += wind
				end
			end
			P += Vector3.new(0, at.bow * h, 0)
		end
		local wild = (alive + at.stir * h) * 0.6
		local px, py, pz = P.X * g, P.Y * g, P.Z * g
		P += Vector3.new(
			sin(py + 1.7 * t) + 0.5 * sin(2.3 * pz - 2.1 * t + 1),
			sin(pz + 1.3 * t + 2) + 0.5 * sin(2.3 * px - 1.9 * t),
			sin(px + 1.5 * t + 4) + 0.5 * sin(2.3 * py - 2.3 * t + 3)
		) * wild
		local a = TAU * phase
		P += Vector3.new(sin(2.1 * t + a), sin(1.7 * t + 2 * a), cos(2.4 * t + a)) * (alive * 0.4)
		local seen = 1
		if layer.appear > 0 or k == 1 then
			seen = clamp((t - layer.start - layer.appear * (if k == 1 then turn else 0)) / 0.12, 0, 1)
		end
		if layer.vanish > 0 then
			seen *= clamp((layer.finish - layer.vanish * bits[b + 3] - t) / 0.16, 0, 1)
		end
		put(i, P, seen)
	end
end

-- The parts of whoever stands behind a binding, R15 or R6. Somebody who is not there is drawn standing at the place.
function Swarm.figure(cast: any, id: string): any
	local model: any = Bindings.model(cast.bindings.values[id])
	local home = cast.bindings:get(id) or CFrame.identity
	local out = {}
	for i, b in BODY do
		local size, at = b[4] :: Vector3, b[3] :: Vector3
		local part: any = model and model:FindFirstChild(b[1])
		if part and part:IsA("BasePart") then
			out[i] = { part.CFrame, part.Size }
			continue
		end
		part = model and model:FindFirstChild(b[2])
		if part and part:IsA("BasePart") then
			out[i] = { part.CFrame * CFrame.new(0, at.Y - (b[5] :: number), 0), size }
		else
			out[i] = { home * CFrame.new(at), size }
		end
	end
	return out
end

function Swarm.swarm(cast: any, layer: any, live: any)
	local data = Swarm.open(layer)
	local folder, tr, bits = cast:folder(), layer.tracks, data.bits
	local most = clamp(math.round(layer.count * math.min(1, cast.intensity)), 1, layer.count)
	local parts, poses, before, long, sizes = {}, {}, {}, {}, {}
	local lo, hi = layer.sizeRange[1], layer.sizeRange[2]
	local mold = Native.ghost(Instance.new("Part"))
	mold.Material = Enum.Material.Neon
	mold.CFrame = HIDDEN
	live.scope:add(mold)
	local tints = {}
	for i, c in layer.tint do
		tints[i] = Color3.new(c[1], c[2], c[3])
	end
	local phase = 0
	return {
		update = function(t: number, dt: number)
			local frame = cast:frame(layer, live)
			if not frame then
				return
			end
			for i = #parts + 1, math.min(most, #parts + BATCH) do
				local p = mold:Clone()
				sizes[i] = lo + (hi - lo) * bits[(i - 1) * BITS + 4] ^ 3
				p.Color = if #tints > 0
					then tints[math.min(#tints, math.floor(bits[(i - 1) * BITS + 3] * #tints) + 1)]
					else Color3.new(1, 1, 1)
				p.Parent = folder
				live.scope:add(p)
				parts[i], poses[i], long[i] = p, HIDDEN, 0
			end
			local bodies: { [string]: any } = {}
			local function figure(id: string): any
				bodies[id] = bodies[id] or Swarm.figure(cast, id)
				return bodies[id]
			end
			local big, clear = Curve.value(tr.size, t), 1 - Curve.value(tr.opacity, t) * cast.alpha
			local cold, hot = cast:color(layer, tr.color, t), cast:color(layer, tr.hotColor, t)
			phase = (phase + 1) % 4 -- colour, length and fading are refreshed for a quarter of them each frame
			local step = math.max(dt or 1 / 60, 1 / 240)
			Swarm.places(layer, data, t, frame, figure, #parts, function(i, P, seen)
				local size = sizes[i] * big * seen
				local way = P - (before[i] or P)
				before[i] = P
				if size < 0.004 or clear > 0.98 then
					poses[i] = HIDDEN
					return
				end
				local speed = way.Magnitude / step
				if speed > 0.5 then
					poses[i] = CFrame.lookAlong(P, way)
				else
					poses[i] = poses[i].Rotation + P
				end
				if i % 4 == phase or long[i] == 0 then
					local stretch = math.min(layer.longest, 1.6 + layer.stretch * speed / size)
					long[i] = stretch
					local p = parts[i]
					p.Size = Vector3.new(size, size, size * stretch)
					p.Transparency = clear
					local base = if #tints > 0 then tints[math.min(#tints, math.floor(bits[(i - 1) * BITS + 3] * #tints) + 1)] else cold
					p.Color = base:Lerp(hot, math.min(1, speed / layer.hotSpeed))
				end
			end)
			workspace:BulkMoveTo(parts, poses, Enum.BulkMoveMode.FireCFrameChanged)
		end,
	}
end

return Swarm
