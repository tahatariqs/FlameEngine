-- Playing, stopping, cancelling, loss of targets, stalls, limits, tiers and leaks, shared limits and exact timing.
local roblox = require("@lune/roblox")
local Host = require("../host")
local U = require("../util")
local CF = roblox.CFrame

return function(o)
	local function fresh(options)
		local h = Host.new(options)
		local F = h.install(o.runtime, o.effects)
		local root = h.game:GetService("ReplicatedStorage").Flame
		return h, F, h.require(root.Motion.Rig)
	end
	local h, F, Rig = fresh()
	local function planOf(id, tier)
		return h.require(h.effects[id][tier or "high"])
	end

	-- 4. The fixture's exact timing: sparks at zero, dust at 0.08, quiet after 0.98, empty at 1.2.
	do
		local at = {}
		local first = #h.emits
		local t0 = h.time
		local cast = F.Prepare("impact-spray", { bindings = { contact = CF.new(0, 1, 0) }, quality = "high" })
		cast.Marker:Connect(function(m, _, t)
			at[m] = t
		end)
		cast:Start()
		U.check(at.hit == 0, "a listener attached before Start must hear the marker at zero")
		U.check(#h.emits == first + 1 and h.emits[first + 1].count == 48, "48 sparks must leave at zero")
		h.run(0.07, 100)
		U.check(#h.emits == first + 1, "dust came early")
		h.run(0.02, 100)
		U.check(#h.emits == first + 2 and h.emits[first + 2].count == 12, "12 dust particles must leave at 0.08")
		U.near(h.emits[first + 2].time - t0, 0.08, 0.011, "dust time")
		h.run(0.92, 100)
		U.check(cast.Status == "playing" and F.Stats().instances <= 2, "only the empty folder and anchor may remain in the quiet tail")
		h.run(0.25, 100)
		U.check(cast.Reason == "completed" and at.clear == 1.2, "the fixture must end at 1.2")
		U.clean(h, F, "impact-spray")
	end

	-- 5. A long stall never bursts old one-shots, and the finish still arrives.
	do
		local n = #h.emits
		local cast = F.Play("impact-spray", { bindings = { contact = CF.new() } })
		h.frame(5)
		U.check(cast.Reason == "completed", "a stall past the end must finish the cast")
		U.check(#h.emits == n + 1, `a stall replayed {#h.emits - n - 1} old bursts`)
		U.clean(h, F, "stall")
	end

	-- 6. A target that is destroyed, one that respawns, and one that never existed.
	do
		local part = roblox.Instance.new("Part")
		part.Parent = h.workspace
		local cast = F.Play("impact-spray", { bindings = { contact = part } })
		part.Parent = nil
		h.run(1.4)
		U.check(cast.Reason ~= nil, "a destroyed target must not keep the cast alive")
		U.clean(h, F, "destroyed target")

		local plan = planOf("black-hole")
		local b = U.bindings(h, plan, Rig)
		local holder = b.caster
		b.caster = function()
			return holder
		end
		cast = F.Play("black-hole", { bindings = b })
		h.run(2)
		holder.Parent = nil
		holder = nil
		h.run(0.5)
		holder = h.character(Rig.R15, Rig.ORDER, "Respawned")
		h.run(6)
		U.check(cast.Reason == "completed", `respawn: ended as {cast.Reason or cast.Status} {cast.Warnings[1]}`)
		U.clean(h, F, "respawn")

		cast = F.Play("impact-spray", { bindings = {} })
		U.check(cast.Status == "failed" and string.find(cast.Error, "contact"), "a missing binding must fail clearly")
		cast = F.Play("impact-spray", { bindings = { contcat = CF.new() } })
		U.check(cast.Status == "failed" and string.find(cast.Error, "contcat"), "a misspelled binding must be named")
		cast = F.Play("no-such-effect")
		U.check(cast.Status == "failed" and string.find(cast.Error, "impact%-spray"), "an unknown effect lists what exists")
		cast:Cancel()
		cast:Stop()
		U.check(cast.Status == "failed", "a failed handle stays failed")
	end

	-- 7. A looping effect survives many laps, resumes nothing twice, and ends when released.
	do
		local laps, grip = 0, roblox.Instance.new("Attachment")
		local part = roblox.Instance.new("Part")
		part.Parent = h.workspace
		grip.Parent = part
		Host.sync(h.workspace)
		local cast = F.Attach("ember-aura", {
			bindings = { grip = grip },
			onMarker = function(m)
				if m == "steady" then
					laps += 1
				end
			end,
		})
		h.run(20)
		U.check(laps >= 12 and laps <= 14, `{laps} laps in 20 s of a 1.5 s loop`)
		U.check(F.Stats().instances < 12, `a loop grew to {F.Stats().instances} instances`)
		cast:Release()
		h.run(3.2)
		U.check(cast.Reason == "completed", "a released loop must reach its ending")
		U.clean(h, F, "loop")
	end

	-- 8. Limits: rapid contacts, the cast ceiling, priorities and late arrivals.
	do
		local b = { contact = CF.new() }
		local a = F.Play("impact-spray", { bindings = b, limit = { key = "car", seconds = 0.2 } })
		local c = F.Play("impact-spray", { bindings = b, limit = { key = "car", seconds = 0.2 } })
		U.check(a.Status == "playing" and c.Status == "skipped", "a repeat inside the limit must be skipped")
		h.run(0.25)
		U.check(
			F.Play("impact-spray", { bindings = b, limit = { key = "car", seconds = 0.2 } }).Status == "playing",
			"the limit must expire"
		)
		for _ = 1, 40 do
			F.Play("impact-spray", { bindings = b })
		end
		U.check(F.Stats().casts == F.Settings.maxCasts, `{F.Stats().casts} casts at once`)
		for cast in h.require(h.game:GetService("ReplicatedStorage").Flame.Core.Scheduler).casts do
			cast.options.priority = 5
		end
		U.check(F.Play("impact-spray", { bindings = b }).Status == "skipped", "a low-priority cast must not evict an important one")
		F.StopAll()
		U.clean(h, F, "ceiling")

		local now = h.workspace:GetServerTimeNow()
		local n = #h.emits
		local late = F.Play("impact-spray", { bindings = b, startServerTime = now - 0.05 })
		h.run(1.2)
		U.check(#h.emits - n == 2 and late.Reason == "completed", "a slightly late viewer still sees both bursts")
		U.check(F.Play("impact-spray", { bindings = b, startServerTime = now - 60 }).Status == "skipped", "an old message is dropped")
		n = #h.emits
		F.Play(
			"black-hole",
			{ bindings = U.bindings(h, planOf("black-hole"), Rig), startServerTime = h.workspace:GetServerTimeNow() - 7.2 }
		)
		U.check(#h.emits == n, `joining after the release replayed {h.emits[#h.emits].name}, {#h.emits - n} in all`)
		F.StopAll()
		U.clean(h, F, "late")
	end

	-- 9. A hundred casts in a row, then a crowd. Counts return to where they started and the pool stays bounded.
	do
		F.Reset()
		local ids = {}
		for id in o.effects do
			table.insert(ids, id)
		end
		table.sort(ids)
		local idle = {}
		for lap = 1, 2 do
			for i = 1, 100 do
				local id = ids[i % #ids + 1]
				local cast = F.Play(id, { bindings = U.bindings(h, planOf(id), Rig), camera = "cinematic" })
				h.run(planOf(id).duration * (i % 7) / 6, 15)
				if i % 2 == 0 then
					cast:Cancel()
				else
					cast:Stop(0)
					h.run(2.1, 10)
				end
				if i % 5 == 0 then
					F.StopAll()
					U.drop(h)
				end
			end
			F.StopAll()
			U.clean(h, F, `lap {lap} of 100 casts`)
			idle[lap] = F.Stats().idle
		end
		U.check(idle[2] <= idle[1] * 1.1 + 4, `the reuse pool grew from {idle[1]} to {idle[2]}`)
		F.Reset()
		U.check(F.Stats().idle == 0, "Reset must empty the pool")
	end

	-- 10. Calmer visuals: no shake, no roll, and flashes held down.
	do
		local h2, F2, Rig2 = fresh()
		h2.game:GetService("GuiService").ReducedMotionEnabled = true
		local plan = h2.require(h2.effects["black-hole"].high)
		F2.Play("black-hole", { bindings = U.bindings(h2, plan, Rig2), camera = "cinematic", quality = "high" })
		local peak = 0
		for _ = 1, 480 do
			h2.frame(1 / 60)
			for _, d in h2.workspace:GetDescendants() do
				if d:IsA("PointLight") then
					peak = math.max(peak, d.Brightness)
				end
			end
		end
		U.check(peak > 0 and peak < 5, `reduced flash left a light at {peak}`)
		U.check(#h2.errors == 0, "reduced motion raised an error")
	end

	-- 11. A held layer stands still, particles included, and goes on from where it stood.
	do
		local h2, F2, Rig2 = fresh()
		local plan = h2.require(h2.effects["black-hole"].high)
		for _, l in plan.layers do
			if l.id == "stones" or l.id == "infall" then
				l.hold = { { 3, 0.5 } }
			end
		end
		F2.Play("black-hole", { bindings = U.bindings(h2, plan, Rig2), quality = "high" })
		local function stones()
			local out = {}
			for _, d in h2.workspace:GetDescendants() do
				if d:IsA("BasePart") and d.Transparency < 1 and d.CFrame.Position.Y > -1000 then
					out[d] = d.CFrame.Position
				end
			end
			return out
		end
		local function still(a, b)
			local n, quiet = 0, 0
			for d, p in a do
				if b[d] then
					n += 1
					quiet += if (b[d] - p).Magnitude < 1e-5 then 1 else 0
				end
			end
			return quiet, n
		end
		local function emitter()
			for _, d in h2.workspace:GetDescendants() do
				if d:IsA("ParticleEmitter") and d.Name == "infall" then
					return d
				end
			end
			return nil
		end
		h2.run(2.7)
		local a = stones()
		h2.run(0.1)
		local before = still(a, stones())
		h2.run(0.3)
		local b, e = stones(), emitter()
		h2.run(0.2)
		local during = still(b, stones())
		U.check(during >= before + 8, `{during} pieces stood still during the hold, {before} before it`)
		U.check(e ~= nil and e.TimeScale == 0, "particles in the air must stop as well")
		h2.run(0.4)
		local c = stones()
		U.check(e ~= nil and e.TimeScale == 1, "particles must go on afterwards")
		h2.run(0.1)
		U.check(still(c, stones()) <= before, "the stones must move again after the hold")
		U.check(#h2.errors == 0, `a hold raised {h2.errors[1]}`)
	end
end
