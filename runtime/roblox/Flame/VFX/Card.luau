-- A flat picture in the world, drawn as one Beam so it can glow (one that moves is a decal, see `film`). It lies in the layer's X/Z plane with +Y as its face,
-- or turns fully toward the camera.
local Choreo = require(script.Parent.Parent.Core.Choreo)
local Curve = require(script.Parent.Parent.Core.Curve)
local Native = require(script.Parent.Parent.Core.Native)

local Card = {}

-- Keeps its own X and rolls about it toward the camera: the flash before a barrel, a flame out of a pipe.
local function rolled(at: CFrame, eye: Vector3): CFrame
	local x = at.XVector
	local y = eye - at.Position
	y -= x * y:Dot(x)
	return if y.Magnitude > 1e-3 then CFrame.fromMatrix(at.Position, x, y.Unit) else at
end

-- A beam can only show a whole picture, so one that plays a flipbook is a paper-thin block with a decal on its upper side.
-- A cloud on a card that is looked at along its axis would be a line: it goes before that. 1 = seen from the side.
local function aside(layer: any, at: CFrame, eye: Vector3): number
	if not (layer.axial and layer.lit) then
		return 1
	end
	local look = eye - at.Position
	if look.Magnitude < 1e-3 then
		return 0
	end
	local along = at.XVector:Dot(look.Unit)
	local q = math.clamp((math.sqrt(math.max(0, 1 - along * along)) - 0.22) / 0.38, 0, 1)
	return q * q * (3 - 2 * q)
end

local function film(cast: any, layer: any, live: any, image: any, calm: number)
	local tr = layer.tracks
	local part = Native.borrow(live.scope, "Part", cast:folder())
	part.Transparency = 1
	local set = Native.painted(part, image, live.scope, false, Enum.NormalId.Top)
	local n = layer.cells * layer.cells
	local lucky = if layer.pick then math.random(0, n - 1) else nil -- every shot shows another one
	return {
		update = function(t: number)
			local pose = cast:frame(layer, live)
			if not pose then
				return
			end
			local w, h = Curve.sample2(tr.size, t)
			local at = pose * CFrame.new(Curve.sample3(tr.move, t))
			local cam = workspace.CurrentCamera.CFrame
			local toward = cam.Position - at.Position
			local seen = aside(layer, at, cam.Position)
			if layer.faceCamera then
				at = CFrame.fromMatrix(at.Position, cam.XVector, cam.ZVector, -cam.YVector)
			elseif layer.axial then
				at = rolled(at, cam.Position)
			end
			if layer.zOffset ~= 0 and toward.Magnitude > 1 then
				at += toward.Unit * math.min(layer.zOffset, toward.Magnitude - 1)
			end
			part.CFrame = at * CFrame.Angles(0, math.rad(Curve.value(tr.spin, t)), 0) * Native.decalRoll
			part.Size = Vector3.new(math.max(0.01, w), 0.01, math.max(0.01, h))
			local share, left, top = Choreo.cell(layer, t)
			if lucky then
				local g = layer.cells
				local k = ((top * g * g + left * g + 0.5) // 1 + lucky) % n
				left, top = k % g / g, k // g / g
			end
			set(
				Curve.value(tr.brightness, t),
				cast:color(layer, tr.color, t),
				Curve.value(tr.opacity, t) * cast.alpha * calm * seen,
				Vector2.new(left, top),
				share
			)
		end,
	}
end

function Card.card(cast: any, layer: any, live: any)
	local tr = layer.tracks
	local image = cast:image(layer.asset)
	local calm = cast:calm(layer)
	if image and image.flipbook and layer.cells then
		return film(cast, layer, live, image, calm)
	end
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
	beam.LightInfluence = if layer.blend == "additive" then 0 else layer.lit or 0.6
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
			local seen = aside(layer, at, workspace.CurrentCamera.CFrame.Position)
			if layer.faceCamera then
				local cam = workspace.CurrentCamera.CFrame
				local dir = cam.XVector * math.cos(spin) + cam.YVector * math.sin(spin)
				at = CFrame.fromMatrix(at.Position, dir, -cam.LookVector)
			else
				if layer.axial then
					at = rolled(at, workspace.CurrentCamera.CFrame.Position)
				end
				at = at * CFrame.Angles(0, spin, 0) * Native.beamRoll
			end
			cast:place(a, at * CFrame.new(-w / 2, 0, 0))
			cast:place(b, at * CFrame.new(w / 2, 0, 0))
			beam.Width0, beam.Width1 = h, h
			beam.Brightness = Curve.value(tr.brightness, t)
			beam.Transparency = Native.clear(Curve.value(tr.opacity, t) * cast.alpha * calm * seen)
			local color = cast:color(layer, tr.color, t)
			if color ~= shown then
				shown = color
				beam.Color = ColorSequence.new(color)
			end
		end,
	}
end

return Card
