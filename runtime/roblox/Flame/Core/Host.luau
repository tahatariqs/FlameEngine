-- The only place that asks Roblox about time, frames and the player's preferences. Tests replace these functions.
local RunService = game:GetService("RunService")
local GuiService = game:GetService("GuiService")
local UserInputService = game:GetService("UserInputService")

local Host = {}

function Host.now(): number
	return os.clock()
end

function Host.serverNow(): number
	return workspace:GetServerTimeNow()
end

-- `render` runs right after the game's own camera update. `rig` runs after animations are applied and before physics.
function Host.connect(render: (number) -> (), rig: ((number) -> ())?, name: string?): () -> ()
	local stops: { any } = {}
	if RunService:IsClient() and RunService:IsRunning() then
		RunService:BindToRenderStep(name or "FlameEngine", Enum.RenderPriority.Camera.Value + 1, render)
		table.insert(stops, function()
			RunService:UnbindFromRenderStep(name or "FlameEngine")
		end)
	else
		local c = RunService.Heartbeat:Connect(render)
		table.insert(stops, function()
			c:Disconnect()
		end)
	end
	if rig then
		local c = RunService.PreSimulation:Connect(rig)
		table.insert(stops, function()
			c:Disconnect()
		end)
	end
	return function()
		for _, stop in stops do
			stop()
		end
	end
end

function Host.canPlay(): (boolean, string?)
	if RunService:IsRunning() and not RunService:IsClient() then
		return false, "Flame plays on clients. Use Flame.Net on the server to tell clients what to play."
	end
	return true, nil
end

function Host.reducedMotion(): boolean
	local ok, on = pcall(function()
		return GuiService.ReducedMotionEnabled
	end)
	return ok and on == true
end

function Host.touchOnly(): boolean
	return UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
end

-- 1 to 10 when the player chose a graphics level, or nil when it is automatic.
function Host.graphicsLevel(): number?
	local ok, level = pcall(function()
		return UserSettings():GetService("UserGameSettings").SavedQualityLevel.Value
	end)
	return if ok and level > 0 then level else nil
end

return Host
