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
const sharedCSS = fs.readFileSync(path.join(htmlRoot, 'index.css'), 'utf8');
const adminCSS = fs.readFileSync(path.join(htmlRoot, 'components/adminpanel/index.css'), 'utf8');
const quickCSS = fs.readFileSync(path.join(htmlRoot, 'components/quickmenu/index.css'), 'utf8');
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
    for (const token of ['--accent: #EF519B', '--accent-light: #FF93CA', '--purple: #A875F5', '--purple-light: #D8B4FE']) assert.ok(sharedCSS.includes(token), token);
    assert.ok(sharedCSS.includes('var(--accent-rgb)') && sharedCSS.includes('var(--purple-rgb)'));
    assert.ok(adminCSS.includes('.ap-nav-item.active') && adminCSS.includes('rgba(var(--purple-rgb)'));
    assert.ok(quickCSS.includes('.qm-header-title .logo') && quickCSS.includes('rgba(var(--accent-rgb)'));
    assert.ok(sharedCSS.includes("stroke='%23FF93CA'"));
    assert.ok(sharedCSS.includes('.item-list-row.selected'));
    assert.ok(sharedCSS.includes('.btn-danger') && sharedCSS.includes('.btn-success'));
    assert.ok(sharedCSS.includes('.btn-action:focus-visible'));
    assert.ok(sharedCSS.includes('rgba(16, 185, 129, 0.3)') && sharedCSS.includes('rgba(239, 68, 68, 0.3)'));
    assert.doesNotMatch([sharedCSS, adminCSS, quickCSS, html].join('\n'), /#(?:3B82F6|60A5FA|93C5FD|8B5CF6|C4B5FD)/i);
    assert.equal(w.document.title, 'Persian Vice Admin');
    assert.equal(w.vuexstore.state.serverName, 'Persian Vice Admin');
    emit('setLocales', locales);
    emit('setMyPermissions', { staff_chat: true, ban: true, view_logs: true, offline_players: true, manage_vehicles: true, fix_vehicle: true, screenshot: true, client_executor: true, manage_resources: true });
    emit('setBanDurations', [{ label: 'Custom', seconds: 42 }]);
    emit('openQuickMenu');
    await tick();
    assert.ok(w.document.querySelector('.quick-menu'));
    assert.ok(w.document.querySelector('.qm-header-title p').textContent.includes('Persian Vice Admin'));
    const quickLogo = w.document.querySelector('.qm-header-title .logo img');
    assert.equal(quickLogo.getAttribute('src'), './images/persian-vice-logo.png');
    assert.equal(quickLogo.getAttribute('alt'), '');
    assert.equal(quickLogo.getAttribute('draggable'), 'false');
    assert.equal(w.document.querySelector('.qm-header-title .logo i'), null);
    emit('closeQuickMenu');
    emit('openAdminPanel');
    await tick();
    assert.ok(w.document.querySelector('.admin-panel'));
    assert.equal(w.document.querySelector('.ap-sidebar-brand h1').textContent, 'Persian Vice Admin');
    const panelLogo = w.document.querySelector('.ap-sidebar-brand .brand-icon img');
    assert.equal(panelLogo.getAttribute('src'), quickLogo.getAttribute('src'));
    assert.equal(panelLogo.getAttribute('alt'), '');
    assert.equal(panelLogo.getAttribute('width'), '542');
    assert.equal(panelLogo.getAttribute('height'), '372');
    assert.equal(w.document.querySelector('.ap-sidebar-brand .brand-icon i'), null);
    for (const [css, selector] of [[adminCSS, '.ap-sidebar-brand .brand-icon'], [quickCSS, '.qm-header-title .logo']]) {
        const wrapper = css.split(selector + ' {')[1].split('}')[0];
        assert.ok(!/background|border|box-shadow/.test(wrapper), selector);
        assert.ok(css.includes(selector + ' img {'));
        assert.ok(css.includes('object-fit: contain'));
    }
    assert.ok(w.adminPanelInstance);
    assert.equal(w.adminPanelInstance.banDurations[0].seconds, 42);
    assert.equal(w.adminPanelInstance.getAdminColor('admin'), 'var(--accent-button)');
    assert.equal(w.adminPanelInstance.getAdminColor('superadmin'), 'var(--purple-dark)');
    assert.equal(w.adminPanelInstance.getAdminColor('developer'), '#EF4444');
    assert.equal(w.adminPanelInstance.getLogIconStyle('teleport'), 'background:rgba(var(--accent-rgb),0.1);color:var(--accent-light)');
    assert.equal(w.adminPanelInstance.getLogIconStyle('inventory'), 'background:rgba(var(--purple-rgb),0.1);color:var(--purple-light)');
    assert.equal(w.adminPanelInstance.getLogIconStyle('heal'), 'background:#10B9811a;color:#10B981');
    assert.equal(w.adminPanelInstance.getLogIconStyle('ban'), 'background:#EF44441a;color:#EF4444');
    assert.ok(w.adminPanelInstance.formatColor('^4native').includes('#3B82F6'));
    assert.ok(w.adminPanelInstance.formatColor('^1native').includes('#EF4444'));
    emit('setJobStats', [{ name: 'Police', count: 3 }, { name: 'EMS', count: 2 }]);
    assert.deepEqual(Array.from(w.adminPanelInstance.jobLegend, (job) => job.color), ['#10B981', 'var(--accent)']);
    assert.ok(w.adminPanelInstance.jobChartStyle.background.includes('var(--accent)'));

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

    emit('setAllItems', [{ name: 'bread', label: 'Bread' }]);
    w.adminPanelInstance.activeActionModal = 'giveitem';
    w.adminPanelInstance.actionForm.itemName = 'bread';
    await tick();
    assert.ok(w.document.querySelector('.item-list-row.selected'));
    w.adminPanelInstance.actionForm.itemName = '';
    await tick();
    assert.equal(w.document.querySelector('.item-list-row.selected'), null);
    w.adminPanelInstance.activeActionModal = null;
    emit('showControlsOverlay', { mode: 'spectate', targetId: 7 });
    assert.ok(w.document.querySelector('#controls-overlay-mode').innerHTML.includes('var(--accent-light)'));
    assert.ok(w.document.querySelector('#controls-overlay-keys').innerHTML.includes('var(--accent-rgb)'));
    emit('showControlsOverlay', { mode: 'noclip' });
    assert.ok(w.document.querySelector('#controls-overlay-mode').innerHTML.includes('var(--purple-light)'));
    emit('hideControlsOverlay');
    assert.equal(w.document.querySelector('#controls-overlay').style.display, 'none');
    emit('setAllItems', {});
    assert.equal(Array.isArray(w.vuexstore.state.allItems), true);
    emit('setPlayers', {});
    assert.equal(w.vuexstore.state.onlineCount, 0);
    emit('setEnabledSections', { bans: false });
    assert.equal(Boolean(w.adminPanelInstance.sections.bans), false);
    assert.ok(requests.some((request) => request.url.endsWith('/getLogs')));
    emit('createNotification', { type: 'error', text: 'Duty disabled' });
    assert.equal(w.vuexstore.state.notification.text, 'Duty disabled');
    emit('clearAdminData');
    await tick();
    assert.equal(w.vuexstore.state.showAdminPanel, false);
    assert.equal(w.vuexstore.state.players.length, 0);
    assert.equal(w.vuexstore.state.bans.length, 0);
    assert.equal(w.vuexstore.state.myPermissions.ban, undefined);
    assert.equal(w.document.querySelector('.admin-panel'), null);
    console.log('UI smoke passed: branding, duty cleanup, theme colors and selection, quick menu, admin panel, bans, logs, screenshots, controls and section overrides.');
})().catch((error) => { console.error(error); process.exitCode = 1; }).finally(() => dom.window.close());
