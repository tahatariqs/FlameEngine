-- Small helpers for making and reusing Roblox instances.
local Native = {}

-- A Beam that does not face the camera is flat in its attachments' X/Z plane. Roblox does not document which side is
-- "up", so the Studio harness shows a test card and this one value corrects every flat beam.
Native.beamRoll = CFrame.identity
-- The same for the upper side of a block: which way the top of a decal points there has not been seen in Studio yet.
Native.decalRoll = CFrame.identity

local SKIP = { Parent = true }

function Native.make(class: string, props: { [string]: any }, parent: Instance?): any
	local inst = Instance.new(class)
	for k, v in props do
		if not SKIP[k] then
			(inst :: any)[k] = v
		end
	end
	inst.Parent = parent
	return inst
end

local GHOST = {
	Anchored = true,
	CanCollide = false,
	CanQuery = false,
	CanTouch = false,
	CastShadow = false,
	Massless = true,
	TopSurface = Enum.SurfaceType.Smooth,
	BottomSurface = Enum.SurfaceType.Smooth,
}
-- Turns any part into cosmetic scenery: it can never push, block, be hit by a ray, or fire Touched.
function Native.ghost(part: any)
	for k, v in GHOST do
		part[k] = v
	end
	return part
end

local flat: { [number]: NumberSequence } = {}
-- Constant transparency from an opacity, quantised so a fade reuses at most 256 sequences.
function Native.clear(opacity: number): NumberSequence
	local q = math.round((1 - math.clamp(opacity, 0, 1)) * 255)
	local s = flat[q]
	if not s then
		s = NumberSequence.new(q / 255)
		flat[q] = s
	end
	return s
end

function Native.numbers(keys: { any }, map: ((number) -> number)?): NumberSequence
	local out = {}
	for i, k in keys do
		out[i] = NumberSequenceKeypoint.new(k[1], if map then map(k[2]) else k[2])
	end
	return NumberSequence.new(out)
end

function Native.colors(keys: { any }, tint: Color3?): ColorSequence
	local out = {}
	for i, k in keys do
		local c = k[2]
		out[i] = ColorSequenceKeypoint.new(k[1], tint or Color3.new(c[1], c[2], c[3]))
	end
	return ColorSequence.new(out)
end

-- image: { id: string? , content: Content? }
function Native.texture(inst: any, image: any, property: string?)
	if image and image.content then
		inst.TextureContent = image.content
	else
		inst[property or "Texture"] = if image then image.id else ""
	end
end

-- Puts a picture on a mesh part. Block parts have no texture coordinates of their own and keep their plain colour.
function Native.skin(part: any, image: any)
	if not image or not part:IsA("MeshPart") then
		return
	elseif image.content then
		part.TextureContent = image.content
	else
		part.TextureID = image.id
	end
end

-- A painting whose own transparency counts, that can shine and slide: bands of light, rings, skies and burning skins on
-- meshes. It is a Decal, which follows the mesh's own texture coordinates and has light of its own (EmissiveMaskContent).
-- `over` keeps the part itself visible under the picture, `face` puts it on one side of a plain block. Returns a function that sets this moment's look.
function Native.painted(
	part: any,
	image: any,
	scope: any,
	over: boolean?,
	face: Enum.NormalId?
): (number, Color3, number, Vector2, number?) -> ()
	if not image or not (face or part:IsA("MeshPart")) then
		Native.skin(part, image)
		return function() end
	end
	local picture = image.content or Content.fromUri(image.id)
	local d = scope:add(Instance.new("Decal"))
	d.ColorMapContent = picture
	local shines = pcall(function() -- newer than the rest of Decal; without it the picture is simply lit like the part
		d.EmissiveMaskContent = picture
	end)
	if face then
		d.Face = face
	end
	d.Parent = part
	local share: number? = nil
	return function(shine: number, color: Color3, opacity: number, slide: Vector2, cell: number?)
		d.Color3 = color
		d.Transparency = 1 - opacity
		if shines then
			d.EmissiveTint, d.EmissiveStrength, d.UVOffset = color, math.max(0, shine), slide
			if cell ~= share then -- one picture of a flipbook instead of the whole sheet
				share = cell
				d.UVScale = Vector2.one * (cell or 1)
			end
		end
		if not over then
			part.Transparency = 1
		end
	end
end

-- Pool ------------------------------------------------------------------------------------------------------------
-- Beams, attachments and block parts are reused. Each one is reset on return, and the pool never holds more than CAP.
local CAP = { Beam = 160, Attachment = 200, Part = 80 }
local RESET = {
	Beam = {
		Attachment0 = false,
		Attachment1 = false,
		Enabled = true,
		Texture = "",
		TextureLength = 1,
		TextureSpeed = 0,
		TextureMode = Enum.TextureMode.Stretch,
		CurveSize0 = 0,
		CurveSize1 = 0,
		Segments = 10,
		Width0 = 1,
		Width1 = 1,
		FaceCamera = false,
		LightEmission = 0,
		LightInfluence = 0,
		Brightness = 1,
		ZOffset = 0,
	},
	Attachment = { CFrame = CFrame.identity },
	Part = {
		Transparency = 0,
		CFrame = CFrame.identity,
		Size = Vector3.one,
		Color = Color3.new(1, 1, 1),
		Material = Enum.Material.SmoothPlastic,
		Shape = Enum.PartType.Block,
	},
}
local idle: { [string]: { any } } = { Beam = {}, Attachment = {}, Part = {} }
local out: { [any]: boolean } = {}
Native.idle = idle

local function reset(class: string, inst: any)
	for k, v in RESET[class] do
		inst[k] = if v == false and (k == "Attachment0" or k == "Attachment1") then nil else v
	end
	if class == "Beam" then
		inst.TextureContent = Content.none
		inst.Transparency = Native.clear(1)
		inst.Color = ColorSequence.new(Color3.new(1, 1, 1))
		inst:SetTextureOffset(0)
	end
end

function Native.take(class: string, parent: Instance): any
	local inst = table.remove(idle[class])
	if not inst then
		inst = Instance.new(class)
		if class == "Part" then
			Native.ghost(inst)
		end
		reset(class, inst)
	end
	out[inst] = true
	inst.Parent = parent
	return inst
end

function Native.give(inst: any)
	if not out[inst] then
		return -- already returned; a stale callback cannot free it twice
	end
	out[inst] = nil
	local class = inst.ClassName
	local list = idle[class]
	-- A part the game destroyed with its parent cannot be reused.
	local ok = #list < CAP[class] and pcall(function()
		inst.Parent = nil
		reset(class, inst)
	end)
	if ok then
		table.insert(list, inst)
	else
		inst:Destroy()
	end
end

function Native.borrow(scope: any, class: string, parent: Instance): any
	local inst = Native.take(class, parent)
	scope:add(function()
		Native.give(inst)
	end)
	return inst
end

function Native.drain()
	for _, list in idle do
		for _, inst in list do
			inst:Destroy()
		end
		table.clear(list)
	end
end

-- The material a plan names and how much one sees through it. "ClearGlass" is a window: Glass stays the cut, painted stone of the drawn side.
function Native.material(name: string): (Enum.Material, number)
	if name == "ClearGlass" then
		return Enum.Material.Glass, 0.62
	end
	return (Enum.Material :: any)[name], 0
end

return Native
