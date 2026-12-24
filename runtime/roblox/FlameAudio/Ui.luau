--!strict
-- Menu sounds for buttons, present and future.
local Voices = require(script.Parent.Voices)

local Ui = {}
local wired: { [GuiButton]: { RBXScriptConnection } } = {}
local rest: { RBXScriptConnection } = {}

-- A button with an attribute Sound = "confirm" uses that instead of the press sound; Sound = "" stays silent.
function Ui.button(b: GuiButton, sounds: { hover: string?, press: string? }?)
	if wired[b] then
		return
	end
	local s: any = sounds or {}
	local list = {}
	wired[b] = list
	table.insert(
		list,
		b.MouseEnter:Connect(function()
			if b.Active ~= false then
				Voices.play(s.hover or "ui-hover")
			end
		end)
	)
	table.insert(
		list,
		b.Activated:Connect(function()
			local own = b:GetAttribute("Sound")
			if own ~= "" then
				Voices.play((if type(own) == "string" then "ui-" .. own else nil) or s.press or "ui-press")
			end
		end)
	)
	table.insert(
		list,
		b.Destroying:Connect(function()
			for _, c in wired[b] or {} do
				c:Disconnect()
			end
			wired[b] = nil
		end)
	)
end

-- Every button under a ScreenGui or frame, and any added later.
function Ui.all(root: Instance, sounds: any?)
	for _, d in root:GetDescendants() do
		if d:IsA("GuiButton") then
			Ui.button(d, sounds)
		end
	end
	table.insert(
		rest,
		root.DescendantAdded:Connect(function(d)
			if d:IsA("GuiButton") then
				Ui.button(d, sounds)
			end
		end)
	)
end

function Ui.reset()
	for _, list in wired do
		for _, c in list do
			c:Disconnect()
		end
	end
	for _, c in rest do
		c:Disconnect()
	end
	table.clear(wired)
	table.clear(rest)
end

return Ui
