--!strict
-- Footsteps and landings that match the floor, for any character, paced by how far it has really moved.
local Voices = require(script.Parent.Voices)

local Steps = {}
local walkers: { [Model]: any } = {}
local kinds: any = nil

-- Roblox's materials in Flame's words, and what to use when a set was not exported.
local FLOOR = {
	Grass = "grass",
	LeafyGrass = "grass",
	Ground = "dirt",
	Mud = "mud",
	Sand = "sand",
	Salt = "sand",
	Snow = "snow",
	Glacier = "ice",
	Ice = "ice",
	Wood = "wood",
	WoodPlanks = "wood",
	RoofShingles = "wood",
	Metal = "metal",
	DiamondPlate = "metal",
	CorrodedMetal = "metal",
	Foil = "metal",
	Glass = "glass",
	ForceField = "glass",
	Fabric = "cloth",
	Carpet = "cloth",
	Leather = "cloth",
	Cardboard = "wood",
	Rubber = "rubber",
	Plastic = "plastic",
	SmoothPlastic = "plastic",
	Neon = "plastic",
	Water = "water",
	Concrete = "concrete",
	Asphalt = "concrete",
	Pavement = "concrete",
	Plaster = "concrete",
	CeramicTiles = "stone",
	ClayRoofTiles = "stone",
}
local NEXT = {
	concrete = "stone",
	stone = "concrete",
	dirt = "grass",
	grass = "dirt",
	mud = "dirt",
	sand = "dirt",
	snow = "sand",
	ice = "stone",
	plastic = "concrete",
	rubber = "plastic",
	glass = "stone",
	metal = "stone",
	wood = "plastic",
	cloth = "dirt",
	water = "mud",
}

function Steps.start(manifest: any)
	kinds = manifest.steps
end

-- The Flame word for a Roblox material, a part or a raycast result.
function Steps.material(of: any): string
	local m = of
	if typeof(of) == "Instance" or typeof(of) == "RaycastResult" then
		m = of.Material
	end
	return FLOOR[(m :: any).Name] or "stone"
end

local function set(table_: any, material: string): string?
	local m: string? = material
	for _ = 1, 6 do
		if m and table_[m] then
			return table_[m] :: any
		end
		m = m and NEXT[m]
	end
	local _, any_ = next(table_)
	return table_.stone or any_ :: any
end

-- One step by hand, for your own animation events.
function Steps.step(at: any, material: string, speed: number?)
	if kinds then
		local id = set(kinds.step, material)
		if id then
			local k = math.clamp((speed or 14) / 16, 0.4, 1.8)
			Voices.play(id, at, { volume = 0.45 + 0.55 * k, pitch = 0.96 + 0.06 * k })
		end
	end
end

function Steps.land(at: any, material: string, fall: number?)
	if kinds and kinds.land then
		local id = set(kinds.land, material)
		if id then
			Voices.play(id, at, { volume = math.clamp((fall or 40) / 60, 0.35, 1.5), size = math.clamp((fall or 40) / 55, 0.8, 1.6) })
		end
	end
end

-- Follows a character until it is gone. quiet: also silences Roblox's own footstep sound on it.
function Steps.follow(character: Model, options: { stride: number?, quiet: boolean? }?)
	assert(kinds, "[FlameAudio] footsteps were not exported; add them to sounds/game.json")
	local o: any = options or {}
	walkers[character] = { gone = 0, air = 0, fall = 0, stride = o.stride or 1, quiet = o.quiet ~= false }
end

function Steps.leave(character: Model)
	walkers[character] = nil
end

function Steps.stepAll(dt: number)
	for character, w in walkers do
		local root = character.PrimaryPart or character:FindFirstChild("HumanoidRootPart") :: BasePart?
		local human = character:FindFirstChildWhichIsA("Humanoid")
		if not character.Parent or not root or not human then
			if not character.Parent then
				walkers[character] = nil
			end
			continue
		end
		if w.quiet then
			for _, name in { "Running", "Landing" } do
				local s = root:FindFirstChild(name)
				if s and s:IsA("Sound") then
					s.Volume = 0
				end
			end
		end
		local v = root.AssemblyLinearVelocity
		local speed, air = Vector3.new(v.X, 0, v.Z).Magnitude, human.FloorMaterial == Enum.Material.Air
		if air then
			w.air += dt
			w.fall = math.max(w.fall, -v.Y)
			w.gone = 0
		else
			local floor = Steps.material(human.FloorMaterial)
			if w.air > 0.18 then
				Steps.land(root, floor, w.fall)
				w.gone = 0
			elseif speed > 1.5 then
				w.gone += speed * dt
				local stride = (2.6 + 0.17 * speed) * w.stride * math.clamp(root.Size.Y / 2, 0.5, 4)
				if w.gone >= stride then
					w.gone -= stride
					Steps.step(root, floor, speed)
				end
			else
				w.gone = 1.4 -- the first step comes soon after setting off
			end
			w.air, w.fall = 0, 0
		end
	end
end

function Steps.reset()
	table.clear(walkers)
end

return Steps
