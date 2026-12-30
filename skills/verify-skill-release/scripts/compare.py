"""Compare two individual skill directories without following symlinks."""
import argparse
import hashlib
import json
from pathlib import Path
import stat
import sys


def inventory(root, identities=None):
    root = Path(root)
    if any(p.is_symlink() for p in (root, *root.parents)) or not root.is_dir():
        raise ValueError("Provide a real directory without symbolic links.")
    result = {}
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            info = path.lstat()
            mode = info.st_mode
            if stat.S_ISDIR(mode):
                pending.append(path)
            elif stat.S_ISREG(mode):
                if identities is not None:
                    identities.add((info.st_dev, info.st_ino))
                digest = hashlib.sha256()
                with path.open("rb") as stream:
                    for part in iter(lambda: stream.read(65536), b""):
                        digest.update(part)
                result[path.relative_to(root).as_posix()] = digest.digest()
            else:
                raise ValueError("Symbolic links and special files are unsupported.")
    return result


def compare(source, installed):
    source_ids, installed_ids = set(), set()
    expected = inventory(source, source_ids)
    if "SKILL.md" not in expected:
        raise ValueError("The reference directory must contain SKILL.md.")
    actual = inventory(installed, installed_ids)
    if Path(source).samefile(installed) or not source_ids.isdisjoint(installed_ids):
        raise ValueError("Provide two independent copies.")
    return {
        "expected_files": len(expected),
        "missing": sorted(expected.keys() - actual.keys()),
        "extra": sorted(actual.keys() - expected.keys()),
        "changed": sorted(k for k in expected.keys() & actual.keys() if expected[k] != actual[k]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference")
    parser.add_argument("installed")
    args = parser.parse_args()
    try:
        result = compare(args.reference, args.installed)
    except (OSError, ValueError):
        print("Comparison incomplete. Check the reference SKILL.md, distinct paths, links and access.", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return int(any(result[k] for k in ("missing", "extra", "changed")))


if __name__ == "__main__":
    sys.exit(main())
