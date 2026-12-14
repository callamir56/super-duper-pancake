fx_version 'cerulean'
lua54 'yes'
game 'gta5'

name 'esx_adminsystem'
author 'Sepehr Karimi - Team DevKrimi; TR (integrated admin menu)'
version '1.1.0'
license 'LGPL-3.0-or-later'
description 'Unified ESX administration system and admin menu'
url 'https://github.com/callamir56/super-duper-pancake'

shared_scripts {
    '@es_extended/imports.lua',
    '@es_extended/locale.lua',
    '@ox_lib/init.lua',
    'locales/*.lua',
    'config.lua',
    'shared/ranks.lua',
    'menu/shared/config.lua',
    'menu/shared/framework.lua',
}

server_scripts {
    '@oxmysql/lib/MySQL.lua',
    'server/functions.lua',
    'server/main.lua',
    'menu/server/database.lua',
    'menu/server/main.lua',
}

client_scripts {
    'client/main.lua',
    'menu/client/main.lua',
}

ui_page 'html/index.html'
files {
    'html/**/*',
    'html/index.html', 'html/index.css', 'html/index.js',
    'html/components/*/*.css', 'html/lib/*.js', 'html/lib/css/*.css',
    'html/lib/licenses/*', 'html/webfonts/*', 'html/utils/*.js',
    'locales/*.json',
}

dependencies { 'es_extended', 'oxmysql', 'ox_lib' }
