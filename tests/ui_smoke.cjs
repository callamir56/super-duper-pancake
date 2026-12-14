const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

let JSDOM, VirtualConsole;
try {
    ({ JSDOM, VirtualConsole } = require('jsdom'));
} catch (_) {
    console.error('Install jsdom first: npm install --prefix /tmp/esx-admin-tests jsdom@26');
    console.error('Then run: NODE_PATH=/tmp/esx-admin-tests/node_modules node tests/ui_smoke.cjs');
    process.exit(1);
}

const root = path.resolve(__dirname, '..', 'esx_adminsystem');
const htmlRoot = path.join(root, 'html');
const html = fs.readFileSync(path.join(htmlRoot, 'index.html'), 'utf8');
const locales = JSON.parse(fs.readFileSync(path.join(root, 'locales/en.json'), 'utf8'));
const virtualConsole = new VirtualConsole();
virtualConsole.on('jsdomError', (error) => console.error(error.message));
virtualConsole.on('error', (...args) => console.error(...args));
const dom = new JSDOM(html, { url: 'https://esx_adminsystem/', runScripts: 'outside-only', pretendToBeVisual: true, virtualConsole });
const w = dom.window;
const requests = [];
w.fetch = async (url, options) => {
    requests.push({ url, data: JSON.parse(options.body) });
    return { ok: true, json: async () => ({}) };
};
w.GetParentResourceName = () => 'esx_adminsystem';
for (const file of ['lib/vue.global.prod.js', 'lib/vuex.global.prod.js', 'utils/postNui.js', 'index.js']) {
    w.eval(fs.readFileSync(path.join(htmlRoot, file), 'utf8'));
}
const emit = (action, payload) => w.dispatchEvent(new w.MessageEvent('message', { data: { action, payload } }));
const tick = () => w.Vue.nextTick();

(async () => {
    emit('setLocales', locales);
    emit('setMyPermissions', { staff_chat: true, ban: true, view_logs: true, offline_players: true, manage_vehicles: true, fix_vehicle: true, screenshot: true, client_executor: true, manage_resources: true });
    emit('setBanDurations', [{ label: 'Custom', seconds: 42 }]);
    emit('openQuickMenu');
    await tick();
    assert.ok(w.document.querySelector('.quick-menu'));
    emit('closeQuickMenu');
    emit('openAdminPanel');
    await tick();
    assert.ok(w.document.querySelector('.admin-panel'));
    assert.ok(w.adminPanelInstance);
    assert.equal(w.adminPanelInstance.banDurations[0].seconds, 42);

    emit('setPlayers', [{ id: 7, name: 'Test', job: 'unemployed' }]);
    emit('setBans', [{ id: 1, name: 'Test', banner_name: 'Admin', reason: 'test', expire: 0 }]);
    await tick();
    assert.equal(w.vuexstore.state.players.length, 1);
    assert.equal(w.vuexstore.state.bans.length, 1);
    w.adminPanelInstance.tab = 'bans';
    await tick();
    assert.ok(w.document.querySelector('.ban-item'));
    assert.equal(w.adminPanelInstance.isBanActive({ expire: 0 }), true);
    assert.equal(w.adminPanelInstance.isBanActive({ expire: 1 }), false);

    emit('setLogs', [{ id: 2, action: 'goto', category: 'adminsystem', details: 'test', timestamp: '2026-01-01 00:00:00' }]);
    w.adminPanelInstance.tab = 'logs';
    await tick();
    assert.ok(w.document.querySelector('.log-entry'));
    assert.equal(w.adminPanelInstance.logCategories.includes('adminsystem'), true);

    w.adminPanelInstance.showScreenshotModal = true;
    emit('receiveScreenshot', 'data:image/webp;base64,abc');
    assert.equal(w.adminPanelInstance.screenshotImage, 'data:image/webp;base64,abc');
    emit('receiveScreenshot', false);
    assert.equal(w.adminPanelInstance.showScreenshotModal, false);

    emit('setAllItems', {});
    assert.equal(Array.isArray(w.vuexstore.state.allItems), true);
    emit('setPlayers', {});
    assert.equal(w.vuexstore.state.onlineCount, 0);
    emit('setEnabledSections', { bans: false });
    assert.equal(Boolean(w.adminPanelInstance.sections.bans), false);
    assert.ok(requests.some((request) => request.url.endsWith('/getLogs')));
    console.log('UI smoke passed: quick menu, admin panel, bans, logs, screenshots and section overrides.');
})().catch((error) => { console.error(error); process.exitCode = 1; }).finally(() => dom.window.close());
