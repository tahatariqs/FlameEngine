-- Opens a real hole in the floor for a crater or a long tear, on this player's screen only. The game hands over the floor part:
--   Flame.Play("my-move", { bindings = ..., ground = workspace.Arena.Floor })
-- A copy with the hole cut out is made while the move builds up. At the hit the original is hidden locally and the copy
-- shown; when the effect ends everything is put back. The original is never changed, moved or destroyed, and it keeps
-- its collision. Without a floor part, or when the cut fails, the crater rises above the ground instead.
local GeometryService = game:GetService("GeometryService")
local Native = require(script.Parent.Parent.Core.Native)

local Ground = {}
local hidden: { [any]: { count: number, before: number } } = {} -- several craters may share one floor

-- What is cut out of the floor: a round hole, or for a tear a row of boxes that follow its pointed shape. They stay under
-- the crater's own ledge, which covers the difference.
local function cutters(layer: any, at: CFrame): { Instance }
	local long, half = layer.opensLength, layer.opens
	local made = {}
	if not long then
		made[1] = Native.make("Part", {
			Shape = Enum.PartType.Cylinder,
			Size = Vector3.new(60, half * 2, half * 2),
			CFrame = at * CFrame.new(0, -25, 0) * CFrame.Angles(0, 0, math.rad(90)),
		}, nil)
	else
		local n = 7
		for i = 1, n do
			local u = 0.04 + 0.92 * (i - 0.5) / n
			made[i] = Native.make("Part", {
				Size = Vector3.new(half * 2 * 0.9 * math.sqrt(4 * u * (1 - u)), 60, long * 0.92 / n + 0.02),
				CFrame = at * CFrame.new(0, -25, long * u),
			}, nil)
		end
	end
	for _, part in made do
		Native.ghost(part)
	end
	return made
end

function Ground.prepare(cast: any)
	local given = cast.options.ground
	if not given then
		return
	end
	local floors = if typeof(given) == "Instance" then { given } else given
	for _, layer in cast.plan.layers do
		if not layer.opens then
			continue
		end
		task.spawn(function()
			local base = cast.bindings:get(layer.binding)
			if not base then
				return
			end
			local o = layer.offset
			local cut = cutters(layer, base * CFrame.new(o[1], o[2], o[3]))
			local copies = {}
			for _, floor in floors do
				local ok, made = pcall(function()
					return GeometryService:SubtractAsync(floor, cut, { CollisionFidelity = Enum.CollisionFidelity.Box, SplitApart = false })
				end)
				if ok and made and made[1] then
					for _, copy in made do
						Native.ghost(copy)
						table.insert(copies, { copy = copy, floor = floor })
					end
				else
					cast:warn(`the floor could not be opened: {made}`)
				end
			end
			for _, part in cut do
				part:Destroy()
			end
			if cast.scope.dead or #copies < #floors then
				for _, c in copies do
					c.copy:Destroy()
				end
				return
			end
			cast.holes = cast.holes or {}
			cast.holes[layer.id] = copies
			cast.scope:add(function()
				for _, c in copies do
					c.copy:Destroy()
				end
			end)
		end)
	end
end

-- Called when the crater's first layer starts. True when the ground is really open under it.
function Ground.open(cast: any, layer: any): boolean
	local copies = cast.holes and cast.holes[layer.id]
	if not copies then
		return false
	end
	cast.holes[layer.id] = nil
	for _, c in copies do
		c.copy.Parent = cast:folder()
		local h = hidden[c.floor] or { count = 0, before = c.floor.LocalTransparencyModifier }
		h.count += 1
		hidden[c.floor] = h
		c.floor.LocalTransparencyModifier = 1
	end
	cast.opened = true
	cast.scope:add(function()
		for _, c in copies do
			local h = hidden[c.floor]
			h.count -= 1
			if h.count <= 0 then
				hidden[c.floor] = nil
				c.floor.LocalTransparencyModifier = h.before
			end
		end
	end)
	return true
end

return Ground
