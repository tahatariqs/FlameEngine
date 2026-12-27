-- One solid object: a primitive, or a mesh asset kept as a rigid group.
local Choreo = require(script.Parent.Parent.Core.Choreo)
local Curve = require(script.Parent.Parent.Core.Curve)
local Edges = require(script.Parent.Edges)
local Meshes = require(script.Parent.Meshes)
local Native = require(script.Parent.Parent.Core.Native)

local Shape = {}

function Shape.shape(cast: any, layer: any, live: any)
	local tr, parts = layer.tracks, {}
	local mesh = Meshes.get(cast, layer.asset)
	local folder = cast:folder()
	local material, clear = Native.material(layer.material)
	if mesh then
		for _, entry in mesh do
			local p = Meshes.clone(entry, live.scope, folder)
			table.insert(parts, { part = p, name = entry.name, offset = entry.offset, size = entry.size, own = entry.color })
			p.Material = if layer.material == "Neon" or string.sub(entry.name, 1, 4) == "glow" then Enum.Material.Neon else material
		end
	else
		local p = Native.borrow(live.scope, "Part", folder)
		if layer.shape == "Ball" then
			-- A Ball part cannot be stretched, so round shapes use a sphere mesh that follows the part's size.
			local round = live.scope:add(Instance.new("SpecialMesh"))
			round.MeshType = Enum.MeshType.Sphere
			round.Parent = p
		else
			p.Shape = (Enum.PartType :: any)[layer.shape]
		end
		p.Material = material
		-- A cylinder's long axis is X in Roblox; ours is Y like every other shape.
		parts[1] = {
			part = p,
			offset = if layer.shape == "Cylinder" then CFrame.Angles(0, 0, math.rad(90)) else CFrame.identity,
			turned = layer.shape == "Cylinder",
		}
	end
	local axis = Vector3.new(layer.spinAxis[1], layer.spinAxis[2], layer.spinAxis[3])
	local painted = layer.material == "Neon"
	local skin = cast:image(layer.skin)
	-- A painting on Neon shines and can slide. With a blend its own transparency counts and nothing else of the part shows.
	local light = skin and mesh and (painted or layer.blend)
	local shines, owners = {}, {}
	for i, p in parts do
		if light then
			p.part.Material = Enum.Material.SmoothPlastic
			shines[i] = Native.painted(p.part, skin, live.scope, not layer.blend)
		else
			Native.skin(p.part, skin)
		end
		p.part.CastShadow = layer.castShadow == true
		owners[i] = { part = p.part, asset = layer.asset, name = p.name }
	end
	local edges = if mesh then Edges.attach(cast, layer, live, owners) else nil
	local calm = cast:calm(layer)
	return {
		update = function(t: number)
			local pose = cast:frame(layer, live)
			if not pose then
				return
			end
			local size, move = Vector3.new(Curve.sample3(tr.size, t)), Vector3.new(Curve.sample3(tr.move, t))
			if layer.raise and not cast.opened then
				size *= Vector3.new(1, layer.raise[2], 1)
				move *= Vector3.new(1, layer.raise[2], 1)
			end
			if layer.faceCamera then
				pose = workspace.CurrentCamera.CFrame.Rotation + pose.Position
			end
			local at = pose * CFrame.new(move) * CFrame.fromAxisAngle(axis, math.rad(Curve.value(tr.spin, t)))
			local opacity = Curve.value(tr.opacity, t) * cast.alpha * calm
			local color = cast:color(layer, tr.color, t)
			local shine = Curve.value(tr.brightness, t)
			for _, p in parts do
				local part = p.part
				if p.size then
					part.Size = p.size * size
					part.CFrame = at * CFrame.new(p.offset.Position * size) * p.offset.Rotation
					part.Color = if painted or skin then color else p.own
				else
					part.Size = Vector3.new(
						math.max(0.01, if p.turned then size.Y else size.X),
						math.max(0.01, if p.turned then size.X else size.Y),
						math.max(0.01, size.Z)
					)
					part.CFrame = at * p.offset
					part.Color = color
				end
				part.Transparency = 1 - opacity * (1 - clear)
			end
			if light then
				local slide = Vector2.new(Curve.sample2(tr.scroll, t))
				local share, left, top = nil, 0, 0
				if skin.flipbook then
					share, left, top = Choreo.cell(layer, t)
				end
				if share then
					slide = Vector2.new(left, top)
				end
				for _, set in shines do
					set(if painted or layer.blend == "additive" then shine else 0, color, opacity, slide, share)
				end
			end
			if edges then
				edges(t, opacity)
			end
		end,
	}
end

return Shape
