-- A flat picture in the world, drawn as one Beam so it can glow. It lies in the layer's X/Z plane with +Y as its face,
-- or turns fully toward the camera.
local Curve = require(script.Parent.Parent.Core.Curve)
local Native = require(script.Parent.Parent.Core.Native)

local Card = {}

function Card.card(cast: any, layer: any, live: any)
	local tr = layer.tracks
	local image = cast:image(layer.asset)
	local calm = cast:calm(layer)
	if not image then -- nothing to draw with yet: a thin native ring keeps the timing, size and angle readable
		local ring = live.scope:add(Instance.new("CylinderHandleAdornment"))
		local anchor = cast:anchor()
		ring.Adornee = anchor
		ring.Height = 0.06
		ring.Parent = anchor
		return {
			update = function(t: number)
				local pose = cast:frame(layer, live)
				if not pose then
					return
				end
				local w, h = Curve.sample2(tr.size, t)
				local at = pose * CFrame.new(Curve.sample3(tr.move, t))
				if layer.faceCamera then
					at = CFrame.lookAt(at.Position, workspace.CurrentCamera.CFrame.Position) * CFrame.Angles(math.rad(90), 0, 0)
				end
				ring.CFrame = (at - cast.origin) * CFrame.Angles(math.rad(90), 0, 0)
				local r = math.max(0.01, math.min(w, h) / 2)
				ring.Radius, ring.InnerRadius = r, r * 0.88
				ring.Color3 = cast:color(layer, tr.color, t)
				ring.Transparency = 1 - math.clamp(Curve.value(tr.opacity, t) * 0.4 * cast.alpha * calm, 0, 1)
			end,
		}
	end
	local anchor = cast:anchor()
	local a = Native.borrow(live.scope, "Attachment", anchor)
	local b = Native.borrow(live.scope, "Attachment", anchor)
	local beam = Native.borrow(live.scope, "Beam", anchor)
	beam.Attachment0, beam.Attachment1 = a, b
	beam.FaceCamera = layer.faceCamera
	beam.Segments = 1
	beam.LightEmission = if layer.blend == "additive" then 1 else 0
	beam.LightInfluence = if layer.blend == "additive" then 0 else 0.6
	beam.ZOffset = layer.zOffset
	Native.texture(beam, image)
	local shown: Color3? = nil
	return {
		update = function(t: number)
			local pose = cast:frame(layer, live)
			if not pose then
				return
			end
			local w, h = Curve.sample2(tr.size, t)
			local spin = math.rad(Curve.value(tr.spin, t))
			local at = pose * CFrame.new(Curve.sample3(tr.move, t))
			if layer.faceCamera then
				local cam = workspace.CurrentCamera.CFrame
				local dir = cam.XVector * math.cos(spin) + cam.YVector * math.sin(spin)
				at = CFrame.fromMatrix(at.Position, dir, -cam.LookVector)
			else
				at = at * CFrame.Angles(0, spin, 0) * Native.beamRoll
			end
			cast:place(a, at * CFrame.new(-w / 2, 0, 0))
			cast:place(b, at * CFrame.new(w / 2, 0, 0))
			beam.Width0, beam.Width1 = h, h
			beam.Brightness = Curve.value(tr.brightness, t)
			beam.Transparency = Native.clear(Curve.value(tr.opacity, t) * cast.alpha * calm)
			local color = cast:color(layer, tr.color, t)
			if color ~= shown then
				shown = color
				beam.Color = ColorSequence.new(color)
			end
		end,
	}
end

return Card
