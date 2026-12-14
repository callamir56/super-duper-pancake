Config = {}
Config.Locale = "en"
Config.AdminLogging = true

Config.DiscordWebhook = "https://discord.com/api/webhooks/1524451517141352458/pHZOuXYSYpMYaGIdNbf-Q7OKtj5njEn-AP1nD1WZk_kizvdINgwaxEejyaF0e09Igweq"

Config.AdminLogWebhook = "https://discord.com/api/webhooks/1524451517141352458/pHZOuXYSYpMYaGIdNbf-Q7OKtj5njEn-AP1nD1WZk_kizvdINgwaxEejyaF0e09Igweq"

Config.CommandLogs = {
     ["goto"]    = "https://discord.com/api/webhooks/1537577494981386270/2yxVwDpO_z3FWSIq3TYXIZsKrX8QmRp_9dsMG_o0CCZgYAQ5JJH27yxCjyfD-GvtQTVf",
     ["bring"]   = "https://discord.com/api/webhooks/1537577491810754570/I8tZTgZ8ih0QHMic2hcXo23mPIdDXX0BPuiEgNDBjINO_ihH-sPxTGwYcRU7YuedkZQc",

 }

Config.AdminLogConsole = true
Config.AdminLogDB = true

Config.TagVisibleDistance = 30.0

local AdminRanks = {
    "verify1", "verify2", "helper", "supporter", "admin", "headadmin",
    "moderator", "administrator", "director", "coordinator", "gangmanager",
    "factionmanager", "manager", "perm14", "perm15", "perm16", "perm17",
    "perm18", "perm19", "servermanager", "generalmanager", "founder"
}

Config.AdminGroups = AdminRanks
Config.GroupHierarchy = { "user" }
Config.AllowedSetGroups = { "user" }
for _, group in ipairs(AdminRanks) do
    Config.GroupHierarchy[#Config.GroupHierarchy + 1] = group
    Config.AllowedSetGroups[#Config.AllowedSetGroups + 1] = group
end

Config.OwnerIdentifiers = {}
