#!/usr/bin/env python3

from pathlib import Path
import sys


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected exactly one match, found {count}")
    return text.replace(old, new, 1)


def patch_formatter(app_root: Path) -> None:
    path = app_root / "lazylibrarian" / "formatter.py"
    source = path.read_text(encoding="utf-8")

    old = """    else:  # replace with specified char (use '_' for goodreads author names)\n        stripped = stripped.encode('ASCII', 'replace')  # replaces with '?'\n        if not isinstance(only_ascii, bool):\n            stripped = stripped.replace(b'?', make_bytestr(str(only_ascii)[0]))\n"""
    new = """    else:\n        if only_ascii is False:\n            # Preserve Unicode while recomposing characters split by NFKD normalization.\n            stripped = unicodedata.normalize('NFC', stripped).encode('utf-8')\n        else:\n            # Non-boolean values select the replacement character.\n            stripped = stripped.encode('ASCII', 'replace')\n            stripped = stripped.replace(b'?', make_bytestr(str(only_ascii)[0]))\n"""
    source = replace_once(source, old, new, "formatter unicode patch")

    old = """            if ((ch == '\\xC2') | (ch == '\\xC3')) & ((chx >= '\\xA0') & (chx <= '\\xFF')):\n                return name, 'UTF-8'\n"""
    new = """            if ((ch == '\\xC2') | (ch == '\\xC3')) & ((chx >= '\\x80') & (chx <= '\\xBF')):\n                return name, 'UTF-8'\n"""
    source = replace_once(source, old, new, "UTF-8 continuation-byte detection patch")

    compile(source, str(path), "exec")
    path.write_text(source, encoding="utf-8")


def patch_providers(app_root: Path) -> None:
    path = app_root / "lazylibrarian" / "providers.py"
    source = path.read_text(encoding="utf-8")

    old = "    if search_type in [\"book\", \"shortbook\", 'titlebook']:\n"
    new = "    if search_type in [\"book\", \"shortbook\"]:\n"

    source = replace_once(source, old, new, "title-only generic search patch")
    compile(source, str(path), "exec")
    path.write_text(source, encoding="utf-8")


def patch_searchbook(app_root: Path) -> None:
    path = app_root / "lazylibrarian" / "searchbook.py"
    source = path.read_text(encoding="utf-8")

    anchor = """            if matches:\n                try:\n"""
    alias_fallback = """                # As a final fallback, try alternate titles stored as \"Title - Localized title\".\n                if not matches and searchtype == 'book' and CONFIG.use_nzb() and ' - ' in book['bookName']:\n                    aliases = [part.strip() for part in book['bookName'].split(' - ') if part.strip()]\n                    for alias in reversed(aliases):\n                        if len(alias) < 4:\n                            continue\n\n                        alias_book = dict(book)\n                        alias_book['bookName'] = alias\n                        alias_book['searchterm'] = f\"{book['authorName']} {alias}\".strip()\n\n                        logger.debug(f\"Trying alternate title search for {book['library']}: {alias}\")\n                        resultlist, nprov = iterate_over_znab_sites(alias_book, 'titlebook')\n                        if not nprov:\n                            warn_mode('nzb')\n                            break\n                        if not resultlist:\n                            continue\n\n                        match = find_best_result(resultlist, alias_book, 'titlebook', 'nzb')\n                        if good_enough(match):\n                            logger.info(\n                                f\"Found NZB alternate-title result: {round(match[0], 2)}%, \"\n                                f\"{match[1]['NZBprov']} priority {match[3]}\")\n                            matches.append(match)\n                            break\n\n"""

    source = replace_once(source, anchor, alias_fallback + anchor, "alternate title fallback patch")
    compile(source, str(path), "exec")
    path.write_text(source, encoding="utf-8")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_lazylibrarian_fixes.py <app-root>")

    app_root = Path(sys.argv[1])
    patch_formatter(app_root)
    patch_providers(app_root)
    patch_searchbook(app_root)
    print("Applied LazyLibrarian Unicode and alternate-title search fixes")


if __name__ == "__main__":
    main()
