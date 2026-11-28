#!/usr/bin/env python3
"""Replay AK9420's CPU controls against the actual Bend 2 pilot addendum.

Usage: python3 tests/pilot-probes/bend2/cpu.py PATH_TO_BEND_GIT [ENGINEERING_CORE_ROOT] [--offline-lint]
Supply a trusted local pilot checkout: its snippets will execute. Needs bun, git, working
clang >=14 and pinned Lean 4.34.0 on PATH. Network not needed.
For --offline-lint, Linux unprivileged user/net namespaces are required. That check proves
cold/provisioned command dispatch with a local argv recorder, NOT linter rules or package integrity.
Exit 2 = missing prerequisites, 1 = failed gate/control, 0 = all CPU cases passed.
No caller checkout is modified; no GPU, archive-install or adoption evidence is claimed.
"""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

PIN = '624dd9f4607cd29b0871a9b96d413bfb11e92f52'
BASE = 'import Base\n'
LAW = 'law sample:\n  {0n == 0n : Nat}\n'
PROOF = BASE + 'import ./LAWS.bend as Laws\n'
DEFINITION = 'def Laws.sample():\n  {==}\n'


def run(*args, **kw):
    return subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90, **kw)


def expect(label, proc, rc=0, contains=''):
    if proc.returncode != rc or contains not in proc.stdout:
        raise ValueError(f'{label}: expected rc={rc}, {contains!r}; got rc={proc.returncode}\n{proc.stdout}')
    print(f'PASS {label}', flush=True)


def probe(doc, source, tmp, offline_lint):
    project = tmp / 'project'
    for subdir in ['tools', 'src', 'build']:
        (project / subdir).mkdir(parents=True)
    for name in ['bend.sh', 'laws.ts', 'check.sh', 'guards.py']:
        found = re.findall(r'^\*\*tools/' + re.escape(name) + r':\*\*\n```[^\n]*\n(.*?)^```$', doc, re.M | re.S)
        if len(found) != 1:
            raise ValueError(f'expected exactly one runnable tools/{name} in pilot addendum')
        file = project / 'tools' / name
        file.write_text(found[0])
        file.chmod(0o755)
    # Locate the actual copyable command, not a handwritten approximation. The output assertion,
    # cleanup and shell chaining are the subject of the stale-output case and may regress.
    builds = [s for s in re.findall(r'`([^`\n]+)`', doc) if 'tools/bend.sh app.bend -o build/app' in s]
    if len(builds) != 1:
        raise ValueError('expected one runnable native app build in pilot addendum')

    compiler = tmp / 'compiler'
    expect('isolated local clone', run('git', 'clone', '--shared', '--no-checkout', str(source), str(compiler)))
    expect('checkout compiler pin', run('git', '-C', compiler, 'checkout', '--detach', PIN))
    env = dict(os.environ, HOME=str(tmp / 'home'), TMPDIR=str(tmp), LC_ALL='C', BEND_LIB=str(tmp / 'empty-lib'),
               BEND_V2_0_40_DIR=str(compiler), BEND_NO_TELEMETRY='1', BEND_HUB='http://127.0.0.1:9',
               BENDRTS='', CC=os.environ.get('CC') or 'clang', MIN_LAWS='1')
    Path(env['HOME']).mkdir()

    def command(*args, **extra):
        return run(*args, cwd=project, env={**env, **extra})

    if offline_lint:
        commands = [s for s in re.findall(r'`([^`\n]+)`', doc) if 'bend-lint --jobs max' in s]
        if len(commands) != 1:
            raise ValueError('expected one runnable advisory lint command')

        def offline():
            return command('unshare', '-Urn', '--', 'bash', '-c', commands[0],
                           BUN_INSTALL_CACHE_DIR=str(tmp / 'empty-bun-cache'))

        expect('offline cold lint (no local binary)', offline(), 127, 'No such file')
        recorder = project / 'node_modules/.bin/bend-lint'
        recorder.parent.mkdir(parents=True)
        recorder.write_text("#!/bin/sh\nprintf '%s\\n' \"$@\" > lint.argv\n")
        recorder.chmod(0o755)
        expect('offline provisioned lint dispatch only', offline())
        if (project / 'lint.argv').read_text().splitlines() != ['--jobs', 'max']:
            raise ValueError('wrong advisory command arguments')

    wrapper = 'tools/bend.sh'
    expect('clean compiler version', command(wrapper, 'version'), contains='bend 2.0.40')
    with (compiler / 'bend2/main.ts').open('a') as file:
        file.write('\n// local compiler edit; HEAD and version unchanged\n')
    expect('dirty compiler rejected', command(wrapper, 'version'), 1, 'modified')
    expect('restore test copy', run('git', '-C', compiler, 'restore', 'bend2/main.ts'))
    expect('wrong checkout root rejected', command(wrapper, 'version', BEND_V2_0_40_DIR=str(compiler / 'bend2')), 1, 'inside')

    # Controls exercise the entire shipped `check`, not just an auxiliary parser.
    (project / 'src/demo-core.bend').write_text(BASE)
    (project / 'imported.bend').write_text(BASE + LAW)
    methods = PROOF + DEFINITION

    def lawcase(label, laws, proof, rc=0, diagnostic='', **extra):
        (project / 'LAWS.bend').write_text(BASE + laws)
        (project / 'PROOF.bend').write_text(proof)
        expect(label, command('tools/check.sh', **extra), rc, diagnostic)

    for label, laws in [('empty', ''), ('multiline string is not a law', 'def title() -> String:\n  "heading:\nlaw sample:\n  example"\n'),
                        ('imported law does not count', 'import ./imported.bend as Imported\n')]:
        lawcase(label, laws, PROOF, 1, '0 laws')
    lawcase('law floor not met', LAW, methods, 1, 'need >= 2', MIN_LAWS='2')
    lawcase('zero floor rejected', '', PROOF, 1, 'MIN_LAWS', MIN_LAWS='0')
    lawcase('wrong law type', LAW.replace('0n == 0n', '0n == "bad"'), methods, 1, 'lawcheck')
    lawcase('invalid proof', LAW.replace('0n == 0n', '0n == 1n'), methods, 1, 'SOME PROOFS FAIL')
    lawcase('unimplemented proof', LAW, PROOF, 1, 'TODO')
    lawcase('singular with relative compiler path', LAW, methods, BEND_V2_0_40_DIR='../compiler')
    lawcase('indented law', '  ' + LAW, methods)
    lawcase('tab-separated law', LAW.replace('law ', 'law\t'), methods)
    lawcase('two laws, floor two', LAW + LAW.replace('sample', 'second'), methods + DEFINITION.replace('sample', 'second'), MIN_LAWS='2')
    expect('independent Lean verdict', command(wrapper, 'PROOF.bend', '--verdict'), contains='ALL PROOFS CHECK')

    (project / 'app.bend').write_text(BASE + 'def main() -> IO(Unit):\n  IO.print("fresh")\n')
    expect('native build', command('bash', '-c', builds[0]))
    expect('native artifact actually runs', command('build/app'), contains='fresh')
    # Isolate the postcondition: the compiler exits zero without emitting. Keep the old GOOD artifact
    # so dropping removal is independently observable and cannot accidentally pass via type errors.
    (project / wrapper).write_text('#!/usr/bin/env bash\nexit 0\n')
    expect('stale native output rejected', command('bash', '-c', builds[0]), 1)
    if (project / 'build/app').exists():
        raise ValueError('stale output still present')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('compiler', type=Path, help='local Bend git repository containing 2.0.40')
    parser.add_argument('root', nargs='?', type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument('--offline-lint', action='store_true', help='test cold/provisioned local dispatch in an offline Linux namespace')
    args = parser.parse_args()
    for tool in ['bun', 'git', 'bash', 'clang', 'lean', 'python3']:
        if not shutil.which(tool):
            parser.exit(2, f'BLOCKED: missing {tool}\n')
    cc = os.environ.get('CC') or 'clang'
    if not shutil.which(cc):
        parser.exit(2, f'BLOCKED: missing {cc}\n')
    with TemporaryDirectory() as tmp:
        smoke = run(cc, '-xc', '-', '-o', str(Path(tmp) / 'smoke'), input='#include <stdbool.h>\nint main(void){return false;}\n')
        if smoke.returncode:
            parser.exit(2, f'BLOCKED: {cc} lacks native build resources: {smoke.stdout}\n')
    if args.offline_lint and (not shutil.which('unshare') or run('unshare', '-Urn', '--', 'true').returncode):
        parser.exit(2, 'BLOCKED: --offline-lint requires an unprivileged user/net namespace\n')
    lean = run('lean', '--version')
    if lean.returncode or not re.search(r'\b4\.34\.0\b', lean.stdout) or '293d5d0c' not in lean.stdout:
        parser.exit(2, f'BLOCKED: need Lean 4.34.0 @293d5d0c; got {lean.stdout}\n')
    if run('git', '-C', args.compiler, 'cat-file', '-e', PIN + '^{commit}').returncode:
        parser.exit(2, f'BLOCKED: Bend commit {PIN} unavailable locally\n')
    try:
        doc = (args.root / 'src/engineering_core/lanes/engineering-bend2.justfile.md').read_text()
        with TemporaryDirectory(prefix='bend2-cpu-') as tmp:
            probe(doc, args.compiler.resolve(), Path(tmp).resolve(), args.offline_lint)
    except (OSError, ValueError, subprocess.TimeoutExpired) as err:
        parser.exit(1, f'FAIL: {err}\n')
    print('PASS: shipped CPU check, verdict, compiler and output controls; no device evidence.')


if __name__ == '__main__':
    main()
