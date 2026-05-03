#!/usr/bin/env python3
"""Audit a draft bibliography for count, language mix, links, and duplicates."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path


ENTRY_RE = re.compile(r"^\s*(?:\[\d+\]|\d+[\.\)]|（\d+）|\(\d+\))\s*(.+?)\s*$")
DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+\b", re.I)
URL_RE = re.compile(r"https?://\S+", re.I)
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")


@dataclass
class Entry:
    index: int
    raw: str

    @property
    def has_doi(self) -> bool:
        return bool(DOI_RE.search(self.raw))

    @property
    def has_url(self) -> bool:
        return bool(URL_RE.search(self.raw))

    @property
    def has_year(self) -> bool:
        return bool(YEAR_RE.search(self.raw))

    @property
    def cjk_chars(self) -> int:
        return len(CJK_RE.findall(self.raw))

    @property
    def latin_chars(self) -> int:
        return sum(1 for ch in self.raw if "A" <= ch <= "Z" or "a" <= ch <= "z")

    @property
    def likely_foreign(self) -> bool:
        return self.latin_chars >= 30 and self.latin_chars > self.cjk_chars * 2

    @property
    def norm_key(self) -> str:
        text = self.raw.lower()
        text = DOI_RE.sub("", text)
        text = URL_RE.sub("", text)
        text = re.sub(r"\b(?:19|20)\d{2}\b", "", text)
        text = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", text)
        return text[:120]


def parse_entries(text: str) -> list[Entry]:
    entries: list[Entry] = []
    current: list[str] = []
    index = 0

    for line in text.splitlines():
        match = ENTRY_RE.match(line)
        if match:
            if current:
                entries.append(Entry(index=len(entries) + 1, raw=" ".join(current).strip()))
            index += 1
            current = [match.group(1)]
        elif current and line.strip():
            current.append(line.strip())

    if current:
        entries.append(Entry(index=len(entries) + 1, raw=" ".join(current).strip()))

    return entries


def audit(text: str) -> dict:
    entries = parse_entries(text)
    seen: dict[str, int] = {}
    duplicates: list[dict[str, int | str]] = []

    for entry in entries:
        key = entry.norm_key
        if key and key in seen:
            duplicates.append({"first": seen[key], "duplicate": entry.index, "key": key[:80]})
        elif key:
            seen[key] = entry.index

    missing_link = [entry.index for entry in entries if not (entry.has_doi or entry.has_url)]
    missing_year = [entry.index for entry in entries if not entry.has_year]
    foreign = [entry.index for entry in entries if entry.likely_foreign]

    warnings: list[str] = []
    if len(entries) < 20:
        warnings.append("total references below 20")
    if len(foreign) < 5:
        warnings.append("likely foreign-language references below 5")
    if missing_link:
        warnings.append("some entries lack DOI or URL")
    if missing_year:
        warnings.append("some entries lack a detected year")
    if duplicates:
        warnings.append("possible duplicate entries detected")

    return {
        "total": len(entries),
        "likely_foreign_count": len(foreign),
        "likely_chinese_or_mixed_count": len(entries) - len(foreign),
        "entries_missing_doi_or_url": missing_link,
        "entries_missing_year": missing_year,
        "possible_duplicates": duplicates,
        "warnings": warnings,
    }


def run_self_test() -> int:
    sample = """
[1] Han J, Lee S. Performance Improvement of Linux CPU Scheduler Using Policy Gradient Reinforcement Learning for Android Smartphones[J]. IEEE Access, 2020, 8: 11031-11045. https://doi.org/10.1109/ACCESS.2020.2965322
[2] 张三. 安卓系统调度优化研究[J]. 计算机工程, 2024, 50(1): 1-8.
"""
    result = audit(sample)
    if result["total"] != 2 or result["likely_foreign_count"] != 1:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1
    print("self-test passed")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", help="Text/Markdown bibliography path, or '-' for stdin.")
    parser.add_argument("--self-test", action="store_true", help="Run a small built-in test.")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    if not args.path:
        parser.error("provide a bibliography path or '-' for stdin")

    if args.path == "-":
        text = sys.stdin.read()
    else:
        text = Path(args.path).read_text(encoding="utf-8")

    print(json.dumps(audit(text), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
