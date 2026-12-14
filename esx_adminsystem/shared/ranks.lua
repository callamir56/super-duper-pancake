AdminSystem = AdminSystem or {}

AdminSystem.GroupAliases = {
    seniorhelper = 'supporter', headhelper = 'moderator', senioradmin = 'headadmin',
    developer = 'administrator', management = 'manager', managers = 'manager',
    leaddeveloper = 'director', gamemaster = 'founder', owner = 'founder',
    coowner = 'generalmanager', superadmin = 'founder',
}

function AdminSystem.NormalizeGroup(group)
    if group == nil then return nil end
    return string.lower(tostring(group))
end

function AdminSystem.ResolveGroup(group)
    local name = AdminSystem.NormalizeGroup(group)
    return name and (AdminSystem.GroupAliases[name] or name) or nil
end

function AdminSystem.GetGroupRank(group)
    local name = AdminSystem.ResolveGroup(group)
    if not name then return nil end
    local order = Config.GroupHierarchy or {}
    for index, entry in ipairs(order) do
        if AdminSystem.NormalizeGroup(entry) == name then return index end
    end
    return nil
end

function AdminSystem.IsStaffGroup(group)
    local rank = AdminSystem.GetGroupRank(group)
    return rank ~= nil and rank > 1
end

function AdminSystem.CanAccessMenu(group)
    local rank = AdminSystem.GetGroupRank(group)
    local minimum = AdminSystem.GetGroupRank('director')
    return rank ~= nil and minimum ~= nil and rank >= minimum
end

function AdminSystem.IsTopGroup(group)
    local rank = AdminSystem.GetGroupRank(group)
    return rank ~= nil and rank >= #(Config.GroupHierarchy or {})
end

function AdminSystem.IsAllowedSetGroup(group)
    local name = AdminSystem.NormalizeGroup(group)
    if not name then return false end
    for _, entry in ipairs(Config.AllowedSetGroups or {}) do
        if AdminSystem.NormalizeGroup(entry) == name then return true end
    end
    return false
end

function AdminSystem.CanManageGroup(actor, target, newGroup, samePlayer)
    if not AdminSystem.IsAllowedSetGroup(newGroup) then return false, 'invalid_group' end
    local actorRank = AdminSystem.GetGroupRank(actor)
    local targetRank = AdminSystem.GetGroupRank(target) or 1
    local newRank = AdminSystem.GetGroupRank(newGroup) or 1
    if not actorRank or actorRank <= 1 then return false, 'cannot_manage_hierarchy' end
    if newRank > actorRank then return false, 'cannot_promote_higher' end
    if samePlayer then return true end
    if targetRank >= actorRank then return false, 'cannot_manage_hierarchy' end
    if newRank == actorRank and not AdminSystem.IsTopGroup(actor) then return false, 'cannot_promote_equal' end
    return true
end

function AdminSystem.CanModerate(actor, target)
    local actorRank = AdminSystem.GetGroupRank(actor)
    if not actorRank or actorRank <= 1 then return false end
    local targetRank = AdminSystem.GetGroupRank(target)
    if not targetRank or targetRank <= 1 then return true end
    return actorRank > targetRank or AdminSystem.IsTopGroup(actor)
end

function AdminSystem.IsOwnerIdentifier(identifiers)
    if not Config.OwnerIdentifiers or #Config.OwnerIdentifiers == 0 then return true end
    local allowed = {}
    for _, identifier in ipairs(Config.OwnerIdentifiers) do allowed[string.lower(tostring(identifier))] = true end
    for _, identifier in ipairs(identifiers or {}) do
        if allowed[string.lower(tostring(identifier))] then return true end
    end
    return false
end

function AdminSystem.GetIdentifierGroup(identifiers)
    for _, identifier in ipairs(identifiers or {}) do
        local group = Config.Menu and Config.Menu.AdminIdentifiers and Config.Menu.AdminIdentifiers[identifier]
        if group and AdminSystem.IsStaffGroup(group) then return AdminSystem.ResolveGroup(group) end
    end
    return nil
end

function AdminSystem.GetPlayerGroup(source)
    if not source or tonumber(source) == nil or tonumber(source) <= 0 then return 'user' end
    local explicit = AdminSystem.GetIdentifierGroup(GetPlayerIdentifiers(source) or {})
    if explicit then return explicit end
    local framework = ESX or exports['es_extended']:getSharedObject()
    local player = framework.GetPlayerFromId and framework.GetPlayerFromId(source)
    if player then
        if player.getGroup then return AdminSystem.NormalizeGroup(player.getGroup()) or 'user' end
        if player.group then return AdminSystem.NormalizeGroup(player.group) or 'user' end
    end
    return 'user'
end
