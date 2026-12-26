-- A fight in the simulated game: at given times every body part and the camera must be where the fight was worked out to have them, and a
-- cut must change bodies and camera on the same frame.
local fs = require("@lune/fs")
local serde = require("@lune/serde")
local roblox = require("@lune/roblox")
local Host = require("../host")
local U = require("../util")
local CF = roblox.CFrame

return function(o)
	local want = serde.decode("json", fs.readFile(o.golden)) -- { id, root, tolerance, at = { { t, camera, who = { name = { joint = place } } } } }
	for _, tier in { "high", "low" } do
		local h = Host.new()
		local F = h.install(o.runtime, { [want.id] = o.effects[want.id] })
		local Rig = h.require(h.game:GetService("ReplicatedStorage").Flame.Motion.Rig)
		local bindings, bodies = { root = CF.new(table.unpack(want.root)) }, {}
		for i, name in want.fighters do
			local model, root = h.character(Rig.R15, Rig.ORDER, name)
			root.CFrame = CF.new(i * 9, 3, 30)
			bindings[name], bodies[name] = model, model
		end
		Host.sync(h.workspace)
		local cast = F.Play(want.id, { bindings = bindings, camera = "cinematic", quality = tier })
		U.check(cast.Status == "playing", `{want.id} {tier}: {cast.Error}`)
		local seen = 0
		for _, w in want.at do
			while cast:IsActive() and (cast.shown or -1) < w.t do
				h.frame(1 / 240)
			end
			if not cast:IsActive() then
				break
			end
			seen += 1
			for name, places in w.who do
				local model = bodies[name]
				local rig, joints = Rig.map(model)
				local pose = {}
				for j, m in joints do
					pose[j] = m.Transform
				end
				local _, parts = Rig.forward(pose, rig, model.PrimaryPart.CFrame)
				for j, p in places do
					local off = (parts[j].Position - roblox.Vector3.new(p[1], p[2], p[3])).Magnitude
					U.check(off < want.tolerance, `{want.id} {tier}: {name}'s {j} is {off} studs off at {w.t} s`)
				end
			end
			h.frame(1 / 240) -- the picture that shows these bodies has the camera of the next frame
			local eye = h.camera.CFrame.Position
			local off = (eye - roblox.Vector3.new(w.camera[1], w.camera[2], w.camera[3])).Magnitude
			U.check(off < want.tolerance * 2, `{want.id} {tier}: the camera is {off} studs off at {w.t} s`)
		end
		U.check(seen == #want.at, `{want.id} {tier}: only {seen} of {#want.at} moments were reached`)
		cast:Cancel()
		h.run(0.5)
		U.check(#cast.Warnings == 0, `{want.id} {tier}: {cast.Warnings[1]}`)
		U.clean(h, F, `{want.id} {tier}`)
	end
end
