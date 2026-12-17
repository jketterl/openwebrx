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
    def test_limits_and_fractional(self):
        for v in [-150,0,150,1.498111]:self.assertEqual(normalize_ppm(v),v)
        for v in [-150.01,150.01,True,None,'1',float('nan'),float('inf')]:
            with self.assertRaises(ValueError):normalize_ppm(v)
    def test_persist_and_reload_only_selected_receiver(self):
        set_receiver_ppm(self.source,self.params(-12.34),allowed=True)
        saved=json.loads(self.path.read_text());self.assertEqual(saved['sdrs']['one']['ppm'],-12.34)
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
