-- Particle layers. A burst fires once at its start; a stream follows a rate curve. Roblox picks each particle's own
-- random values, so counts, timing and ranges are exact while individual paths differ between viewers.
local Curve = require(script.Parent.Parent.Core.Curve)
local Native = require(script.Parent.Parent.Core.Native)

local Emitters = {}
local LAYOUT = { [2] = "Grid2x2", [4] = "Grid4x4", [8] = "Grid8x8" }

local function build(cast: any, layer: any, live: any)
	local pose = cast:frame(layer, live)
	local image = cast:image(layer.asset)
	local em = layer.emitter
	local host, place
	if em then -- shaped emission needs a real part; Roblox ignores the shape on an attachment
		host = live.scope:add(
			Native.ghost(
				Native.make(
					"Part",
					{ Name = layer.id, Transparency = 1, Size = Vector3.new(em.size[1], em.size[2], em.size[3]), CFrame = pose }
				)
			)
		)
		host.Parent = cast:folder()
		place = function(at: CFrame)
			host.CFrame = at
		end
	else
		host = Native.borrow(live.scope, "Attachment", cast:anchor())
		place = function(at: CFrame)
			cast:place(host, at)
		end
	end
	place(pose)
	local calm = cast:calm(layer)
	local e = live.scope:add(Instance.new("ParticleEmitter"))
	e.Enabled = false
	e.Rate = 0
	Native.texture(e, image)
	e.Lifetime = NumberRange.new(layer.lifetime[1], layer.lifetime[2])
	e.Speed = NumberRange.new(layer.speed[1], layer.speed[2])
	e.SpreadAngle = Vector2.new(layer.spread[1], layer.spread[2])
	e.Drag = layer.drag
	e.Acceleration = Vector3.new(layer.acceleration[1], layer.acceleration[2], layer.acceleration[3])
	e.Size = Native.numbers(layer.size)
	e.Squash = Native.numbers(layer.squash)
	e.Transparency = Native.numbers(layer.opacity, function(o)
		return 1 - o * (if layer.flash then calm else 1)
	end)
	e.Color = Native.colors(layer.color, cast:tint(layer))
	e.Rotation = NumberRange.new(layer.rotationRange[1], layer.rotationRange[2])
	e.RotSpeed = NumberRange.new(layer.rotationSpeed[1], layer.rotationSpeed[2])
	e.LightEmission = layer.lightEmission
	e.LightInfluence = layer.lightInfluence
	e.Brightness = layer.brightness
	e.VelocityInheritance = layer.inherit
	e.ZOffset = layer.zOffset
	e.Orientation = (Enum.ParticleOrientation :: any)[layer.orientation]
	e.EmissionDirection = Enum.NormalId.Top
	e.LockedToPart = layer.space == "local"
	if em then
		e.Shape = (Enum.ParticleEmitterShape :: any)[em.shape]
		e.ShapeStyle = if em.surface then Enum.ParticleEmitterShapeStyle.Surface else Enum.ParticleEmitterShapeStyle.Volume
		e.ShapeInOut = if em.inward then Enum.ParticleEmitterShapeInOut.Inward else Enum.ParticleEmitterShapeInOut.Outward
		e.ShapePartial = em.partial
	end
	local book = image and image.flipbook
	if book then
		e.FlipbookLayout = (Enum.ParticleFlipbookLayout :: any)[book.layout]
		e.FlipbookMode = (Enum.ParticleFlipbookMode :: any)[book.mode]
		e.FlipbookStartRandom = book.startRandom
	end
	e.Name = layer.id
	e.Parent = host
	return e, place
end

function Emitters.burst(cast: any, layer: any, live: any, late: number)
	local e, place = build(cast, layer, live)
	-- Someone who joins mid-effect should not see an old hit play from its beginning.
	if late <= 0.15 then
		e:Emit(math.max(1, math.round(layer.count * cast.intensity * cast.detail)))
	end
	return {
		hold = function(on: boolean)
			e.TimeScale = if on then 0 else 1
		end,
		update = if layer.space == "local"
			then function()
				local pose = cast:frame(layer, live)
				if pose then
					place(pose)
				end
			end
			else nil,
	}
end

function Emitters.stream(cast: any, layer: any, live: any)
	local e, place = build(cast, layer, live)
	local stopped, last = false, -1
	local source = { space = "local", binding = layer.binding, offset = layer.offset, rotation = layer.rotation }
	return {
		update = function(t: number)
			if stopped then
				return
			end
			local pose = cast:frame(source, live) -- the source keeps moving; released particles follow LockedToPart
			if pose then
				place(pose)
			end
			local rate = Curve.value(layer.tracks.rate, t) * cast.intensity * cast.detail * cast.alpha
			if math.abs(rate - last) > 0.25 or (rate <= 0) ~= (last <= 0) then
				last = rate
				e.Rate = rate
				e.Enabled = rate > 0
			end
		end,
		hold = function(on: boolean)
			e.TimeScale = if on then 0 else 1
		end,
		stop = function()
			stopped = true
			e.Enabled = false
		end,
	}
end

Emitters.LAYOUT = LAYOUT
return Emitters
