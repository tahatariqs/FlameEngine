-- The Flame Audio runtime against a simulated client. Nothing is heard here: it checks what would be played, when, how loud and where.
local Host = require("../host")
local Util = require("../util")
local roblox = require("@lune/roblox")
local check, near = Util.check, Util.near
local Instance, Vector3, CFrame, Enum = roblox.Instance, roblox.Vector3, roblox.CFrame, roblox.Enum

local function group(volume, priority, duck, voices)
	return { volume = volume, priority = priority, duck = duck, voices = voices }
end
local function sound(files, group_, more)
	local d = {
		files = files,
		group = group_,
		volume = 0.8,
		near = 12,
		far = 200,
		seconds = 1,
		loop = false,
		priority = 3,
		vary = 0.05,
		gap = 0.03,
		limit = 3,
		lead = 0,
	}
	for k, v in more or {} do
		d[k] = v
	end
	return d
end
local function pack()
	local sounds = {
		boom = sound({ "boom-1", "boom-2", "boom-3" }, "Combat", { priority = 5, lead = 1.2, far = 400, seconds = 2.5, travel = true }),
		tick = sound({ "tick-1" }, "Interface", { flat = true, priority = 4 }),
		leaf = sound({ "leaf-1", "leaf-2" }, "Environment", { priority = 1 }),
		bed = sound({ "bed-1" }, "Environment", { loop = true, flat = true, priority = 1, seconds = 20 }),
		dark = sound({ "dark-1" }, "Environment", { loop = true, flat = true, priority = 1, seconds = 20 }),
		sea = sound({ "sea-1" }, "Environment", { loop = true, flat = true, priority = 1, seconds = 20 }),
		silent = sound({ "silent-1" }, "Combat"),
		["ui-hover"] = sound({ "tick-1" }, "Interface", { flat = true }),
		["ui-press"] = sound({ "tick-1" }, "Interface", { flat = true }),
		["ui-buy"] = sound({ "leaf-1" }, "Interface", { flat = true }),
		["step-grass"] = sound({ "s-1", "s-2" }, "Footsteps", { limit = 6 }),
		["step-stone"] = sound({ "t-1", "t-2" }, "Footsteps", { limit = 6 }),
		["land-stone"] = sound({ "t-1" }, "Footsteps"),
		["hit-wood"] = sound({ "t-2" }, "Combat"),
		hit = sound({ "t-1" }, "Combat"),
		shift = sound({ "tick-1" }, "Vehicles"),
		start = sound({ "leaf-1" }, "Vehicles", { seconds = 2 }),
		nitro = sound({ "boom-3" }, "Vehicles"),
		backfire = sound({ "t-1" }, "Vehicles"),
	}
	local rpm, pull, coast = { 900, 1500, 2400, 3800, 6000 }, {}, {}
	for i in rpm do
		pull[i], coast[i] = "pull-" .. i, "coast-" .. i
		sounds[pull[i]] = sound({ "boom-1" }, "Vehicles", { loop = true })
		sounds[coast[i]] = sound({ "boom-2" }, "Vehicles", { loop = true })
		sounds["soft-" .. i] = sound({ "boom-1" }, "Vehicles", { loop = true, volume = 0.3, near = 400, far = 900 })
	end
	local ids = {}
	for i, f in
		{
			"boom-1",
			"boom-2",
			"boom-3",
			"tick-1",
			"leaf-1",
			"leaf-2",
			"bed-1",
			"dark-1",
			"sea-1",
			"s-1",
			"s-2",
			"t-1",
			"t-2",
			"calm",
			"fight",
			"drums",
		}
	do
		ids[f] = 1000 + i
	end
	ids["silent-1"] = 0
	return {
		sounds = {
			version = 1,
			groups = {
				Combat = group(1, 5, 0, 8),
				Environment = group(0.8, 1, 10, 6),
				Interface = group(1, 4, 0, 6),
				Footsteps = group(0.7, 2, 6, 6),
				Vehicles = group(1, 3, 4, 6),
				Music = group(1, 1, 6, 4),
			},
			sounds = sounds,
			zones = {
				forest = { bed = "bed", night = "dark", events = { { sound = "leaf", every = 2 } }, reverb = "Forest" },
				lake = { bed = "sea", underwater = true },
			},
			engines = {
				kart = { rpm = rpm, pull = pull, coast = coast, shift = "shift", gears = 5 },
				quiet = {
					rpm = rpm,
					pull = { "soft-1", "soft-2", "soft-3", "soft-4", "soft-5" },
					coast = { "soft-1", "soft-2", "soft-3", "soft-4", "soft-5" },
					start = "start",
					backfire = "backfire",
					nitro = "nitro",
					nitroLoop = "soft-1",
				},
			},
			music = {
				calm = { stems = { { file = "calm" }, { file = "drums", from = 0.5 } }, volume = 0.5, bar = 2 },
				fight = { stems = { { file = "fight" } }, volume = 0.6, loop = { 4, 60 } },
			},
			steps = { step = { grass = "step-grass", stone = "step-stone" }, land = { stone = "land-stone" } },
		},
		ids = ids,
	}
end

return function(o)
	local function fresh(options)
		local h = Host.new(options)
		local Audio = h.require(h.mount(o.runtime, "FlameAudio", h.game:GetService("ReplicatedStorage")))
		local p = pack()
		Audio.start({ sounds = p.sounds, ids = p.ids, preload = false })
		return h, Audio
	end
	local function part(h, at)
		local p = Instance.new("Part")
		p.CFrame = CFrame.new(at)
		p.Parent = h.workspace
		Host.sync(h.workspace)
		return p
	end
	local function count(h, name)
		local n = 0
		for _, p in h.played do
			if p.name == name then
				n += 1
			end
		end
		return n
	end

	do -- playing, takes, travel time and coming back clean
		local h, Audio = fresh()
		local p = part(h, Vector3.new(0, 6, 0))
		local last
		for i = 1, 12 do
			local v = Audio.play("boom", p)
			check(v ~= nil, "a near sound plays")
			h.frame(0.2)
			local now = h.played[#h.played]
			check(now.id ~= last, `take {i} is never the one before it`)
			last = now.id
			h.run(3)
		end
		check(h.played[1].parent == p, "a sound belongs to the part it was given")
		check(Audio.stats().voices == 0, "voices end by themselves")
		local far = #h.played
		Audio.play("boom", Vector3.new(0, 6, 318))
		h.frame(1 / 60)
		check(#h.played == far, "a far blast is seen before it is heard")
		h.run(0.4)
		check(#h.played == far + 1, "and then it is heard")
		check(h.played[#h.played].sound:FindFirstChildWhichIsA("EqualizerSoundEffect") ~= nil, "from far away it is duller")
		check(Audio.play("boom", Vector3.new(0, 6, 5000)) == nil, "what nobody can hear is not played")
		check(Audio.play("silent", p) == nil and #h.warnings == 1, "a sound without an asset ID warns once and stays silent")
		Audio.play("silent", p)
		check(#h.warnings == 1, "it does not warn again")
		check(Audio.play("nothing", p) == nil, "an unknown sound does not break the game")
		p.Parent = nil
		h.run(0.1)
		Audio.stop()
		check(Audio.stats().voices == 0 and Audio.stats().idle == 0, "stopping gives everything back")
		check(h.game:GetService("SoundService"):FindFirstChild("FlameAudio") == nil, "and removes its groups")
		check(#h.errors == 0, h.errors[1] or "")
	end

	do -- limits, stacking and room for what matters
		local h, Audio = fresh()
		local p = part(h, Vector3.new(0, 6, 0))
		for _ = 1, 30 do
			Audio.play("boom", p)
			Audio.play("leaf", p)
			h.frame(0.05)
		end
		local running = 0
		for _, s in p:GetChildren() do
			if s:IsA("Sound") and s.IsPlaying then
				running += 1
			end
		end
		check(running <= 9, `thirty of each do not all sound at once ({running} do)`)
		local a, b = h.played[1].volume, nil
		h.run(4)
		Audio.play("boom", p)
		Audio.play("boom", p)
		h.frame(1 / 60)
		a, b = h.played[#h.played - 1].volume, h.played[#h.played].volume
		check(b < a * 0.8, "the same sound twice at once is not twice as loud")
		Audio.stop()
		check(#h.errors == 0, h.errors[1] or "")
	end

	do -- ducking and options menu
		local h, Audio = fresh()
		local top = h.game:GetService("SoundService").FlameAudio
		local env = top.World.Environment
		h.run(0.2)
		near(env.Volume, 0.8, 0.01, "a quiet game leaves the environment alone")
		Audio.play("boom", part(h, Vector3.new(0, 6, 10)))
		h.run(0.4)
		check(env.Volume < 0.45, `a blast pushes it down ({env.Volume})`)
		h.run(5)
		near(env.Volume, 0.8, 0.02, "and it comes back")
		Audio.volume("Environment", 0.5)
		h.run(0.1)
		near(env.Volume, 0.4, 0.02, "the player's setting holds")
		check(top.World.Combat.Volume == 1, "the leader is not ducked")
		Audio.muffle(1)
		h.run(1)
		check(top.World.Muffle.Enabled and top.World.Muffle.HighGain < -40, "muffled")
		check(top.Interface.Parent == top, "menus are not in the world, so they stay clear")
		Audio.stop()
	end

	do -- zones
		local h, Audio = fresh()
		local light = h.game:GetService("Lighting")
		light.ClockTime = 12
		local box = part(h, Vector3.new(0, 0, 0))
		box.Size = Vector3.new(100, 100, 100)
		Audio.zone("forest", box)
		Audio.zone("lake", { Vector3.new(300, 0, 0), 40 }, 1)
		h.run(3)
		check(Audio.stats().zone == "forest" and count(h, "bed") == 1, "the zone you stand in sounds")
		h.run(20)
		local leaves = count(h, "leaf")
		check(leaves >= 5 and leaves <= 18, `small sounds now and then ({leaves} in 23 s)`)
		local place = {}
		for _, p in h.played do
			if p.name == "leaf" then
				place[tostring(p.parent)] = true
			end
		end
		light.ClockTime = 22
		h.run(1)
		check(count(h, "dark") == 1, "night has its own air")
		h.camera.CFrame = CFrame.new(300, 0, 0)
		h.run(4)
		check(Audio.stats().zone == "lake" and count(h, "sea") == 1, "walking on changes the air")
		check(h.game:GetService("SoundService").FlameAudio.World.Muffle.HighGain < -30, "under water it is dull")
		local bed = 0
		for _, s in h.game:GetService("SoundService"):GetDescendants() do
			if s:IsA("Sound") and s.IsPlaying then
				bed += 1
			end
		end
		check(bed == 1, `only one bed is left playing ({bed})`)
		h.camera.CFrame = CFrame.new(0, 900, 0)
		h.run(4)
		check(Audio.stats().zone == nil, "and outside there is none")
		Audio.stop()
		check(#h.errors == 0, h.errors[1] or "")
	end

	do -- engines
		local h, Audio = fresh()
		local e = Audio.engine("kart", part(h, Vector3.new(0, 6, 0)))
		local worst, gears = 0, 0
		for i = 1, 600 do
			local speed = i / 600 * 100
			e:drive(speed, 1, 100, 0)
			local was = e.gear
			h.frame(1 / 60)
			gears = math.max(gears, was)
			local power = 0
			for _, pair in e.voices do
				for _, v in pair do
					if v.sound.IsPlaying then
						power += v.sound.Volume ^ 2
						worst = math.max(worst, v.sound.PlaybackSpeed, 1 / v.sound.PlaybackSpeed)
					end
				end
			end
			if i > 10 then
				check(power > 0.1 and power < 1.6, `the engine is always there, never doubled ({power} at {i})`)
			end
		end
		check(gears == 5, `it goes through the gears ({gears})`)
		check(worst < 1.7, `no recording is bent further than its neighbour ({worst})`)
		check(count(h, "shift") == 4, `each change is heard ({count(h, "shift")})`)
		e:stop(0.2)
		h.run(1)
		check(Audio.stats().voices == 0, "and it stops")
		Audio.stop()
		check(#h.errors == 0, h.errors[1] or "")
	end

	do -- an engine as loud as the project says, with a key, nitro and a bang when the foot comes off
		local h, Audio = fresh()
		local e = Audio.engine("quiet", part(h, Vector3.new(0, 6, 0)))
		local function loudest()
			local top = 0
			for _, pair in e.voices do
				for _, v in pair do
					top = math.max(top, v.sound.Volume)
				end
			end
			return top
		end
		e:start()
		h.run(0.2)
		check(count(h, "start") == 1 and loudest() < 0.02, `the engine waits for its starter ({loudest()})`)
		h.run(4)
		e:set(6000, 1, 80)
		h.run(1)
		check(loudest() > 0.15 and loudest() <= 0.31, `never louder than its volume of 0.3 ({loudest()})`)
		e:nitro(true)
		h.run(1.5)
		check(
			count(h, "nitro") == 1 and e.boost.sound.Volume > 0.25,
			`nitro lights and burns on ({count(h, "nitro")}, {e.boost.sound.Volume})`
		)
		e:nitro(true)
		check(count(h, "nitro") == 1, "but only once")
		e:nitro(false)
		h.run(1)
		check(e.boost.sound.Volume < 0.01, "and goes out")
		e:set(6000, 0, 80)
		h.run(0.5)
		check(count(h, "backfire") == 1, `off the throttle it bangs ({count(h, "backfire")})`)
		h.run(1)
		check(count(h, "backfire") == 1, "once")
		e:stop(0.1)
		h.run(1)
		check(Audio.stats().voices == 0, "and all of it stops")
		Audio.stop()
		check(#h.errors == 0, h.errors[1] or "")
	end

	do -- music
		local h, Audio = fresh()
		Audio.music("calm", { fade = 1 })
		h.run(2)
		local g = h.game:GetService("SoundService").FlameAudio.Music
		local calm, drums = g["calm/1"], g["calm/2"]
		near(calm.Volume, 0.5, 0.02, "the first stem is up")
		near(drums.Volume, 0, 0.02, "the drums wait")
		Audio.intensity(1)
		h.run(5)
		near(drums.Volume, 0.5, 0.03, "and join when it gets hot")
		Audio.music("fight", { fade = 1 })
		h.run(0.5)
		check(calm.Volume > 0.2 and g["fight/1"].Volume > 0.2, "they cross without a gap")
		check(g["fight/1"].PlaybackRegionsEnabled and g["fight/1"].LoopRegion.Min == 4, "it loops where it was told to")
		h.run(2)
		check(g:FindFirstChild("calm/1") == nil, "the old track is gone")
		Audio.music(nil)
		h.run(3)
		check(Audio.stats().music == nil and #g:GetChildren() == 0, "and silence is possible")
		Audio.stop()
		check(#h.errors == 0, h.errors[1] or "")
	end

	do -- footsteps, landings, materials
		local h, Audio = fresh()
		local model, human = Instance.new("Model"), Instance.new("Humanoid")
		local root = part(h, Vector3.new(0, 3, 0))
		root.Name, root.Size, root.Parent = "HumanoidRootPart", Vector3.new(2, 2, 1), model
		model.PrimaryPart, human.Parent, model.Parent = root, model, h.workspace
		human.FloorMaterial = Enum.Material.Grass
		Audio.footsteps(model)
		root.AssemblyLinearVelocity = Vector3.new(16, 0, 0)
		h.run(4)
		local steps = count(h, "step-grass")
		check(steps >= 9 and steps <= 16, `about three steps a second at walking speed ({steps / 4})`)
		root.AssemblyLinearVelocity = Vector3.zero
		h.run(2)
		check(count(h, "step-grass") <= steps + 1, "standing still is quiet")
		human.FloorMaterial = Enum.Material.Air
		root.AssemblyLinearVelocity = Vector3.new(0, -50, 0)
		h.run(0.5)
		human.FloorMaterial = Enum.Material.Slate
		root.AssemblyLinearVelocity = Vector3.zero
		h.run(0.2)
		check(count(h, "land-stone") == 1, "one landing, on what is really there")
		Audio.hit("hit", Enum.Material.WoodPlanks, root)
		Audio.hit("hit", Enum.Material.Marble, root)
		h.run(0.1)
		check(count(h, "hit-wood") == 1 and count(h, "hit") == 1, "a hit picks its material, or the plain one")
		model.Parent = nil
		h.run(0.1)
		Audio.stop()
		check(#h.errors == 0, h.errors[1] or "")
	end

	do -- buttons, server calls and Flame FX casts
		local h, Audio = fresh()
		local gui, b = Instance.new("ScreenGui"), Instance.new("TextButton")
		b.Parent = gui
		Audio.buttons(gui)
		b.MouseEnter.fire()
		h.frame(0.1)
		b.Activated.fire()
		b:SetAttribute("Sound", "buy")
		h.frame(0.1)
		b.Activated.fire()
		h.frame(0.1)
		check(count(h, "ui-hover") == 1 and count(h, "ui-press") == 1 and count(h, "ui-buy") == 1, "buttons sound, each in its own way")
		local cast = { Marker = Host.signal(), Finished = Host.signal() }
		local voices = Audio.follow(cast, { bite = "boom" }, part(h, Vector3.new(0, 6, 0)))
		cast.Marker.fire("rise", 1, 0)
		check(#voices == 0, "markers without a sound are quiet")
		cast.Marker.fire("bite", 1, 0.5)
		check(#voices == 1, "a marker plays its sound")
		cast.Finished.fire("cancelled")
		h.run(0.5)
		check(not voices[1]:isPlaying(), "a cancelled cast takes its sound with it")
		Audio.stop()

		local s = Host.new({ client = false })
		local module = s.mount(o.runtime, "FlameAudio", s.game:GetService("ReplicatedStorage"))
		local Server = s.require(module)
		local p = pack()
		Server.start({ sounds = p.sounds, ids = p.ids })
		local got
		module.Net.OnClientEvent:Connect(function(id)
			got = id
		end)
		Server.play("boom", Vector3.zero)
		check(got == "boom", "on the server the same line reaches the players")
		check(#s.played == 0, "and the server itself plays nothing")
		check(#h.errors == 0 and #s.errors == 0, (h.errors[1] or s.errors[1]) or "")
	end
end
