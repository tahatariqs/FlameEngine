-- Branching lightning between two moving points, drawn with camera-facing beams: a narrow core inside a wide halo.
-- The shapes were sampled at build time. A restrike switches between related shapes and reuses the same beams.
local Choreo = require(script.Parent.Parent.Core.Choreo)
local Curve = require(script.Parent.Parent.Core.Curve)
local Native = require(script.Parent.Parent.Core.Native)

local Bolt = {}

function Bolt.bolt(cast: any, layer: any, live: any)
	local tr, anchor = layer.tracks, cast:anchor()
	local image = cast:image(layer.asset)
	local halo = layer.haloOpacity > 0
	local calm = cast:calm(layer)
	-- Room for the largest variant, so switching never allocates.
	local lines = {}
	for _, variant in layer.variants do
		for i, line in variant do
			lines[i] = math.max(lines[i] or 0, #line.p // 3)
		end
	end
	local strands = {}
	for s = 1, layer.strands do
		local rows = {}
		for i, n in lines do
			local row = { points = {}, core = {}, glow = {} }
			for k = 1, n do
				row.points[k] = Native.borrow(live.scope, "Attachment", anchor)
			end
			for k = 1, n - 1 do
				for name, on in { core = true, glow = halo } do
					if on then
						local b = Native.borrow(live.scope, "Beam", anchor)
						b.Attachment0, b.Attachment1 = row.points[k], row.points[k + 1]
						b.FaceCamera, b.Segments = true, 1
						b.LightEmission = 1
						Native.texture(b, image)
						b.ZOffset = if name == "core" then 0.05 else 0
						row[name][k] = b
					end
				end
			end
			rows[i] = row
		end
		strands[s] = rows
	end
	local points, widths = {}, {}
	local shownCore, shownGlow
	return {
		update = function(t: number)
			local pose = cast:frame(layer, live)
			if not pose then
				return
			end
			local to = cast:target(layer, pose)
			local opacity = Curve.value(tr.opacity, t) * cast.alpha * calm
			local width, reveal = Curve.value(tr.width, t), Curve.value(tr.reveal, t)
			local core, glow = cast:color(layer, tr.color, t), cast:color(layer, tr.haloColor, t)
			local recolor = core ~= shownCore or glow ~= shownGlow
			shownCore, shownGlow = core, glow
			local coreColor = recolor and ColorSequence.new(core)
			local glowColor = recolor and ColorSequence.new(glow)
			local clearCore, clearGlow = Native.clear(opacity), Native.clear(opacity * layer.haloOpacity)
			local strike = (t - layer.start) * layer.restrike // 1
			for s, rows in strands do
				local from, roll = Choreo.boltStart(layer, s - 1, t, pose)
				local frame = Choreo.boltFrame(from, to)
				local variant = layer.variants[(strike + s - 1) % #layer.variants + 1]
				for i, row in rows do
					local line = variant[i]
					local grown = if frame and line and opacity > 0.01 then Choreo.bolt(line, frame, roll, reveal, points, widths) else 0
					local n = if grown > 0 then #line.p // 3 else 0
					for k = 1, n do
						cast:place(row.points[k], CFrame.new(points[k]))
					end
					for k, b in row.core do
						local on = k < n
						b.Enabled = on
						local g = row.glow[k]
						if g then
							g.Enabled = on
						end
						if on then
							local near, far = Choreo.haloEnd(k, n), Choreo.haloEnd(k + 1, n)
							b.Width0 = math.max(0.03, widths[k] * width * math.max(0.15, near))
							b.Width1 = math.max(0.03, widths[k + 1] * width * math.max(0.15, far))
							b.Transparency = clearCore
							if coreColor then
								b.Color = coreColor
							end
							if g then
								local wide = width * layer.haloWidth
								g.Width0, g.Width1 = widths[k] * wide * near, widths[k + 1] * wide * far
								g.Transparency = clearGlow
								if glowColor then
									g.Color = glowColor
								end
							end
						end
					end
				end
			end
		end,
	}
end

return Bolt
