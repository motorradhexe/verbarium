"""Every documentation page exists in both languages.

A page added in one language only would otherwise just be missing from the
other site; MkDocs cannot notice, since each language is its own build.
"""

import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1]
LANGUAGES = ("en", "de")


def pages(language: str) -> set[str]:
    root = DOCS / language
    return {str(path.relative_to(root)) for path in root.rglob("*") if path.is_file()}


def main() -> int:
    found = {language: pages(language) for language in LANGUAGES}
    everything = set().union(*found.values())
    problems = [
        f"{language}: missing {page}"
        for language in LANGUAGES
        for page in sorted(everything - found[language])
    ]
    for problem in problems:
        print(problem, file=sys.stderr)
    if not problems:
        print(f"{len(everything)} files present in {', '.join(LANGUAGES)}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
