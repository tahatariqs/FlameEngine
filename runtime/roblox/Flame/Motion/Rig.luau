-- Rig maths: poses, forward kinematics and two-bone reaching. Twin of src/flame/motion.py.
-- Part1 = Part0 * C0 * Transform * C1:Inverse(), as in Motor6D.
local Curve = require(script.Parent.Parent.Core.Curve)

local Rig = {}

-- joint = { parent joint, C0 position, C1 position }, standard block R15.
local function j(parent: string?, a: number, b: number, c: number, d: number, e: number, f: number): any
	return { parent = parent, c0 = CFrame.new(a, b, c), c1 = CFrame.new(d, e, f) }
end
Rig.ORDER = {
	"Root",
	"Waist",
	"Neck",
	"LeftShoulder",
	"LeftElbow",
	"LeftWrist",
	"RightShoulder",
	"RightElbow",
	"RightWrist",
	"LeftHip",
	"LeftKnee",
	"LeftAnkle",
	"RightHip",
	"RightKnee",
	"RightAnkle",
}
Rig.R15 = {
	Root = j(nil, 0, -1, 0, 0, -0.2, 0),
	Waist = j("Root", 0, 0.2, 0, 0, -0.8, 0),
	Neck = j("Waist", 0, 0.8, 0, 0, -0.5, 0),
	LeftShoulder = j("Waist", -1, 0.563, 0, 0.5, 0.394, 0),
	LeftElbow = j("LeftShoulder", 0, -0.334, 0, 0, 0.259, 0),
	LeftWrist = j("LeftElbow", 0, -0.5, 0, 0, 0.125, 0),
	RightShoulder = j("Waist", 1, 0.563, 0, -0.5, 0.394, 0),
	RightElbow = j("RightShoulder", 0, -0.334, 0, 0, 0.259, 0),
	RightWrist = j("RightElbow", 0, -0.5, 0, 0, 0.125, 0),
	LeftHip = j("Root", -0.5, -0.2, 0, 0, 0.421, 0),
	LeftKnee = j("LeftHip", 0, -0.401, 0, 0, 0.379, 0),
	LeftAnkle = j("LeftKnee", 0, -0.548, 0, 0, 0.102, 0),
	RightHip = j("Root", 0.5, -0.2, 0, 0, 0.421, 0),
	RightKnee = j("RightHip", 0, -0.401, 0, 0, 0.379, 0),
	RightAnkle = j("RightKnee", 0, -0.548, 0, 0, 0.102, 0),
}
Rig.CHAINS = {
	["left-hand"] = { "LeftShoulder", "LeftElbow", "LeftWrist", 1 },
	["right-hand"] = { "RightShoulder", "RightElbow", "RightWrist", 1 },
	["left-foot"] = { "LeftHip", "LeftKnee", "LeftAnkle", -1 },
	["right-foot"] = { "RightHip", "RightKnee", "RightAnkle", -1 },
}
local POLES = {
	["left-hand"] = Vector3.new(-0.35, -0.3, 1),
	["right-hand"] = Vector3.new(0.35, -0.3, 1),
	["left-foot"] = Vector3.new(0, 0.1, -1),
	["right-foot"] = Vector3.new(0, 0.1, -1),
}
local BLEND = 0.12

-- Reads a live character. Supports Motor6D and AnimationConstraint R15 rigs of any proportions. Returns the rig, the
-- joint objects by name, and what is missing.
function Rig.map(model: Instance): (any, any, { string })
	local rig, joints, missing = {}, {}, {}
	for _, d: any in model:GetDescendants() do
		if (d:IsA("Motor6D") or d:IsA("AnimationConstraint")) and Rig.R15[d.Name] and not joints[d.Name] then
			joints[d.Name] = d
		end
	end
	for _, name in Rig.ORDER do
		local d = joints[name]
		if d then
			local c0, c1
			if d:IsA("Motor6D") then
				c0, c1 = d.C0, d.C1
			else
				c0, c1 = d.Attachment0.CFrame, d.Attachment1.CFrame
			end
			rig[name] = { parent = Rig.R15[name].parent, c0 = c0, c1 = c1 }
		else
			table.insert(missing, name)
		end
	end
	return rig, joints, missing
end

export type Pose = { [string]: CFrame }

-- A number from -1 to 1 out of three characters, 90 values each.
local function digits(s: string, i: number): number
	local a, b, c = string.byte(s, i * 3 + 1, i * 3 + 3)
	a, b, c = a - (if a > 92 then 36 else 35), b - (if b > 92 then 36 else 35), c - (if c > 92 then 36 else 35)
	return (a * 8100 + b * 90 + c) / 364499.5 - 1
end

-- A clip's poses as CFrames, made the first time it plays. Short clips hold plain matrices; long ones hold their turns
-- as quaternions in text, with one list of times for every joint. `p` or `o` is a limb drawn longer than it is.
local tracks: { [any]: any } = setmetatable({}, { __mode = "k" }) :: any
local function open(clip: any): any
	local ready = tracks[clip]
	if ready then
		return ready
	end
	ready = {}
	local shared = clip.joints[""]
	for name, tr in clip.joints do
		if name == "" then
			continue
		end
		local times, frames = if shared then shared.t else tr.t, {}
		for k = 1, #times do
			local i = (k - 1) * 3
			if shared then
				local x, y, z = digits(tr.q, i), digits(tr.q, i + 1), digits(tr.q, i + 2)
				local w = math.sqrt(math.max(0, 1 - x * x - y * y - z * z))
				local px, py, pz = 0, 0, 0
				if tr.o then
					px, py, pz = digits(tr.o, i) * 4, digits(tr.o, i + 1) * 4, digits(tr.o, i + 2) * 4
				end
				frames[k] = CFrame.new(px, py, pz, x, y, z, w)
			else
				local m, a, p = tr.m, i * 3, tr.p
				local px, py, pz = 0, 0, 0
				if p then
					px, py, pz = p[i + 1], p[i + 2], p[i + 3]
				end
				-- stylua: ignore
				frames[k] = CFrame.new(px, py, pz, m[a + 1], m[a + 2], m[a + 3], m[a + 4], m[a + 5], m[a + 6], m[a + 7], m[a + 8], m[a + 9])
			end
		end
		ready[name] = { t = times, e = if shared then shared.e else tr.e, f = frames }
	end
	tracks[clip] = ready
	return ready
end

function Rig.pose(clip: any, t: number): Pose
	if clip.loop then
		t %= clip.duration
	end
	local out: Pose = {}
	for name, tr in open(clip) do
		local k, x = Curve.locate(tr.t, t)
		x = if x > 0 then Curve.ease(tr.e[k], x) else 0
		out[name] = if x > 0 then tr.f[k]:Lerp(tr.f[k + 1], x) else tr.f[k]
	end
	local move = Vector3.new(Curve.sample3(clip.move, t))
	if move ~= Vector3.zero or out.Root then
		out.Root = (out.Root or CFrame.identity) + move
	end
	return out
end

-- Joint frames and part frames in the root part's space, or the world when `root` is given.
function Rig.forward(pose: Pose, rig: any, root: CFrame?): (Pose, Pose)
	local joints, parts = {}, {}
	for _, name in Rig.ORDER do
		local r = rig[name]
		if r then
			local base = if r.parent then parts[r.parent] else root or CFrame.identity
			if base then
				local at = base * r.c0 * (pose[name] or CFrame.identity)
				joints[name], parts[name] = at, at * r.c1:Inverse()
			end
		end
	end
	return joints, parts
end

local function basis(x: Vector3, y: Vector3): CFrame
	y = if y.Magnitude > 1e-9 then y.Unit else Vector3.yAxis
	x -= y * x:Dot(y)
	x = if x.Magnitude > 1e-6 then x.Unit else y:Cross(Vector3.zAxis).Unit
	return CFrame.fromMatrix(Vector3.zero, x, y, x:Cross(y))
end

-- Two-bone IK. A target out of reach leaves the limb almost straight toward it; it never snaps or produces NaN.
function Rig.solve(pose: Pose, chain: string, target: CFrame, weight: number, rig: any, root: CFrame?, pole: Vector3?): Pose
	local names = Rig.CHAINS[chain]
	local a, b, e, sign = names[1], names[2], names[3], names[4]
	if weight <= 0 or not (rig[a] and rig[b] and rig[e]) or target.X ~= target.X then
		return pose
	end
	local joints, parts = Rig.forward(pose, rig, root)
	local parent, s0 = parts[rig[a].parent], joints[a].Position
	local foot = string.find(chain, "foot") ~= nil
	local b1 = rig[b].c0.Position - rig[a].c1.Position
	local b2 = rig[e].c0.Position - rig[b].c1.Position - (if foot then Vector3.zero else rig[e].c1.Position)
	local l1, l2 = b1.Magnitude, b2.Magnitude
	local goal = if foot then target * rig[e].c1.Position else target.Position
	local d = goal - s0
	local dist = d.Magnitude
	d = if dist > 1e-6 then d / dist else -Vector3.yAxis
	dist = math.min(l1 + l2 - 1e-3, math.max(math.abs(l1 - l2) + 1e-3, dist))
	local frame = (root or CFrame.identity).Rotation
	local pv = frame * (pole or POLES[chain])
	local pp = pv - d * pv:Dot(d)
	if pp.Magnitude > 1e-4 then
		pp = pp.Unit
	else
		local other = d:Cross(frame.XVector)
		pp = if other.Magnitude > 1e-6 then other.Unit else Vector3.zAxis
	end
	local ca = math.clamp((l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist), -1, 1)
	local mid = s0 + d * (ca * l1) + pp * (math.sqrt(1 - ca * ca) * l1)
	local tip = s0 + d * dist
	local x = pp:Cross(d) * sign
	local up = basis(x, s0 - mid) * basis(Vector3.xAxis, -b1):Inverse()
	local lo = basis(x, mid - tip) * basis(Vector3.xAxis, -b2):Inverse()
	local out = table.clone(pose)
	out[a] = (pose[a] or CFrame.identity):Lerp(parent.Rotation:Inverse() * up, weight)
	out[b] = (pose[b] or CFrame.identity):Lerp(up:Inverse() * lo, weight)
	if foot then
		out[e] = (pose[e] or CFrame.identity):Lerp(lo:Inverse() * target.Rotation, weight)
	end
	return out
end

local function contactWeight(k: any, t: number): number
	if t >= k.from and t <= k.to then
		return 1
	end
	local x = 1 - (if t < k.from then k.from - t else t - k.to) / BLEND
	return if x > 0 then x * x * (3 - 2 * x) else 0
end

-- Where each planted limb lands on this rig. Computed from the clip's own pose, so other proportions plant correctly.
function Rig.contacts(clip: any, rig: any): { any }
	local out = {}
	local _, rest = Rig.forward({}, rig)
	for i, k in clip.contacts do
		local last = Rig.CHAINS[k.limb][3]
		local _, parts = Rig.forward(Rig.pose(clip, k.from), rig)
		local at = parts[last]
		if at and k.flat then -- a planted foot stands level, as high as it does at rest
			local f = Vector3.new(at.ZVector.X, 0, at.ZVector.Z)
			local turn = if f.Magnitude > 1e-4
				then CFrame.fromMatrix(Vector3.zero, Vector3.yAxis:Cross(f.Unit), Vector3.yAxis, f.Unit)
				else CFrame.identity
			at = turn + Vector3.new(at.X, rest[last].Y, at.Z)
		end
		out[i] = { limb = k.limb, from = k.from, to = k.to, at = at }
	end
	return out
end

-- The clip's pose with planted hands and feet held in place.
function Rig.solved(clip: any, contacts: { any }, t: number, rig: any): Pose
	local pose = Rig.pose(clip, t)
	for _, k in contacts do
		local w = contactWeight(k, t)
		if w > 0 and k.at then
			pose = Rig.solve(pose, k.limb, k.at, w, rig)
		end
	end
	return pose
end

return Rig
