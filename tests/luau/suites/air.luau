-- Fog, lamps, sun through a window and smoke that are set up with tags: they show, light each other, rest when far, and leave nothing.
local roblox = require("@lune/roblox")
local Host = require("../host")
local U = require("../util")
local CF, V3 = roblox.CFrame, roblox.Vector3

return function(o)
	local h = Host.new({})
	local F = h.install(o.runtime, o.effects)
	local root = h.game:GetService("ReplicatedStorage").Flame
	local def = h.require(h.effects["flame-air"])
	local Air = h.require(root.VFX.Air)
	h.raycast = function(from, way)
		if way.Y < 0 and from.Y > 0 and from.Y + way.Y < 0 then -- a floor at 0
			local k = from.Y / -way.Y
			return { Position = from + way * k, Distance = (way * k).Magnitude }
		end
		return nil
	end
	local function part(at, size, tag, attributes)
		local p = roblox.Instance.new("Part")
		p.CFrame, p.Size, p.Anchored = CF.new(at.X, at.Y, at.Z), size, true
		p.Parent = h.workspace
		if tag then
			p:AddTag(tag)
		end
		for k, v in attributes or {} do
			p:SetAttribute(k, v)
		end
		return p
	end
	local fog = part(V3.new(0, 6, -30), V3.new(100, 12, 90), "FlameFog")
	local post = part(V3.new(0, 12, -30), V3.new(1, 1, 1))
	local lamp = roblox.Instance.new("SpotLight")
	lamp.Face, lamp.Angle, lamp.Range, lamp.Brightness, lamp.Enabled = roblox.Enum.NormalId.Bottom, 60, 30, 2, true
	lamp.Color = roblox.Color3.new(1, 0.2, 0.2)
	lamp.Parent = post
	lamp:AddTag("FlameLight")
	part(V3.new(20, 8, -40), V3.new(8, 10, 0.4), "FlameShafts")
	local tyre = part(V3.new(6, 0.5, -20), V3.new(0.4, 0.4, 0.4), "FlameSmoke", { Kind = "tire", On = false })
	part(V3.new(0, 4, -3000), V3.new(40, 8, 40), "FlameFog")

	local air = Air.Start(F, def, { budget = 400 })
	local function beams()
		local all, glow = 0, 0
		for _, b in air.folder:GetDescendants() do
			if b:IsA("Beam") and b.Enabled then
				U.check(b.Attachment0.CFrame.X == b.Attachment0.CFrame.X, "a piece has no place")
				all += 1
				if b.LightEmission == 1 then
					glow += 1
				end
			end
		end
		return all, glow
	end
	h.run(1.5, 30)
	U.check(#h.errors == 0, `script error: {h.errors[1]}`)
	U.check(#h.warnings == 0, `warned: {h.warnings[1]}`)
	local s = air:Stats()
	U.check(s.things == 5 and s.on == 3, `five things, the near fog, the lamp and the window are on: {s.on} of {s.things}`)
	local all, glow = beams()
	U.check(all > 30, `the air has {all} pieces`)
	U.check(glow > 10, `the lamp lights {glow} of them`)
	local shaft = air.things[h.workspace:GetChildren()[4]]
	U.check(shaft == nil or shaft.tag ~= "FlameShafts" or shaft.beams[1].long < 60, "the sun goes through the floor")

	-- the cone ends at the floor
	local cone = air.things[lamp].beams[1]
	U.near((cone.b.CFrame.Position + air.things[lamp].stage:anchor().Position).Y, 0, 1.5, "the lamp's beam goes through the floor")

	-- a tyre slips, then grips again: the smoke comes, stays a while and goes
	tyre:SetAttribute("On", true)
	h.run(1.2, 30)
	U.check(air.things[tyre].scope ~= nil, "the tyre does not smoke")
	local more = beams()
	U.check(more > all, `smoke adds pieces: {all}, then {more}`)
	tyre:SetAttribute("On", false)
	h.run(0.6, 30)
	U.check(air.things[tyre].scope ~= nil, "the smoke vanished at once")
	h.run(6, 30)
	U.check(air.things[tyre].scope == nil, "the smoke never ends")

	-- the light is switched off: its cone goes, the fog stays
	lamp.Enabled = false
	h.run(0.8, 30)
	U.check(not cone.beam.Enabled, "a lamp that is off still shines in the air")
	U.check((beams()) > 15, "the fog went out with the lamp")

	-- things come and go while the game runs
	fog.Parent = nil
	h.tags.GetInstanceRemovedSignalFlameFog.fire(fog)
	h.run(0.5, 30)
	U.check(air:Stats().things == 4, "a removed part is still remembered")
	air:Stop()
	U.check(h.workspace:FindFirstChild("FlameAir") == nil, "the folder is still there")
	U.check(F.Stats().resources == 0, `{F.Stats().resources} resources left over`)
	U.check(#h.errors == 0, `script error: {h.errors[1]}`)
end
