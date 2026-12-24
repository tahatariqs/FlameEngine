-- Light along the hard edges of solid pieces: thin Neon strips cut ahead of time from the same mesh. Each strip follows
-- the part it belongs to, so whatever moves, spins or stretches that part carries its edges along.
local Curve = require(script.Parent.Parent.Core.Curve)
local Meshes = require(script.Parent.Meshes)

local Edges = {}
local WHITE = Color3.new(1, 1, 1)

-- owners: { { part, asset, name } }. Returns an update(t, opacity), or nil when there is nothing to light.
function Edges.attach(cast: any, layer: any, live: any, owners: { any }): ((number, number) -> ())?
	local tr = layer.tracks
	if not tr or not tr.edgeGlow or cast.Quality == "low" or cast.Quality == "emergency" then
		return nil
	end
	local folder, list = cast:folder(), {}
	for _, owner in owners do
		local strips, base = Meshes.get(cast, `{owner.asset}-edges`), Meshes.get(cast, owner.asset)
		for _, strip in strips or {} do
			for _, own in base or {} do
				if own.name == strip.name and (not owner.name or owner.name == own.name) and not own.seam then
					table.insert(list, {
						owner = owner.part,
						part = Meshes.clone(strip, live.scope, folder),
						ratio = strip.size / own.size,
						shift = (strip.offset.Position - own.offset.Position) / own.size,
					})
				end
			end
			if not owner.name then
				break -- a loose piece shows only the first part of its mesh
			end
		end
	end
	if #list == 0 then
		return nil
	end
	for _, e in list do
		e.part.Material = Enum.Material.Neon
	end
	return function(t: number, opacity: number)
		local glow = Curve.value(tr.edgeGlow, t)
		-- Neon is always at full light, so weak light is shown by letting the stone through and strong light by going white.
		local color = cast:color(layer, tr.edgeColor, t):Lerp(WHITE, math.clamp((glow - 1.5) / 8, 0, 0.8))
		local clear = 1 - math.clamp(glow / 1.2, 0, 1) * opacity
		for _, e in list do
			local size = e.owner.Size
			e.part.Size = size * e.ratio
			e.part.CFrame = e.owner.CFrame * CFrame.new(size * e.shift)
			e.part.Color = color
			e.part.Transparency = math.max(clear, e.owner.Transparency)
		end
	end
end

return Edges
