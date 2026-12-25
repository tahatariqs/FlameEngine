--!strict
-- An engine out of steady recordings at several speeds, each for pulling and for coasting. The two nearest speeds are blended and
-- bent a little to meet, so no recording is ever stretched far from how it was made.
local Voices = require(script.Parent.Voices)

local Engine = {}
Engine.__index = Engine
local running: { [any]: boolean } = {}

function Engine.new(def: any, at: any): any
	local self: any = setmetatable({
		def = def,
		at = at,
		rpm = def.rpm[1],
		load = 0,
		speed = 0,
		slip = 0,
		want = { rpm = def.rpm[1], load = 0, speed = 0, slip = 0 },
		gear = 1,
		voices = {},
		volume = 1,
		cut = 0,
		sleep = 0,
		cool = 0,
	}, Engine)
	for i, id in def.pull do
		self.voices[i] = {
			Voices.play(id, at, { loop = true, volume = 0, held = true }),
			Voices.play(def.coast[i], at, { loop = true, volume = 0, held = true }),
		}
	end
	self.wind = def.wind and Voices.play(def.wind, at, { loop = true, volume = 0, held = true })
	self.road = def.road and Voices.play(def.road, at, { loop = true, volume = 0, held = true })
	self.skid = def.skid and Voices.play(def.skid, at, { loop = true, volume = 0, held = true })
	self.boost = def.nitroLoop and Voices.play(def.nitroLoop, at, { loop = true, volume = 0, held = true })
	self.push = 0
	running[self] = true
	return self
end

-- rpm, throttle 0 to 1, speed in studs a second, slip 0 to 1. Call it every frame, or whenever something changed.
function Engine.set(self: any, rpm: number?, throttle: number?, speed: number?, slip: number?)
	local w = self.want
	w.rpm, w.load, w.speed, w.slip = rpm or w.rpm, throttle or w.load, speed or w.speed, slip or w.slip
end

-- For games without a gearbox of their own: speed in, believable revs and gear changes out.
function Engine.drive(self: any, speed: number, throttle: number, top: number, slip: number?)
	local d, gears = self.def, self.def.gears or 5
	local u = math.clamp(math.abs(speed) / math.max(top, 1), 0, 1)
	local function first(g: number): number
		return ((g - 1) / gears) ^ 1.25
	end
	local gear = self.gear
	if gear < gears and u > first(gear + 1) + 0.015 then
		gear += 1
	elseif gear > 1 and u < first(gear) - 0.03 then
		gear -= 1
	end
	if gear ~= self.gear then
		self:shift(gear > self.gear)
		self.gear = gear
	end
	local a, b = first(gear), first(gear + 1)
	local low = if gear == 1 then 0 else 0.42
	local idle, red = d.rpm[1], d.rpm[#d.rpm]
	self:set(idle + (red - idle) * math.clamp(low + (1 - low) * (u - a) / math.max(b - a, 0.01), 0, 1), throttle, math.abs(speed), slip)
end

function Engine.shift(self: any, up: boolean?)
	self.cut = 0.13 -- the throttle closes for a moment
	if self.def.shift then
		Voices.play(self.def.shift, self.at, { volume = if up == false then 0.6 else 1 })
	end
end

-- Turns the key: the starter motor, then the engine is there. Without it the engine simply runs.
function Engine.start(self: any)
	if self.def.start then
		local v = Voices.play(self.def.start, self.at)
		self.sleep = if v then v.lead.seconds * 0.8 else 0
	end
end

-- Call it with true when the nitro starts and with false when it ends.
function Engine.nitro(self: any, on: boolean)
	if on and not self.burning and self.def.nitro then
		Voices.play(self.def.nitro, self.at)
	end
	self.burning = on
end

local function set(v: any, volume: number, pitch: number)
	if v then
		v:setVolume(volume)
		v:rest(volume < 0.003)
		v:setPitch(math.clamp(pitch, 0.5, 2))
	end
end

function Engine.step(self: any, dt: number)
	local w = self.want
	self.cut = math.max(0, self.cut - dt)
	local load = if self.cut > 0 then 0 else w.load
	self.sleep, self.cool = math.max(0, self.sleep - dt), math.max(0, self.cool - dt)
	self.rpm += (w.rpm - self.rpm) * (1 - math.exp(-dt / (if w.rpm > self.rpm then 0.09 else 0.13)))
	self.load += (load - self.load) * (1 - math.exp(-dt / 0.05))
	self.speed += (w.speed - self.speed) * (1 - math.exp(-dt / 0.15))
	self.slip += (w.slip - self.slip) * (1 - math.exp(-dt / 0.06))
	local rpm = self.def.rpm
	local awake = 1 - math.clamp(self.sleep / 0.5, 0, 1)
	if self.load > 0.75 then
		self.hot = true
	elseif self.load < 0.2 and self.hot then -- off the throttle at high revs: what is left burns in the pipe
		self.hot = false
		if self.def.backfire and self.cut <= 0 and self.cool <= 0 and self.rpm > rpm[#rpm] * 0.62 then
			self.cool = 1.6
			Voices.play(self.def.backfire, self.at)
		end
	end
	self.push += ((if self.burning then 1 else 0) - self.push) * (1 - math.exp(-dt / (if self.burning then 0.5 else 0.12)))
	set(self.boost, self.volume * self.push, 1)
	local r = math.clamp(self.rpm, rpm[1], rpm[#rpm])
	for i, pair in self.voices do
		local g = 0
		if i > 1 and r >= rpm[i - 1] and r < rpm[i] then
			g = math.sin(math.pi / 2 * math.log(r / rpm[i - 1]) / math.log(rpm[i] / rpm[i - 1]))
		elseif i < #rpm and r >= rpm[i] and r < rpm[i + 1] then
			g = math.cos(math.pi / 2 * math.log(r / rpm[i]) / math.log(rpm[i + 1] / rpm[i]))
		elseif r == rpm[i] then
			g = 1
		end
		g *= self.volume * awake * (0.55 + 0.45 * (r - rpm[1]) / (rpm[#rpm] - rpm[1]))
		set(pair[1], g * math.sqrt(self.load), r / rpm[i])
		set(pair[2], g * math.sqrt(1 - self.load) * 0.8, r / rpm[i])
	end
	local fast = math.clamp(self.speed / (self.def.fast or 120), 0, 1.3)
	set(self.wind, self.volume * fast ^ 1.6, 0.8 + 0.5 * fast)
	set(self.road, self.volume * fast ^ 0.8 * 0.7, 0.6 + 0.7 * fast)
	set(self.skid, self.volume * math.clamp(self.slip * 1.3 - 0.2, 0, 1), 0.85 + 0.25 * fast)
end

function Engine.stop(self: any, fade: number?)
	running[self] = nil
	for _, pair in self.voices do
		for _, v in pair do
			v:stop(fade or 0.3)
		end
	end
	for _, v in { self.wind or false, self.road or false, self.skid or false, self.boost or false } do
		if v then
			(v :: any):stop(fade or 0.3)
		end
	end
end

function Engine.stepAll(dt: number)
	for e in running do
		e:step(dt)
	end
end

function Engine.reset()
	for e in table.clone(running) do
		e:stop(0)
	end
end

return Engine
