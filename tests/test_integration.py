"""Integration checks using a Lua 5.4 runtime and mocked FiveM/ESX APIs."""
from pathlib import Path
import json
import re
import unittest

from lupa.lua54 import LuaRuntime

ROOT = Path(__file__).resolve().parents[1]
RESOURCE = ROOT / 'esx_adminsystem'


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lua = LuaRuntime(unpack_returned_tuples=True)
        cls.lua.execute((ROOT / 'tests/mock_server.lua').read_text())
        cls.lua.execute("""Test.seedFrameworkCommands({'vanish','setarmor','healall','heal','car','removecar','setcoords','tp','setjob','cardel','dv','fix','repair','setmoney','giveaccountmoney','removeaccountmoney','giveitem','giveammo','giveweaponcomponent','clear','cls','clearall','clsall','refreshjobs','clearinventory','clearloadout','addadmin','save','saveall','coords','tpm','goto','bring','kill','freeze','unfreeze','noclip','players','kick','pskin','clrinv','clrlo','giveweapon'})""")
        for relative in [
            'config.lua', 'shared/ranks.lua', 'menu/shared/config.lua', 'menu/shared/framework.lua',
            'server/functions.lua', 'server/main.lua', 'menu/server/database.lua', 'menu/server/main.lua',
        ]:
            cls.lua.execute((RESOURCE / relative).read_text())
        cls.lua.execute("Config.AdminLogConsole = false; Test.readyNow()")

    def setUp(self):
        self.lua.execute("Test.reset(); Config.OwnerIdentifiers = {}; Config.Menu.AdminIdentifiers = {}; Test.resources = {}; Test.players[3].group = 'user'; Test.buckets[2] = 0; for _,p in pairs(Test.players) do p.coords = nil end")

    def evaluate(self, code):
        return self.__class__.lua.eval(code)

    def test_all_lua_files_parse(self):
        for file in RESOURCE.rglob('*.lua'):
            with self.subTest(file=file.relative_to(RESOURCE)):
                self.__class__.lua.compile(file.read_text(), str(file))

    def test_rank_aliases_and_permissions(self):
        self.assertTrue(self.evaluate("AdminSystem.IsStaffGroup('helper')"))
        self.assertFalse(self.evaluate("AdminSystem.IsStaffGroup('user')"))
        self.assertEqual(self.evaluate("AdminSystem.ResolveGroup('developer')"), 'administrator')
        self.assertTrue(self.evaluate("AdminSystem.GetMenuPermissions('helper').noclip"))
        self.assertFalse(self.evaluate("AdminSystem.GetMenuPermissions('helper').ban == true"))
        self.assertTrue(self.evaluate("AdminSystem.GetMenuPermissions('admin').ban"))
        self.assertTrue(self.evaluate("AdminSystem.GetMenuPermissions('admin').screenshot"))
        self.assertTrue(self.evaluate("AdminSystem.GetMenuPermissions('founder').client_executor"))
        self.assertFalse(self.evaluate("AdminSystem.GetMenuPermissions('user').noclip == true"))

    def test_hierarchy_blocks_self_promotion_and_higher_target(self):
        self.assertFalse(self.evaluate("(AdminSystem.CanManageGroup('admin', 'admin', 'founder', true))"))
        self.assertFalse(self.evaluate("(AdminSystem.CanManageGroup('admin', 'founder', 'helper', false))"))
        self.assertTrue(self.evaluate("(AdminSystem.CanManageGroup('founder', 'user', 'helper', false))"))
        self.assertTrue(self.evaluate("(AdminSystem.CanManageGroup('founder', 'user', 'founder', false))"))

    def test_identifier_override_and_owner_restriction(self):
        self.__class__.lua.execute("Config.Menu.AdminIdentifiers['license:explicit'] = 'owner'")
        self.assertEqual(self.evaluate("Framework.GetGroup(4)"), 'founder')
        self.__class__.lua.execute("Config.OwnerIdentifiers = { 'license:account1' }")
        self.assertTrue(self.evaluate("AdminSystem.GetMenuPermissions('founder', {'license:account1'}).set_group"))
        self.assertFalse(self.evaluate("AdminSystem.GetMenuPermissions('founder', {'license:explicit'}).set_group == true"))

    def test_unauthorized_ban_and_invalid_target_are_rejected(self):
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:ban', 3, 2, 3600, 'test')")
        self.assertIsNone(self.evaluate("Test.hasQuery('INSERT INTO admin_bans')"))
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:ban', 2, 999, 3600, 'test')")
        self.assertIsNone(self.evaluate("Test.hasQuery('INSERT INTO admin_bans')"))

    def test_ban_uses_unix_expiry_and_stable_identifier(self):
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:ban', 2, 3, 3600, 'test reason')")
        query = self.evaluate("Test.hasQuery('INSERT INTO admin_bans')")
        self.assertIsNotNone(query)
        self.assertEqual(query['params'][1], 'license:account3')
        self.assertEqual(query['params'][2], 'char1:account3')
        self.assertGreaterEqual(query['params'][7], self.evaluate('os.time()') + 3599)
        self.assertLessEqual(query['params'][7], self.evaluate('os.time()') + 3601)
        self.assertEqual(self.evaluate('Test.drops[1].id'), 3)

    def test_legacy_esx_ban_identifier_blocks_connection(self):
        self.__class__.lua.execute("Test.fixture('SELECT * FROM admin_bans WHERE unbanned_by IS NULL', {{id=8, identifier='char1:account3', reason='legacy', expire=0}}); Test.deferrals = {}; local d = {defer=function() end, update=function() end, done=function() Test.deferrals.done=true end, presentCard=function(card) Test.deferrals.card=card end}; Test.emit('playerConnecting', 3, 'Player3', function() end, d)")
        self.assertIsNotNone(self.evaluate('Test.deferrals.card'))
        self.assertIsNone(self.evaluate('Test.deferrals.done'))

    def test_offline_mutation_rejects_online_identifier(self):
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:offlineWarn', 1, 'char1:account3', 'warning')")
        self.assertIsNone(self.evaluate("Test.hasQuery('INSERT INTO admin_warnings')"))

    def test_unban_marks_record_and_rejects_invalid_id(self):
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:unban', 2, 0)")
        self.assertIsNone(self.evaluate("Test.hasQuery('UPDATE admin_bans')"))
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:unban', 2, 12)")
        query = self.evaluate("Test.hasQuery('UPDATE admin_bans')")
        self.assertIsNotNone(query)
        self.assertEqual(query['params'][4], 12)
        self.assertIsNotNone(query['params'][2])

    def test_lower_staff_cannot_kick_or_ban_higher_staff(self):
        self.__class__.lua.execute("Test.commands.kick(5, {'1', 'test'})")
        self.assertEqual(self.evaluate('Test.lastError'), 'You cannot kick a player of equal or higher rank')
        self.assertEqual(self.evaluate('#Test.drops'), 0)
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:ban', 2, 1, 3600, 'test')")
        self.assertIsNone(self.evaluate("Test.hasQuery('INSERT INTO admin_bans')"))

    def test_warnings_use_dedicated_table(self):
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:warn', 2, 3, 'warning')")
        query = self.evaluate("Test.hasQuery('INSERT INTO admin_warnings')")
        self.assertIsNotNone(query)
        self.assertEqual(query['params'][1], 'char1:account3')

    def test_spectate_bucket_is_restricted_and_restored(self):
        data = self.evaluate("Test.call('esx_adminsystem:menu:getCoords', 2, 3)")
        self.assertEqual(data['bucket'], 7)
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:setPlayerBucket', 2, 99)")
        self.assertEqual(self.evaluate('Test.buckets[2]'), 0)
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:setPlayerBucket', 2, 7)")
        self.assertEqual(self.evaluate('Test.buckets[2]'), 7)
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:endSpectate', 2)")
        self.assertEqual(self.evaluate('Test.buckets[2]'), 0)

    def test_screenshot_requires_target_response(self):
        self.__class__.lua.execute("Test.resources.screencapture = 'started'; Test.emit('esx_adminsystem:menu:requestScreenshot', 2, 3)")
        request = self.evaluate("Test.lastEvent('esx_adminsystem:menu:captureScreenshot', 3)")
        self.assertIsNotNone(request)
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:returnScreenshot', 4, 2, 'data:image/webp;base64,abc')")
        self.assertIsNone(self.evaluate("Test.lastEvent('esx_adminsystem:menu:receiveScreenshot', 2)"))
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:returnScreenshot', 3, 2, 'data:image/webp;base64,abc')")
        response = self.evaluate("Test.lastEvent('esx_adminsystem:menu:receiveScreenshot', 2)")
        self.assertIsNotNone(response)
        self.assertEqual(response['data'][1], 'data:image/webp;base64,abc')

    def test_appearance_rejects_malformed_target_data(self):
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:requestAppearance', 2, 3); Test.emit('esx_adminsystem:menu:returnAppearance', 3, 2, {model='invalid'})")
        self.assertFalse(self.evaluate("Test.lastEvent('esx_adminsystem:menu:receiveAppearance', 2).data[1]"))

    def test_screenshot_rejects_external_urls_and_times_out(self):
        self.__class__.lua.execute("Test.resources.screencapture = 'started'; Test.emit('esx_adminsystem:menu:requestScreenshot', 2, 3); Test.emit('esx_adminsystem:menu:returnScreenshot', 3, 2, 'https://example.invalid/tracker')")
        self.assertFalse(self.evaluate("Test.lastEvent('esx_adminsystem:menu:receiveScreenshot', 2).data[1]"))
        self.__class__.lua.execute("Test.reset(); Test.emit('esx_adminsystem:menu:requestScreenshot', 2, 3); Test.runTimers()")
        self.assertFalse(self.evaluate("Test.lastEvent('esx_adminsystem:menu:receiveScreenshot', 2).data[1]"))

    def test_missing_screenshot_resource_reports_failure(self):
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:requestScreenshot', 2, 3)")
        response = self.evaluate("Test.lastEvent('esx_adminsystem:menu:receiveScreenshot', 2)")
        self.assertIsNotNone(response)
        self.assertFalse(response['data'][1])

    def test_logs_merge_menu_and_core_commands_without_duplicates(self):
        self.__class__.lua.execute("Test.fixture('SELECT * FROM admin_logs', {{id=1, action='ban', category='moderation', timestamp='2026-01-01'}}); Test.fixture('FROM prp_admin_logs', {{id=2, admin_name='Founder', title='/goto', message='test', created_at='2026-01-02'}})")
        logs = self.evaluate("Test.call('esx_adminsystem:menu:getLogs', 2)")
        self.assertEqual(len(logs), 2)
        self.assertEqual(logs[1]['action'], 'goto')
        self.assertEqual(logs[1]['category'], 'adminsystem')
        self.assertEqual(logs[2]['action'], 'ban')

    def test_client_registers_commands_and_nui_callbacks(self):
        runtime = LuaRuntime(unpack_returned_tuples=True)
        runtime.execute((ROOT / 'tests/mock_server.lua').read_text())
        runtime.execute("IsDuplicityVersion = function() return false end; Test.nui = {}; RegisterNUICallback = function(name, cb) Test.nui[name] = cb end; RegisterKeyMapping = function() end; ESX.GetPlayerData = function() return {} end")
        for relative in ['config.lua', 'shared/ranks.lua', 'menu/shared/config.lua', 'menu/shared/framework.lua', 'client/main.lua', 'menu/client/main.lua']:
            runtime.execute((RESOURCE / relative).read_text())
        self.assertIsNotNone(runtime.eval('Test.commands.amenu'))
        self.assertIsNotNone(runtime.eval('Test.commands.amenuquick'))
        self.assertIsNotNone(runtime.eval('Test.commands.adminmenu'))
        self.assertIsNotNone(runtime.eval('Test.nui.quickAction'))
        self.assertIsNotNone(runtime.eval("Test.callbacks['esx_adminsystem:getVehicleProperties']"))

    def test_fix_defaults_to_self_and_supports_target_and_console(self):
        self.__class__.lua.execute("Test.vehicles[5] = 50; Test.seats[50] = 5; Test.commands.fix(5, {})")
        self.assertEqual(self.evaluate('Test.playerEvents[1].id'), 5)
        self.assertEqual(self.evaluate('Test.playerEvents[1].name'), 'esx_admin:vehRepair')
        self.__class__.lua.execute("Test.vehicles[3] = 30; Test.seats[30] = 3; Test.commands.repair(0, {'3'})")
        self.assertEqual(self.evaluate('Test.playerEvents[2].id'), 3)
        self.assertEqual(self.evaluate('Test.lastError'), None)
        self.__class__.lua.execute("Test.commands.fix(0, {})")
        self.assertEqual(self.evaluate('Test.lastError'), 'invalid_player_id')
        self.__class__.lua.execute("Test.commands.fix(5, {'999'})")
        self.assertEqual(self.evaluate('Test.lastError'), 'invalid_player_id')

    def test_fix_rejects_missing_vehicle_and_non_driver(self):
        self.__class__.lua.execute("Test.commands.fix(5, {})")
        self.assertEqual(self.evaluate('Test.lastError'), 'not_in_vehicle')
        self.__class__.lua.execute("Test.vehicles[5] = 50; Test.seats[50] = 3; Test.commands.fix(5, {})")
        self.assertEqual(self.evaluate('Test.lastError'), 'not_in_vehicle')
        self.assertEqual(self.evaluate('#Test.playerEvents'), 0)

    def test_kick_parses_multiline_reason_and_validates_id(self):
        self.__class__.lua.execute("Test.commands.kick(5, {'3', 'rule', 'violation'})")
        self.assertEqual(self.evaluate('Test.drops[1].id'), 3)
        self.assertEqual(self.evaluate('Test.drops[1].reason'), 'rule violation')
        self.__class__.lua.execute("Test.commands.kick(5, {})")
        self.assertEqual(self.evaluate('Test.lastError'), 'Invalid player ID')
        self.__class__.lua.execute("Test.commands.kick(5, {'3'})")
        self.assertEqual(self.evaluate('Test.lastError'), 'A reason is required')

    def test_command_aliases_log_only_once(self):
        self.__class__.lua.execute("Test.vehicles[5] = 50; Test.seats[50] = 5; Test.commands.repair(5, {}); local n=0; for _,q in ipairs(Test.queries) do if q.sql:find('INSERT INTO prp_admin_logs', 1, true) then n=n+1 end end; Test.commandLogCount=n")
        self.assertEqual(self.evaluate('Test.commandLogCount'), 1)
        self.assertEqual(self.evaluate("Test.hasQuery('INSERT INTO prp_admin_logs').params[6]"), '5')

    def test_giveweapon_default_ammo_and_inventory_fallback(self):
        self.__class__.lua.execute("Test.commands.giveweapon(1, {'3', 'pistol'})")
        self.assertEqual(self.evaluate('Test.players[3].weapon.name'), 'WEAPON_PISTOL')
        self.assertEqual(self.evaluate('Test.players[3].weapon.ammo'), 250)

    def test_framework_duplicates_are_replaced_without_esx_warnings(self):
        self.assertEqual(self.evaluate('#Test.esxWarnings'), 0)
        self.assertGreaterEqual(self.evaluate('Test.nativeRegistrations.fix'), 2)
        self.assertEqual(self.evaluate('Test.commandOwners.fix'), 'es_extended')
        self.__class__.lua.execute("Test.commands.noclip(5, {}); Test.commands.heal(5, {'3'}); Test.commands.clear(3, {})")
        self.assertEqual(self.evaluate('Test.playerEvents[1].name'), 'esx_adminsystem:menu:toggleNoclip')
        self.assertEqual(self.evaluate("Test.lastEvent('esx_basicneeds:healPlayer', 3).target"), 3)
        self.assertEqual(self.evaluate('Test.playerEvents[2].name'), 'chat:clear')
        self.assertIsNone(self.evaluate('Test.frameworkFallback'))

    def test_native_commands_enforce_ranks_console_and_aces(self):
        self.__class__.lua.execute("Test.commands.fix(3, {}); Test.commands.noclip(0, {}); Test.commands.kick(0, {'3', 'console reason'})")
        self.assertEqual(self.evaluate("Test.lastEvent('esx:showNotification', 3).target"), 3)
        self.assertEqual(self.evaluate('Test.drops[1].id'), 3)
        self.assertEqual(self.evaluate('Test.drops[1].reason'), 'console reason')
        self.assertTrue(self.evaluate("(function() for _,c in ipairs(Test.executed) do if c == 'add_ace group.helper command.fix allow' then return true end end return false end)()"))
        self.assertTrue(self.evaluate("(function() for _,c in ipairs(Test.executed) do if c == 'add_ace group.founder command.addadmin allow' then return true end end return false end)()"))
        self.assertTrue(self.evaluate("(function() for _,c in ipairs(Test.executed) do if c == 'add_ace group.user command.clear allow' then return true end end return false end)()"))
        self.__class__.lua.execute("Test.commands.noclip(0, {})")
        self.assertEqual(self.evaluate('Test.lastError'), 'commanderror_console')

    def test_native_argument_validation_and_aliases(self):
        self.__class__.lua.execute("Test.commands['goto'](5, {})")
        self.assertEqual(self.evaluate('Test.lastError'), 'commanderror_argumentmismatch')
        self.__class__.lua.execute("Test.commands['goto'](5, {'999'})")
        self.assertEqual(self.evaluate('Test.lastError'), 'commanderror_invalidplayerid')
        self.__class__.lua.execute("Test.commands['goto'](5, {'me'})")
        self.assertEqual(self.evaluate('Test.players[5].coords.x'), 50)
        self.__class__.lua.execute("Test.commands.tp(5, {'-1.5', '2', '3'})")
        self.assertEqual(self.evaluate('Test.players[5].coords.x'), -1.5)
        self.assertEqual(self.evaluate('Test.players[5].coords.y'), 2)
        self.__class__.lua.execute("Test.commands.giveitem(1, {'3', 'invalid', '1'})")
        self.assertEqual(self.evaluate('Test.lastError'), 'commanderror_invaliditem')
        self.__class__.lua.execute("Test.commands.giveammo(1, {'3', 'invalid', '10'})")
        self.assertEqual(self.evaluate('Test.lastError'), 'commanderror_invalidweapon')

    def test_esx_restart_reclaims_commands_and_suggestions(self):
        before = self.evaluate('Test.nativeRegistrations.fix')
        self.__class__.lua.execute("Test.resources.es_extended = 'started'; Test.emit('onResourceStart', nil, 'es_extended'); Test.runTimers()")
        self.assertEqual(self.evaluate('Test.nativeRegistrations.fix'), before + 1)
        self.assertEqual(self.evaluate('#Test.esxWarnings'), 0)
        self.assertEqual(self.evaluate("Test.lastSuggestion('/fix', -1).data[1]"), '/fix')
        self.__class__.lua.execute("Test.reset(); Test.emit('esx:playerLoaded', 5, 5, Test.players[5]); Test.runTimers()")
        self.assertEqual(self.evaluate("Test.lastSuggestion('/fix', 5).data[1]"), '/fix')

    def test_manifest_has_database_and_single_resource(self):
        manifest = (RESOURCE / 'fxmanifest.lua').read_text()
        self.assertIn("'menu/server/database.lua'", manifest)
        self.assertLess(manifest.index("'menu/server/database.lua'"), manifest.index("'menu/server/main.lua'"))
        self.assertNotIn('WaveShield', manifest)
        self.assertIn("ui_page 'html/index.html'", manifest)
        self.assertEqual(list(ROOT.glob('*/fxmanifest.lua')), [RESOURCE / 'fxmanifest.lua'])

    def test_manifest_lists_all_nui_files_explicitly(self):
        manifest = (RESOURCE / 'fxmanifest.lua').read_text()
        block = re.search(r'files\s*\{([^}]+)\}', manifest, re.S).group(1)
        files = set(re.findall(r"'([^']+)'", block))
        self.assertNotIn('*', block)
        self.assertIn('html/components/adminpanel/index.css', files)
        self.assertIn('html/components/quickmenu/index.css', files)
        for path in files:
            with self.subTest(path=path):
                self.assertTrue((RESOURCE / path).is_file(), path)
                self.assertGreater((RESOURCE / path).stat().st_size, 0, path)
        html = (RESOURCE / 'html/index.html').read_text()
        for path in re.findall(r'(?:src|href)="\./([^"#?]+)"', html):
            self.assertIn('html/' + path, files, path)

    def test_nui_callbacks_and_locale_keys_are_present(self):
        client = (RESOURCE / 'menu/client/main.lua').read_text()
        js = (RESOURCE / 'html/index.js').read_text()
        html = (RESOURCE / 'html/index.html').read_text()
        locales = json.loads((RESOURCE / 'locales/en.json').read_text())
        for name in re.findall(r"window\.postNUI\('([^']+)'", js):
            self.assertIn(f"RegisterNUICallback('{name}'", client, name)
        for name in re.findall(r"t\('([^']+)'\)", html):
            self.assertIn(name, locales, name)
        for name in re.findall(r"locale\('([^']+)'", (RESOURCE / 'menu/server/main.lua').read_text() + client):
            self.assertIn(name, locales, name)


if __name__ == '__main__':
    unittest.main()
