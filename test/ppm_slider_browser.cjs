const path = require('path'),
    root = path.resolve(__dirname, '..');
const { chromium } = require('playwright'),
    assert = require('assert/strict');
(async () => {
    const b = await chromium.launch({
        executablePath: '/usr/bin/chromium',
        headless: true,
        args: ['--no-sandbox'],
    });
    const p = await b.newPage();
    await p.setContent(
        '<div id="openwebrx-panel-receiver"><div class="openwebrx-modes"></div></div>',
    );
    await p.addScriptTag({
        path: path.join(root, 'htdocs/lib/jquery-3.2.1.min.js'),
    });
    await p.addScriptTag({ path: path.join(root, 'htdocs/ppm-slider.js') });
    await p.locator('#openwebrx-ppm-slider').waitFor({ state: 'attached' });
    await p.evaluate(() => {
        window.sent = [];
        window.ws = {
            readyState: WebSocket.OPEN,
            send: (s) => sent.push(JSON.parse(s)),
        };
        PpmSlider.config({ sdr_id: 'one', ppm: 1.498111, ppm_control: true });
    });
    assert.equal(
        await p.locator('#openwebrx-ppm-slider-value').textContent(),
        '+1.498111 ppm',
    );
    assert.equal(await p.evaluate(() => sent.length), 0);
    assert.equal(
        await p.locator('#openwebrx-ppm-slider').getAttribute('min'),
        '-6',
    );
    assert.equal(
        await p.locator('#openwebrx-ppm-slider').getAttribute('max'),
        '6',
    );
    await p.locator('#openwebrx-ppm-slider').fill('-2.34');
    await p.locator('#openwebrx-ppm-slider').dispatchEvent('change');
    assert.deepEqual(await p.evaluate(() => sent.pop()), {
        type: 'sdrcontrol',
        action: 'set_ppm',
        params: { receiver: 'one', expected_ppm: 1.498111, ppm: -2.34 },
    });
    await p.evaluate(() =>
        PpmSlider.result({ receiver: 'one', ppm: -2.34, saved: true }),
    );
    assert.equal(
        await p.locator('#openwebrx-ppm-slider-status').textContent(),
        'Saved for this receiver',
    );
    await p.locator('#openwebrx-ppm-zero').click();
    assert.equal(await p.evaluate(() => sent.pop().params.ppm), 0);
    await p.evaluate(() => {
        PpmSlider.result({ receiver: 'one', ppm: 0, saved: true });
        PpmSlider.config({ sdr_id: 'two', ppm: -53.676003, ppm_control: true });
    });
    assert.equal(
        await p.locator('#openwebrx-ppm-slider-value').textContent(),
        '-53.676003 ppm',
    );
    assert.equal(await p.locator('#openwebrx-ppm-range-notice').isVisible(), true);
    const writesBeforeConfig = await p.evaluate(() => sent.length);
    await p.evaluate(() => PpmSlider.config({
        sdr_id: 'hackrf', sdr_type: 'HackrfSource',
        ppm: -53.676003, ppm_control: true,
    }));
    assert.equal(await p.locator('#openwebrx-ppm-slider').getAttribute('min'), '-150');
    assert.equal(await p.locator('#openwebrx-ppm-slider').getAttribute('max'), '150');
    assert.equal(await p.locator('#openwebrx-ppm-min').textContent(), '−150');
    assert.equal(await p.locator('#openwebrx-ppm-max').textContent(), '+150');
    assert.equal(await p.locator('#openwebrx-ppm-slider-value').textContent(), '-53.676003 ppm');
    assert.equal(await p.locator('#openwebrx-ppm-range-notice').isVisible(), false);
    await p.evaluate(() => PpmSlider.config({
        sdr_id: 'rsp1a', sdr_type: 'SdrplaySource', ppm: 1.82, ppm_control: true,
    }));
    assert.equal(await p.locator('#openwebrx-ppm-slider').getAttribute('min'), '-6');
    assert.equal(await p.locator('#openwebrx-ppm-slider').getAttribute('max'), '6');
    assert.equal(await p.evaluate(() => sent.length), writesBeforeConfig);
    await p.evaluate(() => PpmSlider.config({ ppm_control: false }));
    assert.equal(
        await p.locator('#openwebrx-ppm-slider-control').isVisible(),
        false,
    );
    console.log(
        'PASS slider range, exact initial values, no automatic writes, save/reset, receiver switch and disabled state',
    );
    await b.close();
})();
