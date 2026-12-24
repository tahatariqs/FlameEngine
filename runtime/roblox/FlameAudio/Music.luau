--!strict
-- Plays the music you brought: one track fades into the next, calm and combat share a pulse, stems come and go with the action.
local Mixer = require(script.Parent.Mixer)
local Voices = require(script.Parent.Voices)

local Music = {}
local tracks: { [string]: any } = {}
local on: any = nil
local leaving: { any } = {}
local places: { [string]: number } = {}
local heat = { now = 0, want = 0 }
local next_: any = nil
local paused = false

function Music.start(manifest: any)
	tracks = manifest.music or {}
end

local function begin(id: string, fade: number, at: number)
	local t = tracks[id]
	local a = { id = id, track = t, fade = fade, level = 0, target = 1, sounds = {}, from = Voices.now() }
	for i, stem in t.stems do
		local content = Voices.id(stem.file)
		if content then
			local s = Instance.new("Sound")
			s.Name, s.SoundId, s.Looped, s.Volume = id .. "/" .. i, content, t.loops ~= false, 0
			s.SoundGroup = Mixer.group("Music").sound
			if t.loop then
				s.PlaybackRegionsEnabled = true
				s.LoopRegion = NumberRange.new(t.loop[1], t.loop[2])
			end
			s.TimePosition = at
			s.Parent = Mixer.group("Music").sound
			s:Play()
			table.insert(a.sounds, { sound = s, stem = stem, level = if stem.from then 0 else 1 })
		end
	end
	on = a
end

local function leave(fade: number)
	if on then
		places[on.id] = if on.sounds[1] then on.sounds[1].sound.TimePosition else 0
		on.fade, on.target = fade, 0
		table.insert(leaving, on)
		on = nil
	end
end

-- Changes track. fade: seconds. onBeat: wait for the next bar, if the track's tempo is known. resume: go on where it was left.
function Music.play(id: string?, options: { fade: number?, onBeat: boolean?, resume: boolean? }?)
	local o: any = options or {}
	assert(id == nil or tracks[id], `[FlameAudio] there is no music called '{id}'`)
	if (on and on.id) == id then
		next_ = nil
		return
	end
	local fade, at = o.fade or 1.6, if o.resume and id then places[id] or 0 else 0
	local bar = on and on.track.bar
	if o.onBeat and bar and on.sounds[1] then
		local t = on.sounds[1].sound.TimePosition - (on.track.first or 0)
		next_ = { id = id, fade = math.min(fade, 0.35), at = Voices.now() + bar - t % bar, start = at }
		return
	end
	leave(fade)
	if id then
		begin(id, fade, at)
	end
end

-- 0 is calm, 1 is everything. Stems with `from` join once the number passes it.
function Music.intensity(x: number)
	heat.want = math.clamp(x, 0, 1)
end

function Music.pause(yes: boolean)
	paused = yes
	for _, a in { on or false } do
		if a then
			for _, s in (a :: any).sounds do
				if yes then
					s.sound:Pause()
				else
					s.sound:Resume()
				end
			end
		end
	end
end

function Music.current(): string?
	return on and on.id
end

local function sound(a: any, dt: number): boolean
	a.level = if a.target > a.level
		then math.min(1, a.level + dt / math.max(a.fade, 0.01))
		else math.max(0, a.level - dt / math.max(a.fade, 0.01))
	for _, s in a.sounds do
		local want = if s.stem.from and heat.now < s.stem.from then 0 else 1
		s.level += (want - s.level) * (1 - math.exp(-dt / 0.6))
		-- equal power, so the middle of a cross-fade does not dip
		s.sound.Volume = (a.track.volume or 0.5) * (s.stem.volume or 1) * s.level * math.sin(a.level * math.pi / 2)
	end
	return a.level <= 0 and a.target == 0
end

function Music.step(dt: number)
	if paused then
		return
	end
	heat.now += (heat.want - heat.now) * (1 - math.exp(-dt / 0.8))
	if next_ and Voices.now() >= next_.at then
		local n = next_
		next_ = nil
		leave(n.fade)
		if n.id then
			begin(n.id, n.fade, n.start)
		end
	end
	if on then
		sound(on, dt)
	end
	for i = #leaving, 1, -1 do
		if sound(leaving[i], dt) then
			for _, s in leaving[i].sounds do
				s.sound:Destroy()
			end
			table.remove(leaving, i)
		end
	end
end

function Music.reset()
	for _, a in { on or false, table.unpack(leaving) } do
		if a then
			for _, s in (a :: any).sounds do
				s.sound:Destroy()
			end
		end
	end
	on, next_, paused = nil, nil, false
	table.clear(leaving)
	table.clear(places)
	heat.now, heat.want = 0, 0
end

return Music
