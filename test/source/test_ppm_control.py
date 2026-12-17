import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from owrx.ppm_control import normalize_ppm,set_receiver_ppm


class PpmTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'settings.json'
        self.data={'sdrs':{'one':{'ppm':1.498111,'profiles':{'a':{'samp_rate':250000}}},'two':{'ppm':-53.676003}},'other':'preserve'}
        self.path.write_text(json.dumps(self.data));self.path.chmod(0o640)
        self.source=type('Source',(),{'getId':lambda s:'one','getProps':lambda s:self.data['sdrs']['one']})()
        for target,options in [('owrx.ppm_control.Config.get',{'return_value':self.data}),('owrx.ppm_control.CoreConfig',{}),('owrx.ppm_control.supports_ppm',{'return_value':True})]:
            p=patch(target,**options);m=p.start();self.addCleanup(p.stop)
            if target.endswith('CoreConfig'):m.return_value.get_data_directory.return_value=self.tmp.name
    def params(self,value,**kwargs):return {'receiver':'one','expected_ppm':1.498111,'ppm':value,**kwargs}
    def test_existing_outside_range_is_preserved_until_explicit_edit(self):
        self.data['sdrs']['one']['ppm']=-53.676003
        self.path.write_text(json.dumps(self.data))
        raw=self.path.read_bytes()
        with self.assertRaises(ValueError):
            set_receiver_ppm(self.source,self.params(-53.676003,expected_ppm=-53.676003),allowed=True)
        self.assertEqual(self.path.read_bytes(),raw)
        set_receiver_ppm(self.source,self.params(-5.5,expected_ppm=-53.676003),allowed=True)
        self.assertEqual(json.loads(self.path.read_text())['sdrs']['one']['ppm'],-5.5)
    def test_hackrf_limits_are_selected_by_actual_receiver(self):
        original=self.source
        self.source=type('HackrfSource',(),{'getId':lambda s:'one','getProps':lambda s:self.data['sdrs']['one']})()
        for value in (-150,150,-53.676003):
            previous=self.data['sdrs']['one']['ppm']
            set_receiver_ppm(self.source,self.params(value,expected_ppm=previous),allowed=True)
            self.assertEqual(json.loads(self.path.read_text())['sdrs']['one']['ppm'],value)
        for value in (-150.01,150.01):
            with self.assertRaises(ValueError):
                set_receiver_ppm(self.source,self.params(value,expected_ppm=-53.676003),allowed=True)
        # A client-provided type cannot enlarge another receiver's permitted range.
        with self.assertRaises(ValueError):
            set_receiver_ppm(original,self.params(150,expected_ppm=-53.676003,sdr_type='HackrfSource'),allowed=True)
    def test_limits_and_fractional(self):
        for v in [-6,0,6,1.498111]:self.assertEqual(normalize_ppm(v),v)
        for v in [-6.01,6.01,True,None,'1',float('nan'),float('inf')]:
            with self.assertRaises(ValueError):normalize_ppm(v)
    def test_persist_and_reload_only_selected_receiver(self):
        set_receiver_ppm(self.source,self.params(-2.34),allowed=True)
        saved=json.loads(self.path.read_text());self.assertEqual(saved['sdrs']['one']['ppm'],-2.34)
        self.assertEqual(saved['sdrs']['two']['ppm'],-53.676003)
        self.assertEqual(saved['sdrs']['one']['profiles'],self.data['sdrs']['one']['profiles'])
        self.assertEqual(saved['other'],'preserve');self.assertEqual(self.path.stat().st_mode&0o777,0o640)
    def test_zero_and_precision(self):
        set_receiver_ppm(self.source,self.params(0),allowed=True)
        set_receiver_ppm(self.source,self.params(1.498111,expected_ppm=0),allowed=True)
        self.assertEqual(json.loads(self.path.read_text())['sdrs']['one']['ppm'],1.498111)
    def test_wrong_receiver_rejected(self):
        with self.assertRaises(ValueError):set_receiver_ppm(self.source,self.params(0,receiver='two'),allowed=True)
    def test_stale_page_rejected(self):
        with self.assertRaises(ValueError):set_receiver_ppm(self.source,self.params(0,expected_ppm=3),allowed=True)
    def test_disabled_rejected(self):
        with self.assertRaises(ValueError):set_receiver_ppm(self.source,self.params(0),allowed=False)
    def test_disk_change_rejected(self):
        d=json.loads(self.path.read_text());d['sdrs']['one']['ppm']=7;self.path.write_text(json.dumps(d))
        with self.assertRaises(ValueError):set_receiver_ppm(self.source,self.params(0),allowed=True)
        self.assertEqual(self.data['sdrs']['one']['ppm'],1.498111)
    def test_failed_save_rolls_back_live_setting(self):
        raw=self.path.read_bytes()
        with patch('owrx.ppm_control.os.replace',side_effect=OSError('fixture')):
            with self.assertRaises(OSError):set_receiver_ppm(self.source,self.params(0),allowed=True)
        self.assertEqual(self.data['sdrs']['one']['ppm'],1.498111);self.assertEqual(self.path.read_bytes(),raw)
        self.assertFalse(list(self.path.parent.glob('.ppm-slider-*')))

if __name__=='__main__':unittest.main(verbosity=2)
