ESX = exports['es_extended']:getSharedObject()

CreateThread(function()
    local previous = nil
    for _, group in ipairs(Config.AdminGroups or {}) do
        local current = string.lower(tostring(group))
        if previous then
            ExecuteCommand(('add_principal group.%s group.%s'):format(current, previous))
        end
        previous = current
    end
end)
