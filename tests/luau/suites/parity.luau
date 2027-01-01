-- Every number the runtime computes must match the Python preview.
local fs = require("@lune/fs")
local serde = require("@lune/serde")
local roblox = require("@lune/roblox")
local Host = require("../host")
local U = require("../util")
local CF, V3 = roblox.CFrame, roblox.Vector3

local function frame(v)
	return CF.new(table.unpack(v, 1, 12))
end
local function list(cf)
	return { cf:GetComponents() }
end
local worst = 0
local function same(got, want, tolerance, label)
	for i, w in want do
		worst = math.max(worst, math.abs((got[i] or 1e9) - w))
		if not (got[i] and math.abs(got[i] - w) <= tolerance) then
			return U.check(false, `{label}[{i}]: runtime {got[i]}, toolkit {w}`)
		end
	end
	return U.check(true, "")
end

return function(o)
	local h = Host.new()
	h.install(o.runtime, o.effects)
	local root = h.game:GetService("ReplicatedStorage").Flame
	local Curve, Choreo, Clock = h.require(root.Core.Curve), h.require(root.Core.Choreo), h.require(root.Core.Clock)
	local Rig, Swarm, Volume = h.require(root.Motion.Rig), h.require(root.VFX.Swarm), h.require(root.VFX.Volume)
	local g = serde.decode("json", fs.readFile(o.golden))
	local FRAME = frame(g.frame)
	for _, s in g.own do
		same({ (Choreo.own({ hold = { { 1, 0.4 }, { 2.2, 0.05 } } }, s[1])) }, { s[2] }, 1e-6, "own clock")
	end
	for _, s in g.clear do
		same({ Choreo.clear(s[1], s[2]) }, { s[3] }, 1e-6, "clear of the lens")
	end
	for _, s in g.halo do
		same({ Choreo.haloEnd(s[1] + 1, s[2]) }, { s[3] }, 1e-6, "ends of a bolt")
	end
	for _, s in g.shake do
		same({ Choreo.shake(s[1], 0.7) }, { s[2], s[3], s[4] }, 1e-6, "shake")
	end
	for _, r in g.reach do
		local rig = {}
		for name, j in Rig.R15 do
			rig[name] = { parent = j.parent, c0 = j.c0.Rotation + j.c0.Position * r.scale, c1 = j.c1.Rotation + j.c1.Position * r.scale }
		end
		local pose = Rig.solve({}, r.chain, CF.new(table.unpack(r.target)), 1, rig, nil, nil)
		local _, parts = Rig.forward(pose, rig)
		for name, want in r.parts do
			same(list(parts[name]), want, 2e-3, `reach {r.chain} x{r.scale} {name}`)
		end
	end
	for id, e in g.effects do
		local module = h.effects:FindFirstChild(id)
		local plan = h.require(module.high)
		for _, c in e.clock do
			local clock, got = Clock.new(plan.events, plan.duration, plan.loop), {}
			local function emit(event, skipped, iteration)
				table.insert(got, `{event.k} {event.id} {if skipped then "skip" else "fire"} {iteration}`)
			end
			clock:begin(c.begin, emit)
			for _, dt in { 1 / 60, 0, 0.013, 1.7, 1 / 30, 0.4, plan.duration } do
				clock:advance(dt, emit)
			end
			local want = {}
			for _, x in c.events do
				table.insert(want, `{x[1]} {x[2]} {x[3]} {x[4]}`)
			end
			U.check(table.concat(got, "\n") == table.concat(want, "\n"), `{id}: event order from {c.begin} differs`)
		end
		for _, l in plan.layers do
			for _, row in e.layers[l.id] do
				local t, at = row.t, `{id}/{l.id}@{string.format("%.3f", row.t)}`
				for name, want in row.tracks do
					local c = l.tracks[name]
					if #want > 3 then
						local got = {}
						Curve.fill(c, t, got)
						same(got, want, 1e-5, `{at}.{name}`)
						continue
					end
					local got = if #want == 1
						then { Curve.value(c, t) }
						elseif #want == 2 then { Curve.sample2(c, t) }
						else { Curve.sample3(c, t) }
					same(got, want, 1e-5, `{at}.{name}`)
				end
				if row.pieces then
					for i, want in row.pieces do
						local pose, k, size
						if l.kind == "orbit" then
							local r = l.rotation
							pose, k = Choreo.orbit(l.pieces[i], l, CF.new(0, 0, 0, table.unpack(r)), t, 0)
						else
							pose, k, size = Choreo.piece(l.pieces[i], l, t - l.start)
						end
						if type(want) == "table" then
							local got = if pose then list(pose) else {}
							table.insert(got, k)
							for _, v in if size then { size.X, size.Y, size.Z } else {} do -- ice that melts gets wide and low
								table.insert(got, v)
							end
							same(got, want, 2e-3, `{at} piece {i}`)
						else
							U.check(pose == nil, `{at} piece {i} should not exist`)
						end
					end
				end
				if row.lines then
					local a, roll = Choreo.boltStart(l, 0, t, FRAME)
					same({ a.X, a.Y, a.Z, roll }, { row.from[1], row.from[2], row.from[3], row.roll }, 1e-3, at .. " bolt start")
					local f = Choreo.boltFrame(a, V3.new(table.unpack(row.to)))
					local points, widths = {}, {}
					for i, want in row.lines do
						local grown = Choreo.bolt(l.variants[1][i], f, roll, row.tracks.reveal[1], points, widths)
						U.near(grown, want.grow, 1e-4, at .. " growth")
						if want.grow > 0 then
							local flat = {}
							for k = 1, #want.w do
								table.insert(flat, points[k].X)
								table.insert(flat, points[k].Y)
								table.insert(flat, points[k].Z)
							end
							same(flat, want.p, 2e-3, at .. " bolt")
							same(widths, want.w, 1e-4, at .. " bolt width")
						end
					end
				end
				if row.runs then
					local out = { p = {}, w = {}, o = {}, u = {} }
					local n = Choreo.strand(l, t, FRAME.Position, V3.new(table.unpack(row.to)), out)
					U.check(n == #row.runs, `{at}: {n} runs instead of {#row.runs}`)
					for k, want in row.runs do
						local first, flat, w, o, u = (k - 1) * (l.pieces + 1), {}, {}, {}, {}
						for i = 1, #want.w do
							local p = out.p[first + i]
							table.insert(flat, p.X)
							table.insert(flat, p.Y)
							table.insert(flat, p.Z)
							w[i], o[i], u[i] = out.w[first + i], out.o[first + i], out.u[first + i]
						end
						same(flat, want.p, 6e-3, `{at} thread {k}`)
						same(w, want.w, 1e-3, `{at} thread {k} width`)
						same(o, want.o, 1e-4, `{at} thread {k} opacity`)
						same(u, want.u, 1e-4, `{at} thread {k} u`)
					end
				end
				if row.step then
					same({ Choreo.riverStep(l) }, { row.step }, 1e-5, `{at} step`)
				end
				if row.drift then
					for i, want in row.drift do
						local d = Choreo.riverDrift(l, i - 1, (t - l.start) * (i - 1) / 4)
						same({ d.X, d.Y, d.Z }, want, 2e-3, `{at} drift {i}`)
					end
					for i, want in row.tip do
						local x = Choreo.riverTip(l, l.start + (l.stop - l.start) * (i - 1) / 4)
						same({ x }, { want }, 1e-4, `{at} tip {i}`)
					end
				end
				if row.u then
					local out = { p = { {}, {} }, u = {} }
					Choreo.ribbon(l, t, l.segments, l.across, out)
					for s = 1, 2 do
						local flat = {}
						for _, p in out.p[s] do
							table.insert(flat, p.X)
							table.insert(flat, p.Y)
							table.insert(flat, p.Z)
						end
						same(flat, row.p[s], 6e-3, `{at} strip {s}`)
					end
					same(out.u, row.u, 1e-4, at .. " u")
				end
				if row.halves then
					for i, want in row.halves do
						same(list(Choreo.half(l.pieces[i], l, t)), want, 1e-3, `{at} half {i}`)
					end
				end
				if row.sheet then
					local spots = { 0, 0.13, 0.5, 0.81, 1 }
					for k, want in row.sheet do
						local points, out, strains, flat = {}, {}, {}, {}
						for _, u in spots do
							for _, v in spots do
								table.insert(points, { u, v, if k > 1 then k - 1 else nil })
							end
						end
						local sheet = Choreo.sheet(l, points)
						Choreo.surface(l, t, sheet, out, strains)
						for _, p in out do
							table.insert(flat, p.X)
							table.insert(flat, p.Y)
							table.insert(flat, p.Z)
						end
						same(flat, want.p, 2e-2, `{at} sheet {k}`)
						same(strains, want.strain, 1e-4, `{at} strain`)
						if k > 1 then
							same({ Choreo.wear(l.patches[k - 1], t) }, want.wear, 1e-5, `{at} wear`)
						end
					end
					for k = 1, #row.seams // 5 do
						for i, u in spots do
							U.near(Choreo.seams(l, u, spots[6 - i])[k], row.seams[(k - 1) * 5 + i], 1e-5, `{at} seam`)
						end
					end
				end
				if row.spine then
					for i, d in { 0, 3.3, 0.5 * l.length, l.length + 5 } do
						same(list(Choreo.spine(l, t, d)), row.spine[i], 2e-2, `{at} spine {i}`)
					end
				end
				if row.links then
					Choreo.chain(l, t, V3.new(1, 3, 0), V3.new(4, 2.5, -14), function(i, p, d, roll)
						same({ p.X, p.Y, p.Z, d.X, d.Y, d.Z, roll }, row.links[i], 6e-3, `{at} link {i}`)
					end)
				end
				if row.swarm then
					local rig = {}
					for i, b in Swarm.BODY do
						rig[i] = { FRAME * CF.new(b[3]), b[4] }
					end
					Swarm.places(
						l,
						Swarm.open(l),
						t,
						FRAME,
						function()
							return rig
						end,
						#row.swarm,
						function(i, p, seen)
							same({ p.X, p.Y, p.Z, seen }, row.swarm[i], 2e-2, `{at} fleck {i}`)
						end
					)
				end
				if row.volume then
					local eye, places = V3.new(table.unpack(row.eye)), {}
					for i, q in l.lamps do
						places[i] = { FRAME * V3.new(table.unpack(q.offset)), FRAME:VectorToWorldSpace(V3.new(table.unpack(q.toward))) }
					end
					local cloud = Volume.pieces(l, Volume.open(l), t, function()
						return FRAME
					end, eye, places)
					local by = {}
					Volume.lit(l, t, cloud, eye, V3.xAxis, V3.yAxis, V3.new(0.36, 0.8, 0.48), places, function()
						return true
					end, function(q, axis, l1, l2, g1, g2)
						by[q[1]] = { q, axis, l1, l2, g1, g2 }
					end)
					for _, want in row.volume do
						local got = by[want[1]]
						assert(got, `{at} piece {want[1]} is missing`)
						local q, a, g1, g2 = got[1], got[2], got[5], got[6]
						same({
							q[2].X,
							q[2].Y,
							q[2].Z,
							q[3],
							q[4],
							q[5],
							q[6],
							a.X,
							a.Y,
							a.Z,
							got[3],
							got[4],
							g1.X,
							g1.Y,
							g1.Z,
							g2.X,
							g2.Y,
							g2.Z,
						}, table.move(want, 2, 19, 1, {}), 3e-2, `{at} piece {want[1]}`)
					end
				end
				if row.cf then
					same(list(Choreo.path(l, t)), row.cf, 2e-3, at .. " path")
				end
				if row.joints then
					local clip = if type(l.clip) == "string" then h.require(module["Clip_" .. l.clip]) else l.clip -- a long one has a script of its own
					local pose = Rig.solved(clip, Rig.contacts(clip, Rig.R15), row.clip, Rig.R15)
					local _, parts = Rig.forward(pose, Rig.R15)
					for name, want in row.joints do
						same(list(parts[name]), want, 4e-3, `{at} {name}`)
					end
				end
			end
		end
	end
end
