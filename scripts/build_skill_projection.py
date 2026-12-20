#!/usr/bin/env python3
"""Build the pi skill projection from engineering-core lanes and disciplines.

This is the DELIVERY LAYER: engineering-core's value realizes when its guidance
enters agent context at the moment of need. Pi loads skills from skills/
directories; this generator projects every lane and discipline doc into a
skill whose description carries the doc's own read_when triggers, plus skill
PROFILES (lane-scoped bundles) that the agent registry / dispatch skillProfile
surface can materialize per agent.

Deterministic: same inputs -> same bytes. Run with --check in CI.
Only committed projections with a matching index and working copy may be
replaced or retired. Preserve local changes separately before regenerating.
Comparison is byte-for-byte; filters and line-ending conversions can block it.

Output layout (generated; do not hand-edit):
  skills/ec-lane-<id>/SKILL.md        one per lane (incl. lane addenda)
  skills/ec-discipline-<id>/SKILL.md  one per discipline
  skills/profiles.json                named bundles for dispatch skill profiles
"""

from __future__ import annotations

import argparse
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANES_DIR = ROOT / "lanes"
DISCIPLINES_DIR = ROOT / "disciplines"
OUT_DIR = ROOT / "skills"
PROFILE_SCHEMA = "engineering-core.skill-profiles/1"
FLEET_ROOT_ENV = "ENGINEERING_CORE_FLEET_ROOT"

# Renaming a published profile requires adding old-key -> new-key here for one
# engineering-core release. Aliases must point directly to canonical profiles.
DEPRECATED_ALIASES: dict[str, str] = {}

# Agent Skills name spec (Pi validateName): lowercase a-z, 0-9, single hyphens, <= 64.
# Lane addenda are dotted (engineering-ts.justfile.md); names use hyphens instead.
PROJECTION_DIR_PREFIXES = ("ec-lane-", "ec-discipline-")


def spec_name(ident: str) -> str:
    return ident.replace(".", "-")

# Budget discipline: the v3/v3b pilots showed small high-signal guidance wins
# and dumps lose. Cap projected skill bodies hard.
MAX_BODY_BYTES = 12_000
TRUNCATION_NOTE = "\n\n[projected skill truncated; read the full doc in engineering-core]\n"

# Disciplines selected by default when nothing narrower is declared (must match
# adoption.infer_repo_selection defaults).
DEFAULT_DISCIPLINES = [
    "validation", "testing", "security-privacy", "documentation",
    "dependency-governance",
]


def parse_front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end < 0:
        return {}, text
    block = text[4:end]
    body = text[end + 5:]
    meta: dict = {}
    current_key = None
    for line in block.splitlines():
        stripped = line.strip()
        if stripped.startswith("- ") and current_key:
            meta.setdefault(current_key, [])
            if isinstance(meta[current_key], list):
                meta[current_key].append(stripped[2:].strip().strip('"'))
        elif ":" in stripped:
            key, _, value = stripped.partition(":")
            key = key.strip()
            value = value.strip()
            if value.startswith('"') and value.endswith('"'):
                value = value[1:-1]
            if value == "":
                current_key = key
                meta[key] = []
            else:
                meta[key] = value
                current_key = None
    return meta, body


def skill_front_matter(name: str, description: str) -> str:
    # JSON strings are YAML-compatible scalars. Quote/escape descriptions so
    # `[ec-*]`, colons, quotes and newlines cannot change frontmatter structure.
    # ASCII escapes also keep Unicode line separators on one physical line.
    return f"---\nname: {name}\ndescription: {json.dumps(description)}\n---\n"


def build_description(kind: str, ident: str, meta: dict) -> str:
    summary = meta.get("summary", f"engineering-core {kind} {ident} guidance")
    triggers = meta.get("read_when", [])
    if isinstance(triggers, str):
        triggers = [triggers]
    trigger_text = " Load when: " + "; ".join(triggers) if triggers else ""
    description = f"[ec-{kind}] {summary}{trigger_text}"
    if len(description) > 950:
        description = description[:947] + "..."
    return description


def project_doc(kind: str, ident: str, path: Path) -> tuple[str, str]:
    text = path.read_text(encoding="utf-8")
    meta, _body = parse_front_matter(text)
    name = f"ec-{kind}-{spec_name(ident)}"
    description = build_description(kind, ident, meta)
    body = text
    if len(body.encode()) > MAX_BODY_BYTES:
        cut = body.encode()[:MAX_BODY_BYTES].decode("utf-8", errors="ignore")
        body = cut + TRUNCATION_NOTE
    skill = skill_front_matter(name, description) + "\n" + body
    if not body.endswith("\n"):
        skill += "\n"
    return name, skill


def build_profiles(
    lane_skills: dict[str, str], discipline_skills: dict[str, str]
) -> dict[str, object]:
    profiles: dict[str, list[str]] = {}
    base_defaults = [discipline_skills[d] for d in DEFAULT_DISCIPLINES if d in discipline_skills]
    for lane, skill_name in lane_skills.items():
        base = lane.replace("-frontend", "").replace("-cuda", "").split(".")[0]
        members = [skill_name]
        if base != lane and base in lane_skills:
            members.append(lane_skills[base])
        members.extend(base_defaults)
        profiles[f"ec-{spec_name(lane)}"] = sorted(set(members))
    profiles["ec-defaults"] = sorted(base_defaults)
    profiles["ec-full"] = sorted(set(lane_skills.values()) | set(discipline_skills.values()))
    return {
        "schema": PROFILE_SCHEMA,
        "profiles": profiles,
        "deprecated_aliases": dict(sorted(DEPRECATED_ALIASES.items())),
    }


def validate_profile_interface(document: object) -> list[str]:
    problems: list[str] = []
    if not isinstance(document, dict):
        return ["profile interface must be an object"]
    if document.get("schema") != PROFILE_SCHEMA:
        problems.append(f"profile interface schema must be {PROFILE_SCHEMA!r}")
    profiles = document.get("profiles")
    aliases = document.get("deprecated_aliases")
    if not isinstance(profiles, dict):
        problems.append("profile interface profiles must be an object")
        profiles = {}
    if not isinstance(aliases, dict):
        problems.append("profile interface deprecated_aliases must be an object")
        aliases = {}
    for profile, members in profiles.items():
        if not isinstance(profile, str) or not profile:
            problems.append("profile keys must be non-empty strings")
            continue
        if not isinstance(members, list) or not members or not all(
            isinstance(member, str) and member for member in members
        ):
            problems.append(f"profile {profile!r} must contain non-empty skill names")
        elif len(members) != len(set(members)):
            problems.append(f"profile {profile!r} contains duplicate skills")
    for alias, target in aliases.items():
        if not isinstance(alias, str) or not alias or not isinstance(target, str) or not target:
            problems.append("deprecated aliases and targets must be non-empty strings")
            continue
        if alias in profiles:
            problems.append(f"deprecated alias {alias!r} collides with a canonical profile")
        if target not in profiles:
            problems.append(f"deprecated alias {alias!r} targets unknown profile {target!r}")
    return problems


def validate_fleet_references(
    fleet_root: Path, document: object
) -> tuple[list[str], list[str]]:
    """Validate skills.profile in each immediate child agent.json, without writes."""
    interface_problems = validate_profile_interface(document)
    if interface_problems:
        return ([f"profile-interface: {problem}" for problem in interface_problems], [])
    assert isinstance(document, dict)
    profiles = document["profiles"]
    aliases = document["deprecated_aliases"]
    assert isinstance(profiles, dict) and isinstance(aliases, dict)

    if not fleet_root.is_dir():
        return ([
            f"fleet-profile: repo={fleet_root} profile=<unreadable>: "
            "fleet root is not a directory"
        ], [])
    manifests = sorted(fleet_root.glob("*/agent.json"))
    if not manifests:
        return ([
            f"fleet-profile: repo={fleet_root} profile=<missing>: no agent.json files found"
        ], [])

    problems: list[str] = []
    warnings: list[str] = []
    for manifest_path in manifests:
        repo = manifest_path.parent
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            problems.append(
                f"fleet-profile: repo={repo} profile=<unreadable>: invalid agent.json: {exc}"
            )
            continue
        skills = manifest.get("skills") if isinstance(manifest, dict) else None
        profile = skills.get("profile") if isinstance(skills, dict) else None
        if not isinstance(profile, str) or not profile:
            problems.append(
                f"fleet-profile: repo={repo} profile={profile!r}: "
                "skills.profile must be a non-empty string"
            )
            continue
        if profile in profiles:
            continue
        target = aliases.get(profile)
        if isinstance(target, str) and target in profiles:
            warnings.append(
                f"fleet-profile: repo={repo} profile={profile!r}: "
                f"deprecated alias; use {target!r}"
            )
            continue
        problems.append(
            f"fleet-profile: repo={repo} profile={profile!r}: unknown profile"
        )
    return problems, warnings


def render_projection() -> tuple[dict[Path, bytes], dict[str, int]]:
    lane_skills: dict[str, str] = {}
    discipline_skills: dict[str, str] = {}
    rendered: dict[Path, bytes] = {}
    for kind, source, prefix, skills in (
        ("lane", LANES_DIR, "engineering-", lane_skills),
        ("discipline", DISCIPLINES_DIR, "", discipline_skills),
    ):
        # Do not mistake a missing or unreadable source directory for mass retirement.
        for path in sorted(source.iterdir()):
            if path.name == "README.md" or path.suffix != ".md":
                continue
            ident = path.stem.removeprefix(prefix)
            name, content = project_doc(kind, ident, path)
            target = OUT_DIR / name / "SKILL.md"
            if target in rendered:
                raise ValueError(f"{path}: duplicate projection {name}")
            skills[ident] = name
            rendered[target] = content.encode()
        if not skills:
            raise ValueError(f"{source}: no {kind} sources")
    interface = build_profiles(lane_skills, discipline_skills)
    if problems := validate_profile_interface(interface):
        raise ValueError("invalid projected skills/profiles.json: " + "; ".join(problems))
    profiles_json = json.dumps(interface, indent=2, sort_keys=True) + "\n"
    rendered[OUT_DIR / "profiles.json"] = profiles_json.encode()
    profiles = interface["profiles"]
    assert isinstance(profiles, dict)
    return rendered, {
        "lanes": len(lane_skills),
        "disciplines": len(discipline_skills),
        "skills": len(lane_skills) + len(discipline_skills),
        "profiles": len(profiles),
    }


def git(*args: str) -> bytes:
    # Never authorize removal against a different repository or temporary index.
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY"):
        if key in os.environ:
            raise ValueError(f"Git repository/index override {key}; retry outside the hook")
    # No index refresh or lazy object downloads, including during --check.
    command = ["git", "--literal-pathspecs", "--no-replace-objects",
               "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false", *args]
    try:
        return subprocess.check_output(
            command, cwd=ROOT, stderr=subprocess.PIPE, timeout=10,
            env=dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1"),
        )
    except (OSError, subprocess.SubprocessError) as exc:
        detail = str(exc)
        if isinstance(exc, subprocess.CalledProcessError) and exc.stderr:
            detail = exc.stderr.decode(errors="replace").splitlines()[0]
        raise ValueError(f"Git ownership evidence unavailable ({args[0]}): {detail}") from exc


def head_blob(relative: str) -> bytes:
    entry = git("ls-tree", "-z", "HEAD", "--", relative)
    if not entry:
        return b""
    if not entry.startswith(b"100644 blob "):
        raise ValueError(f"{relative}: not a regular Git-tracked projection at HEAD")
    return entry.partition(b"\t")[0].split()[2]


def require_pristine(path: Path, content: bytes | None) -> None:
    """The committed profile proves membership; index and disk must still match HEAD."""
    relative = str(path.relative_to(ROOT))
    staged = git("ls-files", "--stage", "-z", "--", relative)
    # Bootstrap an unborn repository only for missing files without staged work.
    if content is None and not staged and not git("rev-parse", "--revs-only", "HEAD"):
        return
    oid = head_blob(relative)
    expected = b"100644 " + oid + b" 0\t" + os.fsencode(relative) + b"\0" if oid else b""
    if staged != expected:
        raise ValueError("Git index differs from HEAD")
    if content is None:
        return
    if not oid:
        raise ValueError("not a regular Git-tracked projection at HEAD")
    if git("cat-file", "blob", oid.decode()) != content:
        raise ValueError("bytes differ from HEAD (modified or filtered)")
    try:
        profile = head_blob("skills/profiles.json")
        if not profile:
            raise ValueError("missing profile")
        interface = json.loads(git("cat-file", "blob", profile.decode()))
    except ValueError as exc:
        raise ValueError(f"cannot read HEAD skills/profiles.json: {exc}") from exc
    if validate_profile_interface(interface) or "ec-full" not in interface["profiles"]:
        raise ValueError("invalid HEAD skills/profiles.json")
    if path.name == "SKILL.md":
        name = path.parent.name
        if name not in interface["profiles"]["ec-full"]:
            raise ValueError("not in HEAD ec-full")
        if not content.startswith(f"---\nname: {name}\ndescription: ".encode()):
            raise ValueError("missing generated skill header")


def directory(path: Path) -> bool:
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return False
    if not stat.S_ISDIR(mode):
        raise NotADirectoryError(f"{path.relative_to(ROOT)}: expected a directory, not a link or other object")
    return True


def preimage(path: Path, orphan: bool, problems: list[str]) -> bytes | None:
    """Inspect parents before children; never traverse a linked output directory."""
    if directory(OUT_DIR) and path.parent != OUT_DIR:
        directory(path.parent)
    if orphan and any(p != path for p in path.parent.iterdir()):
        names = [str(p.relative_to(ROOT)) for p in sorted(path.parent.rglob("*")) if p != path]
        problems.append("unexpected content: " + ", ".join(names))
    try:
        info = path.lstat()
    except FileNotFoundError:
        if orphan:
            raise ValueError("missing generated SKILL.md") from None
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("not a single regular file")
    if info.st_mode & 0o111:
        raise ValueError("unexpected executable mode")
    return path.read_bytes()


def require_writable(path: Path, before: bytes | None, orphan: bool) -> None:
    if orphan:
        targets = (path.parent, OUT_DIR)  # unlink and rmdir respectively
    elif before is None:
        targets = (next(parent for parent in path.parents if parent.exists()),)
    else:
        targets = (path,)
    for target in targets:
        mode = os.W_OK | (os.X_OK if target != path else 0)
        if not os.access(target, mode):
            raise ValueError(f"{target.relative_to(ROOT)}: not writable")


def inspect_projection(rendered: dict[Path, bytes]) -> tuple[dict[Path, bytes | None], list[str]]:
    """Return old bytes for each change and all conflicts, before any mutation."""
    changes: dict[Path, bytes | None] = {}
    problems = []
    targets = set(rendered)
    if directory(OUT_DIR):
        for entry in OUT_DIR.iterdir():
            if entry.name.startswith(PROJECTION_DIR_PREFIXES):
                targets.add(entry / "SKILL.md")
    for path in sorted(targets):
        orphan = path not in rendered
        try:
            before = preimage(path, orphan, problems)
            if before != rendered.get(path):
                require_writable(path, before, orphan)
                require_pristine(path, before)
                changes[path] = before
        except (OSError, ValueError) as exc:
            prefix = "" if isinstance(exc, NotADirectoryError) else f"{path.relative_to(ROOT)}: "
            problems.append(f"{prefix}{exc}")
    return changes, problems


def generate() -> dict[str, object]:
    rendered, summary = render_projection()
    changes, problems = inspect_projection(rendered)
    if problems:
        raise ValueError("\n".join(problems))
    for path, before in changes.items():
        orphan = path not in rendered
        try:
            require_pristine(path, before)
        except ValueError as exc:
            raise ValueError(f"{path.relative_to(ROOT)}: {exc}") from exc
        # Re-read after the Git probes and immediately before mutation.
        if preimage(path, orphan, problems) != before or problems:
            problems.append(f"{path.relative_to(ROOT)}: changed during generation")
            raise ValueError("; ".join(problems))
        if orphan:
            path.unlink()
            path.parent.rmdir()  # A late arrival must survive, even if cleanup fails.
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb" if before is None else "wb") as stream:
                stream.write(rendered[path])
    remaining, problems = inspect_projection(rendered)
    if remaining or problems:
        details = [str(path.relative_to(ROOT)) for path in remaining] + problems
        raise ValueError("projection changed during generation: " + "; ".join(details))
    return {**summary, "files": list(rendered)}


REMEDY = "Preserve local work separately and resolve the listed conflicts before retrying."


def check(fleet_root: Path | None = None) -> int:
    rendered, summary = render_projection()
    changes, blocked = inspect_projection(rendered)
    problems = [
        f"stale projection: {path.relative_to(ROOT)}" if path in rendered else
        f"orphaned projection: {path.parent.relative_to(ROOT)}" for path in changes
    ]
    problems.extend(f"blocked: {reason}" for reason in blocked)
    if rendered != render_projection()[0]:
        problems.append("nondeterministic projection output")

    interface = json.loads(rendered[OUT_DIR / "profiles.json"])
    warnings: list[str] = []
    if fleet_root is not None:
        fleet_problems, warnings = validate_fleet_references(fleet_root, interface)
        problems.extend(fleet_problems)
    for warning in warnings:
        print(warning, file=sys.stderr)
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        if blocked:
            print(REMEDY, file=sys.stderr)
        return 2
    fleet_note = f"; fleet={fleet_root}" if fleet_root is not None else ""
    print(
        f"engineering-core skill projection is current "
        f"({summary['skills']} skills, {summary['profiles']} profiles{fleet_note})"
    )
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument(
        "--fleet-root",
        type=Path,
        default=Path(os.environ[FLEET_ROOT_ENV]) if os.environ.get(FLEET_ROOT_ENV) else None,
        help=f"validate immediate child agent.json files (or set {FLEET_ROOT_ENV})",
    )
    args = parser.parse_args()
    if args.fleet_root is not None and not args.check:
        parser.error("--fleet-root requires --check")
    try:
        if args.check:
            raise SystemExit(check(args.fleet_root))
        summary = generate()
    except (OSError, ValueError) as exc:
        print(f"projection blocked: {exc}", file=sys.stderr)
        print(REMEDY, file=sys.stderr)
        raise SystemExit(2) from None
    print(
        f"projected {summary['skills']} skills "
        f"({summary['lanes']} lanes, {summary['disciplines']} disciplines) "
        f"and {summary['profiles']} profiles into {OUT_DIR.relative_to(ROOT)}/"
    )


if __name__ == "__main__":
    main()
