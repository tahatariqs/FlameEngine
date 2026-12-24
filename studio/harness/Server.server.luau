-- Test-only server side: lets the harness show an effect to every player in a local server test.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Flame = require(ReplicatedStorage:WaitForChild("Flame")) :: any
local allowed = {}
for _, m in ReplicatedStorage:WaitForChild("FlameEffects"):GetChildren() do
	allowed[m.Name] = true
end
Flame.Net.Serve({
	allowed = allowed,
	perSecond = 3,
	authorize = function(_, message)
		return message
	end,
})
