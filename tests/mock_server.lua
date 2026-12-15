Test = { events = {}, callbacks = {}, commands = {}, esxCommands = {}, esxWarnings = {}, nativeRegistrations = {}, commandOwners = {}, executed = {}, prints = {}, notifications = {}, queries = {}, sent = {}, drops = {}, buckets = {}, vehicles = {}, seats = {}, playerEvents = {}, timers = {}, resources = {}, fixtures = {}, ready = {}, kvp = {}, aces = {}, exportAttempts = {} }

local function player(id, group)
    local p = { source = id, identifier = 'char1:account' .. id, name = 'Player' .. id, group = group, inventory = {}, loadout = {} }
    function p.getGroup() return p.group end
    function p.getName() return p.name end
    function p.getIdentifier() return p.identifier end
    function p.getCoords() return p.coords or { x = id * 10, y = 2, z = 3 } end
    function p.setCoords(coords) p.coords = coords end
    function p.getJob() return { name = 'unemployed', label = 'Unemployed', grade = 0, grade_label = '0' } end
    function p.getAccounts() return { { name = 'money', money = 100 }, { name = 'bank', money = 200 } } end
    function p.getInventory() return p.inventory end
    function p.getLoadout() return p.loadout end
    function p.setGroup(group) p.group = group end
    function p.setJob(job, grade) p.job = { name = job, grade = grade } end
    function p.showNotification(message)
        if type(message) == 'string' and (message:match('^commanderror_') or message:match('^invalid_') or message == 'not_in_vehicle' or message:match('^Invalid ') or message:match('^A reason') or message:match('^You cannot') or message:match('^Player not found') or message:match('^Reason must')) then Test.lastError = message end
        Test.notifications[#Test.notifications + 1] = { id = p.source, message = message }
    end
    function p.triggerEvent(name, ...) Test.playerEvents[#Test.playerEvents + 1] = { id = p.source, name = name, data = {...} } end
    function p.addWeapon(name, ammo) p.weapon = { name = name, ammo = ammo } end
    return p
end

Test.players = { [1] = player(1, 'founder'), [2] = player(2, 'admin'), [3] = player(3, 'user'), [4] = player(4, 'user'), [5] = player(5, 'helper') }
Test.buckets = { [1] = 0, [2] = 0, [3] = 7, [4] = 0, [5] = 0 }

function GetConvar(_, default) return default end
function GetCurrentResourceName() return 'esx_adminsystem' end
function GetResourceState(name) return Test.resources[name] or 'missing' end
function IsDuplicityVersion() return true end
function Wait() end
function CreateThread() end
function SetTimeout(ms, cb) Test.timers[#Test.timers + 1] = { ms = ms, cb = cb } end
function ExecuteCommand(command) Test.executed[#Test.executed + 1] = command end
function GetPlayerIdentifiers(id)
    if id == 4 then return { 'license:explicit', 'steam:4' } end
    return { 'license:account' .. tostring(id), 'steam:' .. tostring(id) }
end
function GetPlayerIdentifierByType(id, kind) return kind .. ':account' .. tostring(id) end
function GetPlayerName(id) return Test.players[id] and Test.players[id].name end
function GetPlayerPing() return 10 end
function GetPlayerPed(id) return id end
function PlayerId() return 1 end
function PlayerPedId() return Test.ped or 10 end
function GetPlayerServerId() return Test.clientId or 1 end
function SetPlayerInvincible(_, enabled) Test.playerInvincible = enabled end
function SetEntityInvincible(ped, enabled) Test.entityInvincible = Test.entityInvincible or {}; Test.entityInvincible[ped] = enabled end
function SetEntityProofs(ped, ...) Test.entityProofs = Test.entityProofs or {}; Test.entityProofs[ped] = {...} end
function SetEntityVisible(ped, visible) Test.visibility = Test.visibility or {}; Test.visibility[ped] = visible end
function IsEntityVisible(ped) return not Test.visibility or Test.visibility[ped] ~= false end
function SendNUIMessage(message) Test.nuiMessages = Test.nuiMessages or {}; Test.nuiMessages[#Test.nuiMessages + 1] = message end
function SetNuiFocus(...) Test.focus = {...} end
function TriggerServerEvent(name, ...) Test.serverEvents = Test.serverEvents or {}; Test.serverEvents[#Test.serverEvents + 1] = { name = name, data = {...} } end
function RegisterKeyMapping(command, description, mapper, key) Test.keyMappings = Test.keyMappings or {}; Test.keyMappings[command] = key end
function LoadResourceFile() return nil end
function GetEntityCoords(id) if Test.players[id] and Test.players[id].coords then return Test.players[id].coords end return { x = id * 10, y = 2, z = 3 } end
function SetEntityCoords(id, x, y, z) if Test.players[id] then Test.players[id].coords = { x = x, y = y, z = z } end end
function GetResourceKvpString(key) return Test.kvp[key] end
function SetResourceKvp(key, value) Test.kvp[key] = value end
function IsPlayerAceAllowed(source, ace) return Test.aces[source] and Test.aces[source][ace] == true end
function GetEntityHealth() return 200 end
function GetEntityHeading() return 90 end
function GetPedArmour() return 100 end
function GetVehiclePedIsIn(ped) return Test.vehicles[ped] or 0 end
function GetPedInVehicleSeat(vehicle) return Test.seats[vehicle] or 0 end
function DoesEntityExist(entity) return entity ~= nil and entity ~= 0 end
function GetNumPlayerTokens() return 0 end
function GetPlayerToken() return nil end
function GetPlayerEndpoint() return nil end
function GetPlayerRoutingBucket(id) return Test.buckets[id] or 0 end
function SetPlayerRoutingBucket(id, bucket) Test.buckets[id] = bucket end
function GetPlayers() return { 1, 2, 3, 4, 5 } end
function DropPlayer(id, reason) Test.drops[#Test.drops + 1] = { id = id, reason = reason } end
function PerformHttpRequest() end
function GetNumResources() return 0 end
function RegisterNetEvent() end
function RegisterServerEvent() end
function AddEventHandler(name, handler) Test.events[name] = Test.events[name] or {}; table.insert(Test.events[name], handler) end
function RegisterCommand(name, handler, restricted)
    local owner = Test.nativeOwner or GetCurrentResourceName()
    Test.commandOwners[name] = Test.commandOwners[name] or owner
    Test.nativeRegistrations[name] = (Test.nativeRegistrations[name] or 0) + 1
    Test.commands[name] = handler
    Test.commandRestrictions = Test.commandRestrictions or {}
    Test.commandRestrictions[name] = restricted
end
function print(...)
    local parts = {}
    for index = 1, select('#', ...) do parts[index] = tostring(select(index, ...)) end
    local message = table.concat(parts, ' ')
    Test.prints[#Test.prints + 1] = message
    local warning = message:match('%[%^3WARNING%^7%] (.-)%^7$')
    if warning then Test.lastError = warning end
end
function TriggerEvent(name, ...) for _, handler in ipairs(Test.events[name] or {}) do handler(...) end end
function TriggerClientEvent(name, target, ...) Test.sent[#Test.sent + 1] = { name = name, target = target, data = {...} } end

Citizen = { Wait = Wait, CreateThread = CreateThread }
function Citizen.Await(p) return p.value end
promise = {}
function promise.new() return { resolve = function(self, value) self.value = value end } end

local function decode(value)
    if type(value) ~= 'string' then return value end
    return (load('return ' .. value))()
end
json = { encode = function(value) if type(value) == 'table' then return '{}' end return tostring(value) end, decode = decode }

local function fixture(sql)
    for _, entry in ipairs(Test.fixtures) do if sql:find(entry.pattern, 1, true) then return entry.result end end
    return {}
end
local function record(sql, params) Test.queries[#Test.queries + 1] = { sql = sql, params = params or {} } end
MySQL = { Async = {}, Sync = {}, query = {}, insert = {}, single = {} }
setmetatable(MySQL.query, { __call = function(_, sql, params, cb) record(sql, params); local result = fixture(sql); if cb then cb(result) end return result end })
setmetatable(MySQL.insert, { __call = function(_, sql, params, cb) record(sql, params); if cb then cb(1) end return 1 end })
function MySQL.ready(cb) Test.ready[#Test.ready + 1] = cb end
function MySQL.query.await(sql, params) record(sql, params); return fixture(sql) end
function MySQL.insert.await(sql, params) record(sql, params); return 1 end
function MySQL.single.await(sql, params) record(sql, params); return nil end
function MySQL.Async.fetchAll(sql, params, cb) record(sql, params); if cb then cb(fixture(sql)) end end
function MySQL.Async.fetchScalar(sql, params, cb) record(sql, params); if cb then cb(0) end end
function MySQL.Async.execute(sql, params, cb) record(sql, params); if cb then cb(1) end end
function MySQL.Async.insert(sql, params, cb) record(sql, params); if cb then cb(1) end end
function MySQL.Sync.fetchAll(sql, params) record(sql, params); return fixture(sql) end

lib = { callback = {} }
function lib.locale() end
function lib.callback.register(name, cb) Test.callbacks[name] = cb end
function lib.callback.await(name, ...) if Test.callbacks[name] then return Test.callbacks[name](...) end end

ESX = {}
function ESX.GetPlayerFromId(id) return Test.players[tonumber(id)] end
function ESX.GetExtendedPlayers() local list = {}; for _, p in pairs(Test.players) do list[#list + 1] = p end return list end
function ESX.GetPlayers() return GetPlayers() end
function ESX.RegisterCommand(name, groups, cb, allowConsole, options)
    if type(name) == 'table' then
        for _, alias in ipairs(name) do ESX.RegisterCommand(alias, groups, cb, allowConsole, options) end
        return
    end
    if Test.esxCommands[name] then Test.esxWarnings[#Test.esxWarnings + 1] = name end
    Test.esxCommands[name] = { groups = groups, callback = cb, options = options }
    local previousOwner = Test.nativeOwner
    Test.nativeOwner = 'es_extended'
    RegisterCommand(name, function(source, raw)
        local player = ESX.GetPlayerFromId(source) or false
        if not allowConsole and source == 0 then return end
        local args = raw
        if options and options.arguments then
            args = {}
            for index, spec in ipairs(options.arguments) do
                local value = raw[index]
                if value ~= nil then
                    if spec.type == 'number' then value = tonumber(value)
                    elseif spec.type == 'player' then value = ESX.GetPlayerFromId(value)
                    elseif spec.type == 'merge' then value = table.concat(raw, ' ', index) end
                elseif spec.type == 'merge' then value = '' end
                if value ~= nil then args[spec.name] = value end
            end
        end
        cb(player, args, function(message) Test.lastError = message end)
    end, true)
    Test.nativeOwner = previousOwner
end
function Test.seedFrameworkCommands(names)
    for _, name in ipairs(names) do
        ESX.RegisterCommand(name, 'admin', function() Test.frameworkFallback = name end, true)
    end
end
function ESX.RegisterServerCallback(name, cb) Test.esxCallbacks = Test.esxCallbacks or {}; Test.esxCallbacks[name] = cb end
function ESX.ShowNotification() end
function ESX.DoesJobExist(job, grade) return job == 'police' and grade >= 0 and grade <= 3 end
function ESX.GetJobs() return { unemployed = { label = 'Unemployed', grades = {} }, police = { label = 'Police', grades = {} } } end
function ESX.GetItems() return {} end
function ESX.GetItem(name) return name == 'bread' and { name = name } end
function ESX.GetWeapon(name) return name and (name:lower() == 'pistol' or name:lower() == 'weapon_pistol') and { name = 'WEAPON_PISTOL' } end
function ESX.RefreshJobs() Test.refreshJobs = (Test.refreshJobs or 0) + 1 end
ESX.Items = { bread = { name = 'bread' } }
ESX.Math = { GroupDigits = function(n) return tostring(n) end }
exports = setmetatable({}, { __index = function(_, name) if name == 'es_extended' then return { getSharedObject = function() return ESX end } end return {} end })
function locale(key, ...) return key end
function TranslateCap(key) return key end
Locales = {}

function Test.emit(name, sourceId, ...)
    source = sourceId
    for _, handler in ipairs(Test.events[name] or {}) do handler(...) end
    source = nil
end
function Test.call(name, sourceId, ...) return Test.callbacks[name](sourceId, ...) end
function Test.reset()
    Test.queries, Test.sent, Test.drops, Test.fixtures, Test.playerEvents, Test.vehicles, Test.seats, Test.timers = {}, {}, {}, {}, {}, {}, {}, {}
    Test.prints, Test.notifications = {}, {}
    Test.nuiMessages, Test.serverEvents, Test.entityInvincible, Test.entityProofs, Test.visibility = {}, {}, {}, {}, {}
    Test.playerInvincible, Test.ped, Test.clientId = nil, nil, nil
    Test.lastError = nil
end
function Test.fixture(pattern, result) Test.fixtures[#Test.fixtures + 1] = { pattern = pattern, result = result } end
function Test.readyNow() for _, cb in ipairs(Test.ready) do cb() end Test.ready = {} end
function Test.runTimers() local timers = Test.timers; Test.timers = {}; for _, timer in ipairs(timers) do timer.cb() end end
function Test.hasQuery(pattern)
    for _, entry in ipairs(Test.queries) do if entry.sql:find(pattern, 1, true) then return entry end end
    return nil
end
function Test.lastEvent(name, target)
    for index = #Test.sent, 1, -1 do local event = Test.sent[index]; if event.name == name and (not target or event.target == target) then return event end end
    return nil
end
function Test.lastSuggestion(name, target)
    for index = #Test.sent, 1, -1 do local event = Test.sent[index]; if event.name == 'chat:addSuggestion' and event.target == target and event.data[1] == name then return event end end
    return nil
end
