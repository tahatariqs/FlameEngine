-- Finds or builds the geometry for a mesh asset, in this order:
--   1. a MeshPart or Model you imported, at FlameEffects/<effect>/Templates/<asset>;
--   2. an EditableMesh built from the packaged vertices, when the experience allows it;
--   3. nothing, and the layer draws a primitive of the same size.
-- Building yields, so it happens in the background and the first cast may show primitives. Flame.Preload avoids that.
local AssetService = game:GetService("AssetService")
local Native = require(script.Parent.Parent.Core.Native)

local Meshes = { failures = {} }
local ready: { [any]: { [string]: any } } = {}
local busy: { [any]: { [string]: boolean } } = {}

-- Builds the triangles of one material slot (0 outside, 1 the inside of a cut). Vertices are centred on their own bounds,
-- so the part's CFrame is the middle of what you see; the returned offset puts it back in the asset's space.
local function build(data: any, slot: number): (any, Vector3)
	local mesh = AssetService:CreateEditableMesh()
	if not mesh then
		error("no memory left for editable meshes")
	end
	local ok, result, center = pcall(function()
		local v, c, t, slots, k = data.v, data.c, data.t, data.s, data.k
		local function within(i: number): boolean -- a second cut through an opened half counts as inside too
			return math.min(1, (slots and slots[(i - 1) // 6 + 1]) or 0) == slot
		end
		local lo, hi = Vector3.one * math.huge, Vector3.one * -math.huge
		local used: { [number]: Vector3 } = {}
		for i = 1, #t, 2 do -- vertex, corner pairs; three pairs per triangle
			if within(i) and not used[t[i]] then
				local at = t[i] * 3 - 2
				local p = Vector3.new(v[at], v[at + 1], v[at + 2])
				used[t[i]] = p
				lo, hi = lo:Min(p), hi:Max(p)
			end
		end
		local middle = (lo + hi) / 2
		local vertex, normal, uv, paint = {}, {}, {}, {}
		for id, p in used do
			vertex[id] = mesh:AddVertex(p - middle)
			if k then -- simulated water carries its depth and its foam as colours
				paint[id] = mesh:AddColor(Color3.new(k[id * 3 - 2], k[id * 3 - 1], k[id * 3]), 1)
			end
		end
		local function corner(id: number): (number, number)
			if not normal[id] then
				local at = id * 5 - 4
				normal[id] = mesh:AddNormal(Vector3.new(c[at], c[at + 1], c[at + 2]))
				uv[id] = mesh:AddUV(Vector2.new(c[at + 3], c[at + 4]))
			end
			return normal[id], uv[id]
		end
		for i = 1, #t, 6 do
			if within(i) then
				local face = mesh:AddTriangle(vertex[t[i]], vertex[t[i + 2]], vertex[t[i + 4]])
				local n1, u1 = corner(t[i + 1])
				local n2, u2 = corner(t[i + 3])
				local n3, u3 = corner(t[i + 5])
				mesh:SetFaceNormals(face, { n1, n2, n3 })
				mesh:SetFaceUVs(face, { u1, u2, u3 })
				if k then
					mesh:SetFaceColors(face, { paint[t[i]], paint[t[i + 2]], paint[t[i + 4]] })
				end
			end
		end
		-- A finished mesh is handed over as fixed content, which costs a fraction of the small budget Roblox keeps for editable ones.
		local content, fixed = Content.fromObject(mesh), false
		pcall(function()
			local done, kept = (AssetService :: any):CreateDataModelContentAsync(content)
			if done == Enum.CreateContentResult.Success then
				content, fixed = kept, true
			end
		end)
		local part = AssetService:CreateMeshPartAsync(content, { CollisionFidelity = Enum.CollisionFidelity.Box })
		if fixed then
			mesh:Destroy()
		end
		return part, middle
	end)
	if not ok then
		mesh:Destroy()
		error(result, 0)
	end
	return result, center :: any
end

local function has(slots: { number }, slot: number): boolean
	for _, s in slots do
		if math.min(1, s) == slot then
			return true
		end
	end
	return false
end

local function fromTemplate(template: Instance, data: any): any
	local parts = {}
	local list = if template:IsA("BasePart") then { template } else template:GetDescendants()
	local pivot = if template:IsA("Model") then template:GetPivot() else (list[1] :: any).CFrame
	for _, p: any in list do
		if p:IsA("BasePart") then
			local known = data and data[p.Name]
			local offset = if known then CFrame.new(known.center[1], known.center[2], known.center[3]) else pivot:ToObjectSpace(p.CFrame)
			table.insert(parts, { name = p.Name, part = p, offset = offset, size = p.Size, color = p.Color, material = p.Material })
		end
	end
	return if #parts > 0 then parts else nil
end

function Meshes.prepare(def: any, asset: string): any
	local mine = ready[def] or {}
	ready[def] = mine
	local running = busy[def] or {}
	busy[def] = running
	if mine[asset] ~= nil or running[asset] then
		return mine[asset]
	end
	running[asset] = true
	local source = def.folder:FindFirstChild("Mesh_" .. asset)
	local data = source and require(source)
	local templates = def.folder:FindFirstChild("Templates")
	local template = templates and templates:FindFirstChild(asset)
	local result = nil
	if template then
		result = fromTemplate(template, data)
	elseif data then
		local ok, err = pcall(function()
			local parts = {}
			for name, d in data :: any do
				for slot = 0, if d.s then 1 else 0 do
					if d.s and not has(d.s, slot) then
						continue -- a crumb from deep inside has only cut faces
					end
					local part, center = build(d, slot)
					Native.ghost(part)
					local color = if d.color then Color3.new(d.color[1], d.color[2], d.color[3]) else Color3.new(0.6, 0.6, 0.6)
					table.insert(parts, {
						name = name,
						seam = slot == 1,
						part = part,
						offset = CFrame.new(center),
						size = part.Size,
						color = color,
						material = if slot == 1 then Enum.Material.Neon else Enum.Material.SmoothPlastic,
					})
				end
			end
			table.sort(parts, function(a, b)
				return if a.name == b.name then b.seam else a.name < b.name
			end)
			result = parts
		end)
		if not ok then
			Meshes.failures[asset] = tostring(err)
			warn(`[Flame] mesh '{asset}' will use its simple stand-in: {err}`)
		end
	end
	running[asset] = nil
	mine[asset] = result or false
	return result
end

-- The prepared parts, or nil while they are still being built.
function Meshes.get(cast: any, asset: string?): any
	if not asset then
		return nil
	end
	local mine = ready[cast.def]
	if mine and mine[asset] ~= nil then
		return mine[asset] or nil
	end
	task.spawn(Meshes.prepare, cast.def, asset)
	mine = ready[cast.def]
	return mine and mine[asset] or nil
end

function Meshes.clone(entry: any, scope: any, parent: Instance): any
	local p = scope:add(entry.part:Clone())
	Native.ghost(p)
	p.Anchored = true
	p.Parent = parent
	return p
end

return Meshes
