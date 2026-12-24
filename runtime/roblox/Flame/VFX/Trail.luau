-- A ribbon left behind by a moving edge, such as a blade's guard and tip.
local Native = require(script.Parent.Parent.Core.Native)

local Trail = {}

function Trail.trail(cast: any, layer: any, live: any)
	local anchor = cast:anchor()
	local a = Native.borrow(live.scope, "Attachment", anchor)
	local b = Native.borrow(live.scope, "Attachment", anchor)
	local function follow(): boolean
		local from, to = cast:frame(layer, live), cast.bindings:get(layer.to)
		if from and to then
			cast:place(a, from)
			cast:place(b, to)
			return true
		end
		return false
	end
	follow() -- place both ends before the trail exists, so it cannot streak in from the origin
	local trail = live.scope:add(Instance.new("Trail"))
	trail.Attachment0, trail.Attachment1 = a, b
	trail.Lifetime = layer.trail
	trail.MinLength = layer.minLength
	trail.FaceCamera = layer.faceCamera
	trail.LightEmission = if layer.blend == "additive" then 1 else 0
	trail.LightInfluence = 0
	trail.Brightness = layer.brightness
	trail.Color = Native.colors(layer.color, cast:tint(layer))
	trail.Transparency = Native.numbers(layer.opacity, function(o)
		return 1 - o
	end)
	trail.WidthScale = Native.numbers(layer.widthScale)
	trail.TextureMode = Enum.TextureMode.Stretch
	Native.texture(trail, cast:image(layer.asset))
	trail.Parent = anchor
	local stopped = false
	return {
		update = function()
			if not stopped then
				follow()
			end
		end,
		stop = function()
			stopped = true
			trail.Enabled = false
		end,
	}
end

return Trail
