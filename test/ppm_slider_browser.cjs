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
    await p.locator('#openwebrx-ppm-exact').waitFor({ state: 'attached' });
    assert.equal(await p.locator('input[type=range]').count(),0);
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
        await p.locator('#openwebrx-ppm-exact').getAttribute('min'),
        '-6',
    );
    assert.equal(
        await p.locator('#openwebrx-ppm-exact').getAttribute('max'),
        '6',
    );
    await p.locator('#openwebrx-ppm-exact').fill('-2.34');
    await p.locator('#openwebrx-ppm-apply').click();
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
    await p.locator('#openwebrx-ppm-exact').fill('0');
    await p.locator('#openwebrx-ppm-apply').click();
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
    assert.equal(await p.locator('#openwebrx-ppm-exact').getAttribute('min'), '-60');
    assert.equal(await p.locator('#openwebrx-ppm-exact').getAttribute('max'), '60');
    assert.equal(await p.locator('#openwebrx-ppm-min, #openwebrx-ppm-zero, #openwebrx-ppm-max').count(), 0);
    assert.equal(await p.locator('#openwebrx-ppm-slider-value').textContent(), '-53.676003 ppm');
    assert.equal(await p.locator('#openwebrx-ppm-range-notice').isVisible(), false);
    await p.evaluate(() => PpmSlider.config({
        sdr_id: 'rsp1a', sdr_type: 'SdrplaySource', ppm: 1.82, ppm_control: true,
    }));
    assert.equal(await p.locator('#openwebrx-ppm-exact').getAttribute('min'), '-6');
    assert.equal(await p.locator('#openwebrx-ppm-exact').getAttribute('max'), '6');
    assert.equal(await p.evaluate(() => sent.length), writesBeforeConfig);
    // Exact entry is a draft until Apply/Enter, and preserves sub-slider precision.
    await p.evaluate(() => { sent.length=0; PpmSlider.config({sdr_id:'hackrf',sdr_type:'HackrfSource',ppm:-52.12,ppm_control:true}); });
    assert.equal(await p.locator('#openwebrx-ppm-exact').inputValue(), '-52.12');
    await p.locator('#openwebrx-ppm-exact').fill('-52.123456');
    await p.locator('#openwebrx-ppm-exact').blur();
    assert.equal(await p.evaluate(()=>sent.length),0);
    await p.locator('#openwebrx-ppm-apply').click();
    assert.deepEqual(await p.evaluate(()=>sent.pop().params), {receiver:'hackrf',expected_ppm:-52.12,ppm:-52.123456});
    assert.equal(await p.locator('#openwebrx-ppm-increase').isDisabled(),true);
    await p.evaluate(()=>PpmSlider.result({receiver:'hackrf',ppm:-52.123456,saved:true}));
    await p.locator('#openwebrx-ppm-increase').click();
    assert.equal(await p.evaluate(()=>sent.pop().params.ppm),-52.113456);
    await p.evaluate(()=>PpmSlider.result({receiver:'hackrf',ppm:-52.113456,saved:true}));
    await p.locator('#openwebrx-ppm-decrease').click();
    assert.equal(await p.evaluate(()=>sent.pop().params.ppm),-52.123456);
    await p.evaluate(()=>PpmSlider.result({receiver:'hackrf',ppm:-52.123456,saved:true}));
    await p.locator('#openwebrx-ppm-exact').fill('-52.123');
    await p.locator('#openwebrx-ppm-exact').press('Enter');
    assert.equal(await p.evaluate(()=>sent.pop().params.ppm),-52.123);
    await p.evaluate(()=>PpmSlider.result({receiver:'hackrf',ppm:-52.123,saved:true}));
    for (const invalid of ['', '60.01', '-60.01']) {
        await p.locator('#openwebrx-ppm-exact').fill(invalid);
        await p.locator('#openwebrx-ppm-apply').click();
        assert.equal(await p.evaluate(()=>sent.length),0);
    }
    await p.locator('#openwebrx-ppm-exact').press('Escape');
    assert.equal(await p.locator('#openwebrx-ppm-exact').inputValue(),'-52.123');
    await p.evaluate(()=>PpmSlider.config({ppm:60}));
    assert.equal(await p.locator('#openwebrx-ppm-increase').isDisabled(),true);
    await p.evaluate(()=>PpmSlider.config({ppm:-60}));
    assert.equal(await p.locator('#openwebrx-ppm-decrease').isDisabled(),true);
    await p.evaluate(()=>PpmSlider.config({sdr_id:'rsp1a',sdr_type:'SdrplaySource',ppm:1.23}));
    assert.equal(await p.locator('#openwebrx-ppm-exact').getAttribute('max'),'6');
    await p.locator('#openwebrx-ppm-exact').fill('1.234567');
    await p.evaluate(()=>PpmSlider.config({ppm:1.24}));
    await p.locator('#openwebrx-ppm-apply').click();
    assert.equal(await p.evaluate(()=>sent.pop().params.expected_ppm),1.23);
    await p.evaluate(()=>PpmSlider.result({receiver:'rsp1a',saved:false,message:'Correction changed'}));
    assert.equal(await p.locator('#openwebrx-ppm-exact').inputValue(),'1.24');
    await p.evaluate(() => PpmSlider.config({ ppm_control: false }));
    assert.equal(
        await p.locator('#openwebrx-ppm-slider-control').isVisible(),
        false,
    );
    console.log(
        'PASS exact entry, fine buttons, boundaries, stale drafts, exact field range, exact initial values, no automatic writes, save/reset, receiver switch and disabled state',
    );
    await b.close();
})();
