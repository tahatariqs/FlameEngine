-- Small helpers for making and reusing Roblox instances.
local AssetService = game:GetService("AssetService")

local Native = {}

-- A Beam that does not face the camera is flat in its attachments' X/Z plane. Roblox does not document which side is
-- "up", so the Studio harness shows a test card and this one value corrects every flat beam.
Native.beamRoll = CFrame.identity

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

-- A painting whose own transparency counts, and that can shine: used for painted bands, rings and sheets on meshes.
-- Making it takes a moment, so the plain skin is shown first. Returns a function that sets how strongly it shines.
local appearances: { [string]: any } = {}
function Native.painted(part: any, image: any, scope: any): (number, Color3) -> ()
	local made: any = nil
	Native.skin(part, image)
	if image and part:IsA("MeshPart") then
		task.spawn(function()
			local key = image.id
			local source = if key then appearances[key] else nil
			if not source then
				local ok, result = pcall(function()
					local content = image.content or Content.fromUri(image.id)
					local a = AssetService:CreateSurfaceAppearanceAsync({ ColorMap = content, EmissiveMask = content })
					a.AlphaMode = Enum.AlphaMode.Transparency
					return a
				end)
				if not ok then
					return
				end
				source = result
				if key then
					appearances[key] = source
				end
			end
			if scope.dead then
				return
			end
			made = scope:add(source:Clone())
			made.Parent = part
		end)
	end
	return function(shine: number, color: Color3)
		if made then
			made.Color, made.EmissiveTint = color, color
			made.EmissiveStrength = math.max(0, shine)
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

return Native
