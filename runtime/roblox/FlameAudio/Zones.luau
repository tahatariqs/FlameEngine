--!strict
-- The air of places. Walk into a zone and its bed fades in while the last one fades out; small sounds happen around you at uneven times.
local Lighting = game:GetService("Lighting")
local SoundService = game:GetService("SoundService")
local Mixer = require(script.Parent.Mixer)
local Voices = require(script.Parent.Voices)

local Zones = {}
local defs: { [string]: any } = {}
local areas: { { id: string, inside: (Vector3) -> boolean, rank: number } } = {}
local here: string? = nil
local forced: string? = nil
local beds: { any } = {}
local due: { [string]: number } = {}
local check = 0
local clockTime = 12
Zones.fade = 2.5
Zones.changed = nil :: ((id: string?) -> ())?

function Zones.start(manifest: any)
	defs = manifest.zones or {}
end

local function insidePart(p: BasePart, at: Vector3): boolean
	local q, half = p.CFrame:PointToObjectSpace(at), p.Size / 2
	return math.abs(q.X) <= half.X and math.abs(q.Y) <= half.Y and math.abs(q.Z) <= half.Z
end

-- where: a part or a list of parts (invisible boxes are fine), a folder or model of them, { position, radius }, or a function(position) -> boolean.
-- When zones overlap, the higher rank wins; a room inside a forest gets rank 1.
function Zones.add(id: string, where: any, rank: number?)
	assert(defs[id], `[FlameAudio] there is no zone called '{id}'`)
	local test: (Vector3) -> boolean
	if type(where) == "function" then
		test = where
	elseif type(where) == "table" and typeof(where[1]) == "Vector3" then
		test = function(at)
			return (at - where[1]).Magnitude <= where[2]
		end
	else
		local parts: { BasePart } = {}
		for _, x in if type(where) == "table" then where else { where } do
			if x:IsA("BasePart") then
				table.insert(parts, x)
			end
			for _, c in x:GetDescendants() do
				if c:IsA("BasePart") then
					table.insert(parts, c)
				end
			end
		end
		test = function(at)
			for _, p in parts do
				if p.Parent and insidePart(p, at) then
					return true
				end
			end
			return false
		end
	end
	table.insert(areas, { id = id, inside = test, rank = rank or 0 })
	table.sort(areas, function(a: any, b: any): boolean
		return a.rank > b.rank
	end)
end

local function night(): boolean
	return clockTime < 6 or clockTime > 18.4
end

local function bed(def: any): string?
	return if night() and def.night then def.night else def.bed
end

local function enter(id: string?)
	here = id
	for _, b in beds do
		b.voice:stop(Zones.fade)
	end
	table.clear(beds)
	table.clear(due)
	local def = id and defs[id]
	if def then
		local sound = bed(def)
		local voice = sound and Voices.play(sound, nil, { loop = true, fade = Zones.fade, volume = def.volume or 1, held = true })
		if voice then
			table.insert(beds, { voice = voice, sound = sound })
		end
		for i, e in def.events or {} do
			due[tostring(i)] = Voices.now() + (e.first or e.every) * (0.4 + math.random())
		end
		if def.reverb then
			SoundService.AmbientReverb = (Enum.ReverbType :: any)[def.reverb]
		end
	else
		SoundService.AmbientReverb = Enum.ReverbType.NoReverb
	end
	Mixer.muffle(if def and def.underwater then 0.85 else 0)
	if Zones.changed then
		Zones.changed(id)
	end
end

-- Stay in one zone whatever the position (menus, cutscenes). Zones.set(nil) goes back to where the player is.
function Zones.set(id: string?)
	assert(id == nil or defs[id], `[FlameAudio] there is no zone called '{id}'`)
	forced = id
	check = 0
end

function Zones.current(): string?
	return here
end

function Zones.step(dt: number)
	check -= dt
	if check <= 0 then
		check = 0.25
		clockTime = Lighting.ClockTime
		local at, now: string? = Voices.ear(), forced
		if not now then
			for _, a in areas do
				if a.inside(at) then
					now = a.id
					break
				end
			end
		end
		if now ~= here then
			enter(now)
		elseif now and beds[1] and beds[1].sound ~= bed(defs[now]) then
			enter(now) -- day turned to night
		end
	end
	local def = here and defs[here]
	if def then
		for i, e in def.events or {} do
			local key = tostring(i)
			if Voices.now() >= (due[key] or math.huge) then
				due[key] = Voices.now() + e.every * (0.55 + 1.05 * math.random())
				if not (e.night and not night()) and not (e.day and night()) then
					local turn, away = math.random() * math.pi * 2, (e.near or 18) + ((e.far or 55) - (e.near or 18)) * math.random()
					Voices.play(
						e.sound,
						Voices.ear() + Vector3.new(math.cos(turn) * away, 2 + 6 * math.random(), math.sin(turn) * away),
						{ volume = e.volume or 1 }
					)
				end
			end
		end
	end
end

function Zones.reset()
	table.clear(areas)
	table.clear(beds)
	table.clear(due)
	here, forced, check = nil, nil, 0
end

return Zones
