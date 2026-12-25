-- A pack exactly as `flame audio export` wrote it, taken out of its .rbxmx the way Studio would, played in a simulated client.
-- Nothing is heard: this proves the files fit together, not that they sound good.
local fs = require("@lune/fs")
local roblox = require("@lune/roblox")
local Host = require("../host")
local Util = require("../util")
local check = Util.check
local Instance, Vector3, CFrame = roblox.Instance, roblox.Vector3, roblox.CFrame

return function(o)
	local dir = o.golden
	local h = Host.new()
	local shared = h.game:GetService("ReplicatedStorage")
	local found = {}
	for _, m in roblox.deserializeModel(fs.readFile(dir .. "/FlameAudio.rbxmx")) do
		m.Parent = shared
		found[m.Name] = m
	end
	Host.sync(h.game)
	check(found.FlameAudio and found.FlameSounds and found.FlameSoundIds, "the model file holds all three modules")
	local folder = h.require(h.mount(dir .. "/FlameAudio", "FlameAudioFolder", shared))
	check(folder.Version ~= nil, "the folder for Rojo works too")
	local Audio, sounds, ids = h.require(found.FlameAudio), h.require(found.FlameSounds), h.require(found.FlameSoundIds)
	check(folder.Version == Audio.Version, "both are the same runtime")
	local missing = 0
	for name, d in sounds.sounds do
		check(sounds.groups[d.group] ~= nil, `{name}: its group exists`)
		for _, f in d.files do
			check(ids[f] ~= nil, `{name}: {f} is in the list of IDs`)
			missing += if ids[f] == 0 then 1 else 0
		end
	end
	local given = {}
	local n = 0
	for f, id in ids do -- as if everything had been imported
		n += 1
		given[f] = if id == 0 then 5000000 + n else id
	end
	Audio.start({ sounds = sounds, ids = given, preload = false })
	local p = Instance.new("Part")
	p.CFrame = CFrame.new(0, 6, 0)
	p.Parent = h.workspace
	Host.sync(h.workspace)
	for name, d in sounds.sounds do
		local before = #h.played
		local v = Audio.play(name, p)
		check(v ~= nil, `{name} plays`)
		h.run(0.3)
		check(#h.played > before, `{name} reaches the speakers`)
		if v and d.loop then
			v:stop(0)
		end
		h.run(0.4)
		Audio.stopAll(0)
		h.run(0.2)
	end
	for name in sounds.engines or {} do
		local e = Audio.engine(name, p)
		for i = 0, 60 do
			e:drive(i * 2, 1, 120, if i > 50 then 0.8 else 0)
			h.frame(1 / 30)
		end
		check(Audio.stats().voices > 0, `{name} runs`)
		e:stop(0)
		h.run(0.5)
	end
	for name in sounds.zones or {} do
		Audio.zone(name, p)
		h.run(3)
	end
	for name in sounds.music or {} do
		Audio.music(name)
		h.run(1)
	end
	Audio.stop()
	h.run(0.5)
	check(Audio.stats().voices == 0 and #h.errors == 0, h.errors[1] or "everything stops")
end
