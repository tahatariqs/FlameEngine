-- Builds the test stage around the player: floor, wall, raised target, size markers, a jointed dummy, and the moving
-- stand-ins an effect's preview settings describe. Everything it makes lives in one folder.
local Lighting = game:GetService("Lighting")

local Stage = {}
Stage.__index = Stage

local LIGHT = {
	day = { ClockTime = 13, Brightness = 2, Ambient = Color3.fromRGB(110, 115, 125) },
	dusk = { ClockTime = 18.2, Brightness = 1.2, Ambient = Color3.fromRGB(70, 70, 90) },
	night = { ClockTime = 0, Brightness = 0.6, Ambient = Color3.fromRGB(38, 40, 58) },
	studio = { ClockTime = 12, Brightness = 1.4, Ambient = Color3.fromRGB(128, 128, 128) },
}
-- Part made by each joint, with the size of a standard R15 block body. Kept equal to src/flame/motion.py by a test.
local BODY = {
	Root = { "LowerTorso", 2, 0.4, 1 },
	Waist = { "UpperTorso", 2, 1.6, 1 },
	Neck = { "Head", 1.2, 1.2, 1.2 },
	LeftShoulder = { "LeftUpperArm", 1, 1.169, 1 },
	LeftElbow = { "LeftLowerArm", 1, 1.052, 1 },
	LeftWrist = { "LeftHand", 1, 0.3, 1 },
	RightShoulder = { "RightUpperArm", 1, 1.169, 1 },
	RightElbow = { "RightLowerArm", 1, 1.052, 1 },
	RightWrist = { "RightHand", 1, 0.3, 1 },
	LeftHip = { "LeftUpperLeg", 1, 1.217, 1 },
	LeftKnee = { "LeftLowerLeg", 1, 1.193, 1 },
	LeftAnkle = { "LeftFoot", 1, 0.3, 1 },
	RightHip = { "RightUpperLeg", 1, 1.217, 1 },
	RightKnee = { "RightLowerLeg", 1, 1.193, 1 },
	RightAnkle = { "RightFoot", 1, 0.3, 1 },
}
Stage.BODY = BODY

local function vec(v: any): Vector3
	return if v then Vector3.new(v[1], v[2], v[3]) else Vector3.zero
end
local function turn(v: any): CFrame
	return if v then CFrame.fromEulerAnglesYXZ(math.rad(v[1]), math.rad(v[2]), math.rad(v[3])) else CFrame.identity
end

function Stage.new(config: any, Rig: any)
	local folder = Instance.new("Folder")
	folder.Name = "FlameStage"
	folder.Parent = workspace
	local self = setmetatable({ config = config or {}, folder = folder, Rig = Rig, moving = {}, bindings = {} }, Stage)
	self:part({ size = { 160, 1, 160 }, color = { 0.24, 0.24, 0.29 } }, CFrame.new(0, -0.5, 0)).Name = "Floor"
	self:part({ size = { 40, 16, 1 }, color = { 0.3, 0.3, 0.36 } }, CFrame.new(0, 8, -46)).Name = "Wall"
	self:part({ size = { 6, 8, 6 }, color = { 0.34, 0.34, 0.4 } }, CFrame.new(26, 4, -20)).Name = "RaisedTarget"
	for i = 1, 5 do -- a mark every 5 studs, 1 stud wide
		self:part({ size = { 1, 0.05, 0.2 }, color = { 0.8, 0.8, 0.85 } }, CFrame.new(12, 0.03, -5 * i)).Name = `Mark{5 * i}`
	end
	for _, p in self.config.props or {} do
		if not p.asset then
			local part = self:part(p, CFrame.new(vec(p.position)) * turn(p.rotation))
			if p.binding then
				table.insert(self.moving, { part = part, id = p.binding, offset = CFrame.new(vec(p.offset)) * turn(p.rotation) })
			end
		end
	end
	self:light(self.config.stage)
	return self
end

function Stage:part(p: any, cf: CFrame): Part
	local part = Instance.new("Part")
	part.Anchored, part.CanCollide = true, p.binding == nil
	part.Size = vec(p.size or { 1, 1, 1 })
	local c = p.color or { 0.5, 0.5, 0.55 }
	part.Color = Color3.new(c[1], c[2], c[3])
	part.CFrame = cf
	part.TopSurface, part.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	part.Parent = self.folder
	return part
end

function Stage:light(name: string?)
	for k, v in LIGHT[name or "dusk"] or LIGHT.dusk do
		(Lighting :: any)[k] = v
	end
end

-- An R15-shaped body with real Motor6Ds, so motion can be judged without loading an avatar.
function Stage:dummy(name: string, at: CFrame): Model
	local model = Instance.new("Model")
	model.Name = name
	local root = Instance.new("Part")
	root.Name, root.Size, root.Transparency, root.Anchored, root.CanCollide = "HumanoidRootPart", Vector3.new(2, 2, 1), 1, true, false
	root.CFrame = at
	root.Parent = model
	model.PrimaryPart = root
	local frames, parts = select(2, self.Rig.forward({}, self.Rig.R15, at)), {}
	for _, joint in self.Rig.ORDER do
		local b, def = BODY[joint], self.Rig.R15[joint]
		local part = Instance.new("Part")
		part.Name, part.Size, part.CFrame = b[1], Vector3.new(b[2], b[3], b[4]), frames[joint]
		part.CanCollide, part.Massless = false, true
		part.Color = if joint == "Waist" or string.find(joint, "Shoulder")
			then Color3.fromRGB(52, 108, 158)
			elseif joint == "Neck" or string.find(joint, "Wrist") or string.find(joint, "Elbow") then Color3.fromRGB(237, 199, 140)
			else Color3.fromRGB(57, 61, 76)
		part.Parent = model
		parts[joint] = part
		local m = Instance.new("Motor6D")
		m.Name, m.C0, m.C1 = joint, def.c0, def.c1
		m.Part0, m.Part1 = if def.parent then parts[def.parent] else root, part
		m.Parent = part
	end
	model.Parent = self.folder
	return model
end

-- Where a binding is at scene time t, by the same rules the offline preview uses.
function Stage:pose(id: string, t: number): CFrame
	local b = (self.config.bindings or {})[id] or {}
	if b.joint and self.body then
		local part = self.body:FindFirstChild(BODY[b.joint][1]) :: BasePart
		return part.CFrame * CFrame.new(vec(b.offset)) * turn(b.rotation)
	end
	local at = vec(b.position)
	if b.path then
		at = vec(b.path[#b.path][2])
		if t <= b.path[1][1] then
			at = vec(b.path[1][2])
		else
			for i = 2, #b.path do
				local p, q = b.path[i - 1], b.path[i]
				if t < q[1] then
					at = vec(p[2]):Lerp(vec(q[2]), (t - p[1]) / (q[1] - p[1]))
					break
				end
			end
		end
	end
	return CFrame.new(at + vec(b.velocity) * t) * turn(b.rotation)
end

-- Makes something real for every binding the plan asks for.
function Stage:bind(plan: any): { [string]: any }
	self:clear()
	local who = self.config.character
	local standing = CFrame.new(0, 3, 0)
	if who then
		local feet = if who.binding then self:pose(who.binding, 0) else CFrame.new(vec(who.position)) * turn(who.rotation)
		self.body = self:dummy("Dummy", feet * standing)
	end
	for _, b in plan.bindings do
		if b.kind == "character" or b.kind == "rig" then
			self.body = self.body or self:dummy("Dummy", standing)
			self.bindings[b.id] = self.body
		elseif b.kind == "transform" then
			self.bindings[b.id] = self:pose(b.id, 0)
			if (self.config.bindings or {})[b.id] and self.config.bindings[b.id].velocity then
				self.bindings[b.id] = function()
					return self:pose(b.id, self.time or 0)
				end
			end
		else
			local part = self:part({ size = { 0.4, 0.4, 0.4 }, binding = b.id }, self:pose(b.id, 0))
			part.Transparency, part.Name = 1, b.id
			local target: any = part
			if b.kind == "attachment" then
				target = Instance.new("Attachment")
				target.Parent = part
			end
			-- A prop the effect drives itself must not be moved by the stage as well.
			if b.kind ~= "prop" then
				table.insert(self.moving, { part = part, id = b.id, offset = CFrame.identity, made = true })
			end
			self.bindings[b.id] = target
			if b.kind == "prop" then
				for _, m in self.moving do
					if m.id == b.id then
						m.follow = part
					end
				end
			end
		end
	end
	self:step(0)
	return self.bindings
end

function Stage:step(t: number)
	self.time = t
	for _, m in self.moving do
		m.part.CFrame = (if m.follow then m.follow.CFrame else self:pose(m.id, t)) * m.offset
	end
end

function Stage:clear()
	for _, v in self.bindings do
		if typeof(v) == "Instance" then
			(if v:IsA("Attachment") then v.Parent :: Instance else v):Destroy()
		end
	end
	if self.body and self.body.Parent then
		self.body:Destroy()
	end
	self.body, self.bindings = nil, {}
	for i = #self.moving, 1, -1 do
		if self.moving[i].made then
			table.remove(self.moving, i)
		end
	end
end

-- One question the documentation does not answer: which way a flat beam faces. A correct build shows the arrow's bright
-- side to the sky. If it is edge-on or dark, set Flame.Core.Native.beamRoll to the angle printed on the sign.
function Stage:beamCard(Flame: any): Beam
	local Native = require(Flame.Core.Native) :: any
	local base = self:part({ size = { 3, 0.2, 9 }, color = { 0.1, 0.1, 0.12 } }, CFrame.new(-26, 0.1, -20))
	base.Name = "BeamCard"
	local ends = {}
	for i, z in { 4, -4 } do
		local a = Instance.new("Attachment")
		a.CFrame = CFrame.lookAlong(Vector3.new(0, 1, z), Vector3.new(1, 0, 0), Vector3.yAxis) * Native.beamRoll
		a.Name = `End{i}`
		a.Parent = base
		ends[i] = a
	end
	local beam = Instance.new("Beam")
	beam.Attachment0, beam.Attachment1 = ends[1], ends[2]
	beam.FaceCamera, beam.Width0, beam.Width1, beam.Segments = false, 2.4, 0.2, 1
	beam.Color = ColorSequence.new(Color3.fromRGB(90, 220, 255))
	beam.Parent = base
	return beam
end

function Stage:Destroy()
	self:clear()
	self.folder:Destroy()
end

return Stage
