-- A character who is cut in two, on this player's screen only. The parts the blade went through are divided along its
-- plane with GeometryService while the scene is still running up to it; at the moment they come apart the whole parts are
-- hidden and the pieces take their place, each on the half it belongs to. The character itself is never changed, and is
-- whole again when the cast ends. When a part cannot be divided, the body comes apart at the waist instead.
local AssetService = game:GetService("AssetService")
local GeometryService = game:GetService("GeometryService")
local Native = require(script.Parent.Parent.Core.Native)

local Cut = {}
local FLESH, BIG = Color3.fromHex("#5A0C11"), 16

local function vec(v: any): Vector3
	return Vector3.new(v[1], v[2], v[3])
end

local function frame(v: any): CFrame -- a place and a turn as a quaternion
	return CFrame.new(v[1], v[2], v[3], v[4], v[5], v[6], v[7])
end

-- Frames are written for the measured body. Another body keeps its own sizes, and what is said about it is stretched.
local function fitted(cf: CFrame, k: Vector3): CFrame
	return CFrame.new(cf.Position * k) * cf.Rotation
end

-- One part, divided: what is left above the plane and below it, seen from the part.
local function divide(part: any, at: Vector3, up: Vector3): (any, any)
	local whole = part:Clone()
	for _, c in whole:GetChildren() do
		if not c:IsA("SpecialMesh") and not c:IsA("SurfaceAppearance") then
			c:Destroy()
		end
	end
	whole.CFrame = CFrame.identity
	local side = if math.abs(up.X) > 0.9 then Vector3.zAxis else Vector3.xAxis
	local plane = CFrame.fromMatrix(at, up:Cross(side).Unit, up)
	local made = {}
	for i, away in { -1, 1 } do -- take away what is under the plane, then what is above it
		local block =
			Native.make("Part", { Size = Vector3.one * BIG, Color = FLESH, CFrame = plane * CFrame.new(0, away * BIG / 2, 0) }, nil)
		local ok, out = pcall(function()
			return GeometryService:SubtractAsync(whole, { block }, { CollisionFidelity = Enum.CollisionFidelity.Box, SplitApart = false })
		end)
		block:Destroy()
		if not ok or not out or not out[1] then
			whole:Destroy()
			if made[1] then
				made[1]:Destroy()
			end
			error(if ok then "nothing was left of it" else out, 0)
		end
		made[i] = out[1]
	end
	whole:Destroy()
	return made[1], made[2]
end

-- The flesh on a face of the cut, with its colours in the corners: no picture has to be uploaded for it. Made once, copied after.
local ready: { [any]: any } = {}
local function flesh(data: any): any
	if ready[data] then
		return ready[data]:Clone()
	end
	local mesh = AssetService:CreateEditableMesh()
	if not mesh then
		error("no memory left for editable meshes", 0)
	end
	local ok, out = pcall(function()
		local corner, tint, v = {}, {}, data.v
		for i = 1, #v, 6 do
			table.insert(corner, mesh:AddVertex(Vector3.new(v[i], v[i + 1], v[i + 2])))
			table.insert(tint, mesh:AddColor(Color3.fromRGB(v[i + 3], v[i + 4], v[i + 5]), 1))
		end
		for i = 1, #data.t, 3 do
			local a, b, c = data.t[i], data.t[i + 1], data.t[i + 2]
			mesh:SetFaceColors(mesh:AddTriangle(corner[a], corner[b], corner[c]), { tint[a], tint[b], tint[c] })
		end
		return AssetService:CreateMeshPartAsync(Content.fromObject(mesh), { CollisionFidelity = Enum.CollisionFidelity.Box })
	end)
	if not ok then
		mesh:Destroy()
		error(out, 0)
	end
	ready[data] = out
	return out:Clone()
end

-- A half of its own that the character's shirt and trousers are drawn on, as on the character.
local function half(model: any, name: string): any
	local m: any = Native.make("Model", { Name = name }, nil)
	local mind: any = model:FindFirstChildOfClass("Humanoid")
	if mind then
		local h: any = Native.make("Humanoid", { EvaluateStateMachine = false, RequiresNeck = false }, m)
		for _, class in { "Shirt", "Pants", "BodyColors" } do
			local worn = model:FindFirstChildOfClass(class)
			if worn then
				worn:Clone().Parent = m
			end
		end
	end
	return m
end

-- Gives back what has to be called with the time, every frame.
function Cut.start(cast: any, cut: any, model: any, scope: any): (t: number) -> ()
	local ready, shown = false, false
	local hides: { any }, pieces: { any }, roads = {}, {}, {}
	local halves = { up = half(model, "Upper"), down = half(model, "Lower"), Left = half(model, "Left"), Right = half(model, "Right") }

	-- `piece` goes along with a part of the character, or lies on the road of what was cut off.
	local function hang(piece: any, on: string, offset: CFrame, road: string?)
		Native.ghost(piece)
		piece.Anchored = road ~= nil
		if road then
			table.insert(roads, { part = piece, road = road, offset = offset })
		else
			piece.Massless = true
			piece.CFrame = model[on].CFrame * offset
			Native.make("Weld", { Part0 = model[on], Part1 = piece, C0 = offset }, piece)
		end
		table.insert(pieces, { part = piece, half = halves[road or (if on == "LowerTorso" then "down" else "up")] })
	end

	local function make()
		if not (model:FindFirstChild("UpperTorso") and model:FindFirstChild("LowerTorso")) then
			return -- not a character with R15 parts: the joint at the waist opens
		end
		local size = {}
		for _, p in cut.parts do
			local part = model:FindFirstChild(p.part)
			if part then
				size[p.part] = part.Size / vec(p.size)
				if p.c then
					local k = size[p.part]
					local up = (vec(p.n) / k).Unit
					local top, low = divide(part, vec(p.c) * k, up)
					top.Name, low.Name = p.part, p.part
					hang(top, p.part, top.CFrame)
					hang(
						low,
						"LowerTorso",
						(if p.road then frame(p.at) else fitted(frame(p.at), model.LowerTorso.Size / vec(cut.hips))) * low.CFrame,
						p.road
					)
				else -- all of it has come off
					local copy = part:Clone()
					for _, c in copy:GetChildren() do
						if c:IsA("JointInstance") or c:IsA("Constraint") or c:IsA("WeldConstraint") then
							c:Destroy()
						end
					end
					hang(copy, p.part, frame(p.at), p.road)
				end
				table.insert(hides, part)
			end
		end
		for _, f in cut.faces or {} do
			local ok, made = pcall(flesh, f)
			if not ok then
				cast:warn(`the inside of the cut is drawn plain: {made}`)
				break
			end
			local k = size[f.part] or Vector3.one
			made.Size *= Vector3.new(k.X, 1, k.Z)
			local at = fitted(frame(f.at), k)
			made.CastShadow = false
			if f.up then -- on what fell off: the lower half, or the end of an arm
				local p: any = nil
				for _, q in cut.parts do
					p = if q.part == f.part then q else p
				end
				hang(
					made,
					"LowerTorso",
					(if p.road then frame(p.at) else fitted(frame(p.at), model.LowerTorso.Size / vec(cut.hips))) * at,
					p.road
				)
			else
				hang(made, f.part, at)
			end
		end
		ready = true
	end
	task.spawn(function()
		local ok, err = pcall(make)
		if not ok then
			ready = false
			cast:warn(`the body could not be divided, it comes apart at the waist: {err}`)
		end
		if scope.dead or not ok then
			for _, p in pieces do
				p.part:Destroy()
			end
			table.clear(pieces)
		end
	end)

	local before: { [any]: number } = {}
	local function show(on: boolean)
		if on == shown then
			return
		end
		shown = on
		for _, part in hides do
			if on then
				before[part] = part.LocalTransparencyModifier
			end
			part.LocalTransparencyModifier = if on then 1 else before[part] or 0
		end
		for _, p in pieces do
			p.part.Parent = if on then p.half else nil
		end
		for _, h in halves do
			h.Parent = if on then cast:folder() else nil
		end
	end
	scope:add(function()
		show(false)
		for _, p in pieces do
			p.part:Destroy()
		end
		for _, h in halves do
			h:Destroy()
		end
	end)

	return function(t: number)
		if not ready then
			return
		end
		show(t >= cut.time)
		if not shown then
			return
		end
		local home = cast.bindings:get(cut.from) or CFrame.identity
		for _, r in roads do
			local keys = cut.roads[r.road]
			local i = 1
			while i < #keys and keys[i + 1][1] <= t do
				i += 1
			end
			local a, b = keys[i], keys[math.min(i + 1, #keys)]
			local x = if b[1] > a[1] then math.clamp((t - a[1]) / (b[1] - a[1]), 0, 1) else 0
			local fa = CFrame.new(a[2], a[3], a[4], a[5], a[6], a[7], a[8])
			local fb = CFrame.new(b[2], b[3], b[4], b[5], b[6], b[7], b[8])
			r.part.CFrame = home * fa:Lerp(fb, x) * r.offset
		end
	end
end

return Cut
