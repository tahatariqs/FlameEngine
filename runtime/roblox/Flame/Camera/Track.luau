-- Directed camera for the viewer who asked for it, with strict ownership.
--   gameplay  (default) never touches the camera
--   accent    adds small shake on top of the player's own camera, nothing else
--   cinematic takes the camera, blends out of the player's view and back into it
-- One cast directs at a time. If the game swaps the camera, changes its type or gives a newer cast priority, Flame lets
-- go and restores only what is still its own.
local Choreo = require(script.Parent.Parent.Core.Choreo)
local Curve = require(script.Parent.Parent.Core.Curve)

local Players = game:GetService("Players")

local Track = {}
local owner: any = nil
local v3 = Vector3.new

local function subject(): BasePart?
	local player = Players.LocalPlayer
	local character = player and player.Character
	return character and character:FindFirstChild("HumanoidRootPart") :: any
end

local Claim = {}
Claim.__index = Claim

local function claim(cast: any): any
	local camera = workspace.CurrentCamera
	if not camera then
		return nil
	end
	if owner and owner.cast ~= cast then
		if (owner.cast.options.priority or 0) > (cast.options.priority or 0) then
			return nil
		end
		owner:drop()
	end
	local root = subject()
	owner = setmetatable({
		cast = cast,
		camera = camera,
		kind = camera.CameraType,
		start = camera.CFrame,
		fov = camera.FieldOfView,
		root = root,
		from = root and root.Position,
		amount = 1,
		users = 0,
	}, Claim)
	camera.CameraType = Enum.CameraType.Scriptable
	cast.camera = owner
	return owner
end

-- Still ours? Another script replacing the camera or its type means the game has moved on.
function Claim:held(): boolean
	return owner == self and workspace.CurrentCamera == self.camera and self.camera.CameraType == Enum.CameraType.Scriptable
end

-- Where the player's own view would be now, following their character's movement.
function Claim:home(): CFrame
	local root = self.root
	if root and root.Parent and self.from then
		return self.start + (root.Position - self.from)
	end
	return self.start
end

function Claim:write(pose: CFrame, fov: number)
	if self:held() and pose.X == pose.X then
		self.camera.CFrame, self.camera.FieldOfView = pose, fov
		self.wrote = fov
	end
end

-- Blend back over `seconds`, then hand over. The world effect keeps playing.
function Claim:release(seconds: number)
	if not self.leaving then
		self.leaving, self.amountFrom = math.max(seconds, 1e-3), self.amount
	end
end

function Claim:drop()
	if owner == self then
		local mine = self:held()
		owner = nil
		if mine then
			self.camera.CFrame = self:home()
			self.camera.CameraType = self.kind
		end
		-- Field of view goes back only if nobody changed it after us.
		if self.wrote and math.abs(self.camera.FieldOfView - self.wrote) < 0.01 then
			self.camera.FieldOfView = self.fov
		end
	end
	self.cast.camera = nil
	self.done = true
end

local function shakeScale(cast: any): number
	return if cast.deps.reducedMotion() then 0 else cast.intensity
end

local function accent(cast: any, layer: any)
	return {
		update = function(t: number)
			local camera = workspace.CurrentCamera
			local amp = Curve.value(layer.tracks.shake, t) * shakeScale(cast) * cast.alpha
			if camera and amp > 0 and not owner then
				-- Sideways offset and roll only. The player's look direction is untouched, so aim never drifts.
				local x, y, roll = Choreo.shake(t, amp)
				camera.CFrame = camera.CFrame * CFrame.new(x, y, 0) * CFrame.Angles(0, 0, math.rad(roll))
			end
		end,
	}
end

local rays = RaycastParams.new()
rays.FilterType = Enum.RaycastFilterType.Exclude

-- Pull the camera in front of anything solid between it and what it is looking at.
local function clear(cast: any, from: Vector3, to: Vector3): Vector3
	local skip: { Instance } = { cast:folder() }
	local root = subject()
	if root and root.Parent then
		table.insert(skip, root.Parent)
	end
	rays.FilterDescendantsInstances = skip
	local hit = workspace:Raycast(from, to - from, rays)
	if hit then
		return hit.Position + (from - to).Unit * 0.5
	end
	return to
end

function Track.camera(cast: any, layer: any, live: any)
	local policy = cast.options.camera
	if policy == "accent" then
		return accent(cast, layer)
	elseif policy ~= "cinematic" then
		return nil
	end
	local c = cast.camera or claim(cast)
	if not c then
		return nil
	end
	c.users += 1
	live.scope:add(function()
		c.users -= 1
		if c.users <= 0 and not c.done then
			c:drop()
		end
	end)
	local tr = layer.tracks
	return {
		update = function(t: number, dt: number)
			if c.done then
				return
			end
			if cast.shown and layer.start <= cast.shown then -- a film cut: the camera cuts on the frame on which the bodies do
				t = math.min(t, cast.shown)
			end
			if not c:held() then
				c:drop()
				return
			end
			local pose = cast:frame(layer, live)
			if not pose then
				return
			end
			if c.leaving then
				c.amount = math.max(0, c.amount - c.amountFrom * dt / c.leaving)
				if c.amount <= 0 then
					c:drop()
					return
				end
			end
			local weight = Curve.value(tr.weight, t) * c.amount
			local at = pose * v3(Curve.sample3(tr.position, t))
			local look = pose * v3(Curve.sample3(tr.lookAt, t))
			if layer.collide then
				at = clear(cast, look, at)
			end
			local shot = CFrame.lookAt(at, look)
			local calm = cast.deps.reducedMotion()
			local x, y, roll = Choreo.shake(t, Curve.value(tr.shake, t) * shakeScale(cast))
			shot = shot * CFrame.new(x, y, 0) * CFrame.Angles(0, 0, math.rad(roll + (if calm then 0 else Curve.value(tr.roll, t))))
			local pitch, yaw = Choreo.shakeTurn(t, Curve.value(tr.shakeTurn, t) * shakeScale(cast))
			if layer.handheld and not calm then
				local a, b, d = Choreo.handheld(t, layer.handheld)
				pitch += a
				yaw += b
				shot *= CFrame.Angles(0, 0, math.rad(d))
			end
			shot *= CFrame.fromEulerAnglesYXZ(math.rad(pitch), math.rad(yaw), 0)
			local fov = c.fov + ((if calm then c.fov else Curve.value(tr.fov, t)) - c.fov) * weight
			c:write(c:home():Lerp(shot, weight), fov)
		end,
	}
end

return Track
