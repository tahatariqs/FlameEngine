-- Volumetric air for a whole place: fog banks, lamps whose light stands in the air, sun that falls through openings, and smoke.
-- Everything is set up in Studio with a tag and attributes, no code (CollectionService tags; every attribute may be left out):
--   FlameFog     a part: fog fills its box.        Density 0-1, Color, Drift (Vector3), Follow (true = a box that stays round the player)
--   FlameLight   a SpotLight, SurfaceLight or PointLight: fog and smoke light up in it, and its beam can be seen.   Air 0-1 how much, Power
--   FlameShafts  a part as large as the opening (window, broken roof): sun falls through it.   Power, Count, Reach, Color
--   FlameSmoke   a part or attachment: smoke comes out of it.   Kind (tire, exhaust, plume, fire, soot, dust, rocket), On, Size, Density, Color
-- It only draws on this player's screen. Things far away or beyond the budget rest; the nearest ones go first.
local CollectionService = game:GetService("CollectionService")
local Lighting = game:GetService("Lighting")
local Curve = require(script.Parent.Parent.Core.Curve)
local Host = require(script.Parent.Parent.Core.Host)
local Native = require(script.Parent.Parent.Core.Native)
local Scope = require(script.Parent.Parent.Core.Scope)
local Volume = require(script.Parent.Volume)

local Air = {}
Air.__index = Air

local TAGS = { "FlameFog", "FlameLight", "FlameShafts", "FlameSmoke" }
local LOOK = 0.25 -- seconds between two looks at what is near
local LAMPS = 4 -- lights one cloud answers to at the same time
local DOWN = Vector3.new(0, -1, 0)
local FACES = {
	Front = Vector3.new(0, 0, -1),
	Back = Vector3.new(0, 0, 1),
	Top = Vector3.new(0, 1, 0),
	Bottom = DOWN,
	Left = Vector3.new(-1, 0, 0),
	Right = Vector3.new(1, 0, 0),
}

local function flat(x: number, y: number?, z: number?): any
	return { n = 1, t = { 0 }, v = if y then { x, y, z } else { x }, e = { 1 } }
end

local function ask(inst: Instance, name: string, default: any): any
	local v = inst:GetAttribute(name)
	return if v ~= nil and typeof(v) == typeof(default) then v else default
end

local function home(inst: any): CFrame?
	if not inst.Parent then
		return nil
	elseif inst:IsA("Attachment") then
		return inst.WorldCFrame
	elseif inst:IsA("BasePart") then
		return inst.CFrame
	elseif inst:IsA("Light") then
		return home(inst.Parent)
	end
	return nil
end

-- Where a lamp stands and which way it shines: a frame that looks along the light.
local function shines(light: any): CFrame?
	local at = home(light)
	if not at then
		return nil
	end
	local way = if light:IsA("PointLight") then Vector3.new(0, 0, -1) else FACES[light.Face.Name]
	local D = at:VectorToWorldSpace(way)
	local P = at.Position
	if light.Parent:IsA("BasePart") then
		P += at:VectorToWorldSpace(way * light.Parent.Size * 0.5)
	end
	return CFrame.lookAt(P, P + D, if math.abs(D.Y) > 0.95 then Vector3.xAxis else Vector3.yAxis)
end

-- What Volume.volume needs to know about its cast, for one thing that stands in the place.
function Air:stage(thing: any): any
	local air, scope = self, thing.scope
	local part, origin
	local stage = { alpha = 0, options = {} }
	stage.bindings = {
		get = function(_, name: string?): CFrame?
			local lamp = name and air.lamps[name]
			return if lamp then lamp.frame else home(thing.inst)
		end,
	}
	function stage.frame(_): CFrame?
		return home(thing.inst)
	end
	function stage.anchor(_): any
		if not part then
			origin = (home(thing.inst) or CFrame.identity).Position
			part = scope:add(
				Native.make("Part", { Name = "Air", Size = Vector3.one * 0.05, Transparency = 1, CFrame = CFrame.new(origin) }, nil)
			)
			Native.ghost(part)
			part.Parent = air.folder
		end
		return part
	end
	function stage.place(_, attachment: any, pose: CFrame)
		attachment.CFrame = pose - origin
	end
	function stage.image(_, asset: string): any
		return air.image(asset)
	end
	function stage.color(_, _, curve: any, t: number): Color3
		local r, g, b = Curve.sample3(curve, t)
		return ask(thing.inst, "Color", Color3.new(r, g, b))
	end
	return stage
end

-- A layer of the pattern, made fit for one thing. `share` = how many of its pieces it may have.
function Air:layer(name: string, share: number, change: { [string]: any }): any
	local old = self.patterns[name]
	local layer = table.clone(old)
	local n = math.max(6, math.floor(old.count * share + 0.5))
	local grow = math.sqrt(old.count / n)
	layer.count, layer.sizes, layer.lamps = n, { old.sizes[1] * grow, old.sizes[2] * grow }, {}
	layer.tracks = table.clone(old.tracks)
	for k, v in change do
		layer[k] = v
	end
	return layer
end

function Air:on(thing: any, now: number, share: number)
	local inst = thing.inst
	thing.scope = Scope.new()
	local stage = self:stage(thing)
	local layer
	if thing.tag == "FlameFog" then
		local size = inst.Size
		local wide = math.sqrt(size.X * size.Z)
		layer = self:layer("fog", share, { start = now, area = { size.X, size.Y, size.Z }, follow = ask(inst, "Follow", false) })
		local d = ask(inst, "Drift", Vector3.new(layer.wind[1], layer.wind[2], layer.wind[3]))
		layer.wind = { d.X, d.Y, d.Z }
		local big = wide / math.sqrt(layer.count) * 2.1
		layer.sizes = { big, big * 1.9 }
		layer.floor = 0
		layer.tracks.opacity, layer.tracks.size = flat(ask(inst, "Density", 0.24)), flat(1)
	elseif thing.tag == "FlameSmoke" then
		local kind = ask(inst, "Kind", "plume")
		if not self.patterns[kind] then
			warn(`[Flame] {inst:GetFullName()}: there is no smoke of the kind '{kind}'`)
			kind = "plume"
		end
		layer = self:layer(kind, share, { start = now, stop = math.huge })
		local own = Curve.value(layer.tracks.opacity, self.patterns[kind].start + 0.5)
		layer.tracks.opacity, layer.tracks.rate = flat(ask(inst, "Density", own)), flat(1)
		layer.tracks.size = flat(ask(inst, "Size", layer.sizes[2]) / layer.sizes[2])
		local at = home(inst)
		layer.floor = nil
		if at then
			local hit = workspace:Raycast(at.Position, DOWN * 60)
			layer.floor = if hit then hit.Position.Y else nil
		end
	elseif thing.tag == "FlameLight" then
		layer = self:layer("beam", share, { start = now })
	end
	if layer then
		local glow, warm = layer.tracks.glow, layer.tracks.glowColor
		layer.tracks.glow = flat(Curve.value(glow, 0.5))
		layer.tracks.glowColor = flat(Curve.sample3(warm, 0.5))
		local r, g, b = Curve.sample3(layer.tracks.color, 0.5)
		layer.tracks.color = flat(r, g, b)
		layer.lamps = { self.dark } -- a cloud that starts with a lamp keeps the pieces that glow
		thing.layer, thing.live = layer, { scope = thing.scope }
		thing.run = Volume.volume(stage, layer, thing.live)
	end
	if thing.tag == "FlameLight" or thing.tag == "FlameShafts" then
		thing.beams = {}
		for i = 1, if thing.tag == "FlameLight" then 1 else math.clamp(math.floor(ask(inst, "Count", 5)), 1, 12) do
			local anchor = stage:anchor()
			local a, b = Native.borrow(thing.scope, "Attachment", anchor), Native.borrow(thing.scope, "Attachment", anchor)
			local beam = Native.borrow(thing.scope, "Beam", anchor)
			beam.Attachment0, beam.Attachment1 = a, b
			beam.FaceCamera, beam.Segments = true, 6
			beam.LightEmission, beam.LightInfluence, beam.ZOffset = 1, 0, 0
			beam.TextureMode, beam.TextureLength, beam.TextureSpeed = Enum.TextureMode.Stretch, 1, 0
			beam.CurveSize0, beam.CurveSize1 = 0, 0
			Native.texture(beam, self.image(if thing.tag == "FlameLight" then "cone" else `shaft-{i % 2 + 1}`))
			beam.Enabled = false
			thing.beams[i] = { a = a, b = b, beam = beam }
		end
	end
	thing.stage = stage
	thing.share = share
end

function Air:off(thing: any)
	if thing.scope then
		thing.scope:clean()
	end
	thing.scope, thing.run, thing.layer, thing.live, thing.stage, thing.beams, thing.ending = nil, nil, nil, nil, nil, nil, nil
end

-- The lamps that reach a place, the strongest first.
function Air:near(P: Vector3, wide: number, but: string?): { any }
	local got = {}
	for name, lamp in self.lamps do
		if name ~= but and lamp.power > 0 then
			local r = (lamp.frame.Position - P).Magnitude - wide
			if r < lamp.row.range then
				table.insert(got, { lamp.power * (1 - math.max(r, 0) / lamp.row.range), lamp.row })
			end
		end
	end
	table.sort(got, function(a, b)
		return a[1] > b[1]
	end)
	local out = {}
	for i = 1, math.min(LAMPS, #got) do
		out[i] = got[i][2]
	end
	return out
end

-- What is near, what may be on, and which lamps shine where. A few times a second.
function Air:look(now: number)
	local eye = workspace.CurrentCamera.CFrame.Position
	local level = Host.graphicsLevel() or (if Host.touchOnly() then 4 else 8)
	local share = math.clamp(level / 8, 0.3, 1)
	local budget = self.budget * share
	local sun = Lighting:GetSunDirection()
	local day = sun.Y > 0.05
	self.sun = if day then sun else Lighting:GetMoonDirection()
	self.sunPower = if day then 1 else 0.22
	local list = {}
	for inst, thing in self.things do
		local at = home(inst)
		if at then
			local size = if inst:IsA("BasePart") then inst.Size.Magnitude / 2 else 0
			thing.away = math.max(0, (at.Position - eye).Magnitude - size)
			if thing.tag == "FlameFog" and ask(inst, "Follow", false) then
				thing.away = 0
			end
			table.insert(list, thing)
		elseif thing.scope then
			self:off(thing)
		end
		if thing.tag == "FlameLight" then
			local frame = at and shines(inst)
			local lamp = self.lamps[thing.name]
			if not frame then
				self.lamps[thing.name] = nil
			else
				if not lamp then
					lamp = {
						power = 0,
						row = {
							binding = thing.name,
							offset = { 0, 0, 0 },
							toward = { 0, 0, -1 },
							color = { 0, 0, 0 },
							power = flat(0),
							bars = 0,
							dims = 0.6,
						},
					}
					self.lamps[thing.name] = lamp
				end
				local range = inst.Range * ask(inst, "Reach", 1.4)
				local hit = if inst:IsA("PointLight")
					then nil
					else workspace:Raycast(frame.Position + frame.LookVector * 0.6, frame.LookVector * range)
				lamp.frame, lamp.reach = frame, if hit then hit.Distance + 1.2 else range
				lamp.row.range = range
				lamp.row.cone = if inst:IsA("PointLight") then 180 else math.min(inst.Angle, 150)
			end
		end
	end
	table.sort(list, function(a, b)
		return a.away < b.away
	end)
	local used = 0
	for _, thing in list do
		local wants = thing.away < self.distance
		if thing.tag == "FlameSmoke" then
			wants = wants and (ask(thing.inst, "On", true) or thing.scope ~= nil)
			if thing.scope and not ask(thing.inst, "On", true) then -- the source stops, what is in the air drifts away
				if not thing.ending then
					thing.ending = now
					thing.layer.stop = now
				elseif now > thing.ending + thing.layer.life then
					wants = false
				end
			elseif thing.ending and ask(thing.inst, "On", true) then
				self:off(thing)
			end
		end
		local name = if thing.tag == "FlameFog" then "fog" elseif thing.tag == "FlameLight" then "beam" else ask(thing.inst, "Kind", "plume")
		local cost = if thing.tag == "FlameShafts" then 6 else (self.patterns[name] or self.patterns.plume).count * share
		if wants and used + cost > budget then
			wants = false
		end
		if wants then
			used += cost
			if thing.scope and math.abs(thing.share - share) > 0.2 then
				self:off(thing)
			end
			if not thing.scope then
				self:on(thing, now, share)
			end
		elseif thing.scope then
			self:off(thing)
		end
		if thing.run and thing.tag ~= "FlameLight" then
			local inst = thing.inst
			local rows = self:near((home(inst) :: CFrame).Position, if inst:IsA("BasePart") then inst.Size.Magnitude / 2 else 8)
			thing.layer.lamps = if #rows > 0 then rows else { self.dark }
		end
	end
	self.used = used
end

function Air:step(dt: number)
	local now = Host.now()
	if now >= self.next then
		self.next = now + LOOK
		self:look(now)
	end
	for inst, thing in self.things do
		local lamp = self.lamps[thing.name]
		if lamp then -- a lamp that moves or blinks is followed every frame
			lamp.frame = shines(inst) or lamp.frame
			lamp.power = if inst.Enabled then inst.Brightness * ask(inst, "Power", 1) else 0
			local c = inst.Color
			lamp.row.color = { c.R, c.G, c.B }
			lamp.row.power = flat(1.7 * lamp.power)
		end
	end
	for inst, thing in self.things do
		if not thing.scope then
			continue
		end
		thing.stage.alpha = math.min(1, thing.stage.alpha + dt / 0.6)
		local clear = thing.stage.alpha
		if thing.tag == "FlameLight" then
			local lamp = self.lamps[thing.name]
			local seen = if inst:IsA("PointLight") then 0 else ask(inst, "Air", 0.5) * clear
			local on = lamp.power > 0.01 and seen > 0.01
			local q = thing.beams[1]
			if on then
				local P, D, long = lamp.frame.Position, lamp.frame.LookVector, lamp.row.range
				local wide = 2 * long * math.tan(math.rad(math.min(lamp.row.cone, 120) / 2))
				thing.stage:place(q.a, CFrame.new(P))
				thing.stage:place(q.b, CFrame.new(P + D * lamp.reach))
				local part = lamp.reach / long -- a wall cuts the beam off
				q.beam.Width0, q.beam.Width1, q.beam.TextureLength = 0.02 * wide, wide * part, 1 / part
				q.beam.Color = ColorSequence.new(inst.Color)
				q.beam.Brightness = 0.85 * math.min(lamp.power, 4)
				q.beam.Transparency = Native.clear(0.6 * seen)
				thing.layer.lamps = { lamp.row }
				thing.layer.tracks.opacity = flat(0.6 * seen)
			end
			q.beam.Enabled = on
			if thing.run and on then
				thing.run.update(now)
			elseif thing.run then
				thing.layer.tracks.opacity = flat(0)
				thing.run.update(now)
			end
		elseif thing.tag == "FlameShafts" then
			self:shafts(inst, thing, now, clear)
		elseif thing.run then
			thing.run.update(now)
		end
	end
end

-- Sun through an opening: slanted beams of uneven width from the opening to whatever they hit.
function Air:shafts(inst: any, thing: any, now: number, clear: number)
	local frame, size, n = inst.CFrame, inst.Size, #thing.beams
	local D = -self.sun
	local axes = { { frame.RightVector, size.X }, { frame.UpVector, size.Y }, { frame.LookVector, size.Z } }
	table.sort(axes, function(a, b)
		return a[2] > b[2]
	end)
	local color = ask(inst, "Color", Color3.new(1, 0.914, 0.745))
	local power = ask(inst, "Power", 1) * self.sunPower * clear
	-- light only comes in when the sun stands outside: the thin side of the opening faces it more or less
	local open = math.clamp(math.abs(axes[3][1]:Dot(D)) * 1.6, 0, 1)
	local fresh = now >= (thing.cast or 0)
	if fresh then
		thing.cast = now + 1
	end
	for i, q in thing.beams do
		local u = (i - 0.5) / n - 0.5
		local wide = axes[1][2] / n * (0.8 + 0.7 * ((i * 0.618) % 1))
		local P = frame.Position + axes[1][1] * (u * axes[1][2]) + axes[2][1] * (0.18 * math.sin(i * 2.4) * axes[2][2])
		if fresh or not q.long then
			local reach = ask(inst, "Reach", 90)
			local hit = workspace:Raycast(P + D * 0.6, D * reach)
			q.long = if hit then hit.Distance + 1 else reach
		end
		thing.stage:place(q.a, CFrame.new(P))
		thing.stage:place(q.b, CFrame.new(P + D * q.long))
		q.beam.Width0, q.beam.Width1 = wide, wide * 1.15
		q.beam.Color, q.beam.Brightness = ColorSequence.new(color), 1.1 * power
		q.beam.Transparency = Native.clear(0.5 * open * math.min(power, 1) * (0.7 + 0.3 * math.sin(now * (0.23 + 0.07 * i) + i * 1.9)))
		q.beam.Enabled = open * power > 0.02
	end
end

function Air:add(tag: string, inst: any)
	local fits = if tag == "FlameLight"
		then inst:IsA("Light")
		elseif tag == "FlameSmoke" then inst:IsA("BasePart") or inst:IsA("Attachment")
		else inst:IsA("BasePart")
	if not fits then
		warn(
			`[Flame] {inst:GetFullName()} has the tag {tag} but is a {inst.ClassName}. {if tag == "FlameLight"
				then "Put it on the light itself."
				else "Put it on a part."}`
		)
		return
	end
	if not self.things[inst] then
		self.count += 1
		self.things[inst] = { inst = inst, tag = tag, name = `lamp-{self.count}`, away = math.huge }
	end
end

function Air:remove(inst: any)
	local thing = self.things[inst]
	if thing then
		self:off(thing)
		self.lamps[thing.name], self.things[inst] = nil, nil
	end
end

function Air:Stats(): any
	local on = 0
	for _, thing in self.things do
		on += if thing.scope then 1 else 0
	end
	return { things = #self:list(), on = on, pieces = self.used }
end

function Air:list(): { any }
	local out = {}
	for _, thing in self.things do
		table.insert(out, thing)
	end
	return out
end

function Air:Stop()
	for _, thing in self:list() do
		self:remove(thing.inst)
	end
	self.stop()
	for _, c in self.watch do
		c:Disconnect()
	end
	self.folder:Destroy()
end

-- `def` = the effect "flame-air" that came with this module. `options`: budget (pieces of cloud on screen, 320), distance (studs, 260).
function Air.Start(Flame: any, def: any, options: any?): any
	local o = options or {}
	local plan = require(def.tiers.high)
	local patterns = {}
	for _, layer in plan.layers do
		patterns[layer.id] = layer
	end
	local images = {}
	local self: any = setmetatable({
		things = {},
		lamps = {},
		patterns = patterns,
		budget = o.budget or 320,
		distance = o.distance or 260,
		next = 0,
		used = 0,
		count = 0,
		watch = {},
		sun = Vector3.yAxis,
		sunPower = 1,
		dark = {
			binding = "",
			offset = { 0, 0, 0 },
			toward = { 0, 0, -1 },
			color = { 0, 0, 0 },
			power = flat(0),
			range = 1,
			cone = 180,
			bars = 0,
			dims = 0,
		},
		folder = Native.make("Folder", { Name = "FlameAir" }, workspace),
		image = function(name: string): any
			local asset = if patterns[name] and patterns[name].kind == "strand" then patterns[name].asset else name
			local got = images[asset]
			if not got then
				got = Flame.Internal.deps.art(def, asset, "high")
				images[asset] = got
			end
			return got
		end,
	}, Air)
	for _, tag in TAGS do
		for _, inst in CollectionService:GetTagged(tag) do
			self:add(tag, inst)
		end
		table.insert(
			self.watch,
			CollectionService:GetInstanceAddedSignal(tag):Connect(function(inst)
				self:add(tag, inst)
			end)
		)
		table.insert(
			self.watch,
			CollectionService:GetInstanceRemovedSignal(tag):Connect(function(inst)
				self:remove(inst)
			end)
		)
	end
	self.stop = Host.connect(function(dt)
		self:step(dt)
	end, nil, "FlameAir")
	return self
end

return Air
