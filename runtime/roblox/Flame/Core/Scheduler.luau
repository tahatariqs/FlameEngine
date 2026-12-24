-- One frame loop for every active cast. It disconnects itself when nothing is playing.
local Host = require(script.Parent.Host)

local Scheduler = { casts = {}, listeners = {} }
local stop: (() -> ())?
local last = 0

local function order(): { any }
	local list = {}
	for cast in Scheduler.casts do
		table.insert(list, cast)
	end
	table.sort(list, function(a, b)
		return a.Id < b.Id
	end)
	return list
end

function Scheduler.render()
	local now = Host.now()
	local dt = math.max(0, now - last)
	last = now
	for _, cast in order() do
		cast:advance(dt)
	end
	for _, fn in Scheduler.listeners do
		fn(dt)
	end
	if next(Scheduler.casts) == nil and stop then
		stop()
		stop = nil
	end
end

local rigLast = 0
function Scheduler.rig()
	local now = Host.now()
	local dt = math.clamp(now - rigLast, 0, 0.25)
	rigLast = now
	for _, cast in order() do
		cast:rig(dt)
	end
end

function Scheduler.add(cast: any)
	Scheduler.casts[cast] = true
	if not stop then
		last = Host.now()
		rigLast = last
		stop = Host.connect(Scheduler.render, Scheduler.rig)
	end
end

function Scheduler.remove(cast: any)
	Scheduler.casts[cast] = nil
end

function Scheduler.running(): boolean
	return stop ~= nil
end

function Scheduler.count(): number
	local n = 0
	for _ in Scheduler.casts do
		n += 1
	end
	return n
end

return Scheduler
