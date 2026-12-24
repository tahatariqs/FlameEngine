-- One playing effect: its clock, bindings, live layers and everything it must clean up.
local Bindings = require(script.Parent.Bindings)
local Choreo = require(script.Parent.Choreo)
local Clock = require(script.Parent.Clock)
local Curve = require(script.Parent.Curve)
local Native = require(script.Parent.Native)
local Scope = require(script.Parent.Scope)
local Signal = require(script.Parent.Signal)

local MAX_TAIL = 3 -- a graceful stop never lingers longer than this
local EMITTERS = { burst = true, stream = true, trail = true }

local Cast = {}
Cast.__index = Cast
local nextId = 0

-- deps: { root = Instance, kinds = fn(kind) -> module?, camera = module, settings = table, art = fn }
function Cast.new(def: any, plan: any, tier: string, options: any, deps: any)
	nextId += 1
	local self = setmetatable({
		Id = nextId,
		Effect = def.id,
		Quality = tier,
		Status = "ready",
		Marker = Signal.new(),
		Finished = Signal.new(),
		Warnings = {},
		def = def,
		plan = plan,
		options = options,
		deps = deps,
		scope = Scope.new(),
		clock = Clock.new(plan.events, plan.duration, plan.loop),
		bindings = Bindings.new(plan.bindings, options.bindings or {}, plan.anchor),
		layers = {},
		active = {},
		order = {},
		lingering = {},
		shared = {},
		alpha = 1,
		rate = 1,
		real = 0,
		paused = false,
		intensity = math.clamp(options.intensity or 1, 0, 2),
		detail = 1,
		mode = if options.camera == "cinematic" then "cinematic" else "gameplay",
	}, Cast)
	for _, layer in plan.layers do
		self.layers[layer.id] = layer
	end
	for _, layer in plan.layers do -- an authored path on a carried binding moves it relative to whatever carries it
		local spec = layer.kind == "path" and self.bindings.specs[layer.binding]
		if spec and spec.parent then
			self.bindings.drive[layer.binding] = function(pose: CFrame, t: number?): CFrame
				return pose * Choreo.path(layer, math.clamp((Choreo.own(layer, t or self.clock.time)), layer.start, layer.finish))
			end
		end
	end
	if options.onMarker then
		self.Marker:Connect(options.onMarker)
	end
	if options.onFinished then
		self.Finished:Once(options.onFinished)
	end
	return self
end

function Cast:warn(message: string)
	table.insert(self.Warnings, message)
	warn(`[Flame] {self.Effect}: {message}`)
end

function Cast:fail(message: string)
	self.Error = message
	self:warn(message)
	self:finish("failed")
end

-- Starts the scene. `at` is how far in it already is, for viewers who heard about it late.
function Cast:Start(at: number?)
	if self.Status ~= "ready" then
		return self
	end
	local problem = self.bindings:check()
	if problem then
		self:fail(problem)
		return self
	end
	self.Status = "playing"
	self.deps.attach(self)
	self.bindings:step(self.deps.host.now())
	self:carry()
	local camera = workspace.CurrentCamera
	local home = self.bindings:get(nil)
	if camera and home then -- distant casts keep their timing and shape but emit less
		local far = (camera.CFrame.Position - home.Position).Magnitude
		self.detail = math.clamp(1.25 - far / 400, 0.35, 1)
	end
	if self.options.ground and self.deps.ground then
		self.deps.ground().prepare(self)
	end
	self:run(function(emit)
		self.clock:begin(at or 0, emit)
	end)
	self:update(0)
	return self
end

function Cast:run(step: any)
	step(function(event, skipped, iteration)
		self:event(event, skipped, iteration)
	end)
end

function Cast:event(event: any, skipped: boolean, iteration: number)
	if self.scope.dead then
		return
	end
	if event.k == "marker" then
		if self.Status == "playing" and not skipped then
			self.Marker:fire(event.id, iteration, event.t)
		end
	elseif event.k == "start" then
		if not skipped and self.Status == "playing" then
			self:open(self.layers[event.id])
		end
	else
		local live = self.active[event.id]
		if live then
			if event.k == "stop" then
				if live.object.stop then
					live.object.stop()
				end
			else
				self:close(event.id)
			end
		end
	end
end

-- Brings every carried binding up to the clock.
function Cast:carry()
	if #self.bindings.carried == 0 then
		return
	end
	local t = self.clock.time
	self.bindings:carry(function(spec)
		local host = self.layers[spec.parent]
		if not host or (host.kind ~= "spine" and host.kind ~= "surface") then
			return false
		end
		local live = self.active[host.id]
		local base = self:frame(host, if live then live else {})
		if not base then
			return true
		end
		local at = math.clamp((Choreo.own(host, t)), host.start, host.finish)
		return true, base * (if host.kind == "spine" then Choreo.onSpine else Choreo.onSurface)(host, at, spec.offset or { 0, 0, 0 })
	end)
end

-- Pose for a layer. "world" keeps the pose it had when the layer began; "local" follows the binding.
function Cast:frame(layer: any, live: any): CFrame?
	if layer.space == "world" and live.fixed then
		return live.fixed
	end
	local base = self.bindings:get(layer.binding)
	if not base then
		return nil
	end
	local r, o = layer.rotation, layer.offset
	local lift = if layer.raise and not self.opened then layer.raise[1] else 0 -- no real hole in this floor: the crater stands above it
	local pose = base * CFrame.new(o[1], o[2] + lift, o[3], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9])
	live.fixed = live.fixed or pose
	return pose
end

function Cast:open(layer: any)
	local accent = layer.kind == "camera" and self.options.camera == "accent" -- borrows only the shake of a directed shot
	if layer.modes and not accent and not table.find(layer.modes, self.mode) then
		return
	end
	local kind = self.deps.kinds(layer.kind)
	if not kind then
		self:warn(`layer '{layer.id}' needs the {layer.kind} module, which is not installed`)
		return
	end
	local late = Choreo.own(layer, self.clock.time) - layer.start
	if layer.opens and self.deps.ground then
		self.deps.ground().open(self, layer)
	end
	self:carry()
	local old = self.active[layer.id]
	if old then -- a loop came round again: let the previous pass finish its tail
		self.active[layer.id] = nil
		self:linger(old)
	end
	local live = { layer = layer, scope = Scope.new(), object = {} }
	if (layer.binding or layer.kind ~= "post") and not self:frame(layer, live) then
		return -- an optional binding that was not supplied
	end
	if layer.to and not self.bindings:get(layer.to) then
		return
	end
	local ok, result = pcall(kind, self, layer, live, math.max(0, late))
	if not ok then
		live.scope:clean()
		self:warn(`layer '{layer.id}' could not start: {result}`)
		return
	end
	live.object = result or {}
	self.active[layer.id] = live
	self:sort()
end

function Cast:sort()
	local order = {}
	for _, layer in self.plan.layers do
		if self.active[layer.id] then
			table.insert(order, self.active[layer.id])
		end
	end
	self.order = order
end

function Cast:linger(live: any)
	if live.object.stop then
		live.object.stop()
	end
	local layer = live.layer
	if EMITTERS[layer.kind] then
		live.expire = self.real + (layer.trail or layer.lifetime[2])
		table.insert(self.lingering, live)
	else
		live.scope:clean()
	end
end

function Cast:close(id: string)
	local live = self.active[id]
	if live then
		self.active[id] = nil
		self:sort()
		live.scope:clean()
	end
end

-- Advance by dt seconds of real time. The scheduler calls this once per frame.
function Cast:advance(dt: number)
	if self.paused or self.scope.dead or self.Status == "ready" then
		return
	end
	self.real += dt
	local verdict, who = self.bindings:step(self.deps.host.now())
	if verdict == "cancel" then
		self:warn(`'{who}' went away, so the effect was cancelled`)
		self:finish("cancelled")
		return
	elseif verdict == "fade" and self.Status == "playing" then
		self:Stop(0.25)
	end
	local start = self.options.startServerTime
	local step = dt * self.rate
	if start and self.Status == "playing" and not self.plan.loop then
		-- Small, bounded corrections toward the shared clock; never backwards.
		local want = self.deps.host.serverNow() - start - (self.clock.time + step)
		step += math.clamp(want, -step * 0.5, step * 0.5)
	end
	self:run(function(emit)
		self.clock:advance(step, emit)
	end)
	self:update(step)
	if self.scope.dead then
		return
	end
	if self.Status == "stopping" then
		self.alpha = if self.fade > 0 then math.clamp(1 - (self.real - self.stopped) / self.fade, 0, 1) else 0
		if self.real >= self.stopEnds then
			self:finish("stopped")
		end
	elseif self.clock:done() then
		self:finish("completed")
	end
end

function Cast:update(dt: number)
	local t = self.clock.time
	self:carry()
	for _, live in self.order do
		local fn = live.object.update
		local at, held = Choreo.own(live.layer, t)
		if held ~= (live.held or false) then
			live.held = held
			if live.object.hold then -- particles already in the air stop, and go on from where they stood
				live.object.hold(held)
			end
		end
		if fn and (not held or self.Status == "stopping") then
			local ok, err = pcall(fn, at, dt)
			if not ok then
				live.object = {}
				self:warn(`layer '{live.layer.id}' stopped: {err}`)
				self:close(live.layer.id)
			end
		end
	end
	for i = #self.lingering, 1, -1 do
		if self.real >= self.lingering[i].expire then
			local old: any = table.remove(self.lingering, i)
			old.scope:clean()
		end
	end
end

-- Motion layers write joints between animation and physics.
function Cast:rig(dt: number)
	if self.scope.dead or self.paused then
		return
	end
	for _, shared in self.shared do
		if shared.rig then
			shared.rig(self.clock.time, dt * self.rate)
		end
	end
end

-- Ends emission now, fades continuous visuals over `fade` seconds and lets existing particles live out a bounded tail.
function Cast:Stop(fade: number?)
	if self.Status == "ready" then
		self:finish("cancelled")
		return
	elseif self.Status ~= "playing" then
		return
	end
	self.Status = "stopping"
	self.stopped, self.fade = self.real, math.clamp(fade or 0.2, 0, MAX_TAIL)
	local tail = self.fade
	for _, live in self.order do
		if live.object.stop then
			live.object.stop()
		end
		local layer = live.layer
		if EMITTERS[layer.kind] then
			tail = math.max(tail, math.min(MAX_TAIL, layer.trail or layer.lifetime[2]))
		end
	end
	self.stopEnds = self.real + tail
	if self.camera then
		self.camera:release(self.fade)
	end
end

-- Removes everything immediately. Safe to call at any time, any number of times.
function Cast:Cancel()
	self:finish("cancelled")
end

-- Lets a looping effect continue past its loop into its ending.
function Cast:Release()
	self.clock.released = true
end

-- Returns the camera to the player while the world effect carries on.
function Cast:ReleaseCamera(blend: number?)
	if self.camera then
		self.camera:release(blend or 0.25)
	end
end

-- An outside cue, such as an animation marker, says "this moment is now". Whichever of the cue and the clock comes first
-- fires the marker; the other is ignored.
function Cast:Cue(marker: string): boolean
	if self.Status ~= "playing" or self.clock:fired("marker", marker) then
		return false
	end
	for _, m in self.plan.markers do
		if m.id == marker then
			if m.t > self.clock.time then
				self:run(function(emit)
					self.clock:advance(m.t - self.clock.time, emit)
				end)
				self:update(0)
			end
			return true
		end
	end
	return false
end

function Cast:Wait(): string
	if self.Reason then
		return self.Reason
	end
	local thread = coroutine.running()
	self.Finished:Once(function(reason)
		task.spawn(thread, reason)
	end)
	return coroutine.yield()
end

function Cast:IsActive(): boolean
	return self.Status == "playing" or self.Status == "stopping"
end

function Cast:finish(reason: string)
	if self.scope.dead then
		return
	end
	self.Status = if reason == "completed" or reason == "stopped" then "finished" else reason
	self.Reason = reason
	for _, live in self.active do
		live.scope:clean()
	end
	for _, live in self.lingering do
		live.scope:clean()
	end
	self.active, self.order, self.lingering, self.shared = {}, {}, {}, {}
	self.scope:clean()
	self.deps.detach(self)
	self.Finished:fire(reason)
	self.Marker:clear()
end

-- Helpers for layer modules -------------------------------------------------------------------------------------------
-- One invisible part holds every attachment of a cast. It never rotates, so an attachment's CFrame is just an offset.
function Cast:anchor(): any
	local part = self.anchorPart
	if not part then
		local home = self.bindings:get(nil) or CFrame.identity
		part =
			Native.make("Part", { Name = "Anchor", Size = Vector3.one * 0.05, Transparency = 1, CFrame = CFrame.new(home.Position) }, nil)
		Native.ghost(part)
		part.Parent = self:folder()
		self.anchorPart, self.origin = part, home.Position
	end
	return part
end

function Cast:folder(): Instance
	if not self.root then
		self.root = self.scope:add(Native.make("Folder", { Name = `{self.Effect}#{self.Id}` }, self.deps.root()))
	end
	return self.root
end

function Cast:place(attachment: any, pose: CFrame)
	attachment.CFrame = pose - self.origin
end

function Cast:target(layer: any, frame: CFrame): Vector3
	if layer.to then
		local pose = self.bindings:get(layer.to)
		return if pose then pose.Position else frame.Position
	end
	local o = layer.toOffset
	return frame * Vector3.new(o[1], o[2], o[3])
end

-- { id, content, flipbook, standIn } for this tier, or nil when there is nothing to draw with.
function Cast:image(asset: string?): any
	return if asset then self.deps.art(self.def, asset, self.Quality) else nil
end

-- Brightness multiplier for layers marked as flashes when the player asked for calmer visuals.
function Cast:calm(layer: any): number
	return if layer.flash and self.deps.reducedFlash() then 0.35 else 1
end

function Cast:tint(layer: any): Color3?
	local c = self.options.colors and self.options.colors[layer.id]
	return if typeof(c) == "Color3" then c else nil
end

function Cast:color(layer: any, curve: any, t: number): Color3
	local r, g, b = Curve.sample3(curve, t)
	return self:tint(layer) or Color3.new(math.clamp(r, 0, 1), math.clamp(g, 0, 1), math.clamp(b, 0, 1))
end

return Cast
