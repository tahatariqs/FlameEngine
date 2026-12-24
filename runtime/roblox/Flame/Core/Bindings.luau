-- Turns what the game supplied (a CFrame, Attachment, part, model, tool or function) into a pose each frame, and decides
-- what happens when it goes missing.
local Bindings = {}
Bindings.__index = Bindings

local GRACE = 1.0 -- how long a reference may be absent (streaming, respawn) before its policy applies

local function find(model: Instance, name: string): Instance?
	return model:FindFirstChild(name, true)
end

-- CFrame of any supported value, or nil when it is not there right now.
function Bindings.read(value: any, part: string?): CFrame?
	local kind = typeof(value)
	if kind == "function" then
		return Bindings.read(value(), part)
	elseif kind == "CFrame" then
		return value
	elseif kind == "Vector3" then
		return CFrame.new(value)
	elseif kind ~= "Instance" then
		return nil
	end
	if value:IsA("Player") then
		value = value.Character
	elseif value:IsA("Humanoid") then
		value = value.Parent
	end
	if not value or not value:IsDescendantOf(game) then
		return nil
	end
	if part and not value:IsA("Attachment") then
		local inner = find(value, part)
		if inner then
			return Bindings.read(inner)
		end
	end
	if value:IsA("Bone") then
		return value.TransformedWorldCFrame
	elseif value:IsA("Attachment") then
		return value.WorldCFrame
	elseif value:IsA("BasePart") or value:IsA("Camera") then
		return value.CFrame
	elseif value:IsA("Tool") or value:IsA("Accessory") then
		local handle = value:FindFirstChild("Handle")
		return handle and handle.CFrame
	elseif value:IsA("Model") then
		return value:GetPivot()
	end
	return nil
end

-- The character model behind a binding, for motion layers.
function Bindings.model(value: any): Instance?
	if typeof(value) == "function" then
		value = value()
	end
	if typeof(value) ~= "Instance" then
		return nil
	end
	if value:IsA("Player") then
		return value.Character
	elseif value:IsA("Humanoid") then
		return value.Parent
	end
	return if value:IsA("Model") then value else value:FindFirstAncestorOfClass("Model")
end

function Bindings.new(specs: { any }, values: { [string]: any }, anchor: string?)
	local self = setmetatable({ specs = {}, values = values, pose = {}, since = {}, drive = {}, anchor = anchor }, Bindings)
	for _, s in specs do
		self.specs[s.id] = s
	end
	return self
end

-- Error text when a required binding is not usable at the start.
function Bindings:check(): string?
	for id in self.values do
		if not self.specs[id] then
			local known = {}
			for name in self.specs do
				table.insert(known, name)
			end
			table.sort(known)
			return `there is no binding '{id}' (this effect has: {table.concat(known, ", ")})`
		end
	end
	for id, s in self.specs do
		if s.required and Bindings.read(self.values[id], s.part) == nil and s.onMissing ~= "fallback" then
			return `the required binding '{id}' was not supplied or is not in the game`
		end
	end
	return nil
end

-- Refresh every pose. Returns "cancel" or "fade" when a missing reference demands it.
function Bindings:step(now: number): (string?, string?)
	local verdict, who
	for id, s in self.specs do
		local value = self.values[id]
		if s.follow == "once" and self.pose[id] then
			continue
		end
		local pose = if value ~= nil then Bindings.read(value, s.part) else nil
		if pose and pose.X == pose.X and pose.Y == pose.Y and pose.Z == pose.Z then
			self.since[id] = nil
			local drive = self.drive[id]
			self.pose[id] = if drive then drive(pose) else pose
			continue
		end
		if s.onMissing == "fallback" and not self.pose[id] then
			local home = self.anchor and self.anchor ~= id and self.pose[self.anchor] or CFrame.identity
			self.pose[id] = home * CFrame.new(s.fallback[1], s.fallback[2], s.fallback[3])
		end
		if value == nil or (s.onMissing ~= "cancel" and s.onMissing ~= "fade") then
			continue -- optional and never supplied, or holding the last good pose
		end
		local since = self.since[id] or now
		self.since[id] = since
		-- A destroyed Instance will not come back. A function may start answering again.
		local gone = typeof(value) == "Instance" and not value:IsDescendantOf(game)
		if gone or now - since >= GRACE then
			if verdict ~= "cancel" then
				verdict, who = s.onMissing, id
			end
		end
	end
	return verdict, who
end

function Bindings:get(id: string?): CFrame?
	return self.pose[id or self.anchor]
end

return Bindings
