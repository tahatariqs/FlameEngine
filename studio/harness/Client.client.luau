-- Flame test harness. F plays, G plays with the directed camera, C cancels, V changes view, T changes quality, N asks the
-- server to show it to everyone. An agent drives the same actions from the client side of a playtest:
--   game.ReplicatedStorage.FlameHarness:Invoke("until", 1.2)
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local home = ReplicatedStorage:WaitForChild("FlameHarnessFiles")
local Stage = require(home:WaitForChild("Stage")) :: any
local config = require(home:WaitForChild("Config")) :: any
local Flame = require(ReplicatedStorage:WaitForChild("Flame")) :: any
local Rig = require(ReplicatedStorage.Flame:WaitForChild("Motion"):WaitForChild("Rig")) :: any

local effects = ReplicatedStorage:WaitForChild("FlameEffects")
local art = ReplicatedStorage:FindFirstChild("FlameLocalArt")
local artCount, artProblems = 0, {}
if art then
	artCount, artProblems = Flame.Dev.LocalArt(Flame, art)
end
Flame.Net.Listen(Flame, { camera = "accent" })

local TIERS = { "high", "medium", "low", "emergency" }
local id, quality, view = config.effect, config.quality or "high", "player"
local stage: any, cast: any, target: number?, markers = nil, nil, nil, {}

local function plan(): any
	return require(effects:WaitForChild(id):WaitForChild(quality))
end
local function look()
	local camera = workspace.CurrentCamera
	local v = config.effects[id].views and config.effects[id].views[view]
	if view == "game" or not v then
		camera.CameraType = Enum.CameraType.Custom
		return
	end
	camera.CameraType = Enum.CameraType.Scriptable
	camera.FieldOfView = v.fov
	camera.CFrame = CFrame.lookAt(Vector3.new(v.eye[1], v.eye[2], v.eye[3]), Vector3.new(v.target[1], v.target[2], v.target[3]))
end
local function build()
	if stage then
		stage:Destroy()
	end
	stage = Stage.new(config.effects[id], Rig)
	stage:beamCard(ReplicatedStorage.Flame)
	look()
end
local function play(mode: string?): any
	if cast then
		cast:Cancel()
	end
	markers, target = {}, nil
	look()
	cast = Flame.Prepare(id, { bindings = stage:bind(plan()), quality = quality, camera = mode or "gameplay", seed = config.seed })
	cast.Marker:Connect(function(m, iteration, t)
		table.insert(markers, { id = m, iteration = iteration, time = t })
		print(`FLAME marker {m} {string.format("%.3f", t)}`)
	end)
	cast.Finished:Connect(function(reason)
		print(`FLAME finished {reason} casts={Flame.Stats().casts} instances={Flame.Stats().instances}`)
	end)
	cast:Start()
	return cast
end

local function status(approximate: boolean?): any
	local camera = workspace.CurrentCamera
	return {
		effect = id,
		revision = config.effects[id].revision,
		quality = quality,
		view = view,
		sceneTime = if cast then cast.clock.time else nil,
		status = if cast then cast.Status else "idle",
		error = if cast then cast.Error else nil,
		warnings = if cast then cast.Warnings else {},
		approximateParticles = approximate == true,
		markers = markers,
		stats = Flame.Stats(),
		viewport = { camera.ViewportSize.X, camera.ViewportSize.Y },
		localArt = artCount,
		localArtProblems = artProblems,
	}
end

local actions: { [string]: (...any) -> any } = {
	play = function(mode)
		play(mode)
		return status()
	end,
	-- Plays normally and freezes at scene time t, so particles are the real ones.
	["until"] = function(t, mode)
		play(mode)
		target = t
		local limit = os.clock() + t + 10
		while target and cast:IsActive() and os.clock() < limit do
			task.wait()
		end
		RunService.PreRender:Wait()
		return status()
	end,
	-- Jumps straight to t. Everything but particles and trails is exact.
	hold = function(t)
		play()
		local approximate
		cast, approximate = Flame.Dev.Seek(Flame, cast, t)
		stage:step(cast.clock.time)
		return status(approximate)
	end,
	step = function(seconds)
		Flame.Dev.Step(cast, seconds)
		return status()
	end,
	resume = function()
		Flame.Dev.Pause(cast, false)
		return status()
	end,
	rate = function(r)
		Flame.Dev.Rate(cast, r)
		return status()
	end,
	stop = function(fade)
		cast:Stop(fade)
		return status()
	end,
	cancel = function()
		cast:Cancel()
		return status()
	end,
	view = function(name)
		view = name
		look()
		return status()
	end,
	quality = function(tier)
		quality = tier
		return status()
	end,
	effect = function(name)
		assert(config.effects[name], "this place does not contain that effect")
		id = name
		build()
		return status()
	end,
	light = function(name)
		stage:light(name)
		return status()
	end,
	status = function()
		return status()
	end,
}

build()
RunService.PreRender:Connect(function()
	if cast and cast:IsActive() then
		if target and cast.clock.time >= target then
			target = nil
			Flame.Dev.Pause(cast)
		end
		stage:step(cast.clock.time)
	end
end)
UserInputService.InputBegan:Connect(function(input, typing)
	if typing then
		return
	end
	local key = input.KeyCode
	if key == Enum.KeyCode.F then
		play()
	elseif key == Enum.KeyCode.G then
		play("cinematic")
	elseif key == Enum.KeyCode.C and cast then
		cast:Cancel()
	elseif key == Enum.KeyCode.T then
		quality = TIERS[(table.find(TIERS, quality) or 0) % #TIERS + 1]
		print("FLAME quality " .. quality)
	elseif key == Enum.KeyCode.V then
		local names = { "game" }
		for name in config.effects[id].views or {} do
			table.insert(names, name)
		end
		table.sort(names)
		view = names[(table.find(names, view) or 0) % #names + 1]
		look()
		print("FLAME view " .. view)
	elseif key == Enum.KeyCode.N then
		local where = {}
		for _, b in plan().bindings do
			where[b.id] = stage:pose(b.id, 0)
		end
		ReplicatedStorage.FlameCast:FireServer({ id = id, bindings = where })
	end
end)

local bridge = Instance.new("BindableFunction")
bridge.Name = "FlameHarness"
bridge.OnInvoke = function(action: string, ...)
	local fn = actions[action]
	assert(fn, `unknown action '{action}'`)
	return fn(...)
end
bridge.Parent = ReplicatedStorage
print(`FLAME READY {id} {config.effects[id].revision} art={artCount}`)
