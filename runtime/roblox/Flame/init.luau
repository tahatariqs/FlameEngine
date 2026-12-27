-- Flame Engine runtime 0.1.0
-- Flame.Play(id, options) plays an effect built with the Flame toolkit and returns a handle.
-- It is purely cosmetic: it never deals damage, moves characters or talks to your game's data.
local Cast = require(script.Core.Cast)
local Host = require(script.Core.Host)
local Native = require(script.Core.Native)
local Quality = require(script.Core.Quality)
local Scheduler = require(script.Core.Scheduler)
local Scope = require(script.Core.Scope)

local ContentProvider = game:GetService("ContentProvider")

export type Options = {
	bindings: { [string]: any }?, -- CFrame, Vector3, Attachment, Bone, BasePart, Model, Tool, Player or a function returning one
	seed: number?,
	camera: ("gameplay" | "accent" | "cinematic")?, -- gameplay never touches the camera
	quality: ("auto" | "high" | "medium" | "low" | "emergency")?,
	intensity: number?, -- 0 to 2; scales counts, light and shake
	colors: { [string]: Color3 }?, -- per-layer tint
	ground: any?, -- the floor part (or a list) that craters may open on this screen; without it they rise above the ground
	priority: number?,
	limit: { key: string, seconds: number }?, -- ignore repeats that arrive too fast
	startServerTime: number?,
	onMarker: ((id: string, iteration: number, time: number) -> ())?,
	onFinished: ((reason: string) -> ())?,
}

local Flame = { Version = "0.1.0" }

local settings = {
	quality = "auto",
	maxCasts = 24,
	reducedMotion = nil, -- nil follows the player's Roblox setting
	reducedFlash = nil,
	dynamicSurfaces = false, -- EditableMesh ribbons; turn on after testing them in your place
}
Flame.Settings = settings

local registry: { [string]: any } = {}
local plans: { [any]: any } = {}
local limits: { [string]: number } = {}
local art: any = nil -- set by Dev.LocalArt in Studio
local state = nil
local folder: Instance?

local KINDS = {
	burst = "VFX.Emitters",
	stream = "VFX.Emitters",
	card = "VFX.Card",
	shape = "VFX.Shape",
	orbit = "VFX.Pieces",
	debris = "VFX.Pieces",
	fracture = "VFX.Pieces",
	bolt = "VFX.Bolt",
	ribbon = "VFX.Ribbon",
	strand = "VFX.Strand",
	river = "VFX.Strand",
	surface = "VFX.Sheet",
	spine = "VFX.Spine",
	highlight = "VFX.Highlight",
	wreck = "VFX.Wreck",
	trail = "VFX.Trail",
	liquid = "VFX.Liquid",
	volume = "VFX.Volume",
	lens = "VFX.Post",
	swarm = "VFX.Swarm",
	chain = "VFX.Chain",
	light = "VFX.Light",
	post = "VFX.Post",
	camera = "Camera.Track",
	pose = "Motion.Layers",
	reach = "Motion.Layers",
	spring = "Motion.Layers",
	path = "Motion.Layers",
}
local loaded: { [string]: any } = {}

local function kinds(kind: string): any
	local fn = loaded[kind]
	if not fn then
		local at: Instance? = script
		for part in string.gmatch(KINDS[kind] or "?", "[^%.]+") do
			at = at and at:FindFirstChild(part)
		end
		fn = at and (require(at :: any) :: any)[kind]
		loaded[kind] = fn
	end
	return fn
end

local function reducedFlash(): boolean
	return if settings.reducedFlash ~= nil then settings.reducedFlash else Host.reducedMotion()
end

local function image(def: any, asset: string, tier: string): any
	local table_ = plans[def.assets] or require(def.assets)
	plans[def.assets] = table_
	local row = table_[asset]
	if not row then
		return nil
	end
	local still = row.still and row.still[tier]
	local flipbook = if still then nil else row.flipbook
	if art then
		local found = art(def, asset, tier)
		if found then
			return { content = found, flipbook = flipbook, row = row }
		end
	end
	local id = row.images and row.images[tier]
	if id then
		return { id = id, flipbook = flipbook, row = row }
	end
	return if row.standIn then { id = row.standIn, stand = true, row = row } else nil
end

local deps = {
	host = Host,
	settings = settings,
	kinds = kinds,
	art = image,
	ground = function(): any
		return require(script.VFX.Ground)
	end,
	reducedFlash = reducedFlash,
	reducedMotion = function()
		return if settings.reducedMotion ~= nil then settings.reducedMotion else Host.reducedMotion()
	end,
	attach = Scheduler.add,
	detach = Scheduler.remove,
	root = function(): Instance
		if not folder or not folder.Parent then
			folder = Native.make("Folder", { Name = "FlameRuntime" }, workspace)
		end
		return folder :: Instance
	end,
}
Flame.Internal = {
	deps = deps,
	plans = plans,
	setArt = function(fn)
		art = fn
	end,
}

-- Makes effects available. Every ModuleScript in `container` that returns a Flame effect is added.
function Flame.Register(container: Instance)
	for _, m in container:GetChildren() do
		if m:IsA("ModuleScript") then
			local ok, def = pcall(require, m)
			if ok and type(def) == "table" and def.id and def.tiers then
				if string.split(def.runtime, ".")[1] ~= string.split(Flame.Version, ".")[1] then
					warn(`[Flame] '{def.id}' was built for runtime {def.runtime}; this is {Flame.Version}. Rebuild or update.`)
				end
				registry[def.id] = def
			elseif not ok then
				warn(`[Flame] {m:GetFullName()} could not be loaded: {def}`)
			end
		end
	end
end

function Flame.List(): { string }
	local ids = {}
	for id in registry do
		table.insert(ids, id)
	end
	table.sort(ids)
	return ids
end

local function autoTier(): string
	if not state then
		local level = Host.graphicsLevel()
		local top = if level then (if level <= 3 then 2 elseif level <= 6 then 3 else 4) elseif Host.touchOnly() then 3 else 4
		state = Quality.new(top)
		table.insert(Scheduler.listeners, function(dt)
			Quality.step(state :: any, dt)
		end)
	end
	return Quality.name(state :: any)
end

-- A handle that has not started, so listeners can be attached before anything at time zero. Never throws: on a problem
-- handle.Status is "failed" and handle.Error says why.
function Flame.Prepare(id: string, options: Options?): any
	local opts: any = options or {}
	local def = registry[id]
	local tier: string? = nil
	local problem: string? = nil
	if not def then
		problem = `there is no effect called '{id}'. Installed: {table.concat(Flame.List(), ", ")}`
	else
		local wanted = opts.quality or settings.quality
		tier = Quality.pick(if wanted == "auto" then autoTier() else wanted, def.tiers)
		if not tier then
			problem = `'{tostring(wanted)}' is not a quality tier`
		end
	end
	local plan: any = { events = {}, duration = 0, bindings = {}, layers = {}, markers = {} }
	if not problem then
		local module = def.tiers[tier]
		plan = plans[module] or require(module)
		plans[module] = plan
	end
	local cast: any = Cast.new(def or { id = tostring(id) }, plan, tier or "none", opts, deps)
	local can, why = Host.canPlay()
	if problem or not can then
		cast:fail(problem or why)
	end
	return cast
end

function Flame.Play(id: string, options: Options?): any
	local opts: any = options or {}
	local cast = Flame.Prepare(id, opts)
	if cast.Status == "failed" then
		return cast
	end
	local now = Host.now()
	local limit = opts.limit
	if limit then
		local last = limits[limit.key]
		if last and now - last < limit.seconds then
			cast:finish("skipped")
			return cast
		end
		if not last then
			for key, at in limits do -- forget old keys so the table stays small
				if now - at > 60 then
					limits[key] = nil
				end
			end
		end
		limits[limit.key] = now
	end
	if Scheduler.count() >= settings.maxCasts then
		-- Make room by ending the oldest cast of equal or lower priority; otherwise the newcomer waits its turn.
		local oldest = nil
		for other in Scheduler.casts do
			if (other.options.priority or 0) <= (opts.priority or 0) and (not oldest or other.Id < oldest.Id) then
				oldest = other
			end
		end
		if not oldest then
			cast:finish("skipped")
			return cast
		end
		oldest:Cancel()
	end
	local at = if opts.startServerTime then math.max(0, Host.serverNow() - opts.startServerTime) else 0
	if at >= cast.plan.duration and not cast.plan.loop then
		cast:finish("skipped") -- it was already over
		return cast
	end
	return cast:Start(at)
end

-- For effects that stay on something, such as a weapon aura. Same as Play; the effect's loop keeps it alive until
-- handle:Stop(fade) or handle:Release().
function Flame.Attach(id: string, options: Options?): any
	local cast = Flame.Play(id, options)
	if cast.plan.loop == nil and cast.Status ~= "failed" then
		cast:warn("this effect has no loop, so it will end by itself")
	end
	return cast
end

-- Loads images and builds meshes ahead of time. Returns after `timeout` seconds at most; anything late uses its stand-in.
function Flame.Preload(ids: { string }, timeout: number?): (boolean, { string })
	local problems, waiting, done = {}, {}, false
	for _, id in ids do
		local def = registry[id]
		if not def then
			table.insert(problems, `unknown effect '{id}'`)
			continue
		end
		local seen = {}
		for asset, row in require(def.assets) :: any do
			for _, image_ in row.images or {} do
				if not seen[image_] then
					seen[image_] = true
					table.insert(waiting, image_)
				end
			end
			if row.mesh then
				local meshes = script:FindFirstChild("VFX") and require(script.VFX.Meshes)
				if meshes then
					task.spawn(meshes.prepare, def, asset)
				end
			end
		end
	end
	if #waiting == 0 then
		return #problems == 0, problems
	end
	local thread, parked = coroutine.running(), false
	local function finish()
		if not done then
			done = true
			if parked then
				task.spawn(thread)
			end
		end
	end
	task.spawn(function()
		local ok, err = pcall(function()
			ContentProvider:PreloadAsync(waiting, function(content, status)
				if status ~= Enum.AssetFetchStatus.Success then
					table.insert(problems, `{content}: {status.Name}`)
				end
			end)
		end)
		if not ok then
			table.insert(problems, tostring(err))
		end
		finish()
	end)
	if not done then
		task.delay(timeout or 5, function()
			if not done then
				table.insert(problems, "still loading; stand-ins will be used until it arrives")
			end
			finish()
		end)
		parked = true
		coroutine.yield()
	end
	return #problems == 0, problems
end

-- Ends every cast this runtime owns. With no fade they vanish now.
function Flame.StopAll(fade: number?)
	for cast in table.clone(Scheduler.casts) do
		if fade then
			cast:Stop(fade)
		else
			cast:Cancel()
		end
	end
end

-- Live counts for leak checks and profiling. `idle` is the bounded pool that stays for reuse.
function Flame.Stats(): any
	local idle = 0
	for _, list in Native.idle do
		idle += #list
	end
	return {
		casts = Scheduler.count(),
		resources = Scope.live.count,
		instances = if folder then #folder:GetDescendants() else 0,
		idle = idle,
		running = Scheduler.running(),
		tier = if state then Quality.name(state) else settings.quality,
	}
end

-- Frees the pool and the workspace folder. Call it when leaving a place where effects were used heavily.
function Flame.Reset()
	Flame.StopAll()
	Native.drain()
	if folder then
		folder:Destroy()
		folder = nil
	end
end

-- Effects installed beside the runtime register themselves, including ones that replicate a moment later.
local home = script.Parent
local function adopt(child: Instance?)
	if child and child.Name == "FlameEffects" then
		Flame.Register(child)
		child.ChildAdded:Connect(function()
			Flame.Register(child)
		end)
	end
end
if home then
	adopt(home:FindFirstChild("FlameEffects"))
	home.ChildAdded:Connect(adopt)
end

-- Optional parts, present only when they were installed.
for _, name in { "Motion", "Net", "Dev" } do
	local module = script:FindFirstChild(name)
	if module then
		(Flame :: any)[name] = require(module) :: any
	end
end

return Flame
