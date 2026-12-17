import json
import threading
import time
import unittest
from unittest.mock import patch, Mock
try:
    import numpy as np
except ImportError:
    np = None
from owrx.config import Config
from owrx.property import PropertyLayer
from owrx.source.hackrf import HackrfSource, HackrfDeviceDescription, sampling_plan
from owrx.source.soapy import SoapyConnectorSource


class DecimationTests(unittest.TestCase):
    def source(self, rate=250000):
        Config.sharedConfig = PropertyLayer()
        profiles = PropertyLayer(test_profile=PropertyLayer(name='test', center_freq=145500000,
                                samp_rate=rate, start_freq=145500000, start_mod='nfm'))
        props = PropertyLayer(name='fixture', type='hackrf', device='serial=fixture',
                              profiles=profiles, ppm=-12,
                              rf_gain='LNA=24,AMP=0,VGA=62', bias_tee=False)
        return HackrfSource('fixture', props)

    def test_rates_and_hardware_command_preserve_tuning_gain_ppm(self):
        for rate, plan in [(250000,(2000000,8)),(500000,(2000000,4)),
                           (1000000,(1000000,1)),(8000000,(8000000,1))]:
            self.assertEqual(sampling_plan(rate),plan)
            source=self.source(rate)
            values=source.getCommandValues()
            self.assertEqual(values['samp_rate'],plan[0])
            self.assertEqual(source.props['samp_rate'],rate)
            self.assertEqual(values['tuner_freq'],145500000)
            self.assertEqual(values['ppm'],-12)
            self.assertEqual(values['rf_gain'],'LNA=24,AMP=0,VGA=62')
            self.assertIn('bias_tx=false',values['soapy_settings'])
        for rate in [0,125000,300000,999999,20000001,250000.5,True]:
            with self.assertRaises(ValueError): sampling_plan(rate)

    def test_narrow_transitions_restart_but_native_and_retune_do_not(self):
        source=self.source()
        source.monitor=Mock()
        for old,new,restarts in [(8000000,250000,True),(250000,8000000,True),
                                  (250000,500000,True),(8000000,3000000,False),
                                  (250000,250000,False)]:
            source._output_rate=old
            with patch.object(source,'stop') as stop, patch.object(source,'start') as start, \
                    patch.object(SoapyConnectorSource,'onPropertyChange') as forward:
                source.onPropertyChange({'samp_rate':new})
                self.assertEqual(stop.called,restarts)
                self.assertEqual(start.called,restarts)
                self.assertEqual(forward.called,not restarts)
                if not restarts:
                    self.assertEqual(forward.call_args.args[0]['samp_rate'],sampling_plan(new)[0])
        with patch.object(source,'stop') as stop,patch.object(SoapyConnectorSource,'onPropertyChange') as forward:
            source.onPropertyChange({'center_freq':145501000,'ppm':-13})
            stop.assert_not_called();forward.assert_called_once()
        source.monitor=None

    @unittest.skipUnless(np is not None, "NumPy is required for the numerical IQ fixture")
    def test_real_fir_sample_ratio_and_alias_rejection(self):
        source=self.source()
        tcp=Mock()
        chunks=[]
        with patch.object(source,'_getTcpSource',return_value=tcp):
            output=source.getBuffer()
            self.assertIs(source.getBuffer(),output)
            raw=tcp.setWriter.call_args.args[0]
            self.assertIsNot(raw,output)
            reader=output.getReader()
            def collect():
                try:
                    while True:
                        data=reader.read()
                        if data is None: return
                        chunks.append(bytes(data))
                except Exception: return
            thread=threading.Thread(target=collect,daemon=True);thread.start()
            n=262144
            t=np.arange(n)/2000000
            # 50 kHz is wanted. 400 kHz must not alias to -100 kHz at 250 kS/s.
            signal=(np.exp(2j*np.pi*50000*t)+np.exp(2j*np.pi*400000*t)).astype(np.complex64)
            for offset in range(0,n,4096):raw.write(signal[offset:offset+4096].tobytes())
            deadline=time.monotonic()+5
            while sum(map(len,chunks))<30000*8 and time.monotonic()<deadline:time.sleep(.02)
            reader.stop();thread.join(2)
            source.stop()
            self.assertFalse(thread.is_alive())
            self.assertIsNone(source._decimator)
            self.assertIsNone(source._input_buffer)
            self.assertIsNone(source.buffer)
        samples=np.frombuffer(b''.join(chunks),dtype=np.complex64)
        self.assertGreater(len(samples),30000)
        self.assertLessEqual(len(samples),n//8)
        samples=samples[1024:]
        tt=np.arange(len(samples))/250000
        wanted=abs(np.mean(samples*np.exp(-2j*np.pi*50000*tt)))
        alias=abs(np.mean(samples*np.exp(2j*np.pi*100000*tt)))
        rejection=20*np.log10(max(alias,1e-15)/wanted)
        self.assertGreater(wanted,.9)
        self.assertLess(rejection,-45)
        print(json.dumps(dict(input_samples=n,output_samples=len(samples)+1024,
                              expected_rate=250000,wanted_amplitude=wanted,alias_rejection_db=rejection)))

    def test_native_buffer_bypasses_fir_and_stop_is_idempotent(self):
        source=self.source(8000000)
        with patch.object(source,'_getTcpSource',return_value=Mock()) as get_tcp:
            output=source.getBuffer()
            self.assertIs(get_tcp.return_value.setWriter.call_args.args[0],output)
            self.assertIsNone(source._decimator)
        source.stop();source.stop()

    def test_form_allows_only_supported_narrow_rates(self):
        ranges=HackrfDeviceDescription().getSampleRateRanges()
        for rate in (250000,500000,1000000,8000000):self.assertTrue(any(r.isInRange(rate) for r in ranges))
        self.assertFalse(any(r.isInRange(300000) for r in ranges))


if __name__=='__main__':unittest.main(verbosity=2)
