const { chromium } = require('playwright');
const fs = require('fs');
const assert = require('assert/strict');
(async () => {
    const root = require('path').resolve(__dirname, '..') + '/';
    const browser = await chromium.launch({
        executablePath: '/usr/bin/chromium',
        headless: true,
        args: ['--no-sandbox'],
    });
    const page = await browser.newPage();
    const html = fs.readFileSync(root + 'htdocs/index.html', 'utf8');
    const start = html.indexOf('<div id="openwebrx-hackrf-live-gain"');
    const end = html.indexOf('<div class="openwebrx-panel-line">', start);
    await page.setContent(html.slice(start, end));
    // Safe initial state even before scripts/styles load or receiver identification arrives.
    assert.equal(await page.locator('#openwebrx-hackrf-live-gain').isVisible(), false);
    assert.equal(await page.locator('#openwebrx-live-gain').isVisible(), false);
    await page.addStyleTag({ path: root + 'htdocs/css/openwebrx.css' });
    await page.addScriptTag({ path: root + 'htdocs/lib/jquery-3.2.1.min.js' });
    const js = fs.readFileSync(root + 'htdocs/openwebrx.js', 'utf8');
    await page.addScriptTag({
        content: js.slice(
            js.indexOf('var RTL_GAIN_VALUES'),
            js.indexOf('function updateVolume()'),
        ),
    });
    await page.evaluate(() => {
        window.sent = [];
        window.ws = {
            readyState: WebSocket.OPEN,
            send: (x) => sent.push(JSON.parse(x)),
        };
        window.config = (c) => {
            updateLiveGainControls(c);
            updateHackrfGainControls(c);
        };
        config({
            sdr_type: 'RtlSdrSource',
            rf_gain: 49.6,
            allow_live_gain: false,
        });
    });
    assert.equal(await page.locator('#openwebrx-live-gain').isVisible(), false);
    await page.evaluate(() =>
        config({
            sdr_type: 'RtlSdrSource',
            rf_gain: 49.6,
            allow_live_gain: true,
        }),
    );
    assert.equal(await page.locator('#openwebrx-live-gain').isVisible(), true);
    assert.equal(
        await page.locator('#openwebrx-gain-value').textContent(),
        '49.6 dB',
    );
    await page.locator('#openwebrx-gain').fill('0');
    await page.locator('#openwebrx-gain').dispatchEvent('change');
    assert.deepEqual(await page.evaluate(() => sent.pop()), {
        type: 'sdrcontrol',
        action: 'set_rtlsdr_gain',
        params: { gain: 0 },
    });
    await page.evaluate(() =>
        config({
            sdr_type: 'SdrplaySource',
            rf_gain: 10,
            allow_live_gain: true,
        }),
    );
    assert.equal(
        await page.locator('#openwebrx-gain-value').textContent(),
        '10.0 dB',
    );
    await page.locator('#openwebrx-gain').fill('25');
    await page.locator('#openwebrx-gain').dispatchEvent('change');
    assert.equal(
        await page.evaluate(() => sent.pop().action),
        'set_sdrplay_gain',
    );
    await page.evaluate(() =>
        config({
            sdr_type: 'HackrfSource',
            rf_gain: 'LNA=24,AMP=0,VGA=62',
            allow_live_gain: true,
        }),
    );
    assert.equal(await page.locator('#openwebrx-live-gain').isVisible(), false);
    assert.equal(
        await page.locator('#openwebrx-hackrf-live-gain').isVisible(),
        true,
    );
    assert.equal(await page.locator('#openwebrx-gain-vga').inputValue(), '62');
    await page.locator('#openwebrx-gain-amp').fill('14');
    await page.locator('#openwebrx-gain-amp').dispatchEvent('change');
    assert.deepEqual(await page.evaluate(() => sent.pop()), {
        type: 'sdrcontrol',
        action: 'set_hackrf_gain',
        params: { LNA: 24, AMP: 14, VGA: 62 },
    });
    await page.evaluate(() =>
        config({ sdr_type: 'HackrfSource', allow_live_gain: false }),
    );
    assert.equal(
        await page.locator('#openwebrx-hackrf-live-gain').isVisible(),
        false,
    );
    console.log(
        'PASS: real browser gain visibility, values and messages for all three devices; controls hidden by default and after revocation.',
    );
    await browser.close();
})();
