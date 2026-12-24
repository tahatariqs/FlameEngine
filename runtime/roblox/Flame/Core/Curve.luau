--!strict
-- Keyframed curves. Twin of src/flame/curves.py; shared golden fixtures hold both sides equal.
export type Curve = { n: number, t: { number }, v: { number }, e: { number }, o: { number }?, i: { number }? }

local Curve = {}

local function ease(kind: number, x: number): number
	if kind == 0 then
		return 0
	elseif kind == 1 then
		return x
	elseif kind == 2 then
		return x * x * (3 - 2 * x)
	elseif kind == 3 then
		return x * x
	elseif kind == 4 then
		return 1 - (1 - x) * (1 - x)
	elseif kind == 5 then
		return if x < 0.5 then 4 * x * x * x else 1 - (2 - 2 * x) ^ 3 / 2
	elseif kind == 6 then
		return if x <= 0 then 0 elseif x < 1 then 2 ^ (10 * x - 10) else 1
	elseif kind == 9 then
		return x * x * (2.70158 * x - 1.70158)
	elseif kind == 10 then
		local y = x - 1
		return 1 + y * y * (2.70158 * y + 1.70158)
	elseif kind == 11 then
		return if x <= 0 then 0 elseif x >= 1 then 1 else 2 ^ (-9 * x) * math.sin((x * 9 - 0.75) * 2 * math.pi / 3) + 1
	elseif kind == 12 then
		local a, b = 2.625, 0.984375
		if x < 1 / 2.75 then
			a, b = 0, 0
		elseif x < 2 / 2.75 then
			a, b = 1.5, 0.75
		elseif x < 2.5 / 2.75 then
			a, b = 2.25, 0.9375
		end
		local y = x - a / 2.75
		return 7.5625 * y * y + b
	end
	return if x >= 1 then 1 else 1 - 2 ^ (-10 * x)
end
Curve.ease = ease

-- Index of the last key at or before t, and the fraction to the next one.
function Curve.locate(times: { number }, t: number): (number, number)
	local last = #times
	if t <= times[1] then
		return 1, 0
	elseif t >= times[last] then
		return last, 0
	end
	local lo, hi = 1, last
	while hi - lo > 1 do
		local mid = (lo + hi) // 2
		if times[mid] <= t then
			lo = mid
		else
			hi = mid
		end
	end
	return lo, (t - times[lo]) / (times[lo + 1] - times[lo])
end

local function component(c: Curve, k: number, x: number, j: number): number
	local n, v = c.n, c.v
	local a = v[(k - 1) * n + j]
	if x == 0 then
		return a
	end
	local b = v[k * n + j]
	local kind = c.e[k]
	if kind == 8 then
		local span = c.t[k + 1] - c.t[k]
		local x2, x3 = x * x, x * x * x
		local o, i = c.o :: { number }, c.i :: { number }
		return (2 * x3 - 3 * x2 + 1) * a
			+ (x3 - 2 * x2 + x) * span * o[(k - 1) * n + j]
			+ (3 * x2 - 2 * x3) * b
			+ (x3 - x2) * span * i[k * n + j]
	end
	return a + (b - a) * ease(kind, x)
end

function Curve.value(c: Curve, t: number): number
	local k, x = Curve.locate(c.t, t)
	return component(c, k, x, 1)
end

function Curve.sample2(c: Curve, t: number): (number, number)
	local k, x = Curve.locate(c.t, t)
	return component(c, k, x, 1), component(c, k, x, 2)
end

function Curve.sample3(c: Curve, t: number): (number, number, number)
	local k, x = Curve.locate(c.t, t)
	return component(c, k, x, 1), component(c, k, x, 2), component(c, k, x, 3)
end

-- Every component of a wide curve, written into `out`.
function Curve.fill(c: Curve, t: number, out: { number })
	local k, x = Curve.locate(c.t, t)
	for j = 1, c.n do
		out[j] = component(c, k, x, j)
	end
end

return Curve
