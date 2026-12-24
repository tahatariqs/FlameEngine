--!strict
local Signal = {}
Signal.__index = Signal

type Listener = { fn: ((...any) -> ())?, once: boolean }
export type Connection = { Connected: boolean, Disconnect: (Connection) -> () }
export type Signal = typeof(setmetatable({} :: { list: { Listener } }, Signal))

function Signal.new(): Signal
	return setmetatable({ list = {} }, Signal)
end

local function connect(self: Signal, fn: (...any) -> (), once: boolean): Connection
	local entry: Listener = { fn = fn, once = once }
	table.insert(self.list, entry)
	local connection: Connection
	connection = {
		Connected = true,
		Disconnect = function()
			connection.Connected = false
			entry.fn = nil
			local at = table.find(self.list, entry)
			if at then
				table.remove(self.list, at)
			end
		end,
	}
	return connection
end

function Signal.Connect(self: Signal, fn: (...any) -> ()): Connection
	return connect(self, fn, false)
end

function Signal.Once(self: Signal, fn: (...any) -> ()): Connection
	return connect(self, fn, true)
end

-- Listeners run in their own thread, so a slow or failing listener cannot stall or break a cast.
function Signal.fire(self: Signal, ...: any)
	for _, entry in table.clone(self.list) do
		local fn = entry.fn
		if fn then
			if entry.once then
				entry.fn = nil
				local at = table.find(self.list, entry)
				if at then
					table.remove(self.list, at)
				end
			end
			task.spawn(fn, ...)
		end
	end
end

function Signal.clear(self: Signal)
	table.clear(self.list)
end

return Signal
