-- Lights up a whole character or prop with Roblox's own Highlight, so a target can read as a silhouette of light.
local Bindings = require(script.Parent.Parent.Core.Bindings)
local Curve = require(script.Parent.Parent.Core.Curve)

local Highlight = {}

function Highlight.highlight(cast: any, layer: any, live: any)
	local value = cast.bindings.values[layer.binding]
	local target = Bindings.model(value) or (typeof(value) == "Instance" and value:IsA("BasePart") and value or nil)
	if not target then
		return {} -- a plain position has nothing to light
	end
	local h = live.scope:add(Instance.new("Highlight"))
	h.DepthMode = Enum.HighlightDepthMode.Occluded
	h.Adornee = target
	h.Parent = cast:folder()
	local tr = layer.tracks
	local calm = cast:calm(layer)
	return {
		update = function(t: number)
			h.FillColor = cast:color(layer, tr.color, t)
			h.OutlineColor = cast:color(layer, tr.outline, t)
			h.FillTransparency = 1 - Curve.value(tr.opacity, t) * cast.alpha * calm
			h.OutlineTransparency = 1 - Curve.value(tr.outlineOpacity, t) * cast.alpha * calm
		end,
	}
end

return Highlight
