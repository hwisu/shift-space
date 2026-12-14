"""Command-line interface. Never edits its inputs."""

import argparse
import json
import sys
from pathlib import Path

from .checker import Checker


def reading(s):
    name, sep, hangul = s.partition("=")
    if not sep or not name or not hangul:
        raise argparse.ArgumentTypeError("use TOKEN=한글발음")
    return name, hangul


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="shift-space", description="Offline Korean and English proofreading"
    )
    p.add_argument("files", nargs="*", help="UTF-8 files, or - for stdin")
    p.add_argument("--lang", choices=["en", "ko", "both"], default="both")
    p.add_argument("--noun", action="append", default=[], help="Additional Korean noun")
    p.add_argument("--ignore", action="append", default=[], help="Accepted spelling")
    p.add_argument("--reading", type=reading, action="append", default=[], metavar="TOKEN=한글발음")
    p.add_argument("--json", action="store_true", help="Emit a JSON array")
    p.add_argument("--fail-on-findings", action="store_true", help="Exit 1 if any issues are found")
    args = p.parse_args(argv)
    if args.files.count("-") > 1:
        p.error("stdin can only be read once")
    if args.reading and args.lang != "both":
        p.error("--reading requires --lang both")
    try:
        checker = Checker(args.lang, nouns=args.noun, ignore=args.ignore, readings=dict(args.reading))
        output = []
        for path in args.files or ["-"]:
            data = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8-sig")
            lines = data.splitlines()
            vocab = checker.document_vocabulary(lines)
            for index, text in enumerate(lines):
                hits = checker.find(text, vocabulary=vocab)
                if index + 1 < len(lines):
                    for item in checker.find_boundary(text, lines[index + 1], vocabulary=vocab):
                        if not hits or hits[-1]["offset"] + len(hits[-1]["before"]) <= item["offset"]:
                            hits.append(item)
                output.extend(dict(path=path, line=index + 1, **hit) for hit in hits)
    except (ValueError, OSError) as error:
        p.error(str(error))
    if args.json:
        print(json.dumps(output, ensure_ascii=False, indent=2))
    else:
        for item in output:
            label = "{path}:{line}:{offset} [{rule}] {before}".format(**item)
            if not item.get("review_only"):
                label += " → " + item["after"]
            print(label + "  " + item["message"])
    return int(args.fail_on_findings and bool(output))
