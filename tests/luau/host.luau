-- A simulated Roblox client for headless tests. It runs the unmodified runtime against Lune's real Instance and datatype
-- implementation (built from Roblox's own reflection data), so a misspelled class or property fails here.
-- It is NOT Studio: nothing is rendered, and engine behaviour such as particles, physics and beams is only recorded.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local Instance = roblox.Instance
local Host = {}

local function signal()
	local s = { list = {} }
	function s.Connect(_, fn)
		local c = { fn = fn, Connected = true }
		function c.Disconnect()
			c.Connected = false
			local at = table.find(s.list, c)
			if at then
				table.remove(s.list, at)
			end
		end
		table.insert(s.list, c)
		return c
	end
	function s.Once(self, fn)
		local c
		c = s.Connect(self, function(...)
			c.Disconnect()
			fn(...)
		end)
		return c
	end
	function s.fire(...)
		for _, c in table.clone(s.list) do
			c.fn(...)
		end
	end
	return s
end
Host.signal = signal

-- Per-instance storage for things Lune does not model.
local side = setmetatable({}, { __mode = "k" })
local function slot(inst, name, make)
	local key = inst
	local t = side[key]
	if not t then
		t = {}
		side[key] = t
	end
	if t[name] == nil then
		t[name] = make()
	end
	return t[name]
end

local current
local installed = false
local function implement()
	if installed then
		return
	end
	installed = true
	local P, M = roblox.implementProperty, roblox.implementMethod
	for _, name in { "ChildAdded", "ChildRemoved", "AncestryChanged", "Destroying" } do
		P("Instance", name, function(i)
			return slot(i, name, signal)
		end, function() end)
	end
	for _, name in { "Heartbeat", "PreSimulation", "PreRender", "Stepped", "RenderStepped" } do
		P("RunService", name, function()
			return current.signals[name]
		end, function() end)
	end
	M("RunService", "IsClient", function()
		return current.client
	end)
	M("RunService", "IsServer", function()
		return not current.client
	end)
	M("RunService", "IsRunning", function()
		return true
	end)
	M("RunService", "BindToRenderStep", function(_, name, priority, fn)
		assert(not current.steps[name], "render step bound twice")
		current.steps[name] = { priority = priority, fn = fn }
	end)
	M("RunService", "UnbindFromRenderStep", function(_, name)
		current.steps[name] = nil
	end)
	M("ParticleEmitter", "Emit", function(e, n)
		assert(e.Parent, "emitted before it was parented")
		table.insert(current.emits, { time = current.time, name = e.Name, count = n, emitter = e })
	end)
	M("ParticleEmitter", "Clear", function() end)
	M("Lighting", "GetSunDirection", function()
		return roblox.Vector3.new(0.36, 0.8, 0.48)
	end)
	M("Lighting", "GetMoonDirection", function()
		return roblox.Vector3.new(-0.36, 0.8, -0.48)
	end)
	M("Beam", "SetTextureOffset", function(b, x)
		assert(x == x, "texture offset is not a number")
		slot(b, "offset", function()
			return {}
		end)[1] = x
	end)
	P("Beam", "TextureContent", function(b)
		return slot(b, "content", function()
			return {}
		end)[1]
	end, function(b, v)
		slot(b, "content", function()
			return {}
		end)[1] = v
	end)
	M("Workspace", "BulkMoveTo", function(_, parts, frames)
		assert(#parts == #frames, "BulkMoveTo needs one CFrame per part")
		for i, p in parts do
			local f = frames[i]
			assert(f.X == f.X, "a part was given a NaN position")
			p.CFrame = f
		end
	end)
	M("Workspace", "GetServerTimeNow", function()
		return 1e6 + current.time
	end)
	M("Workspace", "Raycast", function(_, from, direction, params)
		return current.raycast and current.raycast(from, direction, params)
	end)
	M("CollectionService", "GetTagged", function(_, tag)
		local out = {}
		for _, d in current.workspace:GetDescendants() do
			if d:HasTag(tag) then
				table.insert(out, d)
			end
		end
		return out
	end)
	for _, name in { "GetInstanceAddedSignal", "GetInstanceRemovedSignal" } do
		M("CollectionService", name, function(_, tag)
			current.tags[name .. tag] = current.tags[name .. tag] or signal()
			return current.tags[name .. tag]
		end)
	end
	M("PVInstance", "GetPivot", function(m)
		if m:IsA("BasePart") then
			return m.CFrame
		end
		return slot(m, "pivot", function()
			return {}
		end)[1] or (m.PrimaryPart and m.PrimaryPart.CFrame) or roblox.CFrame.new()
	end)
	M("PVInstance", "PivotTo", function(m, cf)
		if m:IsA("BasePart") then
			m.CFrame = cf
			return
		end
		local old = m:GetPivot()
		for _, p in m:GetDescendants() do
			if p:IsA("BasePart") then
				p.CFrame = cf * old:ToObjectSpace(p.CFrame)
			end
		end
		slot(m, "pivot", function()
			return {}
		end)[1] = cf
	end)
	M("Players", "GetPlayers", function()
		return current.players
	end)
	P("Players", "LocalPlayer", function()
		return current.player
	end, function() end)
	for _, name in { "PlayerAdded", "PlayerRemoving" } do
		P("Players", name, function(p)
			return slot(p, name, signal)
		end, function() end)
	end
	P("Player", "Character", function(p)
		return slot(p, "character", function()
			return {}
		end)[1]
	end, function(p, v)
		slot(p, "character", function()
			return {}
		end)[1] = v
	end)
	M("ContentProvider", "PreloadAsync", function(_, list, fn)
		current.preload(list, fn)
	end)
	-- Editable meshes: ids are deliberately noncontiguous, as in Roblox.
	M("AssetService", "CreateEditableMesh", function()
		if not current.editable then
			return nil
		end
		local m = { next = 7, live = true, positions = {}, uvs = {}, faces = 0 }
		local function id(self)
			self.next += 3
			return self.next
		end
		function m.AddVertex(self, v)
			assert(typeof(v) == "Vector3" and v.X == v.X)
			local i = id(self)
			self.positions[i] = v
			return i
		end
		m.AddNormal, m.AddUV = id, id
		function m.AddColor(self, color, alpha)
			assert(typeof(color) == "Color3" and alpha >= 0 and alpha <= 1, "a colour and how solid it is")
			return id(self)
		end
		function m.SetFaceColors(_, _, ids)
			assert(#ids == 3)
		end
		function m.AddTriangle(self, a, b, c)
			assert(self.positions[a] and self.positions[b] and self.positions[c], "triangle uses an unknown vertex")
			assert(a ~= b and b ~= c and a ~= c, "degenerate triangle")
			self.faces += 1
			return id(self)
		end
		function m.SetFaceNormals(_, _, ids)
			assert(#ids == 3)
		end
		function m.SetFaceUVs(_, _, ids)
			assert(#ids == 3)
		end
		function m.SetFaceColors(_, _, ids)
			assert(#ids == 3)
		end
		function m.BatchAdd(self, _, data)
			local ids = {}
			for i, v in data do
				ids[i] = id(self)
				self.positions[ids[i]] = v
			end
			return ids
		end
		function m.BatchSetValues(self, ids, values)
			assert(#ids == #values, "one value per id")
			for i, k in ids do
				assert(self.positions[k], "unknown id")
				self.positions[k] = values[i]
			end
		end
		function m.Destroy(self)
			assert(self.live, "destroyed twice")
			self.live = false
			current.meshes -= 1
		end
		current.meshes += 1
		return m
	end)
	-- Sounds: whether they play, where they are in the file, and never a sound of their own.
	M("Sound", "Play", function(s)
		assert(s.Parent, "played before it was parented")
		assert(s.Volume == s.Volume and s.PlaybackSpeed == s.PlaybackSpeed and s.PlaybackSpeed > 0, "a sound was given a bad number")
		s.IsPlaying = true
		table.insert(
			current.played,
			{ time = current.time, id = s.SoundId, name = s.Name, sound = s, volume = s.Volume, speed = s.PlaybackSpeed, parent = s.Parent }
		)
	end)
	M("Sound", "Stop", function(s)
		s.IsPlaying = false
	end)
	M("Sound", "Pause", function(s)
		s.IsPlaying = false
	end)
	M("Sound", "Resume", function(s)
		s.IsPlaying = true
	end)
	for _, name in { "MouseEnter", "Activated", "DescendantAdded" } do
		P(if name == "DescendantAdded" then "Instance" elseif name == "Activated" then "GuiButton" else "GuiObject", name, function(b)
			return slot(b, name, signal)
		end, function() end)
	end
	M("AssetService", "CreateMeshPartAsync", function(_, content)
		assert(content, "no content")
		local part = Instance.new("MeshPart")
		return part
	end)
	M("AssetService", "CreateDataModelContentAsync", function(_, content)
		assert(content, "no content")
		return Enum.CreateContentResult.Success, content
	end)
	M("AssetService", "CreateSurfaceAppearanceAsync", function()
		return Instance.new("SurfaceAppearance")
	end)
	M("GeometryService", "SubtractAsync", function(_, part, cutters)
		if not current.cut then
			error("this floor cannot be cut")
		end
		assert(#cutters > 0, "nothing to cut") -- the part need not be in the scene
		table.insert(current.cuts, {
			part = part,
			cutter = cutters[1].CFrame,
			count = #cutters,
			last = { X = cutters[#cutters].Size.X, Position = cutters[#cutters].CFrame.Position },
		})
		return { part:Clone() }
	end)
	M("AssetService", "CreateEditableImage", function(_, o)
		return {
			size = o.Size,
			WritePixelsBuffer = function(_, _, size, b)
				assert(buffer.len(b) == size.X * size.Y * 4, "wrong pixel count")
			end,
		}
	end)
	P("RemoteEvent", "OnServerEvent", function(r)
		return slot(r, "server", signal)
	end, function() end)
	P("RemoteEvent", "OnClientEvent", function(r)
		return slot(r, "client", signal)
	end, function() end)
	M("RemoteEvent", "FireClient", function(r, player, ...)
		table.insert(current.sent, { player = player, args = { ... } })
		r.OnClientEvent.fire(...)
	end)
	M("RemoteEvent", "FireAllClients", function(r, ...)
		r.OnClientEvent.fire(...)
	end)
	M("Instance", "WaitForChild", function(i, name)
		return i:FindFirstChild(name)
	end)
end

-- The engine keeps world frames of attachments and bones current. Lune stores them as plain properties, so do it here.
function Host.sync(where)
	for _, d in where:GetDescendants() do
		if d:IsA("BasePart") then
			d.Position = d.CFrame.Position
		elseif d:IsA("Attachment") and d.Parent and d.Parent:IsA("BasePart") then
			d.WorldCFrame = d.Parent.CFrame * d.CFrame
			d.WorldPosition = d.WorldCFrame.Position
			if d:IsA("Bone") then
				d.TransformedWorldCFrame = d.WorldCFrame
			end
		end
	end
end

-- One fresh client with its own game, clock and task scheduler.
function Host.new(options)
	implement()
	options = options or {}
	local game = Instance.new("DataModel")
	local self = {
		game = game,
		time = 0,
		client = options.client ~= false,
		signals = {},
		tags = {},
		steps = {},
		emits = {},
		sent = {},
		props = {},
		warnings = {},
		errors = {},
		delayed = {},
		meshes = 0,
		editable = options.editable == true,
		cut = options.cut ~= false,
		cuts = {},
		played = {},
		players = {},
		preload = function() end,
	}
	current = self
	for _, name in { "Heartbeat", "PreSimulation", "PreRender", "Stepped", "RenderStepped" } do
		self.signals[name] = signal()
	end
	local workspace = game:GetService("Workspace")
	local camera = Instance.new("Camera")
	camera.CFrame = roblox.CFrame.new(0, 6, 18)
	camera.FieldOfView = 70
	camera.Parent = workspace
	workspace.CurrentCamera = camera
	camera.CameraType = roblox.Enum.CameraType.Custom
	self.workspace, self.camera = workspace, camera
	local input = game:GetService("UserInputService")
	input.TouchEnabled, input.KeyboardEnabled = false, true
	game.JobId = "simulated"
	game:GetService("Lighting").ClockTime = 14
	game:GetService("GuiService").ReducedMotionEnabled = false

	local function run(thread, ...)
		local ok, err = coroutine.resume(thread, ...)
		if not ok then
			table.insert(self.errors, tostring(err) .. "\n" .. debug.traceback(thread))
		end
		return thread
	end
	local function start(fn, ...)
		return run(if type(fn) == "thread" then fn else coroutine.create(fn), ...)
	end
	local fakeTask = {
		spawn = start,
		defer = start,
		delay = function(seconds, fn, ...)
			table.insert(self.delayed, { at = self.time + seconds, fn = fn, args = { ... } })
		end,
		wait = function(seconds)
			table.insert(self.delayed, { at = self.time + (seconds or 0), fn = coroutine.running(), args = { seconds } })
			return coroutine.yield()
		end,
		cancel = function() end,
	}
	local env = {
		game = game,
		workspace = workspace,
		task = fakeTask,
		os = {
			clock = function()
				return self.time
			end,
		},
		warn = function(...)
			table.insert(self.warnings, table.concat({ ... }, " "))
		end,
		UserSettings = function()
			return {
				GetService = function()
					return { SavedQualityLevel = { Value = self.graphics or 0 } }
				end,
			}
		end,
		RaycastParams = {
			new = function()
				return {}
			end,
		},
	}
	for name, v in roblox do
		if name ~= "Instance" then
			env[name] = v
		end
	end
	env.Instance = {
		new = function(class)
			local made = Instance.new(class)
			if class == "Sound" then -- values Roblox keeps itself and Lune has no default for
				made.IsLoaded, made.IsPlaying = true, false
			end
			return made
		end,
	}
	-- Editable objects are plain tables here, so a Content made from one is only a marker.
	local real = env.Content
	env.Content = {
		none = real.none,
		fromUri = real.fromUri,
		fromObject = function(o)
			return if o.WritePixelsBuffer then real.fromUri("rbxasset://simulated") else { Object = o }
		end,
	}

	local sources, cache = {}, {}
	local function requireModule(module)
		if cache[module] ~= nil then
			return cache[module]
		end
		local source = sources[module] or (module.Source ~= "" and { text = module.Source, path = module.Name }) -- a model file brings its own
		assert(source, "no source for " .. tostring(module))
		local e = table.clone(env)
		e.script, e.require = module, requireModule
		local fn = luau.load(source.text, { debugName = source.path, environment = e, injectGlobals = true })
		cache[module] = fn()
		return cache[module]
	end
	self.require = requireModule
	function self.source(module, path)
		sources[module] = { text = fs.readFile(path), path = path }
	end

	-- Copies a folder of .luau files into ModuleScripts the way Rojo does.
	local function mount(path, name, parent, skip)
		local init = path .. "/init.luau"
		local node = Instance.new(if fs.isFile(init) then "ModuleScript" else "Folder")
		node.Name = name
		if fs.isFile(init) then
			sources[node] = { text = fs.readFile(init), path = init }
		end
		for _, item in fs.readDir(path) do
			local full = path .. "/" .. item
			if skip and skip[item] then
				continue
			elseif fs.isDir(full) then
				mount(full, item, node, skip)
			elseif item ~= "init.luau" and string.sub(item, -5) == ".luau" then
				local m = Instance.new("ModuleScript")
				m.Name = string.sub(item, 1, -6)
				sources[m] = { text = fs.readFile(full), path = full }
				m.Parent = node
			end
		end
		node.Parent = parent
		return node
	end
	self.mount = mount

	-- Runtime plus built effects, exactly as an installed game has them.
	function self.install(runtime, effects, skip)
		local storage = game:GetService("ReplicatedStorage")
		local folder = Instance.new("Folder")
		folder.Name = "FlameEffects"
		for id, path in effects or {} do
			mount(path, id, folder)
		end
		folder.Parent = storage
		self.effects = folder
		self.Flame = requireModule(mount(runtime, "Flame", storage, skip))
		return self.Flame
	end

	-- One frame: camera-step callbacks, then animation, then the pre-physics signal, then Heartbeat.
	function self.frame(dt)
		current = self
		self.time += dt
		for i = #self.delayed, 1, -1 do
			local d = self.delayed[i]
			if self.time >= d.at then
				table.remove(self.delayed, i)
				start(d.fn, table.unpack(d.args))
			end
		end
		Host.sync(workspace)
		if self.beforeCamera then
			self.beforeCamera(dt)
		end
		for _, s in table.clone(self.steps) do
			s.fn(dt)
		end
		if self.animate then
			self.animate(dt)
		end
		Host.sync(workspace)
		self.signals.PreSimulation.fire(dt)
		self.signals.Heartbeat.fire(dt)
	end
	function self.run(seconds, fps)
		local dt = 1 / (fps or 60)
		for _ = 1, math.round(seconds / dt) do
			self.frame(dt)
		end
	end
	function self.activate()
		current = self
	end
	function self.spawn(fn)
		return start(fn)
	end

	-- A block R15 character with real Motor6D joints.
	function self.character(rig, order, name, scale)
		local model = Instance.new("Model")
		model.Name = name or "Dummy"
		local root = Instance.new("Part")
		root.Name, root.CFrame, root.Anchored = "HumanoidRootPart", roblox.CFrame.new(0, 3, 0), true
		root.Parent = model
		local parts = { HRP = root }
		for _, j in order do
			local p = Instance.new("Part")
			p.Name = j .. "Part"
			p.Parent = model
			parts[j] = p
		end
		for _, j in order do
			local r = rig[j]
			local m = Instance.new("Motor6D")
			m.Name = j
			local k = scale or 1
			m.C0 = r.c0.Rotation + r.c0.Position * k
			m.C1 = r.c1.Rotation + r.c1.Position * k
			m.Part0, m.Part1 = parts[r.parent or "HRP"], parts[j]
			m.Transform = roblox.CFrame.new()
			m.Parent = parts[j]
		end
		model.PrimaryPart = root
		model.Parent = workspace
		return model, root
	end
	return self
end

function Host.offset(beam)
	return slot(beam, "offset", function()
		return {}
	end)[1]
end

return Host
