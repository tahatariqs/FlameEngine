-- Helpers for connecting Flame to animations you already have.
local Rig = require(script.Rig)

local Motion = { Rig = Rig }

-- Lets an AnimationTrack's marker trigger the same-named Flame marker. The scene clock is the fallback: whichever
-- arrives first fires it, once. Returns a function that disconnects.
function Motion.Follow(track: AnimationTrack, cast: any, names: { string }): () -> ()
	local connections = {}
	for _, name in names do
		table.insert(
			connections,
			track:GetMarkerReachedSignal(name):Connect(function()
				cast:Cue(name)
			end)
		)
	end
	local function stop()
		for _, c in connections do
			c:Disconnect()
		end
	end
	cast.scope:add(stop)
	return stop
end

return Motion
