"""A local release may use explicit installs without mutating the caller or mixing paired tools."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/with-release-toolchains.sh'


class ReleaseToolchainSelector(unittest.TestCase):
    def test_selected_pairs_and_missing_formatter_control(self):
        with tempfile.TemporaryDirectory(prefix='release env ') as tmp:
            env = os.environ.copy()
            env['GOROOT'] = '/unrelated/ambient/go'
            for key, tools in {'EC_GO_ROOT': ['go', 'gofmt'], 'EC_OTP_ROOT': ['erl'],
                               'EC_ELIXIR_ROOT': ['elixir', 'mix'], 'EC_SBCL_ROOT': ['sbcl'],
                               'JAVA_HOME': ['java', 'javac']}.items():
                root = Path(tmp, key)
                env[key] = str(root)
                (root / 'bin').mkdir(parents=True)
                for name in tools:
                    tool = root / 'bin' / name
                    tool.touch(mode=0o755)
            env['SBCL_HOME'] = tmp
            Path(tmp, 'sbcl.core').touch()
            def run():
                return subprocess.run([SCRIPT, 'bash', '-ec',
                                       'test -z "${GOROOT+x}" && test "$GOTOOLCHAIN" = local && command -v gofmt'],
                                      env=env, capture_output=True, text=True, check=False)
            good = run()
            self.assertEqual(good.returncode, 0, good.stderr)
            self.assertEqual(good.stdout.strip(), env['EC_GO_ROOT'] + '/bin/gofmt')
            Path(env['EC_GO_ROOT'], 'bin/gofmt').unlink()
            bad = run()
            self.assertEqual(bad.returncode, 2)
            self.assertIn('missing executable:', bad.stderr)
