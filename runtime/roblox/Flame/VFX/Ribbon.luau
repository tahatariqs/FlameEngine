-- A painted strip of energy. Its shape, its artwork and its tear are three separate controls.
-- Default path: two rows of flat beams that share every joint, each showing its own half of the picture.
local Choreo = require(script.Parent.Parent.Core.Choreo)
local Curve = require(script.Parent.Parent.Core.Curve)
local Native = require(script.Parent.Parent.Core.Native)
local Surfaces = require(script.Parent.Surfaces)

local Ribbon = {}
local FRONT = 0.6

local function buffers(): any
	return { p = { {}, {} }, u = {} }
end

local function rows(cast: any, layer: any, live: any, count: number, make: (any) -> ())
	local anchor = cast:anchor()
	local joints, beams = {}, {}
	for i = 0, count do
		joints[i + 1] = Native.borrow(live.scope, "Attachment", anchor)
	end
	for i = 1, count do
		local b = Native.borrow(live.scope, "Beam", anchor)
		b.Attachment0, b.Attachment1 = joints[i], joints[i + 1]
		make(b)
		beams[i] = b
	end
	return { joints = joints, beams = beams }
end

function Ribbon.ribbon(cast: any, layer: any, live: any)
	local tr = layer.tracks
	local image = cast:image(layer.asset)
	local halves = { cast:image(layer.asset and layer.asset .. "-a"), cast:image(layer.asset and layer.asset .. "-b") }
	local additive = layer.blend == "additive"
	local count = math.min(10, layer.segments // 2)
	local shape = buffers()
	local mesh = nil
	if layer.path == "mesh" or (layer.path == "auto" and cast.deps.settings.dynamicSurfaces) then
		local fine = buffers()
		Choreo.ribbon(layer, layer.start, layer.segments, layer.across, fine)
		mesh = Surfaces.open(live.scope, fine, layer.segments, layer.across, image)
		if mesh then
			shape = fine
			for _, m in mesh do
				m.part.Parent = cast:folder()
			end
		elseif layer.path == "mesh" then
			cast:warn(`ribbon '{layer.id}' is using beams: {Surfaces.lastError or "no surface was free"}`)
		end
	end
	if live.scope.dead then
		return nil -- cancelled while the surface was being made
	end
	local strips, rims = {}, {}
	for s = 1, 2 do
		if not mesh then
			strips[s] = rows(cast, layer, live, count, function(b)
				Native.texture(b, halves[s] or image)
				b.Segments = 4
				b.TextureLength = layer.tiles / count
				b.LightEmission = if additive then 1 else 0
				b.LightInfluence = if additive then 0 else 1 - FRONT
				b.Brightness = layer.brightness
			end)
		end
		if layer.rimWidth > 0 then
			rims[s] = rows(cast, layer, live, count, function(b)
				b.FaceCamera, b.Segments = true, 4
				b.LightEmission, b.ZOffset = 1, 0.05
				b.Width0, b.Width1 = layer.rimWidth, layer.rimWidth
			end)
		end
	end
	local shown, shownRim
	return {
		update = function(t: number)
			local pose = cast:frame(layer, live)
			if not pose then
				return
			end
			local n, m = if mesh then layer.segments else count, if mesh then layer.across else 1
			Choreo.ribbon(layer, t, n, m, shape)
			local opacity = Curve.value(tr.opacity, t) * cast.alpha * (if image or mesh then 1 else 0.5)
			local clear, clearRim = Native.clear(opacity), Native.clear(opacity)
			local color = cast:color(layer, tr.color, t)
			local paint = if color ~= shown then ColorSequence.new(color) else nil
			shown = color
			local rim = if tr.rimColor then cast:color(layer, tr.rimColor, t) else color
			local paintRim = if rim ~= shownRim then ColorSequence.new(rim) else nil
			shownRim = rim
			for s = 1, 2 do
				local p = shape.p[s]
				if mesh then
					local part = mesh[s].part
					Surfaces.update(mesh[s], p, shape.u, m)
					part.CFrame = pose
					part.Transparency = 1 - opacity
					part.Color = color
				end
				for _, row in { strips[s], rims[s] } do
					local isRim = row == rims[s]
					local stride = n / count
					for i = 0, count do
						local at = (i * stride + 0.5) // 1 * (m + 1) + 1
						local a, b = p[at], p[at + m]
						local before, after = p[math.max(1, at - (m + 1))], p[math.min(#p - m, at + (m + 1))]
						local along = after - before
						local across = b - a
						local middle = if isRim then (if s == 1 then a else b) else (a + b) / 2
						local x = if along.Magnitude > 1e-6 then along.Unit else Vector3.zAxis
						local y = across:Cross(x)
						y = if y.Magnitude > 1e-6 then y.Unit else Vector3.yAxis
						local joint = pose * CFrame.fromMatrix(middle, x, y)
						cast:place(row.joints[i + 1], if isRim then joint else joint * Native.beamRoll)
						local beam = row.beams[i + 1]
						local previous = row.beams[i]
						if not isRim then
							if beam then
								beam.Width0 = across.Magnitude
							end
							if previous then
								previous.Width1 = across.Magnitude
							end
						end
						if beam then
							local reach = (after - middle).Magnitude * 0.33
							beam.CurveSize0, beam.CurveSize1 = reach, reach
							beam.Transparency = if isRim then clearRim else clear
							local c = if isRim then paintRim else paint
							if c then
								beam.Color = c
							end
							if not isRim then
								beam:SetTextureOffset(shape.u[(i * stride + 0.5) // 1 + 1])
							end
						end
					end
				end
			end
		end,
	}
end

return Ribbon
