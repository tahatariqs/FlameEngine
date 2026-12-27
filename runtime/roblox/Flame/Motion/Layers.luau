-- Motion layers. Poses, reaching and secondary motion for one character are combined in one driver, which writes
-- Transform between animation and physics. It moves joints only: the character is never teleported or re-parented.
local Bindings = require(script.Parent.Parent.Core.Bindings)
local Choreo = require(script.Parent.Parent.Core.Choreo)
local Curve = require(script.Parent.Parent.Core.Curve)
local Cut = require(script.Parent.Cut)
local Rig = require(script.Parent.Rig)
local Spring = require(script.Parent.Spring)

local Layers = {}
-- joint object -> driver that owns it. A later or higher-priority cast takes over; the earlier one lets go quietly.
local owners: { [any]: any } = setmetatable({}, { __mode = "k" }) :: any

local function same(a: CFrame, b: CFrame): boolean
	return a == b
		or (
			(a.Position - b.Position).Magnitude < 1e-5
			and (a.XVector - b.XVector).Magnitude < 1e-5
			and (a.YVector - b.YVector).Magnitude < 1e-5
		)
end

local function driver(cast: any, binding: string): any
	local key = "rig:" .. binding
	local d = cast.shared[key]
	if d then
		return d
	end
	local model = Bindings.model(cast.bindings.values[binding])
	if not model then
		error(`binding '{binding}' is not a character model`, 0)
	end
	local rig, joints, missing = Rig.map(model)
	if not next(joints) then
		error(`'{model.Name}' has no R15 joints (Motor6D or AnimationConstraint)`, 0)
	elseif #missing > 0 then
		cast:warn(`'{model.Name}' has no {table.concat(missing, ", ")}; those joints are skipped`)
	end
	local root: any = model:FindFirstChild("HumanoidRootPart") or (model :: any).PrimaryPart
	d = { layers = {}, bones = rig, joints = joints, model = model, root = root, held = {} }

	local function letGo(joint: any)
		local h = d.held[joint]
		d.held[joint] = nil
		if h and owners[joint] == d then
			owners[joint] = nil
			-- If nothing else has written since, the pose is still ours to undo.
			if joint.Parent and h.wrote and same(joint.Transform, h.wrote) then
				joint.Transform = h.rest
			end
		end
	end

	function d.rig(t: number, dt: number)
		if not model.Parent then
			return
		end
		local pose, weights = {}, {}
		local rootFrame = if root then root.CFrame else CFrame.identity
		for _, l in d.layers do
			l.apply(pose, weights, t, dt, rootFrame)
		end
		for name, joint in joints do
			local w = weights[name]
			if not w or w <= 0 then
				if d.held[joint] then
					letGo(joint)
				end
				continue
			end
			local owner = owners[joint]
			if owner ~= d then
				if owner and (owner.cast.options.priority or 0) > (cast.options.priority or 0) then
					continue
				end
				local h = owner and owner.held[joint]
				d.held[joint] = { rest = if h then h.rest else joint.Transform, base = joint.Transform }
				owners[joint] = d
			end
			local h = d.held[joint]
			-- When an Animator is playing it writes a fresh pose every frame. Blend from that. Otherwise the value we
			-- see is our own last write, so blend from the original instead of from ourselves.
			local now = joint.Transform
			local base = if h.wrote and same(now, h.wrote) then h.rest else now
			local out = base:Lerp(pose[name], math.min(1, w * cast.alpha))
			joint.Transform = out
			h.wrote = joint.Transform
		end
	end
	d.cast = cast
	cast.shared[key] = d
	cast.scope:add(function()
		for _, joint in joints do
			letGo(joint)
		end
	end)
	return d
end

local function join(d: any, live: any, apply: any)
	local entry = { apply = apply }
	table.insert(d.layers, entry)
	live.scope:add(function()
		local at = table.find(d.layers, entry)
		if at then
			table.remove(d.layers, at)
		end
	end)
	return {}
end

function Layers.pose(cast: any, layer: any, live: any)
	local d = driver(cast, layer.binding)
	local clip = layer.clip
	if type(clip) == "string" then -- a long clip has a script of its own, shared by all quality tiers
		local source = cast.def.folder:FindFirstChild("Clip_" .. clip)
		if not source then
			error(`the clip '{clip}' is missing from the effect`, 0)
		end
		clip = require(source) :: any
	end
	local contacts = Rig.contacts(clip, d.bones)
	local mask = nil
	if layer.mask then
		mask = {}
		for _, name in layer.mask do
			mask[name] = true
		end
	end
	local apart = clip.cut and Cut.start(cast, clip.cut, d.model, live.scope)
	return join(d, live, function(pose, weights, t)
		if apart then
			apart(t)
		end
		t = Choreo.own(layer, t)
		local at = (t - layer.start) * layer.rate
		if not clip.loop then
			at = math.min(at, clip.duration)
		end
		local w = Curve.value(layer.tracks.weight, t)
		for name, cf in Rig.solved(clip, contacts, at, d.bones) do
			if not mask or mask[name] then
				local under = pose[name]
				if layer.additive then
					pose[name] = (under or CFrame.identity) * CFrame.identity:Lerp(cf, w)
					weights[name] = math.max(weights[name] or 0, w)
				else
					pose[name] = if under then under:Lerp(cf, w) else cf
					weights[name] = 1 - (1 - (weights[name] or 0)) * (1 - w)
				end
			end
		end
	end)
end

function Layers.reach(cast: any, layer: any, live: any)
	local d = driver(cast, layer.binding)
	local chain = Rig.CHAINS[layer.chain]
	local pole = if layer.pole then Vector3.new(layer.pole[1], layer.pole[2], layer.pole[3]) else nil
	return join(d, live, function(pose, weights, t, _, root)
		local w = Curve.value(layer.tracks.weight, t)
		local target
		if layer.to then
			target = cast.bindings:get(layer.to)
		else
			target = root * CFrame.new(layer.toOffset[1], layer.toOffset[2], layer.toOffset[3])
		end
		if not target or w <= 0 then
			return
		end
		-- Reach from the pose the character is really in, including joints this cast does not control.
		local full = {}
		for name, joint in d.joints do
			local held = d.held[joint]
			local now = if held and held.wrote and same(joint.Transform, held.wrote) then held.rest else joint.Transform
			full[name] = if pose[name] then now:Lerp(pose[name], weights[name] or 1) else now
		end
		local solved = Rig.solve(full, layer.chain, target, 1, d.bones, root, pole)
		for i = 1, 3 do
			local name = chain[i] :: any
			if solved[name] ~= full[name] then
				pose[name] = full[name]:Lerp(solved[name], w)
				weights[name] = math.max(weights[name] or 0, 1)
			end
		end
	end)
end

-- Capes, tails and loose equipment: named joints or bones swing against their parent's movement and settle.
function Layers.spring(cast: any, layer: any, live: any)
	local model = Bindings.model(cast.bindings.values[layer.binding])
	if not model then
		error(`binding '{layer.binding}' is not a model`, 0)
	end
	local list = {}
	for _, name in layer.joints do
		local joint: any = model:FindFirstChild(name, true)
		if joint and (joint:IsA("Motor6D") or joint:IsA("AnimationConstraint") or joint:IsA("Bone")) then
			local from: any = if joint:IsA("Motor6D")
				then joint.Part0
				elseif joint:IsA("Bone") then joint:FindFirstAncestorWhichIsA("BasePart")
				else joint.Attachment0.Parent
			if from then
				table.insert(list, { joint = joint, from = from, rest = joint.Transform, x = 0, z = 0, vx = 0, vz = 0 })
			end
		else
			cast:warn(`spring joint '{name}' was not found`)
		end
	end
	live.scope:add(function()
		for _, s in list do
			if s.joint.Parent and s.wrote and same(s.joint.Transform, s.wrote) then
				s.joint.Transform = s.rest
			end
		end
	end)
	local limit = math.rad(layer.limit)
	cast.shared["spring:" .. layer.id] = {
		rig = function(_, dt: number)
			if live.scope.dead or dt <= 0 then
				return
			end
			for _, s in list do
				if not s.joint.Parent then
					continue
				end
				local at = s.from.CFrame
				local moved = if s.last then at:VectorToObjectSpace(at.Position - s.last) / dt else Vector3.zero
				s.last = at.Position
				-- Lean against the motion: moving forward (-Z) swings the piece back.
				local tx = math.clamp(-moved.Z * 0.05, -limit, limit)
				local tz = math.clamp(-moved.X * 0.05, -limit, limit)
				s.x, s.vx = Spring.step(s.x, s.vx, tx, layer.stiffness, layer.damping, dt)
				s.z, s.vz = Spring.step(s.z, s.vz, tz, layer.stiffness, layer.damping, dt)
				s.x, s.z = math.clamp(s.x, -limit * 1.5, limit * 1.5), math.clamp(s.z, -limit * 1.5, limit * 1.5)
				local base = if s.wrote and same(s.joint.Transform, s.wrote) then s.rest else s.joint.Transform
				s.joint.Transform = base * CFrame.Angles(s.x * cast.alpha, 0, s.z * cast.alpha)
				s.wrote = s.joint.Transform
			end
		end,
	}
	live.scope:add(function()
		cast.shared["spring:" .. layer.id] = nil
	end)
	return {}
end

-- Moves a binding along an authored path, seen from where it is, or from another binding (`from`): several characters who
-- meet need one common ground. A CFrame binding moves only inside the effect. A real part or model moves
-- only when the binding says allowDrive, is anchored first by you, and goes back where it was when the cast ends.
function Layers.path(cast: any, layer: any, live: any)
	local id = layer.binding
	if cast.bindings.specs[id].parent then
		return {} -- the cast already moves it relative to its carrier
	end
	local value = cast.bindings.values[id]
	local home = cast.bindings:get(id)
	local from = layer.from
	local real = typeof(value) == "Instance"
	local seat = CFrame.identity -- a character is moved by its root part, wherever its pivot is
	if real then
		if not cast.bindings.specs[id].allowDrive then
			error(`binding '{id}' does not have allowDrive, so Flame will not move it`, 0)
		end
		if not value:IsA("PVInstance") then
			error(`binding '{id}' must be a part or model to be moved`, 0)
		end
		local pivot = value:GetPivot()
		local root = from and value:FindFirstChild("HumanoidRootPart")
		if root then
			seat = root.CFrame:ToObjectSpace(pivot)
		end
		cast.scope:add(function()
			if value.Parent and live.wrote and same(value:GetPivot(), live.wrote) then
				value:PivotTo(pivot)
			end
		end)
	end
	local function at(t: number): CFrame
		return (if from then cast.bindings:get(from) or home else home) * Choreo.path(layer, t)
	end
	cast.bindings.drive[id] = function()
		return at((Choreo.own(layer, cast.clock.time)))
	end
	cast.bindings.pose[id] = at(layer.start)
	local function go(t: number)
		if real and value.Parent then
			value:PivotTo(at(t) * seat)
			live.wrote = value:GetPivot()
		end
	end
	if not (real and from) then
		return { update = go }
	end
	-- Somebody in a scene: joints show one frame after they are written, so the body is carried together with them, and a
	-- directed camera waits for both (`cast.shown`). Otherwise every cut would flash an old pose in a new place.
	local key = "way:" .. layer.id
	cast.shared[key] = {
		rig = function(t: number)
			if not live.scope.dead then
				cast.shown = t
				go(math.clamp((Choreo.own(layer, t)), layer.start, layer.finish))
			end
		end,
	}
	live.scope:add(function()
		cast.shared[key] = nil
	end)
	go(layer.start)
	return {}
end

return Layers
