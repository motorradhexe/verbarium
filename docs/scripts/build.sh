#!/usr/bin/env sh
# Builds both language versions into site/: English at the root, German
# under site/de. English first — its build empties site/.
#   pip install -r docs/requirements.txt && sh docs/scripts/build.sh
set -eu
cd "$(dirname "$0")/../.."
python docs/scripts/check_translations.py
mkdocs build --strict -f mkdocs.yml
mkdocs build --strict -f mkdocs.de.yml
