-- A wide painted sheet that folds, carries its painting, and tears into prepared pieces.
-- Default path: a few bands of flat beams, each showing its own lengthwise part of the picture; a torn sheet separates
-- along those cells. With Flame.Settings.dynamicSurfaces the sheet is one live mesh cut along its real torn outline.
local Choreo = require(script.Parent.Parent.Core.Choreo)
local Curve = require(script.Parent.Parent.Core.Curve)
local Native = require(script.Parent.Parent.Core.Native)
local Surfaces = require(script.Parent.Surfaces)

local Sheet = {}
local BANDS = 4
local LIFT = 0.04 -- the travelling accent lies this far above the painting

local function owner(layer: any, u: number, v: number): number?
	for i, d in Choreo.seams(layer, u, v) do
		if d > 0 then
			return i
		end
	end
	return if #layer.patches > 0 then 1 else nil
end

-- How much of a burning sheet is left at a place, and how hot it is there. A front of fire runs outward from `burnFrom`.
local function burnt(layer: any, burn: number, u: number, v: number, seed: number): (number, number)
	if burn <= 0 then
		return 1, 0
	end
	local at = layer.burnFrom or { 0.5, 0.5 }
	local ragged = math.sin(seed * 12.9898) * 43758.5453 % 1
	local far = math.sqrt(((u - at[1]) * 1.25) ^ 2 + ((v - at[2]) * 0.8) ^ 2)
	local b = burn * 1.35 - far * 0.95 - (0.18 + 0.26 * ragged) + 0.1
	return 1 - math.clamp(b / 0.35, 0, 1), math.exp(-math.abs(b) / 0.12)
end
Sheet.burnt = burnt

-- Beams: every cell owns its two ends, so neighbours that belong to different pieces part cleanly.
local function beams(cast: any, layer: any, live: any): any
	local count = math.clamp(layer.segments // 5, 4, 12)
	local anchor, additive = cast:anchor(), false
	local points, cells = {}, {}
	local paint, gold = {}, {}
	for b = 1, BANDS do
		paint[b] = cast:image(`{layer.asset}-v{b}`) or cast:image(layer.asset)
		gold[b] = layer.accent and cast.Quality ~= "low" and cast:image(`{layer.accent}-v{b}`)
	end
	local function beam(a: any, b: any, image: any, tiles: number, glow: number): any
		local x = Native.borrow(live.scope, "Beam", anchor)
		x.Attachment0, x.Attachment1 = a, b
		Native.texture(x, image)
		x.Segments, x.TextureLength = 4, tiles / count
		x.LightEmission, x.LightInfluence = glow, 0.35 * (1 - glow)
		x.Brightness = layer.brightness
		return x
	end
	for b = 1, BANDS do
		for i = 1, count do
			local patch = owner(layer, (i - 0.5) / count, (b - 0.5) / BANDS)
			local first = #points
			for _, u in { (i - 1) / count, i / count } do
				for _, v in { (b - 1) / BANDS, b / BANDS } do
					table.insert(points, { u, v, patch })
				end
			end
			local a0, a1 = Native.borrow(live.scope, "Attachment", anchor), Native.borrow(live.scope, "Attachment", anchor)
			local cell = { first = first, a0 = a0, a1 = a1, patch = patch, at = (i - 1) / count }
			cell.u, cell.v = (i - 0.5) / count, (b - 0.5) / BANDS
			cell.paint = beam(a0, a1, paint[b], 1, 0.75 * (layer.glass or 0)) -- glass lets the world through and glows by itself
			cell.paint:SetTextureOffset(cell.at)
			if gold[b] then
				cell.gold = beam(a0, a1, gold[b], layer.accentTiles[1], 1)
				cell.gold.ZOffset = LIFT
			end
			table.insert(cells, cell)
		end
	end
	local sheet, out = Choreo.sheet(layer, points), {}
	local tr = layer.tracks
	return function(t: number, pose: CFrame, opacity: number)
		Choreo.surface(layer, t, sheet, out)
		local color, accent = ColorSequence.new(cast:color(layer, tr.color, t)), ColorSequence.new(cast:color(layer, tr.accentColor, t))
		local flow, shine = Curve.value(tr.flow, t), Curve.value(tr.accentBrightness, t)
		local burn = if tr.burn then Curve.value(tr.burn, t) else 0
		local fire = if burn > 0 then cast:color(layer, tr.burnColor, t) else nil
		for k, c in cells do
			local p1, p2, p3, p4 = out[c.first + 1], out[c.first + 2], out[c.first + 3], out[c.first + 4]
			local a, b = (p1 + p2) / 2, (p3 + p4) / 2
			local along = b - a
			local x = if along.Magnitude > 1e-6 then along.Unit else Vector3.xAxis
			for k, side in { p2 - p1, p4 - p3 } do
				local y = side:Cross(x)
				y = if y.Magnitude > 1e-6 then y.Unit else Vector3.yAxis
				cast:place(if k == 1 then c.a0 else c.a1, pose * CFrame.fromMatrix(if k == 1 then a else b, x, y) * Native.beamRoll)
			end
			local shown = opacity
			if c.patch then
				local _, left = Choreo.wear(layer.patches[c.patch], t)
				shown *= left
			end
			local whole, heat = burnt(layer, burn, c.u, c.v, k)
			shown *= whole
			for _, beam_ in { c.paint, c.gold } do
				beam_.Width0, beam_.Width1 = (p2 - p1).Magnitude, (p4 - p3).Magnitude
				beam_.Color = if beam_ ~= c.paint
					then accent
					elseif fire and heat > 0.05 then ColorSequence.new(color.Keypoints[1].Value:Lerp(fire, heat))
					else color
				beam_.Transparency = Native.clear(if beam_ == c.paint then shown else shown * math.min(1, shine))
			end
			if c.gold then
				c.gold.Brightness = math.max(1, shine)
				c.gold:SetTextureOffset(c.at * layer.accentTiles[1] - flow)
			end
		end
	end
end

-- Cuts the grid along the torn outline, so every piece keeps its own ragged edge and its own part of the picture.
local function cut(layer: any): ({ any }, { number })
	local pieces = math.max(1, #layer.patches)
	-- Thin strips need a finer grid across, or their edges would leave gaps.
	local N, M = layer.segments, if pieces > 1 then math.max(layer.across, math.min(44, pieces * 5)) else layer.across
	local own = {}
	for i = 0, N do
		for j = 0, M do
			own[i * (M + 1) + j + 1] = if #layer.patches > 0 then Choreo.seams(layer, i / N, j / M) else { 1 }
		end
	end
	local points, faces, known = {}, {}, {}
	local function vertex(u: number, v: number, piece: number): number
		local key = `{piece}:{math.round(u * 1e5)}:{math.round(v * 1e5)}`
		local id = known[key]
		if not id then
			table.insert(points, { u, v, if #layer.patches > 0 then piece else nil })
			id = #points
			known[key] = id
		end
		return id
	end
	for piece = 1, pieces do
		for i = 0, N - 1 do
			for j = 0, M - 1 do
				local q = { { i, j }, { i + 1, j }, { i + 1, j + 1 }, { i, j + 1 } }
				local ring = {}
				for k, a in q do
					local b = q[k % 4 + 1]
					local da, db = own[a[1] * (M + 1) + a[2] + 1][piece], own[b[1] * (M + 1) + b[2] + 1][piece]
					if da > 0 then
						table.insert(ring, vertex(a[1] / N, a[2] / M, piece))
					end
					if (da > 0) ~= (db > 0) then
						local f = da / (da - db)
						table.insert(ring, vertex((a[1] + (b[1] - a[1]) * f) / N, (a[2] + (b[2] - a[2]) * f) / M, piece))
					end
				end
				for k = 3, #ring do
					if ring[1] ~= ring[k - 1] and ring[k - 1] ~= ring[k] and ring[k] ~= ring[1] then
						table.insert(faces, ring[1])
						table.insert(faces, ring[k - 1])
						table.insert(faces, ring[k])
					end
				end
			end
		end
	end
	return points, faces
end
Sheet.cut = cut

local function mesh(cast: any, layer: any, live: any): any
	local points, faces = cut(layer)
	local sheet, out, over = Choreo.sheet(layer, points), {}, {}
	Choreo.surface(layer, layer.start, sheet, out)
	local rest, gold = {}, {}
	for i, p in points do
		rest[i] = Vector2.new(p[1], p[2])
		gold[i] = Vector2.new(p[1] * layer.accentTiles[1], p[2] * layer.accentTiles[2])
	end
	local base = Surfaces.free(live.scope, out, rest, faces, cast:image(layer.asset))
	if not base then
		return nil
	end
	local accent = layer.accent and Surfaces.free(live.scope, out, gold, faces, cast:image(layer.accent))
	for _, m in { base, accent } do
		m.part.Parent = cast:folder()
	end
	local tr = layer.tracks
	local glass = layer.glass or 0
	return function(t: number, pose: CFrame, opacity: number)
		Choreo.surface(layer, t, sheet, out)
		for i, p in layer.patches do -- a worn-out piece closes toward its middle instead of popping
			local _, left = Choreo.wear(p, t)
			if left < 1 then
				local sum, n = Vector3.zero, 0
				for k, q in points do
					if q[3] == i then
						sum += out[k]
						n += 1
					end
				end
				for k, q in points do
					if q[3] == i then
						out[k] = sum / n + (out[k] - sum / n) * math.max(left, 1e-3)
					end
				end
			end
		end
		local burn = if tr.burn then Curve.value(tr.burn, t) else 0
		if burn > 0 then -- burnt cloth shrinks into its own threads until nothing is left
			for k, p in points do
				local whole = burnt(layer, burn, p[1], p[2], k // 7)
				if whole < 1 then
					local n = points[if k > 1 then k - 1 else 2]
					local near = out[if k > 1 then k - 1 else 2]
					if n[3] == p[3] then
						out[k] = near + (out[k] - near) * math.max(whole, 1e-3)
					end
				end
			end
		end
		Surfaces.move(base, out)
		local color, shown = cast:color(layer, tr.color, t), opacity * (1 - 0.25 * glass)
		base.part.CFrame, base.part.Color, base.part.Transparency = pose, color, 1 - shown
		local folds = if tr.foldGlow then Curve.value(tr.foldGlow, t) else 0
		base.look(layer.brightness * glass + 0.35 * folds, color, shown, Vector2.zero)
		if accent then
			for i, p in out do
				over[i] = p + Vector3.yAxis * LIFT
			end
			Surfaces.move(accent, over)
			local tint, shine = cast:color(layer, tr.accentColor, t), Curve.value(tr.accentBrightness, t)
			local seen = opacity * math.min(1, shine)
			accent.part.CFrame, accent.part.Color, accent.part.Transparency = pose, tint, 1 - seen
			accent.look(shine, tint, seen, Vector2.new(-Curve.value(tr.flow, t), 0))
		end
	end
end

function Sheet.surface(cast: any, layer: any, live: any)
	local draw = nil
	if layer.path == "mesh" or (layer.path == "auto" and cast.deps.settings.dynamicSurfaces) then
		draw = mesh(cast, layer, live)
		if not draw then
			cast:warn(`surface '{layer.id}' is using beams: {Surfaces.lastError or "no surface was free"}`)
		end
	end
	if live.scope.dead then
		return nil -- cancelled while the surface was being made
	end
	draw = draw or beams(cast, layer, live)
	return {
		update = function(t: number)
			local pose = cast:frame(layer, live)
			if pose then
				draw(t, pose, Curve.value(layer.tracks.opacity, t) * cast.alpha)
			end
		end,
	}
end

return Sheet
