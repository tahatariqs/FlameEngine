-- Somebody cut in two in the simulated game: before that moment they are whole, after it every piece is where the fight was worked out to have it,
-- and when the cast ends they are whole again. Also when the game cannot divide parts.
local fs = require("@lune/fs")
local serde = require("@lune/serde")
local roblox = require("@lune/roblox")
local Host = require("../host")
local U = require("../util")
local CF, V3 = roblox.CFrame, roblox.Vector3

return function(o)
	local want = serde.decode("json", fs.readFile(o.golden)) -- { id, who, fighters, cut, t, up, down, loose = { part = place } }
	for _, case in { { cut = true, editable = true }, { cut = true, editable = false }, { cut = false, editable = true } } do
		local h = Host.new(case)
		local label = serde.encode("json", case)
		local F = h.install(o.runtime, { [want.id] = o.effects[want.id] })
		local Rig = h.require(h.game:GetService("ReplicatedStorage").Flame.Motion.Rig)
		local bindings = { root = CF.new() }
		for i, name in want.fighters do
			local model, root = h.character(Rig.R15, Rig.ORDER, name)
			root.CFrame = CF.new(i * 9, 3, 30)
			bindings[name] = model
			local shirt = roblox.Instance.new("Shirt")
			shirt.Parent = model
			local mind = roblox.Instance.new("Humanoid")
			mind.Parent = model
			for joint, part in want.names do -- the names and sizes of a real character
				local p = model:FindFirstChild(joint .. "Part")
				p.Name, p.Size = part, V3.new(table.unpack(want.sizes[part]))
				p.LocalTransparencyModifier = 0 -- the simulated host has no default for it
			end
		end
		Host.sync(h.workspace)
		local model = bindings[want.who]
		local torso = model.UpperTorso
		local cast = F.Play(want.id, { bindings = bindings, camera = "cinematic", quality = "high" })
		U.check(cast.Status == "playing", `{label}: {cast.Error}`)
		while cast:IsActive() and (cast.shown or -1) < want.cut - 0.05 do
			h.frame(1 / 60)
		end
		U.check(torso.LocalTransparencyModifier == 0, `{label}: the body is hidden before the cut`)
		while cast:IsActive() and (cast.shown or -1) < want.t do
			h.frame(1 / 240)
		end
		local pieces = {}
		for _, d in h.workspace:GetDescendants() do
			if d:IsA("Model") and (d.Name == "Upper" or d.Name == "Lower" or d.Name == "Left" or d.Name == "Right") then
				pieces[d.Name] = d
			end
		end
		if case.cut then
			U.check(torso.LocalTransparencyModifier == 1, `{label}: the whole body is still there`)
			U.check(pieces.Upper and pieces.Lower, `{label}: the halves are missing`)
			U.check(pieces.Upper and pieces.Upper:FindFirstChildOfClass("Shirt") ~= nil, `{label}: the upper half has lost its shirt`)
			local rig, joints = Rig.map(model)
			local pose = {}
			for j, m in joints do
				pose[j] = m.Transform
			end
			local _, parts = Rig.forward(pose, rig, model.PrimaryPart.CFrame)
			local function near(piece, at, p, what)
				local off = (at.Position - V3.new(p[1], p[2], p[3])).Magnitude
				U.check(off < 0.12, `{label}: {what} is {off} studs off`)
			end
			local function hung(half, name)
				local piece = half and half:FindFirstChild(name)
				return piece, piece and piece:FindFirstChildOfClass("Weld")
			end
			local up, w = hung(pieces.Upper, "UpperTorso")
			U.check(w and w.Part0 == torso, `{label}: the upper half does not go with the chest`)
			near(up, parts.Waist * w.C0, want.up, "the upper half")
			local low, v = hung(pieces.Lower, "UpperTorso")
			U.check(v and v.Part0 == model.LowerTorso, `{label}: the lower half does not go with the hips`)
			near(low, parts.Root * v.C0, want.down, "the lower half")
			for side, list in want.loose do
				for name, p in list do
					local piece = pieces[side] and pieces[side]:FindFirstChild(name)
					if U.check(piece, `{label}: {name} did not come off`) then
						near(piece, piece.CFrame, p, name)
					end
				end
			end
			local meat = 0
			for _, half in pieces do
				for _, d in half:GetChildren() do
					meat += if d:IsA("MeshPart") and d.Name == "MeshPart" then 1 else 0
				end
			end
			U.check((meat > 0) == case.editable, `{label}: {meat} faces of flesh`)
		else
			U.check(torso.LocalTransparencyModifier == 0 and not pieces.Upper, `{label}: hidden, although it could not be divided`)
			U.check(#cast.Warnings > 0, `{label}: nobody was told`)
		end
		cast:Cancel()
		h.run(0.5)
		U.check(torso.LocalTransparencyModifier == 0, `{label}: the body did not come back`)
		U.clean(h, F, label)
	end
end
