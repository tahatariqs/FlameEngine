-- Camera ownership: directed shots give the view back, and never fight the game.
local roblox = require("@lune/roblox")
local Host = require("../host")
local U = require("../util")
local CF, E = roblox.CFrame, roblox.Enum.CameraType

return function(o)
	local h = Host.new()
	local F = h.install(o.runtime, o.effects)
	local Rig = h.require(h.game:GetService("ReplicatedStorage").Flame.Motion.Rig)
	local plan = h.require(h.effects["black-hole"].high)
	local function play(options)
		options.bindings = U.bindings(h, plan, Rig)
		options.quality = "high"
		return F.Play("black-hole", options)
	end
	local home = h.camera.CFrame
	local function moved()
		return (h.camera.CFrame.Position - home.Position).Magnitude > 0.5
	end
	local function restored(label)
		U.check(h.camera.CameraType == E.Custom, label .. ": camera type not restored")
		U.check(h.camera.FieldOfView == 70, `{label}: field of view is {h.camera.FieldOfView}`)
		U.check((h.camera.CFrame.Position - home.Position).Magnitude < 0.01, label .. ": the view did not come back")
	end

	local cast = play({ camera = "gameplay" })
	h.run(8.1)
	U.check(cast.Reason == "completed" and not moved() and h.camera.CameraType == E.Custom, "gameplay must never touch the camera")

	cast = play({ camera = "accent" })
	h.run(6.52)
	U.check(h.camera.CameraType == E.Custom, "accent must not take the camera")
	U.check(h.camera.CFrame.LookVector:Dot(home.LookVector) > 0.99999, "accent must not turn the player's aim")
	cast:Cancel()
	h.camera.CFrame = home

	cast = play({ camera = "cinematic" })
	h.run(4)
	U.check(moved() and h.camera.CameraType == E.Scriptable, "cinematic must direct the shot")
	h.run(4.2)
	restored("finished shot")

	-- Skipping hands the view back while the world effect carries on.
	cast = play({ camera = "cinematic" })
	h.run(4)
	cast:ReleaseCamera(0.3)
	h.run(0.5)
	restored("skipped shot")
	U.check(cast.Status == "playing", "skipping the camera must not stop the effect")
	cast:Cancel()

	-- Two directed casts: the newer one takes over, and the view still comes back once.
	local a = play({ camera = "cinematic" })
	h.run(3)
	local b = play({ camera = "cinematic" })
	h.run(1)
	a:Cancel()
	U.check(h.camera.CameraType == E.Scriptable, "ending the older cast must not steal the newer one's shot")
	h.run(1)
	b:Cancel()
	restored("two directed casts")

	-- An important shot is not interrupted by an ordinary one.
	a = play({ camera = "cinematic", priority = 5 })
	h.run(3)
	b = play({ camera = "cinematic" })
	h.run(0.5)
	U.check(a.camera and not b.camera, "a lower priority must not take the camera")
	F.StopAll()
	restored("priority")

	-- The game takes the camera back mid-shot: Flame lets go and leaves the game's choice alone.
	cast = play({ camera = "cinematic" })
	h.run(3)
	h.camera.CameraType = E.Track
	h.run(1)
	U.check(h.camera.CameraType == E.Track, "Flame fought the game for the camera")
	cast:Cancel()
	U.check(h.camera.CameraType == E.Track, "ending the cast overwrote the game's camera type")
	h.camera.CameraType = E.Custom
	h.camera.CFrame, h.camera.FieldOfView = home, 70

	-- The camera is replaced, as on respawn.
	cast = play({ camera = "cinematic" })
	h.run(3)
	local new = roblox.Instance.new("Camera")
	new.CFrame, new.FieldOfView = CF.new(1, 2, 3), 55
	new.Parent = h.workspace
	h.workspace.CurrentCamera = new
	h.run(1)
	cast:Cancel()
	U.check(new.FieldOfView == 55 and new.CFrame.Position.X == 1, "the replacement camera was changed")

	-- Something solid between the subject and the lens pulls the shot forward.
	h.workspace.CurrentCamera = h.camera
	h.camera.CFrame, h.camera.FieldOfView, h.camera.CameraType = home, 70, E.Custom
	h.raycast = function(from, direction)
		return { Position = from + direction * 0.5 }
	end
	cast = play({ camera = "cinematic" })
	h.run(4)
	local look = CF.new(1, 4, -11).Position
	U.check((h.camera.CFrame.Position - look).Magnitude < 20, "the shot went through a wall")
	cast:Cancel()
	U.clean(h, F, "camera")
end
