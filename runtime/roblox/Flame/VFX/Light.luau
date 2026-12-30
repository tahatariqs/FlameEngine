local Curve = require(script.Parent.Parent.Core.Curve)
local Native = require(script.Parent.Parent.Core.Native)

local Light = {}

function Light.light(cast: any, layer: any, live: any)
	local tr = layer.tracks
	local at = Native.borrow(live.scope, "Attachment", cast:anchor())
	local light = live.scope:add(Instance.new("PointLight"))
	light.Shadows = layer.shadows == true
	light.Brightness = 0
	light.Parent = at
	local calm = cast:calm(layer)
	return {
		update = function(t: number)
			local pose = cast:frame(layer, live)
			if pose then
				cast:place(at, pose)
			end
			light.Brightness = Curve.value(tr.brightness, t) * cast.alpha * calm * cast.intensity
			light.Range = Curve.value(tr.range, t)
			light.Color = cast:color(layer, tr.color, t)
		end,
	}
end

return Light
