-- Development tools: pause, slow motion, stepping, seeking, looping and local art. Leave this folder out of shipped games.
local AssetService = game:GetService("AssetService")

local Dev = {}

local APPROXIMATE = { burst = true, stream = true, trail = true, spring = true }

-- Holds a cast, with its particles frozen in the air.
function Dev.Pause(cast: any, on: boolean?)
	cast.paused = on ~= false
	for _, d in if cast.root then cast.root:GetDescendants() else {} do
		if d:IsA("ParticleEmitter") then
			d.TimeScale = if cast.paused then 0 else math.min(1, cast.rate)
		end
	end
end

function Dev.Rate(cast: any, rate: number)
	cast.rate = math.clamp(rate, 0, 8)
end

function Dev.Step(cast: any, seconds: number?)
	local was = cast.paused
	cast.paused = false
	cast:advance((seconds or 1 / 60) / math.max(cast.rate, 1e-3))
	cast.paused = was
end

-- Rebuilds the scene at time t by starting a fresh cast there. Solid layers, light and camera are exact. Particles and
-- trails cannot be rewound in Roblox, so the second result says when what you see is approximate.
function Dev.Seek(Flame: any, cast: any, t: number): (any, boolean)
	local options = table.clone(cast.options)
	options.quality = if cast.Quality == "none" then nil else cast.Quality
	cast:Cancel()
	local fresh = Flame.Prepare(cast.Effect, options)
	fresh:Start(math.clamp(t, 0, fresh.plan.duration))
	Dev.Pause(fresh)
	local approximate = false
	for _, live in fresh.active do
		approximate = approximate or APPROXIMATE[live.layer.kind] == true
	end
	return fresh, approximate
end

function Dev.Loop(Flame: any, id: string, options: any, gap: number?): () -> ()
	local on, cast = true, nil
	task.spawn(function()
		while on do
			cast = Flame.Play(id, options)
			cast:Wait()
			task.wait(gap or 0.5)
		end
	end)
	return function()
		on = false
		if cast then
			cast:Cancel()
		end
	end
end

-- Base64 to bytes.
local function decode(text: string): buffer
	local map = {}
	for i = 1, 64 do
		map[string.byte("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/", i)] = i - 1
	end
	local pad = if string.sub(text, -2) == "==" then 2 elseif string.sub(text, -1) == "=" then 1 else 0
	local size = #text // 4 * 3 - pad
	local b, at = buffer.create(size), 0
	for i = 1, #text, 4 do
		local x, y, z, w = string.byte(text, i, i + 3)
		local n = map[x] * 262144 + map[y] * 4096 + (map[z] or 0) * 64 + (map[w] or 0)
		for shift = 16, 0, -8 do
			if at < size then
				buffer.writeu8(b, at, n // 2 ^ shift % 256)
				at += 1
			end
		end
	end
	return b
end
Dev.decode = decode

-- Shows the exported art in Studio without uploading anything, by painting it into EditableImages. `container` is the
-- FlameLocalArt folder from `flame export --dev`. Returns how many pictures loaded and why any did not.
function Dev.LocalArt(Flame: any, container: Instance): (number, { string })
	local made, problems, count = {}, {}, 0
	for _, folder in container:GetChildren() do
		for _, m in folder:GetChildren() do
			local ok, err = pcall(function()
				local data: any = require(m :: any)
				if not data.width then
					return -- the second half of a long picture; its first half has asked for it already
				end
				local size = Vector2.new(data.width, data.height)
				local image = AssetService:CreateEditableImage({ Size = size })
				if not image then
					error("no memory left for editable images")
				end
				image:WritePixelsBuffer(Vector2.zero, size, decode(data.rgba))
				made[folder.Name .. "/" .. m.Name] = { image = image, content = Content.fromObject(image) }
				count += 1
			end)
			if not ok then
				table.insert(problems, `{m.Name}: {err}`)
			end
		end
	end
	Flame.Internal.setArt(function(def, asset)
		local found = made[def.id .. "/" .. asset]
		return found and found.content
	end)
	return count, problems
end

return Dev
