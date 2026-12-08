"""Project pinned runtime dependencies from the canonical requirements.txt.

The default runtime preserves the original core installation. Add --profile
qday for the optional verifier, or another profile for scoped test environments.
Output goes to stdout so callers can use a disposable build/test requirements
file. All versions and profile memberships live in requirements.txt.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import re
import sys
from typing import Iterable

GROUPS = frozenset({"core", "dev", "reactive", "qday", "cortensor", "flagsmith"})
PROFILES = frozenset({"runtime", "all", *GROUPS})
_PIN = re.compile(
    r"([A-Za-z0-9][A-Za-z0-9._-]*)==([0-9][A-Za-z0-9.!+_-]*)"
    r"\s+# profiles: ([a-z]+(?:,[a-z]+)*)\Z"
)


@dataclass(frozen=True)
class Pin:
    name: str
    version: str
    profiles: frozenset[str]


def parse_manifest(text: str) -> tuple[Pin, ...]:
    pins = []
    names = set()
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = _PIN.fullmatch(line)
        if match is None:
            raise ValueError(f"Expected one exact pin and reviewed profiles at line {number}")
        name = re.sub(r"[-_.]+", "-", match[1]).lower()
        if name in names:
            raise ValueError(f"Duplicate normalized package at line {number}")
        profiles = frozenset(match[3].split(","))
        if not profiles <= GROUPS:
            raise ValueError(f"Unknown dependency profile at line {number}")
        names.add(name)
        pins.append(Pin(name, match[2], profiles))
    if not pins:
        raise ValueError("The canonical manifest contains no pinned packages")
    return tuple(pins)


def project(manifest: Iterable[Pin], profiles: Iterable[str]) -> str:
    selected = frozenset(profiles)
    if not selected or not selected <= PROFILES:
        raise ValueError("Select a reviewed dependency profile")
    groups = GROUPS if "all" in selected else (selected & GROUPS) | {"core"}
    pins = sorted((pin for pin in manifest if pin.profiles & groups), key=lambda pin: pin.name)
    return "".join(f"{pin.name}=={pin.version}\n" for pin in pins)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=sorted(PROFILES), action="append")
    args = parser.parse_args(argv)
    try:
        manifest = parse_manifest((Path(__file__).resolve().parents[1] / "requirements.txt").read_text())
        output = project(manifest, args.profile or ["runtime"])
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
