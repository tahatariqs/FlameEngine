-- Linked pieces that shoot from one binding, arc around another, lock into a ring, pull tight and shatter.
-- Cosmetic only: it never holds or moves the target.
local Choreo = require(script.Parent.Parent.Core.Choreo)
local Curve = require(script.Parent.Parent.Core.Curve)
local Meshes = require(script.Parent.Meshes)
local Native = require(script.Parent.Parent.Core.Native)

local Chain = {}

function Chain.chain(cast: any, layer: any, live: any)
	local tr, folder = layer.tracks, cast:folder()
	local mesh = Meshes.get(cast, layer.asset)
	local size = Vector3.new(layer.linkSize[1], layer.linkSize[2], layer.linkSize[3])
	local parts, poses = {}, {}
	for i = 1, layer.links do
		local p = if mesh then Meshes.clone(mesh[1], live.scope, folder) else Native.borrow(live.scope, "Part", folder)
		p.Material = (Enum.Material :: any)[layer.material]
		p.Size = size
		parts[i] = p
	end
	return {
		update = function(t: number)
			local pose, target = cast:frame(layer, live), cast.bindings:get(layer.to)
			if not pose or not target then
				return
			end
			local clear = 1 - Curve.value(tr.opacity, t) * cast.alpha * (if Curve.value(tr.reveal, t) > 1e-3 then 1 else 0)
			local color = cast:color(layer, tr.color, t)
			Choreo.chain(layer, t, pose.Position, target.Position, function(i, p, tangent, roll)
				poses[i] = CFrame.lookAlong(p, tangent) * CFrame.Angles(0, 0, roll)
				parts[i].Transparency = clear
				parts[i].Color = color
			end)
			workspace:BulkMoveTo(parts, poses, Enum.BulkMoveMode.FireCFrameChanged)
		end,
	}
end

return Chain
