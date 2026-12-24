--!strict
-- Picks a tier for new casts from the player's settings and measured frame time. Running casts keep their tier, so
-- nothing flickers. Two different thresholds plus a cooldown stop it from bouncing.
local Quality = {}

Quality.ORDER = { "emergency", "low", "medium", "high" }
Quality.SLOW, Quality.FAST = 1 / 34, 1 / 52 -- seconds per frame
Quality.DOWN_AFTER, Quality.UP_AFTER, Quality.COOLDOWN = 1.5, 8, 6

export type State = { level: number, ceiling: number, slow: number, fast: number, cool: number, average: number }

function Quality.new(ceiling: number?): State
	local top = ceiling or 4
	return { level = top, ceiling = top, slow = 0, fast = 0, cool = 0, average = 1 / 60 }
end

function Quality.step(s: State, dt: number)
	if dt > 0.5 then
		return -- a hitch or a paused window is not a performance trend
	end
	s.average += (dt - s.average) * math.min(1, dt * 2)
	s.cool = math.max(0, s.cool - dt)
	s.slow = if s.average > Quality.SLOW then s.slow + dt else 0
	s.fast = if s.average < Quality.FAST then s.fast + dt else 0
	if s.cool > 0 then
		return
	end
	-- Automatic changes stop at "low". The emergency tier is for failed resources or an explicit choice.
	if s.slow >= Quality.DOWN_AFTER and s.level > 2 then
		s.level -= 1
		s.slow, s.cool = 0, Quality.COOLDOWN
	elseif s.fast >= Quality.UP_AFTER and s.level < s.ceiling then
		s.level += 1
		s.fast, s.cool = 0, Quality.COOLDOWN
	end
end

function Quality.name(s: State): string
	return Quality.ORDER[s.level]
end

-- The best available tier at or below the wanted one, else the lowest one that exists.
function Quality.pick(wanted: string, tiers: { [string]: any }): string?
	local at = table.find(Quality.ORDER, wanted)
	if not at then
		return nil
	end
	for i = at, 1, -1 do
		if tiers[Quality.ORDER[i]] then
			return Quality.ORDER[i]
		end
	end
	for _, name in Quality.ORDER do
		if tiers[name] then
			return name
		end
	end
	return nil
end

return Quality
