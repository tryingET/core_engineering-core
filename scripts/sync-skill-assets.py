#!/usr/bin/env python3
"""Sync the packaged engineering-core skill and regenerate the skill projection.

Two outputs, one decision. The packaged skill is copied to
skills/engineering-core/SKILL.md, and build_skill_projection.py owns every other
generated path under skills/. Both are inspected completely before either is
written, so a conflict in one never leaves the other half applied.

  --check   read-only; reports drift and conflicts of both outputs together
  (none)    writes only when nothing is blocked; otherwise changes nothing

The copy is replaced only when Git proves it disposable: a regular file whose
bytes and index entry match HEAD. Anything else is somebody's work and stays;
commit regenerated output before regenerating again. Not transactional against
crashes or concurrent edits: a late change stops the run and is reported.

Exit status: 0 current or synced; 1 --check found drift or conflicts;
2 nothing was written because of conflicts, or the run stopped part-way.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import os
import stat
import sys
import tempfile
from pathlib import Path

# A check must not leave bytecode beside the script it imports.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_skill_projection as projection  # noqa: E402

ROOT = projection.ROOT
SOURCE = ROOT / "src" / "engineering_core" / "skill" / "SKILL.md"
DESTINATION = projection.OUT_DIR / "engineering-core" / "SKILL.md"
NAME = str(DESTINATION.relative_to(ROOT))
PENDING = (f".{DESTINATION.name}.", ".sync")  # bytes waiting beside the copy they replace


def require_committed(before: bytes | None) -> None:
    """Only the copy Git already holds, unstaged and unedited, may be replaced."""
    projection.require_pristine(DESTINATION, None)  # the index entry equals HEAD
    if before is None:
        return
    oid = projection.head_blob(NAME)
    if not oid:
        raise ValueError("not a regular Git-tracked file at HEAD")
    if projection.git("cat-file", "blob", oid.decode()) != before:
        raise ValueError("bytes differ from HEAD (modified or filtered)")


def inspect_asset() -> tuple[bytes | None, bytes | None, list[str]]:
    """Return wanted bytes, current bytes and conflicts, before any mutation."""
    problems: list[str] = []
    try:
        wanted = SOURCE.read_bytes()
    except OSError as exc:
        return None, None, [f"{SOURCE.relative_to(ROOT)}: cannot read the packaged skill: {exc.strerror}"]
    try:
        before = projection.preimage(DESTINATION, False, problems)
        if before is not None:
            # An interrupted run may have left its pending bytes; never guess, never delete.
            for leftover in sorted(DESTINATION.parent.glob(PENDING[0] + "*" + PENDING[1])):
                problems.append(f"{leftover.relative_to(ROOT)}: left by an interrupted sync; inspect and remove it")
        if before != wanted:
            projection.require_writable(DESTINATION, before, False)
            if before is not None and not os.access(DESTINATION.parent, os.W_OK | os.X_OK):
                raise ValueError("its directory is not writable")
            require_committed(before)
        if not problems:
            return wanted, before, problems
    except NotADirectoryError as exc:
        problems.append(str(exc))
    except (OSError, ValueError) as exc:
        text = str(exc)
        problems.append(text if text.startswith(NAME) else f"{NAME}: {text}")
    return None, None, problems


def write_asset(wanted: bytes, before: bytes | None) -> None:
    """Prove and re-read immediately before the write; a late change wins.

    A replacement lands beside the copy first, so a failed write leaves the old
    bytes whole and a link that appears late is replaced, never followed. Only
    files this call created are ever removed.
    """
    late: list[str] = []
    require_committed(before)
    if projection.preimage(DESTINATION, False, late) != before or late:
        raise ValueError("changed during sync")
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    if before is None:
        try:
            with DESTINATION.open("xb") as stream:  # refuses a file that appeared meanwhile
                stream.write(wanted)
        except FileExistsError:
            raise
        except OSError:
            DESTINATION.unlink(missing_ok=True)
            raise
        return
    handle, name = tempfile.mkstemp(dir=DESTINATION.parent, prefix=PENDING[0], suffix=PENDING[1])
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(wanted)
        os.chmod(name, stat.S_IMODE(DESTINATION.lstat().st_mode))
        os.replace(name, DESTINATION)
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(name)


def say(*lines: str) -> None:
    """Progress is a courtesy: a closed or full stdout must not change the outcome."""
    try:
        for line in lines:
            print(line, flush=True)
    except OSError:
        # Let the interpreter's final flush succeed too.
        with contextlib.suppress(OSError, ValueError, AttributeError):
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())


def check() -> int:
    wanted, before, problems = inspect_asset()
    for problem in problems:
        print(f"blocked: {problem}", file=sys.stderr)
    stale = not problems and wanted != before
    if stale:
        print(f"stale asset: {NAME}", file=sys.stderr)
    elif not problems:
        say("engineering-core skill asset is current")
    fleet = os.environ.get(projection.FLEET_ROOT_ENV)
    remedied = False
    try:
        # Classify here; the generator then prints its own diagnostics, and its
        # remedy exactly when it is blocked.
        changes, blocked = projection.inspect_projection(projection.render_projection()[0])
        current = io.StringIO()
        with contextlib.redirect_stdout(current):
            status = projection.check(Path(fleet) if fleet else None)
        say(*current.getvalue().splitlines())
        remedied = bool(blocked)
    except (OSError, ValueError) as exc:
        print(f"projection blocked: {exc}", file=sys.stderr)
        changes, blocked, status = {}, ["projection"], 2
        problems.append("projection")
    if problems and not remedied:
        print(projection.REMEDY, file=sys.stderr)
    if problems or blocked:
        print("skill assets are blocked; a sync would write nothing", file=sys.stderr)
    elif stale or changes:
        print("skill assets differ; run scripts/sync-skill-assets.py, then check again", file=sys.stderr)
    elif status:
        print("skill asset check failed; a sync cannot repair this", file=sys.stderr)
    return 1 if problems or blocked or stale or changes or status else 0


def sync() -> int:
    wanted, before, problems = inspect_asset()
    try:
        rendered, _ = projection.render_projection()
        found = projection.inspect_projection(rendered)[1]
        problems.extend(problem for problem in found if problem not in problems)
    except (OSError, ValueError) as exc:
        problems.append(f"projection: {exc}")
    if problems or wanted is None:
        for problem in problems:
            print(f"blocked: {problem}", file=sys.stderr)
        print(projection.REMEDY, file=sys.stderr)
        print("nothing was written", file=sys.stderr)
        return 2
    try:
        summary = projection.generate()  # preflights again, then rechecks each change
    except (OSError, ValueError) as exc:
        print(f"projection blocked: {exc}", file=sys.stderr)
        print(f"the projection may be partly regenerated; {NAME} was not written", file=sys.stderr)
        print(projection.REMEDY, file=sys.stderr)
        return 2
    try:
        if wanted != before:
            write_asset(wanted, before)
    except (OSError, ValueError) as exc:
        print(f"blocked: {NAME}: {exc}", file=sys.stderr)
        print(f"the projection was regenerated; {NAME} was not written", file=sys.stderr)
        print(projection.REMEDY, file=sys.stderr)
        return 2
    say(f"projected {summary['skills']} skills and {summary['profiles']} profiles",
        f"{NAME} is current" if wanted == before else f"synced {NAME}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    raise SystemExit(check() if args.check else sync())


if __name__ == "__main__":
    main()
