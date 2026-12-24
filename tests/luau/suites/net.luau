-- The multiplayer helper: what the server refuses, and what clients ignore.
local roblox = require("@lune/roblox")
local Host = require("../host")
local U = require("../util")
local CF = roblox.CFrame

return function(o)
	local h = Host.new()
	local F = h.install(o.runtime, o.effects)
	local function player(name, x)
		local p = roblox.Instance.new("Player")
		p.Name = name
		local model, root = roblox.Instance.new("Model"), roblox.Instance.new("Part")
		root.Name, root.CFrame, root.Parent, model.Parent = "HumanoidRootPart", CF.new(x, 0, 0), model, h.workspace
		p.Character = model
		return p
	end
	local near, far = player("Near", 0), player("Far", 900)
	h.players = { near, far }
	Host.sync(h.workspace)
	local asked = 0
	local server = F.Net.Serve({
		allowed = { ["impact-spray"] = true },
		radius = 300,
		perSecond = 3,
		authorize = function(_, m)
			asked += 1
			return m
		end,
	})
	local stop = F.Net.Listen(F)
	local good = { id = "impact-spray", bindings = { contact = CF.new(0, 1, 0) } }
	local id = server.Play(good)
	U.check(id and #h.sent == 1 and h.sent[1].player == near, "only players in range are told")
	U.check(F.Stats().casts == 1, "the client plays it")
	local message = h.sent[1].args[2]
	h.game:GetService("ReplicatedStorage").FlameCast.OnClientEvent.fire("play", message)
	U.check(F.Stats().casts == 1, "a duplicate message plays nothing")
	server.Stop(id, 0)
	h.run(1)
	U.check(F.Stats().casts == 0, "the server can stop a cast early")

	for name, m in
		{
			["not allowed"] = { id = "black-hole", bindings = {} },
			["not a table"] = "impact-spray",
			["NaN position"] = { id = "impact-spray", bindings = { contact = CF.new(0 / 0, 0, 0) } },
			["huge position"] = { id = "impact-spray", bindings = { contact = roblox.Vector3.new(1e30, 0, 0) } },
			["a function"] = { id = "impact-spray", bindings = { contact = function() end } },
			["bad seed"] = { id = "impact-spray", bindings = {}, seed = "x" },
			["infinite intensity"] = { id = "impact-spray", bindings = {}, intensity = math.huge },
		}
	do
		U.check(server.Play(m) == nil, name .. " must be refused")
	end
	U.check(F.Net.check({ id = "x", bindings = {}, intensity = 9, extra = "y" }).intensity == 2, "intensity is clamped")
	U.check(F.Net.check({ id = "x", bindings = {}, extra = "y" }).extra == nil, "unknown fields are dropped")

	local remote = h.game:GetService("ReplicatedStorage").FlameCast
	for _ = 1, 50 do
		remote.OnServerEvent.fire(near, good)
	end
	U.check(asked == 3, `{asked} requests got through a limit of 3 per second`)
	h.run(1)
	remote.OnServerEvent.fire(near, good)
	U.check(asked == 4, "the limit refills")
	stop()
	F.StopAll()
	U.clean(h, F, "net")
end
