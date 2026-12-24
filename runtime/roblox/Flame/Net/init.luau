-- Optional multiplayer helper. The server decides; clients only draw. Your game keeps every rule about damage, cooldowns
-- and who may do what: Flame.Net just carries "play this effect, here, at this server time" to the right viewers.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Net = {}
local NAME = "FlameCast"
local MAX_BINDINGS = 8

local function finite(v: any): boolean
	local kind = typeof(v)
	if kind == "number" then
		return v == v and math.abs(v) < 1e6
	elseif kind == "Vector3" then
		return finite(v.X) and finite(v.Y) and finite(v.Z)
	elseif kind == "CFrame" then
		return finite(v.Position) and finite(v.XVector) and finite(v.YVector)
	end
	return false
end

-- A plain, bounded message, or nil and the reason it was refused.
function Net.check(m: any): (any, string?)
	if type(m) ~= "table" or type(m.id) ~= "string" or #m.id > 64 then
		return nil, "no effect id"
	end
	local out: any = { id = m.id, bindings = {} }
	local n = 0
	for name, value in if type(m.bindings) == "table" then m.bindings else {} do
		n += 1
		local kind = typeof(value)
		if n > MAX_BINDINGS or type(name) ~= "string" or #name > 64 then
			return nil, "bad binding"
		elseif kind == "Instance" or ((kind == "CFrame" or kind == "Vector3") and finite(value)) then
			out.bindings[name] = value
		else
			return nil, `binding '{name}' is not a position or an instance`
		end
	end
	if m.seed ~= nil then
		if not finite(m.seed) then
			return nil, "bad seed"
		end
		out.seed = m.seed // 1
	end
	if m.intensity ~= nil then
		if not finite(m.intensity) then
			return nil, "bad intensity"
		end
		out.intensity = math.clamp(m.intensity, 0, 2)
	end
	return out, nil
end

-- Server ------------------------------------------------------------------------------------------------------------------
export type ServerOptions = {
	allowed: { [string]: boolean }, -- effects clients may be shown
	authorize: ((player: Player, message: any) -> any)?, -- return the message to approve, or nil. Leave out to refuse requests.
	perSecond: number?,
	radius: number?, -- only tell players within this many studs of the first position
}

function Net.Serve(options: ServerOptions): any
	local remote = ReplicatedStorage:FindFirstChild(NAME) or Instance.new("RemoteEvent")
	remote.Name = NAME
	remote.Parent = ReplicatedStorage
	local count, budget = 0, {}
	local server = {}

	local function near(player: Player, where: Vector3?): boolean
		if not options.radius or not where then
			return true
		end
		local character = player.Character
		local root: any = character and character:FindFirstChild("HumanoidRootPart")
		return root ~= nil and (root.Position - where).Magnitude <= options.radius :: number
	end

	-- players: a list, or nil for everyone in range. director: the one player whose camera a cinematic may use.
	function server.Play(m: any, players: { Player }?, director: Player?): string?
		local clean, why = Net.check(m)
		if not clean or not options.allowed[clean.id] then
			warn(`[Flame] not sent: {why or `'{m.id}' is not on the allowed list`}`)
			return nil
		end
		count += 1
		clean.cast = `{game.JobId}:{count}`
		clean.at = workspace:GetServerTimeNow()
		local where
		for _, v in clean.bindings do
			if typeof(v) == "CFrame" then
				where = v.Position
			elseif typeof(v) == "Vector3" then
				where = v
			end
		end
		for _, player in players or Players:GetPlayers() do
			if near(player, where) then
				clean.direct = player == director
				remote:FireClient(player, "play", clean)
			end
		end
		return clean.cast
	end

	function server.Stop(cast: string, fade: number?)
		remote:FireAllClients("stop", cast, fade)
	end

	-- A client asking for an effect. Refused unless you supplied `authorize`, and rate limited per player.
	server.connection = remote.OnServerEvent:Connect(function(player, raw)
		local now = workspace:GetServerTimeNow()
		local b = budget[player] or { left = options.perSecond or 5, at = now }
		budget[player] = b
		b.left = math.min(options.perSecond or 5, b.left + (now - b.at) * (options.perSecond or 5))
		b.at = now
		if b.left < 1 or not options.authorize then
			return
		end
		b.left -= 1
		local clean = Net.check(raw)
		if clean and options.allowed[clean.id] then
			local approved = options.authorize(player, clean)
			if approved then
				server.Play(approved, nil, player)
			end
		end
	end)
	server.leaving = Players.PlayerRemoving:Connect(function(player)
		budget[player] = nil
	end)
	return server
end

-- Client ------------------------------------------------------------------------------------------------------------------
-- Plays what the server announces. Duplicates are ignored, and a late message joins the scene partway or is dropped when
-- the effect is already over.
function Net.Listen(Flame: any, options: any?): () -> ()
	assert(RunService:IsClient(), "Flame.Net.Listen runs on clients")
	local remote: any = ReplicatedStorage:WaitForChild(NAME, 10)
	if not remote then
		warn("[Flame] the server has not called Flame.Net.Serve")
		return function() end
	end
	local seen, active = {}, {}
	local queue = {}
	local connection = remote.OnClientEvent:Connect(function(action, m, fade)
		if action == "stop" then
			local cast = active[m]
			if cast then
				cast:Stop(fade)
			end
			return
		end
		if seen[m.cast] then
			return
		end
		seen[m.cast] = true
		table.insert(queue, m.cast)
		if #queue > 200 then
			seen[table.remove(queue, 1) :: any] = nil
		end
		local cast = Flame.Play(m.id, {
			bindings = m.bindings,
			seed = m.seed,
			intensity = m.intensity,
			startServerTime = m.at,
			camera = if m.direct then (options and options.camera or "gameplay") else "gameplay",
			onFinished = function()
				active[m.cast] = nil
			end,
		})
		if cast:IsActive() then
			active[m.cast] = cast
		end
	end)
	return function()
		connection:Disconnect()
	end
end

return Net
