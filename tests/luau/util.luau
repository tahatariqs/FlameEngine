local serde = require("@lune/serde")
local roblox = require("@lune/roblox")
local Util = { failures = {}, checks = 0 }

function Util.check(ok, message)
	Util.checks += 1
	if not ok then
		table.insert(Util.failures, message)
	end
	return ok
end
function Util.near(a, b, tolerance, message)
	local ok = type(a) == "number" and type(b) == "number" and math.abs(a - b) <= tolerance
	return Util.check(ok, if ok then "" else `{message}: got {a}, wanted {b}`)
end
function Util.report()
	print(serde.encode("json", { checks = Util.checks, failures = Util.failures }))
end

-- Plausible bindings for any effect: real instances where the effect expects them, plain positions otherwise.
function Util.bindings(h, plan, Rig)
	local out = {}
	for i, b in plan.bindings do
		if b.kind == "character" or b.kind == "rig" then
			out[b.id] = h.character(Rig.R15, Rig.ORDER, "Actor" .. i)
			table.insert(h.props, out[b.id])
		elseif b.kind == "attachment" or b.kind == "target" or b.kind == "prop" then
			local part = roblox.Instance.new("Part")
			part.CFrame = roblox.CFrame.new(i * 2, 3, -i * 3)
			part.Parent = h.workspace
			table.insert(h.props, part)
			if b.kind == "attachment" then
				local a = roblox.Instance.new("Attachment")
				a.Parent = part
				out[b.id] = a
			else
				out[b.id] = part
			end
		else
			out[b.id] = roblox.CFrame.new(i, 4, -10 - i)
		end
	end
	require("./host").sync(h.workspace)
	return out
end

-- Remove the stand-ins again, so a long run does not measure its own clutter.
function Util.drop(h)
	for _, p in h.props do
		p.Parent = nil
	end
	h.props = {}
end

-- Everything Flame may have left behind, apart from its bounded pool.
function Util.clean(h, F, label)
	local s = F.Stats()
	Util.check(s.casts == 0 and s.resources == 0, `{label}: {s.casts} casts and {s.resources} resources left over`)
	Util.check(s.instances == 0, `{label}: {s.instances} instances left in the workspace`)
	Util.check(#h.errors == 0, `{label}: script error: {h.errors[1]}`)
end
return Util
