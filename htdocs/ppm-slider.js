/* Shared device correction; loading a page never applies a value. */
window.PpmSlider = (function () {
    'use strict';
    var state = {}, editing = null, pending = false, root;
    function text(value) {
        return (value > 0 ? '+' : '') + Number(value).toFixed(6).replace(/\.?0+$/, '') + ' ppm';
    }
    function render() {
        if (!root) return;
        root.toggle(state.ppm_control === true);
        var value = Number(state.ppm || 0);
        var limit = state.sdr_type === "HackrfSource" ? 150 : 6;
        $('#openwebrx-ppm-slider').attr({min: -limit, max: limit});
        $('#openwebrx-ppm-min').text('−' + limit);
        $('#openwebrx-ppm-max').text('+' + limit);
        $('#openwebrx-ppm-range-notice').text('Saved correction is outside ±' + limit +
            ' PPM. Moving the slider replaces it.').toggle(value < -limit || value > limit);
        if (!editing && !pending) {
            $('#openwebrx-ppm-slider').val(value);
            $('#openwebrx-ppm-slider-value').text(text(value));
        }
        $('#openwebrx-ppm-slider, #openwebrx-ppm-zero').prop('disabled', pending || state.ppm_control !== true);
    }
    function begin() {
        if (!editing) editing = {receiver: state.sdr_id, expected_ppm: Number(state.ppm || 0)};
    }
    function apply(value) {
        begin();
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
            '<div style="display:flex;justify-content:space-between"><label for="openwebrx-ppm-slider">Frequency correction</label><output id="openwebrx-ppm-slider-value"></output></div>' +
            '<input id="openwebrx-ppm-slider" type="range" min="-6" max="6" step="0.01" value="0" aria-label="Receiver frequency correction in PPM" style="width:100%;margin:5px 0">' +
            '<div style="display:flex;justify-content:space-between"><span id="openwebrx-ppm-min">−6</span><button id="openwebrx-ppm-zero" type="button" title="Set and save zero PPM">0</button><span id="openwebrx-ppm-max">+6</span></div>' +
            '<div id="openwebrx-ppm-range-notice" style="display:none;margin:4px 0;color:#ffe39a">Saved correction is outside ±6 PPM. Moving the slider replaces it.</div>' +
            '<div id="openwebrx-ppm-slider-status" role="status" style="margin-top:4px;color:#ccc">Shared receiver · remembered</div></section>');
        $('#openwebrx-panel-receiver .openwebrx-modes').before(root);
        $('#openwebrx-ppm-slider').on('pointerdown keydown', begin).on('input', function () {
            begin(); $('#openwebrx-ppm-slider-value').text(text(Number(this.value)));
        }).on('change', function () { apply(Number(this.value)); });
        $('#openwebrx-ppm-zero').on('click', function () { apply(0); });
        render();
    });
    return {config: config, result: result};
}());
