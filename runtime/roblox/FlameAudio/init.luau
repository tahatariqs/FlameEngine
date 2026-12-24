--!strict
-- Flame Audio runtime 0.1.0
-- Plays the sounds packed by `flame audio export`. In a LocalScript: Audio.play("explosion", part). In a server Script the same line
-- plays it for everyone. It needs two modules beside it: FlameSounds (what each sound is) and FlameSoundIds (your asset IDs).
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Engine = require(script.Engine)
local Mixer = require(script.Mixer)
local Music = require(script.Music)
local Steps = require(script.Steps)
local Ui = require(script.Ui)
local Voices = require(script.Voices)
local Zones = require(script.Zones)

export type Options = Voices.Options

local Audio = { Version = "0.1.0", Zones = Zones, Music = Music }
local manifest: any = nil
local loop: RBXScriptConnection? = nil
local remote: RemoteEvent? = nil
local listening: RBXScriptConnection? = nil

local function find(name: string): any
	local m = script.Parent and script.Parent:FindFirstChild(name)
	return m and require(m) :: any
end

local function wall(from: Vector3, to: Vector3, on: Instance?): number
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local skip: { Instance } = {}
	local me = Players.LocalPlayer
	if me and me.Character then
		table.insert(skip, me.Character)
	end
	if typeof(on) == "Instance" then
		table.insert(skip, (on :: Instance):FindFirstAncestorWhichIsA("Model") or on :: Instance)
	end
	params.FilterDescendantsInstances = skip
	local hit = workspace:Raycast(from, to - from, params)
	return if hit and (hit.Position - to).Magnitude > 3 then 0.6 else 0
end

-- Starts by itself on first use. Call it early, with a table to change what is packed: Audio.start({ occlusion = true, voices = 32 }).
function Audio.start(options: { sounds: any?, ids: any?, voices: number?, occlusion: boolean?, preload: boolean? }?)
	local o: any = options or {}
	if manifest then
		return
	end
	manifest = o.sounds or find("FlameSounds")
	assert(manifest, "[FlameAudio] there is no FlameSounds module beside it. Run flame audio export and install the pack.")
	if not RunService:IsClient() then
		return
	end
	Voices.most = o.voices or (if UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled then 28 else 48)
	Voices.occlude = if o.occlusion then wall else nil
	Mixer.start(manifest)
	Voices.start(manifest, o.ids or find("FlameSoundIds") or {})
	Zones.start(manifest)
	Music.start(manifest)
	Steps.start(manifest)
	loop = RunService.Heartbeat:Connect(function(dt)
		Voices.step(dt)
		Engine.stepAll(dt)
		Steps.stepAll(dt)
		Zones.step(dt)
		Music.step(dt)
		Mixer.step(dt, Voices.now())
	end)
	if o.preload ~= false then
		task.spawn(Voices.preload :: any)
	end
end

local function net(): RemoteEvent
	if not remote then
		remote = script:FindFirstChild("Net") :: RemoteEvent?
		if not remote and not RunService:IsClient() then
			local r = Instance.new("RemoteEvent")
			r.Name = "Net"
			r.Parent = script
			remote = r
		end
	end
	return remote :: RemoteEvent
end

-- at: a part, attachment, model, player, Vector3 or CFrame; leave it out for a sound that is everywhere. Returns a voice with
-- :stop(fade), :setVolume(x), :setPitch(x) and :isPlaying(), or nil if it was too far, too many or has no asset ID.
function Audio.play(id: string, at: any, options: Options?): any
	Audio.start()
	if not RunService:IsClient() then
		net():FireAllClients(id, at, options)
		return nil
	end
	return Voices.play(id, at, options)
end

-- From the server, for one player only.
function Audio.playFor(player: Player, id: string, at: any, options: Options?)
	Audio.start()
	net():FireClient(player, id, at, options)
end

-- A sound that keeps going until you stop it: a hum, a torch, a held beam.
function Audio.loop(id: string, at: any, options: Options?): any
	local o: any = table.clone(options or {} :: any)
	o.loop, o.fade = true, o.fade or 0.15
	return Audio.play(id, at, o)
end

function Audio.stopAll(fade: number?)
	Voices.stop(fade)
end

-- group: Master, Combat, Abilities, Environment, Interface, Footsteps, Vehicles, Destruction, Dialogue, Music or Cinematic.
function Audio.volume(group: string, value: number)
	Audio.start()
	Mixer.volume(group, value)
end

-- 0 clear, 1 deep under water. Zones marked underwater do this by themselves.
function Audio.muffle(amount: number)
	Mixer.muffle(amount)
end

function Audio.engine(id: string, at: any): any
	Audio.start()
	local def = (manifest.engines or {})[id]
	assert(def, `[FlameAudio] there is no engine called '{id}'`)
	return Engine.new(def, at)
end

function Audio.zone(id: string, where: any, rank: number?)
	Audio.start()
	Zones.add(id, where, rank)
end

function Audio.music(id: string?, options: any?)
	Audio.start()
	Music.play(id, options)
end

function Audio.intensity(x: number)
	Music.intensity(x)
end

function Audio.footsteps(character: Model, options: any?)
	Audio.start()
	Steps.follow(character, options)
end

function Audio.step(at: any, material: any, speed: number?)
	Audio.start()
	Steps.step(at, if type(material) == "string" then material else Steps.material(material), speed)
end

function Audio.land(at: any, material: any, fall: number?)
	Audio.start()
	Steps.land(at, if type(material) == "string" then material else Steps.material(material), fall)
end

-- Something hit something: picks "<what>-<material>" if you packed one ("hit-wood"), otherwise "<what>".
function Audio.hit(what: string, material: any, at: any, options: Options?): any
	Audio.start()
	local m = if type(material) == "string" then material else Steps.material(material)
	return Audio.play(if manifest.sounds[`{what}-{m}`] then `{what}-{m}` else what, at, options)
end

function Audio.buttons(root: Instance, sounds: any?)
	Audio.start()
	if root:IsA("GuiButton") then
		Ui.button(root, sounds)
	end
	Ui.all(root, sounds)
end

-- Ties sound to a Flame FX effect. what: one sound for the whole cast, or { marker = sound } for its named moments. It ends with the cast.
function Audio.follow(cast: any, what: any, at: any): any
	Audio.start()
	local voices = {}
	if type(what) == "string" then
		table.insert(voices, Voices.play(what, at, { priority = 5 }) or nil)
	else
		cast.Marker:Connect(function(id: string)
			local name = what[id]
			if name then
				table.insert(voices, Voices.play(name, at, { priority = 5 }) or nil)
			end
		end)
	end
	cast.Finished:Connect(function(reason: string)
		if reason ~= "completed" then
			for _, v in voices do
				v:stop(0.25)
			end
		end
	end)
	return voices
end

function Audio.stats(): any
	return { voices = Voices.count(), idle = Voices.idle(), zone = Zones.current(), music = Music.current() }
end

-- Ends everything and gives back every instance.
function Audio.stop()
	if loop then
		loop:Disconnect()
		loop = nil
	end
	Engine.reset()
	Ui.reset()
	Steps.reset()
	Music.reset()
	Zones.reset()
	Voices.reset()
	Mixer.stop()
	manifest = nil
end

if RunService:IsClient() and not listening then
	local function hear(r: Instance)
		if r.Name == "Net" and r:IsA("RemoteEvent") and not listening then
			listening = r.OnClientEvent:Connect(function(id, at, options)
				Audio.play(id, at, options)
			end)
		end
	end
	for _, c in script:GetChildren() do
		hear(c)
	end
	script.ChildAdded:Connect(hear)
elseif not RunService:IsClient() then
	net()
end

return Audio
