#!/usr/bin/env python3
"""Run the Bend 2 pilot's parsed inventory and purity controls (no GPU/Lean assertion).

Usage: python3 tests/pilot-probes/bend2/semantic.py /path/to/clean/pinned/Bend2
No network or package installation is needed. Missing toolchain: exit 2; failed control: exit 1.
"""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

PIN = '624dd9f4607cd29b0871a9b96d413bfb11e92f52'
DOC = Path(__file__).resolve().parents[3] / 'src/engineering_core/lanes/engineering-bend2.justfile.md'
BASE = 'import Base\n'
LAW = 'law sample: {0n == 0n : Nat}\n'
PROOF = BASE + 'import ./LAWS.bend as Laws\ndef Laws.sample(): {==}\n'


def probe(source, root):
    (root / 'tools').mkdir()
    (root / 'src').mkdir()
    for name, block in re.findall(r'^\*\*(tools/[\w.]+):\*\*\n```\w+\n(.*?)^```$', DOC.read_text(), re.M | re.S):
        script = root / name
        script.write_text(block); script.chmod(0o755)
    env = os.environ | dict(BEND_NO_TELEMETRY='1', BEND_V2_0_40_DIR=str(source), MIN_LAWS='1',
                            BEND_LIB=str(root / 'empty-lib'), HOME=str(root))
    def expect(label, cmd, rc, text=''):
        proc = subprocess.run(cmd, cwd=root, env=env, text=True, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=60)
        if proc.returncode != rc or text not in proc.stdout:
            raise ValueError(f'{label}: expected rc={rc}, {text!r}; got rc={proc.returncode}\n{proc.stdout}')
        if cmd[:2] == ['bun', 'tools/laws.ts'] and proc.stdout.strip() != text.strip():
            raise ValueError(f'{label}: inventory must be a single exact count, got {proc.stdout!r}')
        print(f'PASS {label}: rc={rc}', flush=True)

    expect('verified compiler', ['tools/bend.sh', 'version'], 0, 'bend 2.0.40')
    check = ['tools/check.sh']
    inventory = ['bun', 'tools/laws.ts', str(source), 'LAWS.bend']
    laws, proof, core = (root / name for name in ('LAWS.bend', 'PROOF.bend', 'src/demo-core.bend'))
    (root / 'legal.bend').write_text(BASE + LAW)
    core.write_text(BASE)
    for label, src, count in [('local declaration', LAW, 1), ('local declaration plus fill', LAW + 'def sample(): {==}\n', 1),
                             ('imported-only', 'import ./legal.bend as L\n', 0),
                             ('fill of imported law is not a declaration', 'import ./legal.bend as L\ndef L.sample(): {==}\n', 0)]:
        laws.write_text(BASE + src)
        expect(label, inventory, 0, f'{count}\n')
    proof.write_text(BASE + 'import ./LAWS.bend as Laws\n')
    expect('imported fill cannot meet floor', check, 1, 'declares 0 laws')
    laws.write_text(BASE + LAW)
    proof.write_text(PROOF)
    unsafe = 'def skip?(x: Nat) -> Nat: x\n'
    (root / 'src/worker.bend').write_text(BASE + unsafe)
    for label, src, want in [('safe definition', 'def skip(x: Nat) -> Nat: x\n', 0),
                             ('comment and string are not declarations', '# @unsafe def x? and ?TODO\ndef s() -> String: "@unsafe # ?TODO"\n', 0),
                             ('unsafe shorthand', unsafe, 1),
                             ('annotated unsafe after char', "def c() -> Char: '#'\n@unsafe\ndef skip(x: Nat) -> Nat: x\n", 1),
                             ('inline foreign', 'def f() -> U32: import "./f.c"\n', 1),
                             ('indented foreign', 'def f() -> U32:\n  import "./f.c"\n', 1),
                             ('explicit hole', 'def f(x: Nat) -> Nat: ?TODO\n', 1),
                             ('unsafe in import closure', 'import ./worker.bend as W\n', 1)]:
        core.write_text(BASE + src)
        expect(label, check, want, 'not pure' if want else '')
    core.unlink()
    expect('no core must not pass', check, 1, 'the pure core is missing')
    core.write_text(BASE)
    laws.write_text(BASE + LAW + unsafe)
    expect('unsafe alongside law', check, 1, 'not pure')
    laws.write_text(BASE + LAW)
    proof.write_text(PROOF.replace('Laws.sample(', 'Laws.sample?('))
    expect('unsafe proof filling law', check, 1, 'not pure')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source', type=Path, help='clean pinned Bend checkout')
    args = cli.parse_args()
    for tool in ['bash', 'git', 'bun']:
        if not shutil.which(tool):
            cli.exit(2, f'BLOCKED: missing {tool}\n')
    source = args.source.resolve()
    head = subprocess.run(['git', '-C', source, 'rev-parse', 'HEAD'], text=True, capture_output=True)
    if head.returncode or head.stdout.strip() != PIN:
        cli.exit(2, 'BLOCKED: supply the pinned compiler tree\n')
    try:
        with TemporaryDirectory(prefix='ec-bend2-semantic-') as tmp:
            probe(source, Path(tmp))
    except (ValueError, OSError, subprocess.TimeoutExpired) as e:
        sys.exit(f'FAIL: {e}')
