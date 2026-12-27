-- Simulated liquid, played as a short run of baked meshes: one is visible at a time, like the pages of a flip book.
-- The best ones come from an import of art/<asset>-frames.glb at FlameEffects/<effect>/Templates/<asset>-frames. Until that
-- is there, a lighter run is built from the package where the game allows editable meshes; where it does not, the painted
-- splashes around it carry the moment and this layer shows nothing. A part called f07 is the seventh moment.
local Curve = require(script.Parent.Parent.Core.Curve)
local Meshes = require(script.Parent.Meshes)

local Liquid = {}

function Liquid.liquid(cast: any, layer: any, live: any)
	local name = `{layer.asset}-frames`
	local frames = Meshes.get(cast, name)
	local row = cast.def.assets and (require(cast.def.assets) :: any)[name]
	local times = row and row.times
	if not frames or not times then
		return {}
	end
	frames = table.clone(frames)
	table.sort(frames, function(a, b)
		return a.name < b.name
	end)
	local folder, tr, pages = cast:folder(), layer.tracks, {}
	local size = layer.size or 1
	-- Dark matter is black and shiny, not glass, and burns along its outline.
	local void = row.look == "void"
	for _, entry in frames do
		local i = (tonumber(string.match(entry.name, "%d+")) or 0) + 1
		local p = Meshes.clone(entry, live.scope, folder)
		p.Material, p.Transparency = if void then Enum.Material.SmoothPlastic else Enum.Material.Glass, 1
		p.Size = entry.size * size
		pages[i] = { part = p, offset = entry.offset.Rotation + entry.offset.Position * size }
	end
	local outline: any = nil
	if void then
		outline = Instance.new("Highlight")
		outline.FillTransparency, outline.OutlineTransparency = 1, 1
		outline.DepthMode = Enum.HighlightDepthMode.Occluded
		outline.Parent = folder
		live.scope:add(outline)
	end
	local shown = 0
	return {
		update = function(t: number)
			local pose = cast:frame(layer, live)
			if not pose then
				return
			end
			local at, now = Curve.value(tr.time, t), 0
			for i, when in times do
				if at >= when - 1e-4 and pages[i] then
					now = i
				end
			end
			if shown ~= now and pages[shown] then
				pages[shown].part.Transparency = 1
			end
			shown = now
			local page = pages[now]
			if outline then
				outline.Adornee = page and page.part or nil
				outline.OutlineColor = cast:color(layer, tr.glowColor, t)
				outline.OutlineTransparency = 1 - Curve.value(tr.opacity, t) * cast.alpha * 0.75
			end
			if page then
				local glow = if void then 0 else math.clamp(Curve.value(tr.glow, t) * 0.12, 0, 0.6)
				page.part.CFrame = pose * page.offset
				page.part.Color = Color3.new(1, 1, 1):Lerp(cast:color(layer, tr.glowColor, t), glow)
				page.part.Reflectance = if void then 0.06 else 0.12
				page.part.Transparency = 1 - Curve.value(tr.opacity, t) * cast.alpha * (if void then 1 else 0.92)
			end
		end,
	}
end

return Liquid
