import contextlib,io,runpy,sys,unittest
argv=sys.argv
class Policy(unittest.TestCase):
 def get(self,flags,answer=None):
    sys.argv=['serve.py',*flags]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            if answer is None: return runpy.run_path(__file__.replace('test-lan.py','serve.py'))
            import unittest.mock
            with unittest.mock.patch('builtins.input',return_value=answer):return runpy.run_path(__file__.replace('test-lan.py','serve.py'))
    finally:sys.argv=argv
 def test_preview_assets_allowed(self):
    valid=self.get(['--lan-stdin'],'192.168.0.14')['safe_path']
    for n in ['/', '/art/', '/art/overview.mjs','/art/phase5-scenes.json','/art/models/sieve.glb','/ground5/data.json','/gpu/lod-policy.js','/device-test.js']:self.assertTrue(valid(n),n)
 def test_raw_and_escape_denied(self):
    valid=self.get(['--lan-stdin'],'192.168.0.14')['safe_path']
    for n in ['/models5/blend/sieve.blend','/crate-private/ANT-crate-light.glb','/SHA256SUMS','/art/models/sieve.blend','/art/%2e%2e/README.md','/art/%5c/r','/verification/raw.json']:self.assertFalse(valid(n),n)
 def test_non_local_bind_rejected(self):
    with contextlib.redirect_stderr(io.StringIO()):
     for bad in ['0.0.0.0','8.8.8.8','::','127.0.0.1']:
      with self.assertRaises(SystemExit): self.get(['--lan-stdin'],bad)
if __name__=='__main__':unittest.main()
