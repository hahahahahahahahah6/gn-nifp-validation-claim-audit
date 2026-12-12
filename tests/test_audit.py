import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from gn_nifp_validation_claim_audit.audit import audit, claims, evidence, prose
from gn_nifp_validation_claim_audit.phrases import NIFPVALIDATION, NONIFPVALIDATION, GENERIC_NAMES

class AuditTests(unittest.TestCase):
    def test_phrases(self):
        for values, count in ((NIFPVALIDATION, 50), (NONIFPVALIDATION, 24), (GENERIC_NAMES, 24)):
            self.assertEqual(len(values), count)
            self.assertEqual(len(set(values)), count)
        for phrase in NIFPVALIDATION:
            self.assertEqual(claims(phrase), (True, False), phrase)
        for phrase in NONIFPVALIDATION:
            self.assertTrue(any(p in phrase for p in NIFPVALIDATION), phrase)
            self.assertEqual(claims(phrase), (False, True), phrase)
        self.assertEqual(claims('validate nifp and no nifp validation'), (True, True))
        self.assertEqual(claims('science fiction'), (False, False))
        self.assertEqual(claims(prose('```\nvalidate nifp\n```')), (False, False))

    def test_routes_and_shadows(self):
        for source in ('from stdnum.gn.nifp import validate\nvalidate(x)', 'from stdnum.gn.nifp import is_valid as v\nv(x)', 'import stdnum.gn.nifp as c\nc.validate(x)', 'from stdnum.gn import nifp\nnifp.is_valid(x)', 'import stdnum\nstdnum.gn.nifp.validate(x)', 'from stdnum import gn\ngn.nifp.validate(x)'):
            self.assertTrue(evidence(source), source)
        for name in GENERIC_NAMES:
            self.assertTrue(evidence('obj.' + name + '(x)'), name)
        for source in ('validate(x)', 'x.validate(x)', 'from stdnum.gn.nifp import validate', 'from stdnum.gn.nifp import compact\ncompact(x)', 'from stdnum.gn.nifp import validate\ndef validate(x): pass\nvalidate(x)', 'import stdnum.gn.nifp as c\nc = object()\nc.validate(x)', 'from stdnum.gn import vsk\nvsk.validate(x)'):
            self.assertFalse(evidence(source), source)

    def test_audit_and_cli(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        def run(*args):
            return subprocess.run([sys.executable, '-m', 'gn_nifp_validation_claim_audit', *args], env=env, capture_output=True, text=True)
        self.assertEqual(run('--version').stdout.strip(), '0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'README.md').write_text('validate nifp')
            result = run('audit', tmp, '--json')
            self.assertEqual(result.returncode, 2)
            finding = json.loads(result.stdout)['findings'][0]
            self.assertEqual(finding['id'], 'documented-gn-nifp-validation-claim-false')
            self.assertEqual(run('audit', tmp, '--fail-on', finding['id']).returncode, 1)
            self.assertEqual(run('audit', tmp, '--ignore', finding['id']).returncode, 0)
            (root / 'tests').mkdir()
            (root / 'tests/test_x.py').write_text('from stdnum.gn.nifp import validate\nvalidate(x)')
            self.assertEqual(audit(root)['findings'][0]['severity'], 'MEDIUM')
            (root / 'main.py').write_text('from stdnum.gn.nifp import validate\nvalidate(x)')
            self.assertEqual(run('audit', tmp).returncode, 0)
            (root / 'README.md').write_text('no nifp validation')
            self.assertEqual(json.loads(run('audit', tmp, '--json').stdout)['findings'][0]['id'], 'documented-no-gn-nifp-validation-claim-false')
            self.assertIn('Claim:', run('audit', tmp, '--verbose').stderr)
        self.assertEqual(run('audit', '/nonexistent/is-nifp-test').returncode, 1)

    def test_self_audit(self):
        self.assertEqual(claims(prose((ROOT / 'README.md').read_text())), (False, False))
        self.assertEqual(audit(ROOT)['findings'], [])

    @unittest.skipUnless(importlib.util.find_spec('stdnum') is not None, 'python-stdnum is not installed')
    def test_upstream_facts(self):
        from stdnum.gn import nifp
        from stdnum.exceptions import InvalidChecksum, InvalidFormat, InvalidComponent, InvalidLength
        from stdnum import luhn
        for value in ('693770885', '693-770-885', '693 770 885', '000000000', '123456782'):
            self.assertTrue(nifp.is_valid(value), value)
            self.assertEqual(nifp.validate(value), nifp.compact(value))
        for value, exc in (('', InvalidLength), ('12345678', InvalidLength), ('1234567890', InvalidLength), ('693.770.885', InvalidLength), ('693/770/885', InvalidLength), ('69377088A', InvalidFormat), ('693770880', InvalidChecksum)):
            with self.subTest(value=value), self.assertRaises(exc):
                nifp.validate(value)
        # Length precedes format, which precedes checksum.
        for value, exc in (('A', InvalidLength), ('AAAAAAAAA', InvalidFormat)):
            with self.subTest(value=value), self.assertRaises(exc):
                nifp.validate(value)
        for name in ('validate', 'is_valid', 'compact', 'clean', 'format', 'InvalidComponent'):
            self.assertTrue(hasattr(nifp, name))
        self.assertIs(nifp.InvalidComponent, InvalidComponent)
        self.assertFalse(hasattr(nifp, 'calc_check_digit'))
        self.assertFalse(hasattr(nifp, 'checksum'))
        self.assertEqual(luhn.calc_check_digit('12345678'), '2')
        self.assertEqual(nifp.compact(' 693-770 885 '), '693770885')
        self.assertEqual(nifp.format('693770885'), '693-770-885')
        self.assertEqual(nifp.format('123'), '123--123')
        self.assertEqual(nifp.format(''), '--')

if __name__ == '__main__':
    unittest.main()
