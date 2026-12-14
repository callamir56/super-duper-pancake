ESX = exports['es_extended']:getSharedObject()

CreateThread(function()
    local previous = 'user'
    for _, group in ipairs(Config.AdminGroups or {}) do
        local current = string.lower(tostring(group))
        if previous then
            ExecuteCommand(('add_principal group.%s group.%s'):format(current, previous))
        end
        previous = current
    end
    for alias, canonical in pairs(AdminSystem.GroupAliases or {}) do
        if AdminSystem.IsStaffGroup(canonical) then
            ExecuteCommand(('add_principal group.%s group.%s'):format(canonical, alias))
        end
    end
end)
