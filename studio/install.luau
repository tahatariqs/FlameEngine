-- Installs a Flame package into the open Studio place, or removes one, as a single undoable step.
-- `PACKAGE` is filled in by `flame install --studio`. Returns JSON. Nothing changes unless every check passes.
local ChangeHistoryService = game:GetService("ChangeHistoryService")
local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local function sum(text: string): string
	local a, b = 1, 0
	for i = 1, #text do
		a = (a + string.byte(text, i)) % 65521
		b = (b + a) % 65521
	end
	return string.format("%08x", b * 65536 + a)
end
local function answer(status: string, data: any): string
	data.status = status
	return HttpService:JSONEncode(data)
end

if RunService:IsRunning() then
	return answer("failed", { reason = "A playtest is running. Stop it first; changes made during a playtest are lost." })
end
if PACKAGE.placeId and game.PlaceId ~= PACKAGE.placeId then
	return answer("failed", { reason = `This is place {game.PlaceId}, not {PACKAGE.placeId}. Nothing was changed.` })
end

-- What is there now. Only things carrying a Flame mark count as ours.
local function at(path: string): Instance?
	local node: Instance? = ReplicatedStorage
	for name in string.gmatch(path, "[^/]+") do
		node = node and node:FindFirstChild(name)
	end
	return node
end
local conflicts, plan = {}, {}
for _, top in { "Flame", "FlameEffects" } do
	local found = at(top)
	if found and not found:GetAttribute("FlameSum") then
		table.insert(
			conflicts,
			`ReplicatedStorage.{top} already exists and was not installed by this tool. It may belong to your game or to Rojo.`
		)
	end
end
local wanted = {}
for _, m in PACKAGE.modules do
	wanted[m.path] = true
	local now: any = at(m.path)
	local fresh = sum(m.source)
	if not now then
		table.insert(plan, { kind = "add", m = m, sum = fresh })
	elseif now.ClassName ~= m.class then
		table.insert(conflicts, `{m.path} is a {now.ClassName}, not a {m.class}.`)
	else
		local current = if m.class == "ModuleScript" then sum(now.Source) else fresh
		if current == fresh then
			if now:GetAttribute("FlameSum") ~= fresh then
				table.insert(plan, { kind = "mark", m = m, sum = fresh, now = now })
			end
		elseif current == now:GetAttribute("FlameSum") then
			table.insert(plan, { kind = "update", m = m, sum = fresh, now = now })
		else
			table.insert(conflicts, `{m.path} was edited in Studio. Move your change out, or undo it, then try again.`)
		end
	end
end
-- Modules of ours that the new package no longer has.
if PACKAGE.removing then
	local top = at("FlameEffects")
	if not (top and top:FindFirstChild(PACKAGE.removing)) then
		return answer("ok", { changed = 0, note = `{PACKAGE.removing} is not installed here.` })
	end
	if #top:GetChildren() == 1 then -- the last effect takes the shared runtime with it
		PACKAGE.sweep = { "Flame", "FlameEffects" }
	end
end
local owned = {}
for _, root in PACKAGE.sweep do
	local top = at(root)
	if top then
		for _, d in top:GetDescendants() do
			table.insert(owned, d)
		end
		table.insert(owned, top)
	end
end
for _, d in owned do
	local path, node = d.Name, d.Parent
	while node and node ~= ReplicatedStorage do
		path, node = node.Name .. "/" .. path, node.Parent
	end
	if not wanted[path] then
		local mark = d:GetAttribute("FlameSum")
		if not mark then
			table.insert(conflicts, `{path} is inside the package but is not ours. Move it out first.`)
		elseif d:IsA("ModuleScript") and sum((d :: any).Source) ~= mark then
			table.insert(conflicts, `{path} was edited in Studio. Move your change out, or undo it, then try again.`)
		else
			table.insert(plan, { kind = "remove", now = d, m = { path = path } })
		end
	end
end
if #conflicts > 0 then
	return answer("conflict", { conflicts = conflicts })
end
if #plan == 0 then
	return answer("ok", { changed = 0, note = "Already installed; nothing changed." })
end

local recording = ChangeHistoryService:TryBeginRecording("Flame: " .. PACKAGE.title)
local undo: { () -> () } = {}
local ok, err = pcall(function()
	for i, p in plan do
		if PACKAGE.failAfter and i > PACKAGE.failAfter then
			error("injected failure")
		end
		if p.kind == "add" then
			local parentPath = string.match(p.m.path, "^(.*)/[^/]+$")
			local parent = if parentPath then at(parentPath) else ReplicatedStorage
			local inst: any = Instance.new(p.m.class)
			inst.Name = string.match(p.m.path, "[^/]+$")
			if p.m.class == "ModuleScript" then
				inst.Source = p.m.source
			end
			inst:SetAttribute("FlameSum", p.sum)
			inst.Parent = parent
			table.insert(undo, function()
				inst.Parent = nil
			end)
		elseif p.kind == "remove" then
			local parent = p.now.Parent
			p.now.Parent = nil
			table.insert(undo, function()
				p.now.Parent = parent
			end)
		else
			local source, mark = if p.m.class == "ModuleScript" then p.now.Source else nil, p.now:GetAttribute("FlameSum")
			table.insert(undo, function()
				if source then
					p.now.Source = source
				end
				p.now:SetAttribute("FlameSum", mark)
			end)
			if source then
				p.now.Source = p.m.source
			end
			p.now:SetAttribute("FlameSum", p.sum)
		end
	end
	local top = at("FlameEffects")
	if top then
		for key, value in PACKAGE.receipt do
			local before = top:GetAttribute(key)
			top:SetAttribute(key, if value == "" then nil else value)
			table.insert(undo, function()
				top:SetAttribute(key, before)
			end)
		end
	end
end)
if not ok then
	for i = #undo, 1, -1 do
		undo[i]()
	end
end
if recording then
	ChangeHistoryService:FinishRecording(
		recording,
		if ok then Enum.FinishRecordingOperation.Commit else Enum.FinishRecordingOperation.Cancel
	)
end
if not ok then
	return answer("failed", { reason = tostring(err), restored = true })
end
local counts = { add = 0, update = 0, mark = 0, remove = 0 }
for _, p in plan do
	counts[p.kind] += 1
end
return answer("ok", { changed = #plan, counts = counts, undo = recording ~= nil, place = game.PlaceId })
