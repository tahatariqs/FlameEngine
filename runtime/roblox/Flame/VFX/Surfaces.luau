-- EXPERIMENTAL. Two live EditableMesh strips whose vertices and painting move independently. Off unless
-- Flame.Settings.dynamicSurfaces is true, because it depends on the experience's Mesh / Image API permission, memory
-- and engine behaviour that must be checked in your own place. Any failure returns nil and the ribbon uses beams.
local AssetService = game:GetService("AssetService")
local Native = require(script.Parent.Parent.Core.Native)

local Surfaces = { limit = 2, sheets = 12, inUse = 0, made = 0, lastError = nil :: string? }

local function strip(points: { Vector3 }, us: { number }, segments: number, across: number, half: number, image: any)
	local mesh = AssetService:CreateEditableMesh()
	if not mesh then
		error("no memory left for editable meshes")
	end
	local ok, result = pcall(function()
		local vertices = mesh:BatchAdd(Enum.MeshAttribute.Vertex, points)
		local coords = {}
		for i = 0, segments do
			for j = 0, across do
				table.insert(coords, Vector2.new(us[i + 1], (j / across) * 0.5 + 0.5 * half))
			end
		end
		local uvs = mesh:BatchAdd(Enum.MeshAttribute.UV, coords)
		for i = 0, segments - 1 do
			for j = 0, across - 1 do
				local a = i * (across + 1) + j + 1
				local b, c, d = a + 1, a + across + 2, a + across + 1
				for _, f in { { a, b, c }, { a, c, d } } do
					local face = mesh:AddTriangle(vertices[f[1]], vertices[f[2]], vertices[f[3]])
					mesh:SetFaceUVs(face, { uvs[f[1]], uvs[f[2]], uvs[f[3]] })
				end
			end
		end
		local part = AssetService:CreateMeshPartAsync(Content.fromObject(mesh), { CollisionFidelity = Enum.CollisionFidelity.Box })
		Native.ghost(part)
		part.DoubleSided = true
		if image then
			local skin = AssetService:CreateSurfaceAppearanceAsync({ ColorMap = image.content or Content.fromUri(image.id) })
			skin.AlphaMode = Enum.AlphaMode.Transparency
			skin.Parent = part
		end
		return { mesh = mesh, part = part, vertices = vertices, uvs = uvs, coords = coords }
	end)
	if not ok then
		mesh:Destroy()
		error(result, 0)
	end
	return result
end

-- shape: { p = {strip, strip}, u = {...} } from Choreo.ribbon. Returns a list of two live strips, or nil.
function Surfaces.open(scope: any, shape: any, segments: number, across: number, image: any): any
	if Surfaces.inUse >= Surfaces.limit then
		return nil
	end
	Surfaces.inUse += 1
	local made = {}
	local ok, err = pcall(function()
		for s = 1, 2 do
			made[s] = strip(shape.p[s], shape.u, segments, across, s - 1, image)
		end
	end)
	local function close()
		Surfaces.inUse -= 1
		for _, m in made do
			m.part:Destroy()
			m.mesh:Destroy()
		end
	end
	if not ok then
		Surfaces.lastError = tostring(err)
		close()
		return nil
	end
	scope:add(close)
	return made
end

function Surfaces.update(live: any, points: { Vector3 }, us: { number }, across: number)
	live.mesh:BatchSetValues(live.vertices, points)
	local coords, row = live.coords, across + 1
	for i = 1, #coords do
		coords[i] = Vector2.new(us[(i - 1) // row + 1], coords[i].Y)
	end
	live.mesh:BatchSetValues(live.uvs, coords)
end

-- One live mesh from free points, texture coordinates and faces (three point numbers each). Returns nil when the engine
-- refuses or too many are open. The engine allows 60,000 vertices and 20,000 triangles in one mesh.
function Surfaces.free(scope: any, points: { Vector3 }, uvs: { Vector2 }, faces: { number }, image: any): any
	if Surfaces.made >= Surfaces.sheets then
		Surfaces.lastError = "too many live surfaces"
		return nil
	end
	local mesh, part
	local ok, result = pcall(function()
		mesh = AssetService:CreateEditableMesh() or error("no memory left for editable meshes")
		local vertices = mesh:BatchAdd(Enum.MeshAttribute.Vertex, points)
		local coords = mesh:BatchAdd(Enum.MeshAttribute.UV, uvs)
		for i = 1, #faces, 3 do
			local a, b, c = faces[i], faces[i + 1], faces[i + 2]
			local face = mesh:AddTriangle(vertices[a], vertices[b], vertices[c])
			mesh:SetFaceUVs(face, { coords[a], coords[b], coords[c] })
		end
		part = AssetService:CreateMeshPartAsync(Content.fromObject(mesh), { CollisionFidelity = Enum.CollisionFidelity.Box })
		Native.ghost(part)
		part.DoubleSided = true
		if image then
			local skin = AssetService:CreateSurfaceAppearanceAsync({ ColorMap = image.content or Content.fromUri(image.id) })
			skin.AlphaMode = Enum.AlphaMode.Transparency
			skin.Parent = part
		end
		return { mesh = mesh, part = part, vertices = vertices, uvs = coords }
	end)
	if not ok then
		Surfaces.lastError = tostring(result)
		for _, x in { part, mesh } do
			x:Destroy()
		end
		return nil
	end
	Surfaces.made += 1
	scope:add(function()
		Surfaces.made -= 1
		part:Destroy()
		mesh:Destroy()
	end)
	return result
end

function Surfaces.move(live: any, points: { Vector3 }, uvs: { Vector2 }?)
	live.mesh:BatchSetValues(live.vertices, points)
	if uvs then
		live.mesh:BatchSetValues(live.uvs, uvs)
	end
end

return Surfaces
