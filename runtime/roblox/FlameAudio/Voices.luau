--!strict
-- Plays sounds. Keeps a pool, limits how many run at once, never repeats the same take twice in a row, skips what nobody could hear,
-- and delays and dulls what is far away.
local ContentProvider = game:GetService("ContentProvider")
local Mixer = require(script.Parent.Mixer)

local Voices = {}

export type Options = {
	volume: number?, -- times the sound's own level
	pitch: number?, -- times its own speed
	size: number?, -- 1 is as designed; 2 is deeper, louder and carries farther
	far: number?, -- studs at which it is gone
	delay: number?, -- seconds
	from: (number | string)?, -- start this far into the sound; "hit" starts it on its blow, without the swing before it
	fade: number?, -- seconds to fade in
	priority: number?, -- 5 leads, 1 is background
	loop: boolean?,
	take: number?, -- a certain variation instead of a random one
	held: boolean?, -- part of something bigger (an engine, a zone): never dropped to make room
}

local manifest: any = nil
local ids: { [string]: any } = {}
local live: { any } = {}
local idle: { Sound } = {}
local spare: { Attachment } = {}
local last: { [string]: { take: number, at: number, stack: number } } = {}
local told: { [string]: boolean } = {}
local clock = 0
Voices.most = 48
Voices.occlude = nil :: ((from: Vector3, to: Vector3, on: Instance?) -> number)?

local function say(key: string, text: string)
	if not told[key] then
		told[key] = true
		warn("[FlameAudio] " .. text)
	end
end

function Voices.start(m: any, given: { [string]: any })
	manifest, ids = m, given
end

function Voices.now(): number
	return clock
end

function Voices.id(file: string): string?
	local v = ids[file]
	if type(v) == "number" and v > 0 then
		return "rbxassetid://" .. string.format("%d", v)
	elseif type(v) == "string" and v ~= "" then
		return if string.match(v, "^%d+$") then "rbxassetid://" .. v else v
	end
	say(file, `'{file}' has no asset ID yet, so it is silent. Import the file, then put its ID in FlameSoundIds.`)
	return nil
end

-- Where the ears are.
function Voices.ear(): Vector3
	local camera = workspace.CurrentCamera
	return if camera then camera.CFrame.Position else Vector3.zero
end

local function place(at: any): (Instance?, Vector3?, boolean)
	if at == nil then
		return nil, nil, false
	end
	local kind = typeof(at)
	if kind == "CFrame" then
		at, kind = at.Position, "Vector3"
	end
	if kind == "Vector3" then
		local a = table.remove(spare) or Instance.new("Attachment")
		a.Name = "FlameAudio"
		a.Parent = workspace.Terrain
		a.WorldPosition = at
		return a, at, true
	end
	if at:IsA("Player") then
		at = at.Character
	end
	if at and at:IsA("Model") then
		at = at.PrimaryPart or at:FindFirstChildWhichIsA("BasePart", true)
	end
	if at and at:IsA("Attachment") then
		return at, at.WorldPosition, false
	elseif at and at:IsA("BasePart") then
		return at, at.Position, false
	end
	return nil, nil, false
end

local function release(v: any)
	if v.over then
		return
	end
	v.over = true
	local s: Sound = v.sound
	pcall(function()
		s:Stop()
		if #idle < 32 then
			for _, e in s:GetChildren() do
				e:Destroy()
			end
			s.Parent = nil
			table.insert(idle, s)
		else
			s:Destroy()
		end
	end)
	if v.holder then
		if #spare < 32 then
			v.holder.Parent = nil
			table.insert(spare, v.holder)
		else
			v.holder:Destroy()
		end
	end
	if v.ended then
		task.spawn(v.ended)
	end
end

-- Lets go of a voice, over `fade` seconds.
local Voice = {}
Voice.__index = Voice
function Voice.stop(v: any, fade: number?)
	if v.over or v.leaving then
		return
	end
	if fade and fade > 0 then
		v.leaving = { from = clock, over = fade }
	else
		v.done = true
	end
end
-- 1 is as loud as Flame measured it to be right for its group, like the volume you give to play.
function Voice.setVolume(v: any, x: number)
	v.volume = x * v.base
end
function Voice.setPitch(v: any, x: number)
	v.pitch = x
	v.sound.PlaybackSpeed = x * v.speed
end
-- Silent parts of an engine or a zone are paused, not played at zero.
function Voice.rest(v: any, on: boolean)
	if v.resting ~= on and not v.over and not v.waiting then
		v.resting = on
		if on then
			v.sound:Pause()
		else
			v.sound:Resume()
		end
	end
end
function Voice.isPlaying(v: any): boolean
	return not v.over and not v.done
end

local function heard(d: any, volume: number, distance: number): number
	if d.flat then
		return volume
	end
	return volume * math.clamp(d.near / math.max(distance, d.near), 0, 1) * (if distance > d.far then 0 else 1)
end

-- Makes room: drops the least important, least audible voice, or says no.
local function room(d: any, id: string, weight: number): boolean
	local all, same, group = 0, 0, 0
	local worst: any, worstSame: any, worstGroup: any = nil, nil, nil
	for _, v: any in live do
		if v.done or v.over or v.held or v.leaving then
			continue
		end
		all += 1
		if not worst or v.weight < worst.weight then
			worst = v
		end
		if v.id == id then
			same += 1
			if not worstSame or v.started < worstSame.started then
				worstSame = v
			end
		end
		if v.group == d.group then
			group += 1
			if not worstGroup or v.weight < worstGroup.weight then
				worstGroup = v
			end
		end
	end
	if same >= (d.limit or 4) and worstSame then
		worstSame:stop(0.06)
	end
	if group >= Mixer.group(d.group).voices and worstGroup then
		if worstGroup.weight > weight then
			return false
		end
		worstGroup:stop(0.05)
	elseif all >= Voices.most and worst then
		if worst.weight > weight then
			return false
		end
		worst:stop(0.05)
	end
	return true
end

-- Is there such a sound in the pack?
function Voices.has(id: string): boolean
	return manifest ~= nil and manifest.sounds[id] ~= nil
end

function Voices.play(id: string, at: any, options: Options?): any
	local o: any = options or {}
	local d = manifest.sounds[id]
	if not d then
		say("?" .. id, `there is no sound called '{id}'.`)
		return nil
	end
	local size = o.size or 1
	local far = (o.far or d.far) * size ^ 0.8
	local loop = if o.loop ~= nil then o.loop else d.loop
	local parent, where, borrowed = place(at)
	if at ~= nil and not parent then
		return nil -- the thing it belongs to is already gone
	end
	local distance = if where then (Voices.ear() - where).Magnitude else 0
	local mark = last[id] or { take = 0, at = -1, stack = 0 }
	last[id] = mark
	local function no()
		if borrowed and parent then
			parent.Parent = nil
			table.insert(spare, parent :: Attachment)
		end
		return nil
	end
	if where and distance > far * 1.02 and not loop then
		return no()
	end
	if not o.held and clock - mark.at < (d.gap or 0.03) and clock > mark.at then
		return no() -- the same thing twice in one blink is only louder, not better
	end
	mark.stack = if not o.held and clock - mark.at < 0.12 then mark.stack + 1 else 0 -- eight karts on one grid are eight engines
	local base = d.volume * size ^ 0.4 * 0.75 ^ mark.stack
	local volume = (o.volume or 1) * base
	local weight = (o.priority or d.priority) * 10 + heard(d, volume, distance)
	if not o.held and not room(d, id, weight) then
		return no()
	end
	local take = o.take or (if #d.files > 1 then math.random(#d.files - 1) else 1)
	if not o.take and #d.files > 1 and take >= mark.take then
		take += 1
	end
	mark.take, mark.at = take, clock
	local content = Voices.id(d.files[take])
	if not content then
		return no()
	end
	local vary = if loop then 0 else d.vary or 0
	local pitch = (o.pitch or 1) * (1 + (math.random() * 2 - 1) * vary) * size ^ -0.22
	local from: number = if o.from == "hit" then math.max(0, (d.hit or 0) - 0.008) else tonumber(o.from) or 0
	local s = table.remove(idle) or Instance.new("Sound")
	s.Name, s.SoundId, s.Looped, s.PlaybackSpeed = id, content, loop, pitch
	s.RollOffMode = Enum.RollOffMode.InverseTapered
	s.RollOffMinDistance, s.RollOffMaxDistance = d.near * size ^ 0.5, far
	s.SoundGroup = Mixer.group(d.group).sound
	s.TimePosition = from
	s.Parent = parent or Mixer.group(d.group).sound
	if where and not d.flat then
		-- Air eats the bright part of far sounds, and so does a wall in between.
		local wall = if Voices.occlude then Voices.occlude(Voices.ear(), where, at) else 0
		local away = math.clamp((distance - far * 0.25) / (far * 0.75), 0, 1)
		if away + wall > 0.05 then
			local e = Instance.new("EqualizerSoundEffect")
			e.LowGain, e.MidGain, e.HighGain = 0, -7 * away - 9 * wall, -20 * away - 22 * wall
			e.Parent = s
		end
	end
	local wait_ = (o.delay or 0) + (if where and d.travel and distance > 60 then math.min(1.2, distance * 0.28 / 343) else 0)
	local v: any = setmetatable({
		id = id,
		sound = s,
		holder = if borrowed then parent else nil,
		group = d.group,
		weight = weight,
		volume = volume,
		base = base,
		speed = pitch / (o.pitch or 1),
		pitch = o.pitch or 1,
		started = clock + wait_,
		ends = if loop then math.huge else clock + wait_ + (d.seconds - from) / pitch + 0.2,
		loop = loop,
		waiting = true,
		rise = o.fade or 0,
		held = o.held,
		lead = d,
		power = math.clamp(heard(d, volume, distance) * 1.2, 0, 1),
		priority = o.priority or d.priority,
	}, Voice)
	s.Volume = if v.rise > 0 then 0 else volume
	table.insert(live, v)
	if wait_ <= 0 then
		Voices.begin(v)
	end
	return v
end

function Voices.begin(v: any)
	v.waiting = false
	v.sound:Play()
	if v.priority >= 4 and v.lead.lead and v.lead.lead > 0 then
		Mixer.lead(v.priority, v.lead.lead, v.power, clock)
	end
end

function Voices.step(dt: number)
	clock += dt
	for i = #live, 1, -1 do
		local v = live[i]
		local gone = v.done or v.sound.Parent == nil
		if not gone and v.waiting then
			if clock >= v.started then
				Voices.begin(v)
			end
		elseif not gone then
			local g = v.volume
			if v.rise > 0 then
				g *= math.clamp((clock - v.started) / v.rise, 0, 1)
			end
			if v.leaving then
				local t = (clock - v.leaving.from) / v.leaving.over
				g *= math.max(0, 1 - t)
				gone = t >= 1
			end
			if v.sound.Volume ~= g then
				v.sound.Volume = g
			end
			gone = gone or clock > v.ends + (if v.sound.IsLoaded then 0 else 6)
		end
		if gone then
			table.remove(live, i)
			release(v)
		end
	end
end

function Voices.count(): number
	return #live
end

function Voices.idle(): number
	return #idle
end

function Voices.stop(fade: number?)
	for _, v in live do
		v:stop(fade)
	end
end

function Voices.reset()
	for _, v in live do
		v.ended = nil
		release(v)
	end
	for _, s in idle do
		s:Destroy()
	end
	for _, a in spare do
		a:Destroy()
	end
	for _, t: any in { live, idle, spare, last, told } do
		table.clear(t)
	end
	clock = 0
end

-- Fetches files ahead of time, so the first hit is not late.
function Voices.preload(names: { string }?)
	local list: { Instance } = {}
	for id, d in manifest.sounds do
		if not names or table.find(names, id) then
			for _, f in d.files do
				local v = ids[f]
				if v and v ~= 0 and v ~= "" then
					local s = Instance.new("Sound")
					s.SoundId = Voices.id(f) :: string
					table.insert(list, s)
				end
			end
		end
	end
	if #list > 0 then
		pcall(function()
			ContentProvider:PreloadAsync(list)
		end)
		for _, s in list do
			s:Destroy()
		end
	end
end

return Voices
