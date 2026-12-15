"""Integration checks using a Lua 5.4 runtime and mocked FiveM/ESX APIs."""
from pathlib import Path
import json
import re
import struct
import unittest
import zlib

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
            'shared/compat.lua', 'locales/en.lua', 'config.lua', 'shared/ranks.lua', 'menu/shared/config.lua', 'menu/shared/framework.lua',
            'server/functions.lua', 'server/main.lua', 'menu/server/database.lua', 'menu/server/main.lua',
        ]:
            cls.lua.execute((RESOURCE / relative).read_text())
        cls.lua.execute("Config.AdminLogConsole = false; Test.readyNow()")

    def setUp(self):
        self.lua.execute("for _, id in ipairs({1,2,3,4,5}) do Test.emit('playerDropped', id) end; Test.reset(); Config.OwnerIdentifiers = {}; Config.Menu.AdminIdentifiers = {}; Config.Menu.AdminDutyCheck = nil; Test.resources = {}; Test.players[1].group = 'founder'; Test.players[2].group = 'admin'; Test.players[3].group = 'user'; Test.players[4].group = 'user'; Test.players[5].group = 'helper'; Test.buckets[2] = 0; for _,p in pairs(Test.players) do p.coords = nil end")

    def evaluate(self, code):
        return self.__class__.lua.eval(code)

    def on_duty(self, *ids):
        for source in ids:
            self.__class__.lua.execute(f"Test.commands.aa({source}, {{}})")

    def menu_duty(self, source=2):
        self.__class__.lua.execute(f"Test.players[{source}].group = 'director'")
        self.on_duty(source)

    def client_runtime(self):
        runtime = LuaRuntime(unpack_returned_tuples=True)
        runtime.execute((ROOT / 'tests/mock_server.lua').read_text())
        runtime.execute("IsDuplicityVersion = function() return false end; Test.nui = {}; Test.serverEvents = {}; Test.nuiMessages = {}; RegisterNUICallback = function(name, cb) Test.nui[name] = cb end; ESX.GetPlayerData = function() return {} end")
        for relative in ['shared/compat.lua', 'locales/en.lua', 'config.lua', 'shared/ranks.lua', 'menu/shared/config.lua', 'menu/shared/framework.lua', 'client/main.lua', 'menu/client/main.lua']:
            runtime.execute((RESOURCE / relative).read_text())
        return runtime

    def test_all_lua_files_parse(self):
        for file in RESOURCE.rglob('*.lua'):
            with self.subTest(file=file.relative_to(RESOURCE)):
                self.__class__.lua.compile(file.read_text(), str(file))

    def test_rank_aliases_and_permissions(self):
        self.assertTrue(self.evaluate("AdminSystem.IsStaffGroup('helper')"))
        self.assertFalse(self.evaluate("AdminSystem.IsStaffGroup('user')"))
        self.assertFalse(self.evaluate("AdminSystem.CanAccessMenu('administrator')"))
        self.assertTrue(self.evaluate("AdminSystem.CanAccessMenu('director')"))
        self.assertTrue(self.evaluate("AdminSystem.CanAccessMenu('leaddeveloper')"))
        self.assertTrue(self.evaluate("AdminSystem.CanAccessMenu('founder')"))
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
        self.menu_duty()
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:ban', 3, 2, 3600, 'test')")
        self.assertIsNone(self.evaluate("Test.hasQuery('INSERT INTO admin_bans')"))
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:ban', 2, 999, 3600, 'test')")
        self.assertIsNone(self.evaluate("Test.hasQuery('INSERT INTO admin_bans')"))

    def test_ban_uses_unix_expiry_and_stable_identifier(self):
        self.menu_duty()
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
        self.on_duty(1)
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:offlineWarn', 1, 'char1:account3', 'warning')")
        self.assertIsNone(self.evaluate("Test.hasQuery('INSERT INTO admin_warnings')"))

    def test_unban_marks_record_and_rejects_invalid_id(self):
        self.menu_duty()
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:unban', 2, 0)")
        self.assertIsNone(self.evaluate("Test.hasQuery('UPDATE admin_bans')"))
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:unban', 2, 12)")
        query = self.evaluate("Test.hasQuery('UPDATE admin_bans')")
        self.assertIsNotNone(query)
        self.assertEqual(query['params'][4], 12)
        self.assertIsNotNone(query['params'][2])

    def test_lower_staff_cannot_kick_or_ban_higher_staff(self):
        self.on_duty(5)
        self.menu_duty()
        self.__class__.lua.execute("Test.commands.kick(5, {'1', 'test'})")
        self.assertEqual(self.evaluate('Test.lastError'), 'You cannot kick a player of equal or higher rank')
        self.assertEqual(self.evaluate('#Test.drops'), 0)
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:ban', 2, 1, 3600, 'test')")
        self.assertIsNone(self.evaluate("Test.hasQuery('INSERT INTO admin_bans')"))

    def test_warnings_use_dedicated_table(self):
        self.menu_duty()
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:warn', 2, 3, 'warning')")
        query = self.evaluate("Test.hasQuery('INSERT INTO admin_warnings')")
        self.assertIsNotNone(query)
        self.assertEqual(query['params'][1], 'char1:account3')

    def test_spectate_bucket_is_restricted_and_restored(self):
        self.menu_duty()
        data = self.evaluate("Test.call('esx_adminsystem:menu:getCoords', 2, 3)")
        self.assertEqual(data['bucket'], 7)
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:setPlayerBucket', 2, 99)")
        self.assertEqual(self.evaluate('Test.buckets[2]'), 0)
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:setPlayerBucket', 2, 7)")
        self.assertEqual(self.evaluate('Test.buckets[2]'), 7)
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:endSpectate', 2)")
        self.assertEqual(self.evaluate('Test.buckets[2]'), 0)

    def test_screenshot_requires_target_response(self):
        self.menu_duty()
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
        self.menu_duty()
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:requestAppearance', 2, 3); Test.emit('esx_adminsystem:menu:returnAppearance', 3, 2, {model='invalid'})")
        self.assertFalse(self.evaluate("Test.lastEvent('esx_adminsystem:menu:receiveAppearance', 2).data[1]"))

    def test_screenshot_rejects_external_urls_and_times_out(self):
        self.menu_duty()
        self.__class__.lua.execute("Test.resources.screencapture = 'started'; Test.emit('esx_adminsystem:menu:requestScreenshot', 2, 3); Test.emit('esx_adminsystem:menu:returnScreenshot', 3, 2, 'https://example.invalid/tracker')")
        self.assertFalse(self.evaluate("Test.lastEvent('esx_adminsystem:menu:receiveScreenshot', 2).data[1]"))
        self.__class__.lua.execute("Test.reset(); Test.emit('esx_adminsystem:menu:requestScreenshot', 2, 3); Test.runTimers()")
        self.assertFalse(self.evaluate("Test.lastEvent('esx_adminsystem:menu:receiveScreenshot', 2).data[1]"))

    def test_missing_screenshot_resource_reports_failure(self):
        self.menu_duty()
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:requestScreenshot', 2, 3)")
        response = self.evaluate("Test.lastEvent('esx_adminsystem:menu:receiveScreenshot', 2)")
        self.assertIsNotNone(response)
        self.assertFalse(response['data'][1])

    def test_logs_merge_menu_and_core_commands_without_duplicates(self):
        self.menu_duty()
        self.__class__.lua.execute("Test.fixture('SELECT * FROM admin_logs', {{id=1, action='ban', category='moderation', timestamp='2026-01-01'}}); Test.fixture('FROM prp_admin_logs', {{id=2, admin_name='Founder', title='/goto', message='test', created_at='2026-01-02'}})")
        logs = self.evaluate("Test.call('esx_adminsystem:menu:getLogs', 2)")
        self.assertEqual(len(logs), 2)
        self.assertEqual(logs[1]['action'], 'goto')
        self.assertEqual(logs[1]['category'], 'adminsystem')
        self.assertEqual(logs[2]['action'], 'ban')

    def test_client_registers_commands_and_nui_callbacks(self):
        runtime = self.client_runtime()
        self.assertIsNotNone(runtime.eval('Test.commands.amenu'))
        self.assertIsNotNone(runtime.eval('Test.commands.amenuquick'))
        self.assertIsNotNone(runtime.eval('Test.commands.adminmenu'))
        self.assertIsNotNone(runtime.eval('Test.commands.amenu_f9'))
        self.assertEqual(runtime.eval('Test.keyMappings.amenu_f9'), 'F9')
        self.assertEqual(runtime.eval('Test.keyMappings.amenu'), 'DELETE')
        self.assertEqual(runtime.eval('Test.keyMappings.amenuquick'), 'F10')
        self.assertIsNotNone(runtime.eval('Test.nui.quickAction'))
        self.assertIsNotNone(runtime.eval("Test.callbacks['esx_adminsystem:getVehicleProperties']"))

    def test_fix_defaults_to_self_and_supports_target_and_console(self):
        self.on_duty(5)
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
        self.on_duty(5)
        self.__class__.lua.execute("Test.commands.fix(5, {})")
        self.assertEqual(self.evaluate('Test.lastError'), 'not_in_vehicle')
        self.__class__.lua.execute("Test.vehicles[5] = 50; Test.seats[50] = 3; Test.commands.fix(5, {})")
        self.assertEqual(self.evaluate('Test.lastError'), 'not_in_vehicle')
        self.assertEqual(self.evaluate('#Test.playerEvents'), 0)

    def test_kick_parses_multiline_reason_and_validates_id(self):
        self.on_duty(5)
        self.__class__.lua.execute("Test.commands.kick(5, {'3', 'rule', 'violation'})")
        self.assertEqual(self.evaluate('Test.drops[1].id'), 3)
        self.assertEqual(self.evaluate('Test.drops[1].reason'), 'rule violation')
        self.__class__.lua.execute("Test.commands.kick(5, {})")
        self.assertEqual(self.evaluate('Test.lastError'), 'Invalid player ID')
        self.__class__.lua.execute("Test.commands.kick(5, {'3'})")
        self.assertEqual(self.evaluate('Test.lastError'), 'A reason is required')

    def test_command_aliases_log_only_once(self):
        self.on_duty(5)
        self.__class__.lua.execute("Test.vehicles[5] = 50; Test.seats[50] = 5; Test.commands.repair(5, {}); local n=0; for _,q in ipairs(Test.queries) do if q.sql:find('INSERT INTO prp_admin_logs', 1, true) then n=n+1 end end; Test.commandLogCount=n")
        self.assertEqual(self.evaluate('Test.commandLogCount'), 1)
        self.assertEqual(self.evaluate("Test.hasQuery('INSERT INTO prp_admin_logs').params[6]"), '5')

    def test_giveweapon_default_ammo_and_inventory_fallback(self):
        self.on_duty(1)
        self.__class__.lua.execute("Test.commands.giveweapon(1, {'3', 'pistol'})")
        self.assertEqual(self.evaluate('Test.players[3].weapon.name'), 'WEAPON_PISTOL')
        self.assertEqual(self.evaluate('Test.players[3].weapon.ammo'), 250)

    def test_framework_duplicates_are_replaced_without_esx_warnings(self):
        self.on_duty(5)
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
        self.on_duty(1, 5)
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

    def test_duty_defaults_off_and_only_staff_can_toggle(self):
        self.assertFalse(self.evaluate('AdminSystem.IsOnDuty(1)'))
        self.assertFalse(self.evaluate('AdminSystem.IsOnDuty(5)'))
        self.assertFalse(self.evaluate("Test.call('esx_adminsystem:menu:checkDuty', 1)"))
        self.__class__.lua.execute("Test.commands.aa(3, {}); Test.commands.aa(0, {})")
        self.assertFalse(self.evaluate('AdminSystem.IsOnDuty(3)'))
        self.assertEqual(self.evaluate('Test.notifications[1].message'), 'admin_duty_staff_only')
        self.assertEqual(self.evaluate('Test.lastError'), 'commanderror_console')
        self.on_duty(1)
        self.assertTrue(self.evaluate('AdminSystem.IsOnDuty(1)'))
        self.assertTrue(self.evaluate("Test.call('esx_adminsystem:menu:checkDuty', 1)"))
        self.assertEqual(self.evaluate('AdminsOnline[1].rank'), 'founder')
        state = self.evaluate("Test.lastEvent('esx_adminsystem:duty:state', 1)")
        self.assertTrue(state['data'][1])
        self.assertTrue(state['data'][2])
        self.assertEqual(self.evaluate("Test.lastEvent('admin:updateAdmins', -1).data[1][1].id"), 1)
        self.on_duty(1)
        self.assertFalse(self.evaluate('AdminSystem.IsOnDuty(1)'))
        self.assertIsNone(self.evaluate('AdminsOnline[1]'))
        self.assertIsNone(self.evaluate("Test.lastEvent('admin:updateAdmins', -1).data[1][1]"))
        self.assertFalse(self.evaluate("Test.lastEvent('esx_adminsystem:duty:state', 1).data[1]"))

    def test_admin_commands_require_duty_but_public_commands_work(self):
        self.__class__.lua.execute("Test.commands.noclip(5, {}); Test.commands.testgroup(5, {}); Test.commands.clear(5, {}); Test.commands.cls(3, {})")
        self.assertEqual(self.evaluate('Test.notifications[1].message'), 'admin_not_on_duty')
        self.assertEqual(self.evaluate('Test.notifications[2].message'), 'admin_not_on_duty')
        self.assertEqual(self.evaluate('#Test.playerEvents'), 2)
        self.assertEqual(self.evaluate('Test.playerEvents[1].name'), 'chat:clear')
        self.assertEqual(self.evaluate('Test.playerEvents[2].name'), 'chat:clear')
        self.assertEqual(self.evaluate("(function() for _, p in ipairs(Test.prints) do if p:find('GROUP:', 1, true) then return true end end return false end)()"), False)
        self.on_duty(5)
        self.__class__.lua.execute("Test.commands.noclip(5, {}); Test.commands.testgroup(5, {})")
        self.assertEqual(self.evaluate('Test.playerEvents[3].name'), 'esx_adminsystem:menu:toggleNoclip')
        self.assertTrue(self.evaluate("(function() for _, p in ipairs(Test.prints) do if p:find('GROUP:', 1, true) then return true end end return false end)()"))

    def test_menu_requires_director_and_duty_on_all_entry_points(self):
        self.on_duty(2)
        self.assertTrue(self.evaluate('AdminSystem.IsOnDuty(2)'))
        self.assertFalse(self.evaluate('AdminSystem.IsMenuAllowed(2)'))
        self.assertFalse(self.evaluate("Test.call('esx_adminsystem:menu:checkDuty', 2)"))
        self.assertEqual(len(self.evaluate("Test.call('esx_adminsystem:menu:getMyPermissions', 2)")), 0)
        self.assertEqual(len(self.evaluate("Test.call('esx_adminsystem:menu:getPlayers', 2)")), 0)
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:ban', 2, 3, 3600, 'denied')")
        self.assertIsNone(self.evaluate("Test.hasQuery('INSERT INTO admin_bans')"))
        self.__class__.lua.execute("AdminSystem.SetPlayerGroup(2, 'director')")
        self.assertTrue(self.evaluate('AdminSystem.IsMenuAllowed(2)'))
        self.assertTrue(self.evaluate("Test.call('esx_adminsystem:menu:getMyPermissions', 2).ban"))
        self.assertTrue(self.evaluate("Test.call('esx_adminsystem:menu:checkDuty', 2)"))
        self.on_duty(2)
        self.assertFalse(self.evaluate('AdminSystem.IsMenuAllowed(2)'))
        self.assertFalse(self.evaluate("Test.call('esx_adminsystem:menu:checkDuty', 2)"))
        self.assertEqual(len(self.evaluate("Test.call('esx_adminsystem:menu:getMyPermissions', 2)")), 0)
        self.assertEqual(self.evaluate("Test.call('esx_adminsystem:menu:getMyGroup', 2)"), 'director')

    def test_menu_events_cannot_spoof_duty_or_end_active_session(self):
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:startDuty', 1)")
        self.assertFalse(self.evaluate('AdminSystem.IsOnDuty(1)'))
        self.assertIsNone(self.evaluate("Test.hasQuery('INSERT INTO admin_duty_sessions')"))
        self.on_duty(1)
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:endDuty', 1); Test.emit('esx_adminsystem:menu:startDuty', 1)")
        self.assertTrue(self.evaluate('AdminSystem.IsOnDuty(1)'))
        self.assertIsNone(self.evaluate("Test.hasQuery('UPDATE admin_duty_sessions')"))
        self.assertEqual(self.evaluate("(function() local n=0; for _,q in ipairs(Test.queries) do if q.sql:find('INSERT INTO admin_duty_sessions', 1, true) then n=n+1 end end return n end)()"), 1)
        self.on_duty(1)
        self.assertIsNotNone(self.evaluate("Test.hasQuery('UPDATE admin_duty_sessions')"))

    def test_duty_sessions_and_tags_end_on_disconnect(self):
        self.on_duty(5)
        query = self.evaluate("Test.hasQuery('INSERT INTO admin_duty_sessions')")
        self.assertEqual(query['params'][1], 'char1:account5')
        self.assertEqual(query['params'][3], 'helper')
        self.assertIsNotNone(self.evaluate('AdminsOnline[5]'))
        self.__class__.lua.execute("Test.emit('playerDropped', 5)")
        self.assertFalse(self.evaluate('AdminSystem.IsOnDuty(5)'))
        self.assertIsNone(self.evaluate('AdminsOnline[5]'))
        self.assertIsNotNone(self.evaluate("Test.hasQuery('UPDATE admin_duty_sessions')"))

    def test_spectate_bucket_restores_when_duty_is_disabled(self):
        self.menu_duty()
        self.assertEqual(self.evaluate("Test.call('esx_adminsystem:menu:getCoords', 2, 3).bucket"), 7)
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:setPlayerBucket', 2, 7)")
        self.assertEqual(self.evaluate('Test.buckets[2]'), 7)
        self.on_duty(2)
        self.assertEqual(self.evaluate('Test.buckets[2]'), 0)
        self.__class__.lua.execute("Test.emit('esx_adminsystem:menu:setPlayerBucket', 2, 7)")
        self.assertEqual(self.evaluate('Test.buckets[2]'), 0)
        self.assertIsNone(self.evaluate("Test.call('esx_adminsystem:menu:getCoords', 2, 3)"))

    def test_demotion_revokes_menu_and_duty_as_appropriate(self):
        self.menu_duty()
        self.__class__.lua.execute("AdminSystem.SetPlayerGroup(2, 'helper')")
        self.assertTrue(self.evaluate('AdminSystem.IsOnDuty(2)'))
        self.assertFalse(self.evaluate('AdminSystem.IsMenuAllowed(2)'))
        self.assertEqual(self.evaluate('AdminsOnline[2].rank'), 'helper')
        self.__class__.lua.execute("AdminSystem.SetPlayerGroup(2, 'user')")
        self.assertFalse(self.evaluate('AdminSystem.IsOnDuty(2)'))
        self.assertFalse(self.evaluate('AdminSystem.IsMenuAllowed(2)'))
        self.assertIsNone(self.evaluate('AdminsOnline[2]'))
        self.assertFalse(self.evaluate("Test.lastEvent('esx_adminsystem:duty:state', 2).data[1]"))

    def test_sync_sends_current_tags_and_own_duty_only(self):
        self.on_duty(1)
        self.__class__.lua.execute("Test.emit('esx_adminsystem:duty:sync', 3)")
        self.assertEqual(self.evaluate("Test.lastEvent('admin:updateAdmins', 3).data[1][1].id"), 1)
        self.assertFalse(self.evaluate("Test.lastEvent('esx_adminsystem:duty:state', 3).data[1]"))
        self.assertFalse(self.evaluate("Test.lastEvent('esx_adminsystem:duty:state', 3).data[2]"))
        self.assertTrue(self.evaluate("(function() for _,a in ipairs(Test.call('esx_adminsystem:menu:getOnlineAdmins', 1)) do if a.id == 1 then return a.duty end end return false end)()"))
        self.assertTrue(self.evaluate("(function() for _,a in ipairs(Test.call('esx_adminsystem:menu:getOnlineAdmins', 1)) do if a.id == 2 then return not a.duty end end return false end)()"))

    def test_core_admin_callback_is_blocked_off_duty(self):
        self.__class__.lua.execute("Test.esxCallbacks.getOwnedVehicles(5, function(result) Test.vehicleResult = result end)")
        self.assertEqual(len(self.evaluate('Test.vehicleResult')), 0)
        self.assertIsNone(self.evaluate("Test.hasQuery('SELECT plate FROM owned_vehicles')"))
        self.on_duty(5)
        self.__class__.lua.execute("Test.fixture('SELECT plate FROM owned_vehicles', {{plate='ABC123'}}); Test.esxCallbacks.getOwnedVehicles(5, function(result) Test.vehicleResult = result end)")
        self.assertEqual(self.evaluate('Test.vehicleResult[1].plate'), 'ABC123')

    def test_optional_duty_check_cannot_grant_off_duty_access(self):
        self.__class__.lua.execute("Config.Menu.AdminDutyCheck = function() return true end")
        self.assertFalse(self.evaluate('AdminSystem.IsMenuAllowed(1)'))
        self.on_duty(1)
        self.assertTrue(self.evaluate('AdminSystem.IsMenuAllowed(1)'))
        self.__class__.lua.execute("Config.Menu.AdminDutyCheck = function() return false end")
        self.assertFalse(self.evaluate('AdminSystem.IsMenuAllowed(1)'))
        self.assertTrue(self.evaluate('AdminSystem.IsOnDuty(1)'))

    def test_client_godmode_tag_and_menu_cleanup(self):
        runtime = self.client_runtime()
        runtime.execute("Test.emit('esx_adminsystem:duty:state', 1, true, true); Test.emit('admin:updateAdmins', 1, {[1]={id=1, rank='founder'}})")
        self.assertTrue(runtime.eval('AdminSystem.IsClientOnDuty()'))
        self.assertTrue(runtime.eval('AdminSystem.CanClientAccessMenu()'))
        self.assertTrue(runtime.eval('Test.playerInvincible'))
        self.assertTrue(runtime.eval('Test.entityInvincible[10]'))
        self.assertTrue(runtime.eval('Test.entityProofs[10][8]'))
        runtime.execute("Test.ped = 11; AdminSystem.ApplyDutyGodmode(); Test.emit('admin:vanish', 1)")
        self.assertFalse(runtime.eval('Test.entityInvincible[10]'))
        self.assertTrue(runtime.eval('Test.entityInvincible[11]'))
        self.assertFalse(runtime.eval('Test.visibility[11]'))
        runtime.execute("Test.emit('esx_adminsystem:duty:state', 1, false, false)")
        self.assertFalse(runtime.eval('AdminSystem.IsClientOnDuty()'))
        self.assertFalse(runtime.eval('AdminSystem.CanClientAccessMenu()'))
        self.assertFalse(runtime.eval('Test.playerInvincible'))
        self.assertFalse(runtime.eval('Test.entityInvincible[11]'))
        self.assertFalse(runtime.eval('Test.entityProofs[11][8]'))
        self.assertTrue(runtime.eval('Test.visibility[11]'))
        self.assertTrue(runtime.eval("(function() for _,m in ipairs(Test.nuiMessages) do if m.action == 'clearAdminData' then return true end end return false end)()"))

    def test_client_f9_and_nui_are_blocked_when_off(self):
        runtime = self.client_runtime()
        runtime.execute("Test.callbacks['esx_adminsystem:menu:getMyGroup'] = function() return 'director' end; Test.callbacks['esx_adminsystem:menu:checkDuty'] = function() return false end; Test.commands.amenu_f9(); Test.nui.quickAction({action='noclip'}, function() end)")
        self.assertFalse(runtime.eval("(function() for _,m in ipairs(Test.nuiMessages) do if m.action == 'openAdminPanel' then return true end end return false end)()"))
        self.assertTrue(runtime.eval("(function() for _,m in ipairs(Test.nuiMessages) do if m.action == 'createNotification' then return true end end return false end)()"))
        self.assertEqual(runtime.eval('#Test.serverEvents'), 0)
        runtime.execute("Test.callbacks['esx_adminsystem:menu:checkDuty'] = function() return true end; Test.callbacks['esx_adminsystem:menu:getMyPermissions'] = function() return {noclip=true} end; Test.callbacks['esx_adminsystem:menu:getPlayers'] = function() return {} end; Test.callbacks['esx_adminsystem:menu:getMyAvatar'] = function() return nil end; Test.emit('esx_adminsystem:duty:state', 1, true, true); Test.commands.amenu_f9()")
        self.assertTrue(runtime.eval("(function() for _,m in ipairs(Test.nuiMessages) do if m.action == 'openAdminPanel' then return true end end return false end)()"))
        runtime.execute("Test.nui.quickAction({action='heal', targetId=3}, function() end)")
        self.assertEqual(runtime.eval('Test.serverEvents[1].name'), 'esx_adminsystem:menu:heal')
        runtime.execute("Test.serverEvents = {}; Test.emit('esx_adminsystem:duty:state', 1, false, false); Test.nui.quickAction({action='noclip'}, function() end)")
        self.assertTrue(runtime.eval("(function() for _,m in ipairs(Test.nuiMessages) do if m.action == 'closeAdminPanel' then return true end end return false end)()"))
        self.assertEqual(runtime.eval('#Test.serverEvents'), 0)

    def test_manifest_has_database_and_single_resource(self):
        manifest = (RESOURCE / 'fxmanifest.lua').read_text()
        self.assertIn("'menu/server/database.lua'", manifest)
        self.assertLess(manifest.index("'menu/server/database.lua'"), manifest.index("'menu/server/main.lua'"))
        self.assertNotIn('WaveShield', manifest)
        self.assertNotIn('@es_extended', manifest)
        self.assertNotIn("dependencies { 'es_extended'", manifest)
        self.assertIn("'shared/compat.lua'", manifest)
        self.assertIn("ui_page 'html/index.html'", manifest)
        self.assertEqual(list(ROOT.glob('*/fxmanifest.lua')), [RESOURCE / 'fxmanifest.lua'])

    def test_manifest_lists_all_nui_files_explicitly(self):
        manifest = (RESOURCE / 'fxmanifest.lua').read_text()
        block = re.search(r'files\s*\{([^}]+)\}', manifest, re.S).group(1)
        files = set(re.findall(r"'([^']+)'", block))
        self.assertNotIn('*', block)
        self.assertIn('html/components/adminpanel/index.css', files)
        self.assertIn('html/components/quickmenu/index.css', files)
        self.assertIn('html/images/persian-vice-logo.png', files)
        for path in files:
            with self.subTest(path=path):
                self.assertTrue((RESOURCE / path).is_file(), path)
                self.assertGreater((RESOURCE / path).stat().st_size, 0, path)
        html = (RESOURCE / 'html/index.html').read_text()
        for path in re.findall(r'(?:src|href)="\./([^"#?]+)"', html):
            self.assertIn('html/' + path, files, path)

    def test_brand_logo_is_a_transparent_rgba_png(self):
        data = (RESOURCE / 'html/images/persian-vice-logo.png').read_bytes()
        self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
        chunks = {}
        offset = 8
        while offset < len(data):
            length = struct.unpack('>I', data[offset:offset + 4])[0]
            kind = data[offset + 4:offset + 8]
            chunks.setdefault(kind, []).append(data[offset + 8:offset + 8 + length])
            offset += length + 12
        width, height, depth, color, compression, filtering, interlace = struct.unpack('>IIBBBBB', chunks[b'IHDR'][0])
        self.assertEqual((width, height, depth, color, compression, filtering, interlace), (542, 372, 8, 6, 0, 0, 0))
        raw = zlib.decompress(b''.join(chunks[b'IDAT']))
        stride = width * 4
        previous = bytearray(stride)
        alpha = []
        for y in range(height):
            offset = y * (stride + 1)
            filter_type = raw[offset]
            row = bytearray(raw[offset + 1:offset + 1 + stride])
            for i in range(stride):
                left = row[i - 4] if i >= 4 else 0
                up = previous[i]
                upper_left = previous[i - 4] if i >= 4 else 0
                if filter_type == 1:
                    predictor = left
                elif filter_type == 2:
                    predictor = up
                elif filter_type == 3:
                    predictor = (left + up) // 2
                elif filter_type == 4:
                    estimate = left + up - upper_left
                    distances = (abs(estimate - left), abs(estimate - up), abs(estimate - upper_left))
                    predictor = (left, up, upper_left)[distances.index(min(distances))]
                else:
                    self.assertEqual(filter_type, 0)
                    predictor = 0
                row[i] = (row[i] + predictor) & 255
            alpha.extend(row[3::4])
            previous = row
        self.assertEqual([alpha[0], alpha[width - 1], alpha[-width], alpha[-1]], [0, 0, 0, 0])
        self.assertGreater(alpha.count(0), width * height // 3)
        self.assertGreater(alpha.count(255), width * height // 10)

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


class StandaloneIntegration(unittest.TestCase):
    def runtime(self, client=False, kvp=None, native_locale=False):
        runtime = LuaRuntime(unpack_returned_tuples=True)
        runtime.execute((ROOT / 'tests/mock_server.lua').read_text())
        runtime.execute("""Test.frameworkObject = ESX; ESX = nil; exports = setmetatable({}, { __index = function(_, name) if name == 'es_extended' then Test.exportAttempts[#Test.exportAttempts + 1] = name; error('es_extended is not installed') end return {} end }); Test.resources = {}; if not IsDuplicityVersion() then end""")
        if kvp:
            for key, value in kvp.items():
                runtime.execute(f'Test.kvp[{json.dumps(key)}] = {json.dumps(value)}')
        if native_locale:
            runtime.execute('TranslateCap = nil; Translate = nil')
        if client:
            runtime.execute("IsDuplicityVersion = function() return false end; Test.nui = {}; RegisterNUICallback = function(name, cb) Test.nui[name] = cb end")
        files = ['shared/compat.lua', 'locales/en.lua', 'config.lua', 'shared/ranks.lua', 'menu/shared/config.lua', 'menu/shared/framework.lua']
        if client:
            files += ['client/main.lua', 'menu/client/main.lua']
        else:
            files += ['server/functions.lua', 'server/main.lua', 'menu/server/database.lua', 'menu/server/main.lua']
        for relative in files:
            runtime.execute((RESOURCE / relative).read_text())
        if not client:
            runtime.execute('Config.AdminLogConsole = false; Test.readyNow()')
        return runtime

    def test_console_addadmin_persists_and_unlocks_menu_after_duty(self):
        lua = self.runtime()
        self.assertEqual(lua.eval('Framework.Name'), 'standalone')
        self.assertEqual(lua.eval("Test.call('esx_adminsystem:menu:getMyGroup', 3)"), 'user')
        lua.execute("Test.commands.addadmin(0, {'3', 'founder'})")
        self.assertEqual(lua.eval('Framework.GetGroup(3)'), 'founder')
        self.assertEqual(lua.eval("Test.kvp['esx_adminsystem:rank:license:account3']"), 'founder')
        self.assertEqual(lua.eval("Test.kvp['esx_adminsystem:rank:steam:3']"), 'founder')
        self.assertTrue(lua.eval("(function() for _, c in ipairs(Test.executed) do if c == 'add_principal identifier.license:account3 group.founder' then return true end end return false end)()"))
        self.assertTrue(lua.eval("(function() for _, c in ipairs(Test.prints) do if c:find('Set Player3 to group founder', 1, true) then return true end end return false end)()"))
        self.assertIsNotNone(lua.eval("Test.lastEvent('esx_adminsystem:menu:notification', 3)"))
        self.assertFalse(lua.eval('AdminSystem.IsMenuAllowed(3)'))
        lua.execute('Test.commands.aa(3, {})')
        self.assertTrue(lua.eval('AdminSystem.IsOnDuty(3)'))
        self.assertTrue(lua.eval("Test.call('esx_adminsystem:menu:checkDuty', 3)"))
        self.assertEqual(lua.eval("Test.call('esx_adminsystem:menu:getMyGroup', 3)"), 'founder')
        self.assertTrue(lua.eval("Test.call('esx_adminsystem:menu:getMyPermissions', 3).set_group"))
        self.assertEqual(len(lua.eval("Test.call('esx_adminsystem:menu:getPlayers', 3)")), 5)
        self.assertEqual(lua.eval("Framework.GetIdentifier(3)"), 'license:account3')
        self.assertEqual(lua.eval("Test.call('esx_adminsystem:menu:getPlayerData', 3, 3).uuid"), 'license:account3')
        self.assertIsNone(lua.eval("Test.hasQuery('SELECT COUNT(*) FROM owned_vehicles')"))
        self.assertEqual(lua.eval('#Test.exportAttempts'), 0)

    def test_console_demotion_removes_duty_and_persists_user(self):
        lua = self.runtime()
        lua.execute("Test.commands.addadmin(0, {'3', 'founder'}); Test.commands.aa(3, {}); Test.commands.addadmin(0, {'3', 'user'}); Test.commands.aa(3, {}); Test.commands.clear(3, {}); Test.commands.cls(3, {})")
        self.assertEqual(lua.eval('Framework.GetGroup(3)'), 'user')
        self.assertEqual(lua.eval("Test.kvp['esx_adminsystem:rank:license:account3']"), 'user')
        self.assertFalse(lua.eval('AdminSystem.IsOnDuty(3)'))
        self.assertFalse(lua.eval("Test.call('esx_adminsystem:menu:checkDuty', 3)"))
        self.assertTrue(lua.eval("(function() for _, c in ipairs(Test.executed) do if c == 'remove_principal identifier.license:account3 group.founder' then return true end end return false end)()"))
        self.assertEqual(lua.eval("Test.lastEvent('chat:clear', 3).target"), 3)

    def test_ace_and_config_can_bootstrap_standalone_staff(self):
        lua = self.runtime()
        lua.execute("Test.aces[4] = { ['esx_adminsystem.director'] = true }; Test.commands.aa(4, {})")
        self.assertEqual(lua.eval('Framework.GetGroup(4)'), 'director')
        self.assertTrue(lua.eval('AdminSystem.IsMenuAllowed(4)'))
        lua.execute("Config.Menu.AdminIdentifiers['license:explicit'] = 'owner'")
        self.assertEqual(lua.eval('Framework.GetGroup(4)'), 'founder')
        self.assertTrue(lua.eval("(function() for _, c in ipairs(Test.executed) do if c == 'add_ace group.director esx_adminsystem.director allow' then return true end end return false end)()"))

    def test_standalone_menu_guards_framework_only_features(self):
        lua = self.runtime()
        lua.execute("Config.Menu.AdminIdentifiers['license:account1'] = 'founder'; Test.commands.aa(1, {}); Test.emit('esx_adminsystem:menu:setJob', 1, 3, 'police', 1)")
        self.assertEqual(len(lua.eval("Test.call('esx_adminsystem:menu:getAllJobs', 1)")), 0)
        self.assertEqual(len(lua.eval("Test.call('esx_adminsystem:menu:getVehicles', 1)")), 0)
        self.assertEqual(len(lua.eval("Test.call('esx_adminsystem:menu:getOfflinePlayers', 1)")), 0)
        self.assertEqual(len(lua.eval("Test.call('esx_adminsystem:menu:getTopPlayers', 1).richest")), 0)
        self.assertIsNone(lua.eval("Test.hasQuery('FROM users')"))
        self.assertIsNone(lua.eval("Test.hasQuery('FROM players')"))
        self.assertEqual(lua.eval("Test.lastEvent('esx_adminsystem:menu:notification', 1).data[2]"), 'framework_required')

    def test_invalid_console_target_and_group_do_not_succeed(self):
        lua = self.runtime()
        lua.execute("Test.commands.addadmin(0, {'999', 'founder'})")
        self.assertEqual(lua.eval('Test.lastError'), 'commanderror_invalidplayerid')
        lua.execute("Test.commands.addadmin(0, {'3', 'invalid'})")
        self.assertEqual(lua.eval('Framework.GetGroup(3)'), 'user')
        self.assertIsNone(lua.eval("Test.kvp['esx_adminsystem:rank:license:account3']"))
        self.assertTrue(lua.eval("(function() for _, c in ipairs(Test.prints) do if c:find('not allowed', 1, true) then return true end end return false end)()"))
        self.assertTrue(lua.eval('Test.commandRestrictions.addadmin'))
        lua.execute('Test.commands.addadmin(0, {})')
        self.assertTrue(lua.eval("(function() for _, c in ipairs(Test.prints) do if c:find('Usage: addadmin', 1, true) then return true end end return false end)()"))

    def test_rank_survives_a_fresh_resource_runtime(self):
        first = self.runtime()
        first.execute("Test.commands.addadmin(0, {'3', 'director'})")
        rank = first.eval("Test.kvp['esx_adminsystem:rank:license:account3']")
        second = self.runtime(kvp={'esx_adminsystem:rank:license:account3': rank})
        self.assertEqual(second.eval('Framework.GetGroup(3)'), 'director')
        second.execute('Test.commands.aa(3, {})')
        self.assertTrue(second.eval('AdminSystem.IsMenuAllowed(3)'))

    def test_optional_esx_can_start_later(self):
        lua = self.runtime()
        self.assertEqual(lua.eval('Framework.Name'), 'standalone')
        lua.execute("Test.resources.es_extended = 'started'; exports = setmetatable({}, { __index = function(_, name) if name == 'es_extended' then return {getSharedObject=function() return Test.frameworkObject end} end return {} end }); Test.emit('onResourceStart', nil, 'es_extended'); Test.runTimers()")
        self.assertEqual(lua.eval('Framework.Name'), 'esx')
        self.assertEqual(lua.eval('Framework.GetGroup(1)'), 'founder')
        lua.execute("Test.resources.es_extended = 'stopped'; Test.emit('onResourceStop', nil, 'es_extended')")
        self.assertEqual(lua.eval('Framework.Name'), 'standalone')
        self.assertEqual(lua.eval('Framework.GetGroup(1)'), 'user')

    def test_client_loads_without_esx_and_registers_native_fallbacks(self):
        lua = self.runtime(client=True)
        self.assertEqual(lua.eval('Framework.Name'), 'standalone')
        self.assertEqual(len(lua.eval('ESX.GetPlayerData()')), 0)
        self.assertFalse(lua.eval('AdminSystem.IsClientOnDuty()'))
        self.assertIsNotNone(lua.eval('Test.commands.amenu_f9'))
        self.assertIsNotNone(lua.eval("Test.events['esx_adminsystem:spawnVehicle'][1]"))
        self.assertIsNotNone(lua.eval("Test.events['esx_adminsystem:giveWeapon'][1]"))
        self.assertEqual(lua.eval('#Test.exportAttempts'), 0)

    def test_standalone_reconnect_restores_ace_and_session_is_cleared(self):
        lua = self.runtime()
        lua.execute("Test.commands.addadmin(0, {'3', 'director'}); Test.commands.aa(3, {}); Test.emit('playerDropped', 3); Test.executed = {}; Test.emit('playerJoining', 3); Test.runTimers()")
        self.assertFalse(lua.eval('AdminSystem.IsOnDuty(3)'))
        self.assertEqual(lua.eval('Framework.GetGroup(3)'), 'director')
        self.assertTrue(lua.eval("(function() for _, c in ipairs(Test.executed) do if c == 'add_principal identifier.license:account3 group.director' then return true end end return false end)()"))

    def test_command_locale_does_not_require_esx_imports(self):
        lua = self.runtime(native_locale=True)
        self.assertEqual(lua.eval("TranslateCap('admin_not_on_duty')"), 'You are not on duty! Use /aa to enable admin duty.')
        self.assertEqual(lua.eval("TranslateCap('commanderror_argumentmismatch', 1, 2)"), 'Invalid argument count (passed 1, wanted 2)')

    def test_standalone_core_commands_use_native_events(self):
        lua = self.runtime()
        lua.execute("Test.commands.addadmin(0, {'3', 'founder'}); Test.commands.aa(3, {}); Test.commands.heal(3, {'4'}); Test.commands.noclip(3, {}); Test.commands.kick(0, {'5', 'native reason'}); Test.commands.clear(4, {})")
        self.assertEqual(lua.eval("Test.lastEvent('esx_adminsystem:menu:heal', 4).target"), 4)
        self.assertEqual(lua.eval("Test.lastEvent('esx_adminsystem:menu:toggleNoclip', 3).target"), 3)
        self.assertEqual(lua.eval('Test.drops[1].id'), 5)
        self.assertEqual(lua.eval('Test.drops[1].reason'), 'native reason')
        self.assertEqual(lua.eval("Test.lastEvent('chat:clear', 4).target"), 4)
        self.assertEqual(lua.eval('#Test.exportAttempts'), 0)
