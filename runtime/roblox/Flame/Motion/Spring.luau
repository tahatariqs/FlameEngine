--!strict
-- Damped spring solved exactly per step, so 15 fps and 240 fps settle the same way.
local Spring = {}

-- Returns the new position and velocity after dt, for stiffness k (1/s^2) and damping ratio z.
function Spring.step(x: number, v: number, target: number, k: number, z: number, dt: number): (number, number)
	local w = math.sqrt(k)
	local y = x - target
	if z < 0.9999 then
		local wd = w * math.sqrt(1 - z * z)
		local e, c, s = math.exp(-z * w * dt), math.cos(wd * dt), math.sin(wd * dt)
		local b = (v + z * w * y) / wd
		local ny = e * (y * c + b * s)
		return target + ny, e * ((b * wd - z * w * y) * c - (y * wd + z * w * b) * s)
	elseif z > 1.0001 then
		local q = w * math.sqrt(z * z - 1)
		local r1, r2 = -z * w + q, -z * w - q
		local c2 = (v - r1 * y) / (r2 - r1)
		local c1 = y - c2
		local e1, e2 = math.exp(r1 * dt), math.exp(r2 * dt)
		return target + c1 * e1 + c2 * e2, c1 * r1 * e1 + c2 * r2 * e2
	end
	local e = math.exp(-w * dt)
	local b = v + w * y
	return target + (y + b * dt) * e, (v - w * b * dt) * e
end

return Spring
