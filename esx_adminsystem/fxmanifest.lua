fx_version 'cerulean'
lua54 'yes'
games { 'gta5' }

name 'esx_adminsystem'
author 'Sepehr Karimi - Team DevKrimi'
version '1.0.0'
license 'LGPL-3.0-or-later'
description 'ESX administration system developed by Sepehr Karimi - Team DevKrimi'
url 'https://devkarimi.ir'

shared_scripts {
    '@es_extended/imports.lua',
    '@es_extended/locale.lua',
    '@ox_lib/init.lua',
    'locales/*.lua',
    'config.lua'
}

server_scripts {
    '@oxmysql/lib/MySQL.lua',
    'server/functions.lua',
    'server/main.lua'
}

client_scripts {
    'client/main.lua'
}
