-- Motion on real joint objects: other animation, other proportions, ownership, release, and use without the VFX folder.
local roblox = require("@lune/roblox")
local Host = require("../host")
local U = require("../util")
local CF, V3 = roblox.CFrame, roblox.Vector3

return function(o)
	-- Installed without VFX, the motion-only effects still run.
	local h = Host.new()
	local F = h.install(o.runtime, o.effects, { VFX = true })
	local Rig = h.require(h.game:GetService("ReplicatedStorage").Flame.Motion.Rig)
	local function joint(model, name)
		for _, d in model:GetDescendants() do
			if d.Name == name and d:IsA("Motor6D") then
				return d
			end
		end
	end
	local function parts(model)
		local rig, joints = Rig.map(model)
		local pose = {}
		for name, j in joints do
			pose[name] = j.Transform
		end
		local _, p = Rig.forward(pose, rig, model.PrimaryPart.CFrame)
		return p
	end
	local model, root = h.character(Rig.R15, Rig.ORDER, "Lifter")
	local before = root.CFrame
	local cast = F.Play("heavy-lift", { bindings = { actor = model } })
	U.check(cast.Status == "playing", `motion without VFX: {cast.Error}`)
	h.run(1.5)
	local planted = parts(model).LeftAnkle
	local slide = 0
	for _ = 1, 240 do
		h.frame(1 / 60)
		slide = math.max(slide, (parts(model).LeftAnkle.Position - planted.Position).Magnitude)
	end
	U.check(slide < 0.05, `the planted foot slid {slide} studs`)
	U.check(root.CFrame == before, "motion moved the character's root")
	h.run(1)
	U.check(cast.Reason == "completed" and #cast.Warnings == 0, `heavy-lift: {cast.Reason} {cast.Warnings[1]}`)
	U.check(joint(model, "Root").Transform == CF.new(), "joints must return to rest")
	U.clean(h, F, "motion without VFX")

	-- A different build of character plants its feet at its own height.
	local tall = h.character(Rig.R15, Rig.ORDER, "Tall", 1.5)
	cast = F.Play("heavy-lift", { bindings = { actor = tall } })
	h.run(3)
	local foot, ground = parts(tall).LeftAnkle.Position.Y, 3 + (-1 - 0.2 - 0.421 - 0.401 - 0.379 - 0.548 - 0.102 + 0.2) * 1.5
	U.near(foot, ground, 0.05, "a taller rig's foot height")
	cast:Cancel()

	-- An Animator writing every frame is blended with, not fought, and is untouched afterwards.
	local neck = joint(model, "Neck")
	h.animate = function()
		neck.Transform = CF.Angles(0, 0.3, 0)
	end
	cast = F.Play("heavy-lift", { bindings = { actor = model } })
	h.run(1)
	U.check(neck.Transform ~= CF.Angles(0, 0.3, 0), "the clip must show over the animation")
	cast:Stop(0.3)
	h.run(0.5)
	U.check((neck.Transform.LookVector - CF.Angles(0, 0.3, 0).LookVector).Magnitude < 1e-3, "the animation must be back after the fade")
	h.animate = nil
	neck.Transform = CF.new()

	-- Two casts on one body: the newer takes the joints, and the rest pose survives both.
	local a = F.Play("heavy-lift", { bindings = { actor = model } })
	h.run(1)
	local b = F.Play("heavy-lift", { bindings = { actor = model } })
	h.run(1)
	a:Cancel()
	h.run(0.2)
	U.check(joint(model, "LeftKnee").Transform ~= CF.new(), "ending the older cast must not drop the newer pose")
	b:Cancel()
	for _, name in Rig.ORDER do
		U.check(joint(model, name).Transform == CF.new(), `{name} was left posed after two casts`)
	end

	-- Reaching: on target, out of range, and a target that vanishes.
	local goal = roblox.Instance.new("Part")
	goal.CFrame = CF.new(-1.4, 4.2, -1.2)
	goal.Parent = h.workspace
	cast = F.Play("tool-reach", { bindings = { actor = model, goal = goal } })
	h.run(1.2)
	goal.CFrame = CF.new(parts(model).LeftShoulder.Position + V3.new(-0.3, 0.1, -0.7))
	h.run(0.2)
	local p = parts(model)
	local hand = p.LeftWrist.Position
	U.check((hand - goal.CFrame.Position).Magnitude < 0.12, `the hand is {(hand - goal.CFrame.Position).Magnitude} studs from its goal`)
	goal.CFrame = CF.new(-3, 9, -40)
	h.run(0.2)
	p = parts(model)
	for name, cf in p do
		U.check(cf.X == cf.X, name .. " became NaN out of reach")
	end
	U.check((p.LeftWrist.Position - p.LeftShoulder.Position).Magnitude > 1.1, "an unreachable goal should straighten the arm")
	goal.Parent = nil
	h.run(3)
	U.check(cast.Reason ~= nil, "a vanished goal must not hang the cast")
	U.clean(h, F, "reach")

	-- Path: only a binding marked for it moves, and it goes home unless the game moved it meanwhile.
	local car = roblox.Instance.new("Part")
	car.CFrame = CF.new(5, 10, 5)
	car.Parent = h.workspace
	cast = F.Play("ramp-landing", { bindings = { car = car } })
	h.run(1)
	U.check((car.CFrame.Position - V3.new(5, 10, 5)).Magnitude > 5, "the display car did not move")
	cast:Cancel()
	U.check((car.CFrame.Position - V3.new(5, 10, 5)).Magnitude < 1e-4, "the display car did not go home")
	cast = F.Play("ramp-landing", { bindings = { car = car } })
	h.run(1)
	cast.paused = true
	car.CFrame = CF.new(0, 50, 0)
	cast:Cancel()
	U.check(car.CFrame.Position.Y == 50, "Flame overrode where the game put the car")

	-- The NPC entrance: skipping half way hands back the view and stops the walk.
	local npc = h.character(Rig.R15, Rig.ORDER, "Npc")
	cast = F.Play("npc-entrance", { bindings = { npc = npc, mark = CF.new(0, 3, -11) }, camera = "cinematic" })
	h.run(2)
	U.check(h.camera.CameraType == roblox.Enum.CameraType.Scriptable, "the entrance must be directed")
	cast:Stop(0.3)
	h.run(0.6)
	U.check(h.camera.CameraType == roblox.Enum.CameraType.Custom and cast.Reason == "stopped", "skipping must restore control")
	U.clean(h, F, "entrance")

	-- Animation markers: whichever of the track and the clock is first fires the event, once.
	local track = { signal = Host.signal() }
	function track.GetMarkerReachedSignal()
		return track.signal
	end
	local fired = 0
	cast = F.Play("heavy-lift", {
		bindings = { actor = model },
		onMarker = function(m)
			if m == "grip" then
				fired += 1
			end
		end,
	})
	F.Motion.Follow(track, cast, { "grip" })
	h.run(1.5)
	track.signal.fire()
	U.check(fired == 1, "the animation marker must fire the event early")
	h.run(2)
	track.signal.fire()
	U.check(fired == 1, `the event fired {fired} times`)
	cast:Cancel()
	U.check(#track.signal.list == 0, "a marker connection was left behind")

	-- Springs settle at the same place whatever the frame rate.
	local Spring = h.require(h.game:GetService("ReplicatedStorage").Flame.Motion.Spring)
	for _, z in { 0.4, 1, 2.2 } do
		local ends = {}
		for _, fps in { 12, 60, 240 } do
			local x, v = 1, 0
			for _ = 1, fps // 2 do
				x, v = Spring.step(x, v, 0.2, 90, z, 1 / fps)
			end
			table.insert(ends, x)
		end
		U.near(ends[1], ends[3], 1e-6, `spring damping {z}`)
	end
end
