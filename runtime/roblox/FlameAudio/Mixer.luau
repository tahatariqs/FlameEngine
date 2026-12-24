--!strict
-- The mixing desk: one SoundGroup per kind of sound, all under one master, and big sounds that push small ones down for a moment.
local SoundService = game:GetService("SoundService")

local Mixer = {}

export type Group = {
	volume: number,
	priority: number,
	duck: number,
	voices: number,
	user: number,
	sound: SoundGroup,
	now: number,
}

local groups: { [string]: Group } = {}
local leaders: { { priority: number, from: number, hold: number, power: number } } = {}
local master: SoundGroup? = nil
local tone: EqualizerSoundEffect? = nil
local dull = { now = 0, want = 0 }

local OUTSIDE = { Interface = true, Music = true } -- what is not in the world is not muffled by it

local function make(class: string, props: { [string]: any }, parent: Instance): any
	local i: any = Instance.new(class :: any)
	for k, v in props do
		i[k] = v
	end
	i.Parent = parent
	return i
end

function Mixer.start(manifest: any)
	if master then
		return
	end
	local top = make("SoundGroup", { Name = "FlameAudio", Volume = manifest.volume or 1 }, SoundService)
	master = top
	make("CompressorSoundEffect", { Name = "Safety", Threshold = -9, Ratio = 6, Attack = 0.1, Release = 0.3, GainMakeup = 0 }, top)
	local world = make("SoundGroup", { Name = "World", Volume = 1 }, top)
	tone = make("EqualizerSoundEffect", { Name = "Muffle", LowGain = 0, MidGain = 0, HighGain = 0, Enabled = false }, world)
	for name, g in manifest.groups do
		groups[name] = {
			volume = g.volume,
			priority = g.priority,
			duck = g.duck,
			voices = g.voices,
			user = 1,
			now = 1,
			sound = make("SoundGroup", { Name = name, Volume = g.volume }, if OUTSIDE[name] then top else world),
		}
	end
end

function Mixer.stop()
	if master then
		master:Destroy()
	end
	master, tone = nil, nil
	table.clear(groups)
	table.clear(leaders)
	dull.now, dull.want = 0, 0
end

function Mixer.group(name: string): Group
	local g = groups[name]
	if not g then
		error(`[FlameAudio] there is no mixing group '{name}'`, 3)
	end
	return g
end

-- What the player set in your options menu, 0 to 1 (or more).
function Mixer.volume(name: string, value: number)
	if name == "Master" then
		assert(master, "[FlameAudio] call Audio.start() first").Volume = value
	else
		Mixer.group(name).user = value
	end
end

-- A sound that matters has begun: everything of lower priority steps back until it is over.
function Mixer.lead(priority: number, seconds: number, power: number, now: number)
	table.insert(leaders, { priority = priority, from = now, hold = seconds, power = math.clamp(power, 0, 1) })
	if #leaders > 24 then
		table.remove(leaders, 1)
	end
end

-- 0 is clear, 1 is deep under water or behind a wall.
function Mixer.muffle(amount: number)
	dull.want = math.clamp(amount, 0, 1)
end

function Mixer.step(dt: number, now: number)
	for i = #leaders, 1, -1 do
		if now - leaders[i].from > leaders[i].hold + 1 then
			table.remove(leaders, i)
		end
	end
	for _, g in groups do
		local press = 0
		for _, l in leaders do
			if l.priority > g.priority then
				local t = now - l.from
				local live = if t < l.hold then 1 else math.max(0, 1 - (t - l.hold) / 0.8)
				press = math.max(press, live * l.power * math.min(1, (l.priority - g.priority + 1) / 4))
			end
		end
		local want = 10 ^ (-g.duck * press / 20)
		g.now += (want - g.now) * (1 - math.exp(-dt / (if want < g.now then 0.03 else 0.35)))
		g.sound.Volume = g.volume * g.user * g.now
	end
	if tone and math.abs(dull.now - dull.want) > 0.001 then
		dull.now += (dull.want - dull.now) * (1 - math.exp(-dt / 0.12))
		tone.HighGain, tone.MidGain, tone.LowGain = -46 * dull.now, -16 * dull.now, 2 * dull.now
		tone.Enabled = dull.now > 0.01
	end
end

return Mixer
