-- Colour grading shared by every cast. Flame owns one ColorCorrectionEffect and one BlurEffect, adds up what each cast
-- asks for and removes them when nobody needs them. The game's own effects are never read or changed.
local Lighting = game:GetService("Lighting")
local Curve = require(script.Parent.Parent.Core.Curve)

local Post = {}
local wanted: { [any]: any } = {}
local effect: any = nil
local blur: any = nil

local function apply()
	if next(wanted) == nil then
		if effect then
			effect:Destroy()
			effect = nil
		end
		if blur then
			blur:Destroy()
			blur = nil
		end
		return
	end
	if not effect or effect.Parent ~= Lighting then
		if effect then
			effect:Destroy()
		end
		effect = Instance.new("ColorCorrectionEffect")
		effect.Name = "FlameColor"
		effect.Parent = Lighting
	end
	local b, c, s, r, g, bl, rush = 0, 0, 0, 1, 1, 1, 0
	for _, w in wanted do
		b += w[1] + math.clamp(math.log(math.max(w[5], 0.05), 2) * 0.09, -0.3, 0.3) -- exposure in stops, as far as this effect can carry it
		c += w[2]
		s += w[3]
		r *= w[4].R
		g *= w[4].G
		bl *= w[4].B
		rush = math.max(rush, w[6])
	end
	effect.Brightness = math.clamp(b, -0.6, 0.6)
	effect.Contrast = math.clamp(c, -0.6, 0.6)
	effect.Saturation = math.clamp(s, -1, 1)
	effect.TintColor = Color3.new(r, g, bl)
	-- The streaks of a zoom punch need a screen shader; a very short blur at the same moment gives the same jolt.
	if rush > 0.004 then
		if not blur or blur.Parent ~= Lighting then
			blur = Instance.new("BlurEffect")
			blur.Name = "FlameBlur"
			blur.Parent = Lighting
		end
		blur.Size = math.min(14, rush * 90)
	elseif blur then
		blur:Destroy()
		blur = nil
	end
end

function Post.post(cast: any, layer: any, live: any)
	local tr, key = layer.tracks, live
	local calm = cast:calm(layer)
	live.scope:add(function()
		wanted[key] = nil
		apply()
	end)
	return {
		update = function(t: number)
			local k = cast.alpha * calm
			wanted[key] = {
				Curve.value(tr.brightness, t) * k,
				Curve.value(tr.contrast, t) * k,
				Curve.value(tr.saturation, t) * k,
				Color3.new(1, 1, 1):Lerp(cast:color(layer, tr.tint, t), cast.alpha),
				1 + (Curve.value(tr.exposure, t) - 1) * k,
				Curve.value(tr.zoom, t) * k,
			}
			apply()
		end,
	}
end

-- Bending the picture round a hole needs a screen shader, which Roblox does not offer. The layer is accepted and shows
-- nothing: rims, storms and streaks are separate layers and carry the look.
function Post.lens(): any
	return {}
end

return Post
