/* Shared device correction; loading a page never applies a value. */
window.PpmSlider = (function () {
    'use strict';
    var state = {}, editing = null, pending = false, root;
    function text(value) {
        return (value > 0 ? '+' : '') + Number(value).toFixed(6).replace(/\.?0+$/, '') + ' ppm';
    }
    function limit() { return state.sdr_type === 'HackrfSource' ? 60 : 6; }
    function exactValue() {
        var raw = $('#openwebrx-ppm-exact').val();
        return raw.trim() === '' ? NaN : Number(raw);
    }
    function render() {
        if (!root) return;
        root.toggle(state.ppm_control === true);
        var value = Number(state.ppm || 0);
        var bound = limit();
        $('#openwebrx-ppm-exact').attr({min: -bound, max: bound});
        $('#openwebrx-ppm-min').text('−' + bound);
        $('#openwebrx-ppm-max').text('+' + bound);
        $('#openwebrx-ppm-range-notice').text('Saved correction is outside ±' + bound +
            ' PPM. Applying a new correction replaces it.').toggle(value < -bound || value > bound);
        if (!editing && !pending) {
            $('#openwebrx-ppm-exact').val(Number(value.toFixed(6)));
            $('#openwebrx-ppm-slider-value').text(text(value));
        }
        root.find('input, button').prop('disabled', pending || state.ppm_control !== true);
        if (!pending && state.ppm_control === true) {
            var draft = exactValue();
            $('#openwebrx-ppm-decrease').prop('disabled', !Number.isFinite(draft) || draft <= -bound);
            $('#openwebrx-ppm-increase').prop('disabled', !Number.isFinite(draft) || draft >= bound);
        }
    }
    function begin() {
        if (!editing) editing = {receiver: state.sdr_id, expected_ppm: Number(state.ppm || 0)};
    }
    function apply(value) {
        if (pending || state.ppm_control !== true) return;
        begin();
        if (!Number.isFinite(value) || Math.abs(value) > limit()) {
            $('#openwebrx-ppm-slider-status').text('Enter a number between −' + limit() + ' and +' + limit() + ' PPM');
            return;
        }
        if (!window.ws || ws.readyState !== WebSocket.OPEN) {
            editing = null;
            $('#openwebrx-ppm-slider-status').text('Disconnected — not saved');
            render(); return;
        }
        if (editing.receiver !== state.sdr_id) {
            editing = null;
            $('#openwebrx-ppm-slider-status').text('Receiver changed — not saved');
            render(); return;
        }
        var params = Object.assign({}, editing, {ppm: value});
        editing = null; pending = true;
        $('#openwebrx-ppm-slider-status').text('Saving…');
        render();
        ws.send(JSON.stringify({type: 'sdrcontrol', action: 'set_ppm', params: params}));
    }
    function nudge(delta) {
        var value = exactValue();
        if (!Number.isFinite(value)) return;
        apply(Math.max(-limit(), Math.min(limit(), Number((value + delta).toFixed(6)))));
    }
    function config(value) {
        Object.assign(state, value);
        render();
    }
    function result(value) {
        pending = false; editing = null;
        if (value.receiver === state.sdr_id && value.ppm !== undefined) state.ppm = value.ppm;
        $('#openwebrx-ppm-slider-status').text(value.saved ? 'Saved for this receiver' : value.message || 'Not saved');
        render();
    }
    $(function () {
        root = $('<section id="openwebrx-ppm-slider-control" style="display:none;margin:5px 0;padding:6px;border:1px solid #777;border-radius:4px;font-size:11px">' +
            '<div style="display:flex;justify-content:space-between"><label for="openwebrx-ppm-exact">Frequency correction</label><output id="openwebrx-ppm-slider-value"></output></div>' +
            '<div style="display:flex;justify-content:space-between"><span id="openwebrx-ppm-min">−6</span><button id="openwebrx-ppm-zero" type="button" title="Set and save zero PPM">0</button><span id="openwebrx-ppm-max">+6</span></div>' +
            '<div style="display:flex;align-items:center;gap:4px;margin-top:6px;flex-wrap:wrap">' +
            '<button id="openwebrx-ppm-decrease" type="button" aria-label="Decrease correction by 0.01 PPM">−0.01</button>' +
            '<input id="openwebrx-ppm-exact" type="number" step="0.000001" min="-6" max="6" value="0" aria-label="Exact frequency correction in PPM" style="width:100px;min-width:0;flex:1">' +
            '<button id="openwebrx-ppm-increase" type="button" aria-label="Increase correction by 0.01 PPM">+0.01</button>' +
            '<button id="openwebrx-ppm-apply" type="button">Apply</button></div>' +
            '<div style="margin-top:3px">Exact PPM: type a value, then Apply or Enter.</div>' +
            '<div id="openwebrx-ppm-range-notice" style="display:none;margin:4px 0;color:#ffe39a">Saved correction is outside ±6 PPM. Moving the slider replaces it.</div>' +
            '<div id="openwebrx-ppm-slider-status" role="status" style="margin-top:4px;color:#ccc">Shared receiver · remembered</div></section>');
        $('#openwebrx-panel-receiver .openwebrx-modes').before(root);
        $('#openwebrx-ppm-exact').on('input', function () {
            begin(); render();
            $('#openwebrx-ppm-slider-status').text('Not applied');
        }).on('keydown', function (event) {
            event.stopPropagation();
            if (event.key === 'Enter') { event.preventDefault(); apply(exactValue()); }
            if (event.key === 'Escape') { event.preventDefault(); editing = null; render(); $('#openwebrx-ppm-slider-status').text('Shared receiver · remembered'); }
        }).on('keyup keypress', function (event) { event.stopPropagation(); });
        $('#openwebrx-ppm-decrease').on('click', function () { nudge(-0.01); });
        $('#openwebrx-ppm-increase').on('click', function () { nudge(0.01); });
        $('#openwebrx-ppm-apply').on('click', function () { apply(exactValue()); });
        $('#openwebrx-ppm-zero').on('click', function () { apply(0); });
        render();
    });
    return {config: config, result: result};
}());
