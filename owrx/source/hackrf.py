from owrx.live_gain import LiveGainDeviceDescription
from owrx.source.soapy import SoapyConnectorSource, SoapyConnectorDeviceDescription
from owrx.form.input import Input
from owrx.form.input.device import BiasTeeInput
from owrx.form.input.validator import Range
from typing import List
import threading
from pycsdr.modules import Buffer, FirDecimate
from pycsdr.types import Format


def sampling_plan(output_rate):
    """Profile rate is the delivered complex-IQ rate, not a display-only zoom."""
    if isinstance(output_rate, bool) or int(output_rate) != output_rate:
        raise ValueError("HackRF sample rate must be an integer")
    output_rate = int(output_rate)
    if output_rate in (250000, 500000):
        return 2000000, 2000000 // output_rate
    if 1000000 <= output_rate <= 20000000:
        return output_rate, 1
    raise ValueError("Unsupported HackRF output sample rate")


class HackrfSource(SoapyConnectorSource):
    def __init__(self, id, props):
        self._decimator = None
        self._input_buffer = None
        self._output_rate = None
        self._buffer_lock = threading.RLock()
        super().__init__(id, props)

    def getCommandValues(self):
        values = super().getCommandValues()
        values["samp_rate"], _ = sampling_plan(values["samp_rate"])
        return values

    def preStart(self):
        self._output_rate = int(self.props["samp_rate"])
        hardware_rate, factor = sampling_plan(self._output_rate)
        self.logger.info("HackRF IQ: hardware %d S/s, output %d S/s, decimation %dx",
                         hardware_rate, self._output_rate, factor)
        super().preStart()

    def getBuffer(self):
        with self._buffer_lock:
            _, factor = sampling_plan(self.props["samp_rate"])
            if factor == 1:
                return super().getBuffer()
            if self.buffer is None:
                # Anti-alias low-pass before decimation; the same native FIR
                # implementation and transition convention as OWRX Resampler.
                output = Buffer(Format.COMPLEX_FLOAT)
                raw = Buffer(Format.COMPLEX_FLOAT)
                decimator = FirDecimate(factor, 0.15 / factor)
                decimator.setReader(raw.getReader())
                decimator.setWriter(output)
                self._getTcpSource().setWriter(raw)
                self._input_buffer = raw
                self._decimator = decimator
                self.buffer = output
            return self.buffer

    def onPropertyChange(self, changes):
        if self.monitor is None:
            return
        if "samp_rate" in changes:
            new_rate = int(changes["samp_rate"])
            sampling_plan(new_rate)
            if new_rate != self._output_rate and (
                    new_rate < 1000000 or (self._output_rate or new_rate) < 1000000):
                # Reconnect all DSP readers through the normal STOPPING/RUNNING
                # lifecycle; never feed a consumer the wrong-rate old buffer.
                self.stop()
                self.start()
                return
            self._output_rate = new_rate
            # A repeated rate event must still use the physical rate on the
            # connector control socket, even when no pipeline restart is due.
            changes = dict(changes, samp_rate=sampling_plan(new_rate)[0])
        super().onPropertyChange(changes)

    def stop(self):
        try:
            super().stop()
        finally:
            with self._buffer_lock:
                if self._decimator is not None:
                    self._decimator.stop()
                    self._decimator = None
                self._input_buffer = None
                self.buffer = None
                self._output_rate = None

    def getSoapySettingsMappings(self):
        mappings = super().getSoapySettingsMappings()
        mappings.update({"bias_tee": "bias_tx"})
        return mappings

    def getDriver(self):
        return "hackrf"


class HackrfDeviceDescription(LiveGainDeviceDescription, SoapyConnectorDeviceDescription):
    def getName(self):
        return "HackRF"

    def supportsPpm(self):
        # not implemented by the SoapySDR module.
        # see discussion here: https://groups.io/g/openwebrx/topic/78339109
        return False

    def getInputs(self) -> List[Input]:
        return super().getInputs() + [BiasTeeInput()]

    def getDeviceOptionalKeys(self):
        return super().getDeviceOptionalKeys() + ["bias_tee"]

    def getProfileOptionalKeys(self):
        return super().getProfileOptionalKeys() + ["bias_tee"]

    def getGainStages(self):
        return ["LNA", "AMP", "VGA"]

    def getSampleRateRanges(self) -> List[Range]:
        return [Range(250000), Range(500000), Range(1000000, 20000000)]
