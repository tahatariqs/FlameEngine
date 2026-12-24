--!strict
-- The scene clock. Twin of src/flame/timeline.py Clock.
-- begin(t) dispatches everything due at entry. advance(dt) handles (previous, now]. Each discrete event fires once per
-- loop pass, and a start whose layer already ended is skipped instead of played late.
export type Event = { t: number, k: string, id: string, p: number, x: number }
export type Emit = (event: Event, skipped: boolean, iteration: number) -> ()

local Clock = {}
Clock.__index = Clock

local EPS = 1e-9

export type Clock = typeof(setmetatable(
	{} :: {
		events: { Event },
		duration: number,
		loop: { from: number, to: number }?,
		time: number,
		iteration: number,
		released: boolean,
		seen: { [string]: number },
	},
	Clock
))

function Clock.new(events: { Event }, duration: number, loop: { from: number, to: number }?): Clock
	return setmetatable({ events = events, duration = duration, loop = loop, time = 0, iteration = 0, released = false, seen = {} }, Clock)
end

function Clock.collect(self: Clock, lo: number, hi: number, now: number, includeLo: boolean, includeHi: boolean, emit: Emit)
	for _, e in self.events do
		local t = e.t
		if t > hi then
			break -- events are sorted by time
		end
		if (t > lo or (includeLo and t == lo)) and (t < hi or includeHi) then
			local key = e.k .. "\0" .. e.id
			if self.seen[key] ~= self.iteration then
				self.seen[key] = self.iteration
				emit(e, e.k == "start" and e.x <= now - EPS, self.iteration)
			end
		end
	end
end

function Clock.begin(self: Clock, at: number, emit: Emit)
	local now = at
	local loop = self.loop
	if loop and at >= loop.to then
		local span = loop.to - loop.from
		self.iteration = (at - loop.from) // span
		now = loop.from + (at - loop.from) % span
	end
	self:collect(-math.huge, now, now, false, true, emit)
	self.time = now
end

function Clock.advance(self: Clock, dt: number, emit: Emit)
	local target = self.time + math.max(0, dt)
	local loop = self.loop
	if loop and not self.released and target >= loop.to and self.time < loop.to then
		local span = loop.to - loop.from
		self:collect(self.time, loop.to, loop.to, false, false, emit)
		local laps = (target - loop.from) // span
		local now = target - laps * span
		self.iteration += laps
		self:collect(loop.from, now, now, true, true, emit)
		self.time = now
		return
	end
	self:collect(self.time, target, target, false, true, emit)
	self.time = target
end

-- True once this marker has fired in the current loop pass.
function Clock.fired(self: Clock, kind: string, id: string): boolean
	return self.seen[kind .. "\0" .. id] == self.iteration
end

function Clock.done(self: Clock): boolean
	return self.time >= self.duration - EPS and (self.loop == nil or self.released)
end

return Clock
