"""Compare expanded, rendered skill text and the displayed install command offline."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import stat
import sys
import unicodedata


def read_input(path):
    if any(p.is_symlink() for p in (path, *path.parents)) or not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("Expected a regular file.")
    with path.open("rb") as stream:
        raw = stream.read(2_000_001)
    if len(raw) > 2_000_000 or b"\x00" in raw:
        raise ValueError("Invalid input.")
    return raw.decode("utf-8-sig")


def normalize(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


class Fragment(HTMLParser):
    """Extract ordered headings and prose from isolated rendered HTML fragments."""
    block = set("p div li tr th td table ul ol section br hr pre blockquote article dl dt dd details summary dialog".split())
    headings = set("h1 h2 h3 h4 h5 h6".split())
    unsafe = set("script style template noscript head title iframe object svg nav footer form button".split())

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.titles = []
        self.prose = []
        self.sections = []
        self.heading = None
        self.label = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag in {"details", "dialog"} and "open" not in attributes:
            raise ValueError("Expand the closed section before capturing it.")
        if (tag in self.unsafe or "hidden" in attributes
                or (attributes.get("aria-hidden") or "").lower() == "true"):
            raise ValueError("Use only visible skill content.")
        if tag in self.headings:
            if self.heading is not None:
                raise ValueError("Nested heading.")
            self.heading = tag
            self.label = []
            self.sections.append(normalize("".join(self.prose)))
            self.prose.clear()
        elif tag in self.block:
            self.handle_data(" ")

    def handle_endtag(self, tag):
        if tag in self.headings:
            title = normalize("".join(self.label))
            if self.heading != tag or not title:
                raise ValueError("Invalid heading.")
            self.titles.append((tag, title))
            self.heading = None
            self.prose.append(" ")
        elif tag in self.block:
            self.handle_data(" ")

    def handle_data(self, data):
        if self.heading:
            self.label.append(data)
        else:
            self.prose.append(data)

    def content(self, html):
        self.feed(html)
        self.close()
        self.sections.append(normalize("".join(self.prose)))
        if self.heading or not self.titles or not any(self.sections):
            raise ValueError("Expected headings and body text.")
        return self.titles, self.sections


def check(args):
    files = [args.reference, args.snapshot, args.command_file]
    if args.previous:
        files.append(args.previous)
    content = [read_input(path) for path in files]
    if len({(p.stat().st_dev, p.stat().st_ino) for p in files}) != len(files):
        raise ValueError("Provide independent files.")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]*/[a-zA-Z0-9][a-zA-Z0-9_.-]*", args.repo):
        raise ValueError("Invalid repository.")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", args.skill):
        raise ValueError("Invalid skill name.")
    lines = content[2].splitlines()
    if len(lines) != 1 or not lines[0].strip().removeprefix("$ ").strip():
        raise ValueError("Expected one displayed command.")
    command = lines[0].strip().removeprefix("$ ").strip()
    supported = [f"npx skills add {repo} --skill {args.skill}"
                 for repo in (args.repo, "https://github.com/" + args.repo)]
    target = Fragment().content(content[0])
    actual = Fragment().content(content[1])
    previous = Fragment().content(content[3]) if args.previous else None

    def status(ok):
        return "match" if ok else "mismatch"

    result = {
        "command": status(command in supported),
        "headings": status(actual[0] == target[0]),
        "body": "unverified",
        "preview": "unverified",
    }
    if not args.expanded:
        result["headings"] = "unverified"
        return result, 2
    result["body"] = status(actual[1] == target[1])
    result["preview"] = ("current" if actual == target else
                         "matches_previous" if actual == previous else "different")
    return result, int(actual != target or command not in supported)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="Rendered HTML from the tested revision")
    parser.add_argument("snapshot", type=Path, help="Captured catalog skill body in HTML")
    parser.add_argument("--previous", type=Path, help="Rendered HTML from an earlier revision")
    parser.add_argument("--command-file", type=Path, required=True, help="One displayed command, never run")
    parser.add_argument("--repo", required=True, help="Expected owner/repository")
    parser.add_argument("--skill", required=True, help="Expected skill slug")
    parser.add_argument("--expanded", action="store_true", help="Confirm the entire body was captured")
    args = parser.parse_args()
    try:
        result, code = check(args)
    except (OSError, ValueError, AssertionError, RecursionError):
        print(json.dumps({"preview": "unverified", "reason": "Check inputs and visible HTML fragments."}))
        return 2
    print(json.dumps(result, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
