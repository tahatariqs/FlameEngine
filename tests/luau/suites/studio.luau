-- The Studio installer and the test harness, run against simulated Studio instances.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")
local Host = require("../host")
local U = require("../util")

return function(o)
	-- golden = a folder holding a/ (first effect), b/ (second), a2/ (first, updated), fail/ and remove-a/, remove-b/
	local dir = o.golden
	local game = roblox.Instance.new("DataModel")
	local RS = game:GetService("ReplicatedStorage")
	local running, recordings = false, {}
	local services = {
		RunService = {
			IsRunning = function()
				return running
			end,
		},
		ChangeHistoryService = {
			TryBeginRecording = function(_, name)
				table.insert(recordings, { name = name })
				return tostring(#recordings)
			end,
			FinishRecording = function(_, id, how)
				recordings[tonumber(id)].how = how.Name
			end,
		},
		HttpService = {
			JSONEncode = function(_, v)
				return serde.encode("json", v)
			end,
		},
		ReplicatedStorage = RS,
	}
	local fake = setmetatable({
		PlaceId = 0,
		GetService = function(_, n)
			return services[n]
		end,
	}, { __index = game })
	local shared_ = {}
	local function run(name)
		local last
		local files = fs.readDir(`{dir}/{name}`)
		table.sort(files)
		for _, f in files do
			local fn = luau.load(fs.readFile(`{dir}/{name}/{f}`), {
				debugName = f,
				injectGlobals = false,
				environment = setmetatable(
					{ game = fake, shared = shared_, Instance = roblox.Instance, Enum = roblox.Enum, typeof = typeof } :: any,
					{ __index = getfenv and getfenv() or _G }
				),
			})
			last = fn()
		end
		return serde.decode("json", last)
	end
	local function count()
		return #RS:GetDescendants()
	end

	running = true
	U.check(run("a").status == "failed" and count() == 0, "a running playtest must be refused")
	running = false
	local r = run("a")
	U.check(r.status == "ok" and r.undo == true, `install: {r.status} {r.reason or (r.conflicts and r.conflicts[1])}`)
	U.check(recordings[#recordings].how == "Commit", "the change must be one committed recording")
	local n = count()
	r = run("a")
	U.check(r.status == "ok" and r.changed == 0 and count() == n, "installing again must change nothing")

	local mine = roblox.Instance.new("Folder")
	mine.Name = "MyGameStuff"
	mine.Parent = RS
	run("b")
	local first = RS.FlameEffects["impact-spray"]
	local source = first.high.Source
	r = run("a2")
	U.check(
		r.status == "ok" and first.high.Source ~= source and first.Parent == RS.FlameEffects,
		"an update must change the module in place"
	)
	U.check(RS.FlameEffects:FindFirstChild("ember-aura") ~= nil, "updating one effect must keep the other")

	source = first.high.Source
	n = count()
	r = run("fail")
	U.check(
		r.status == "failed" and r.restored and first.high.Source == source and count() == n,
		"a failure half way must put everything back"
	)
	U.check(recordings[#recordings].how == "Cancel", "the failed recording must be cancelled")

	first.high.Source = "-- my own tweak"
	r = run("a")
	U.check(r.status == "conflict" and string.find(r.conflicts[1], "edited"), "a hand edit must be reported")
	U.check(first.high.Source == "-- my own tweak", "a hand edit must survive")
	first.high.Source = source

	r = run("remove-a")
	U.check(
		r.status == "ok" and RS.FlameEffects:FindFirstChild("impact-spray") == nil and RS:FindFirstChild("Flame") ~= nil,
		"removing one keeps the runtime"
	)
	r = run("remove-b")
	U.check(RS:FindFirstChild("Flame") == nil and RS:FindFirstChild("FlameEffects") == nil, "removing the last takes the runtime")
	U.check(#RS:GetChildren() == 1 and mine.Parent == RS, "the game's own folder must survive")
	U.check(run("remove-b").changed == 0, "removing twice does nothing")

	local other = roblox.Instance.new("Folder")
	other.Name = "Flame"
	other.Parent = RS
	r = run("a")
	U.check(r.status == "conflict" and other.Parent == RS and #RS:GetChildren() == 2, "somebody else's Flame folder must not be touched")

	-- The harness: every effect gets real bindings, plays, and the stage cleans up after itself.
	local h = Host.new()
	local F = h.install(o.runtime, o.effects)
	local FR = h.game:GetService("ReplicatedStorage").Flame
	local Rig = h.require(FR.Motion.Rig)
	local module = roblox.Instance.new("ModuleScript")
	module.Name = "Stage"
	h.source(module, "studio/harness/Stage.luau")
	module.Parent = h.game:GetService("ReplicatedStorage")
	local Stage = h.require(module)
	local stand = {}
	for name, b in Stage.BODY do
		stand[b[1]] = b
		U.check(Rig.R15[name] ~= nil, name .. " is not a joint")
	end
	for id in o.effects do
		local config = serde.decode("json", fs.readFile(`examples/showcase/effects/{id}/effect.json`)).preview
		local stage = Stage.new(config, Rig)
		local plan = h.require(h.effects[id].high)
		local bound = stage:bind(plan)
		for _, d in h.workspace:GetDescendants() do -- Roblox's default, which Lune leaves unset
			if d:IsA("Motor6D") then
				d.Transform = roblox.CFrame.new()
			elseif d:IsA("BasePart") then
				d.LocalTransparencyModifier = 0
			end
			if d:IsA("BasePart") then
				d.LocalTransparencyModifier = 0 -- the simulated host has no default for it
			end
		end
		Host.sync(h.workspace)
		local cast = F.Play(id, { bindings = bound, quality = "high", camera = "cinematic" })
		for _ = 1, math.ceil(plan.duration * 15) + 2 do
			if cast.plan.loop and cast.clock.time > 1 then
				cast:Release()
			end
			stage:step(cast.clock.time)
			h.frame(1 / 15)
		end
		local told = {} -- a cut body that is plain inside for want of editable meshes says so: that is meant
		for _, w in cast.Warnings do
			if not string.find(w, "the inside of the cut is drawn plain", 1, true) then
				table.insert(told, w)
			end
		end
		U.check(cast.Reason == "completed" and #told == 0, `{id} in the harness: {cast.Reason or cast.Status} {cast.Error or told[1]}`)
		stage:Destroy()
		U.clean(h, F, id .. " in the harness")
	end
	local stage = Stage.new({ character = { position = { 0, 0, 0 } } }, Rig)
	stage:beamCard(FR)
	local body = stage:dummy("D", roblox.CFrame.new(0, 3, 0))
	U.near(body.LeftFoot.CFrame.Y - 0.15, 0, 0.02, "the dummy's soles must touch the floor")
end
