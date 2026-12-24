--!strict
-- Owns everything a cast creates. Cleaning twice is safe, and one failing cleanup never blocks the rest.
local Scope = {}
Scope.__index = Scope

export type Scope = typeof(setmetatable({} :: { items: { any }, dead: boolean, live: { count: number } }, Scope))

local live = { count = 0 }
Scope.live = live

local function release(item: any)
	if typeof(item) == "Instance" then
		item:Destroy()
	elseif type(item) == "function" then
		item()
	elseif type(item) == "table" and item.Disconnect then
		item:Disconnect()
	elseif type(item) == "table" and item.clean then
		item:clean()
	else
		(item :: any):Disconnect() -- RBXScriptConnection
	end
end

function Scope.new(): Scope
	return setmetatable({ items = {}, dead = false, live = live }, Scope)
end

function Scope.add<T>(self: Scope, item: T): T
	if self.dead then -- something arrived after cancellation; do not let it live on
		release(item)
		return item
	end
	table.insert(self.items, item)
	live.count += 1
	return item
end

function Scope.clean(self: Scope)
	if self.dead then
		return
	end
	self.dead = true
	local items = self.items
	self.items = {}
	live.count -= #items
	for i = #items, 1, -1 do
		local ok, err = pcall(function()
			release(items[i])
		end)
		if not ok then
			warn("[Flame] cleanup problem: " .. tostring(err))
		end
	end
end

return Scope
