#!/usr/bin/env bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")"
export HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
h=$HERMES_HOME
legacy="$h/skills/health/fitness-nutrition"
current="$h/skills/health/suya-fitness-nutrition"
t="$current"
dest="$current"
b="$h/backups"
mode=${1:-check}
[[ "$h" == /* && "$h" != / && -d "$h" ]] || exit 2
for p in "$h/skills" "$h/skills/health" "$t" "$legacy" "$b"; do
  [[ ! -L "$p" ]] || { echo 'Unexpected linked install directory'; exit 2; }
done
exec 9<"$h"
flock -n 9
if [[ -e "$legacy" && -e "$current" ]]; then echo 'Both names exist; review first'; exit 2; fi
if [[ -e "$legacy" ]]; then
  t="$legacy"
  if [[ "$mode" != check && "$mode" != --migrate && "$mode" != rollback ]]; then echo 'Review old skill and use --migrate'; exit 2; fi
elif [[ "$mode" == --migrate ]]; then echo 'No legacy skill'; exit 2
fi
python3 -B - "$current" "$h/user-health" "$b" "$legacy" <<'PY'
import sys
from pathlib import Path
t,r,b,old=map(lambda x: Path(x).resolve(),sys.argv[1:])
for p in [t,b,old]:
    if r==p or r in p.parents or p in r.parents: sys.exit("Archive overlaps install or backup path")
PY
case "$mode" in
 rollback)
   [[ ${2:-} =~ ^fn3-[a-zA-Z0-9]{8}$ ]] || exit 2
   src="$b/$2/previous"
   [[ -f "$b/$2/original-name" ]] || exit 2
   case $(cat "$b/$2/original-name") in
     fitness-nutrition) dest="$legacy";;
     suya-fitness-nutrition) dest="$current";;
     *) exit 2;;
   esac
   [[ ! -L "$b/$2" && ! -L "$src" && -f "$src/SKILL.md" && -d "$t" ]] || exit 2
   ;;
 check|install|--upgrade|--migrate)
   python3 -B -c 'import yaml,sys,zoneinfo;sys.exit(sys.version_info<(3,9))'
   python3 -B -m unittest discover -s tests
   python3 -B scripts/archive.py check
   python3 -B - "$h" "$t" <<'PY'
from pathlib import Path
import re,sys
for f in (Path(sys.argv[1])/'skills').rglob('SKILL.md'):
    if f.parent!=Path(sys.argv[2]) and (f.parent.name in ('fitness-nutrition','suya-fitness-nutrition') or re.search(r"""(?m)^name:[ \t]*['"]?(?:suya-)?fitness-nutrition['"]?[ \t]*$""",f.read_text())):
        sys.exit("Duplicate skill, review first: "+str(f))
PY
   [[ "$mode" != check ]] || exit 0
   if [[ "$mode" == install ]]; then
      [[ ! -e "$t" ]] || { echo 'Use --upgrade'; exit 2; }
   else
      grep -qx "name: ${t##*/}" "$t/SKILL.md"
      if [[ -e "$h/user-health" ]]; then
        state=$(python3 -B scripts/archive.py check)
        if [[ $state != *'"empty_body": true'* ]]; then
            python3 -B scripts/query.py body >/dev/null || { echo 'Review profile before upgrading'; exit 2; }
        fi
      fi
   fi
   ;;
 *) exit 2;;
esac
mkdir -p "$b" "$h/skills/health"
snap=$(mktemp -d "$b/fn3-XXXXXXXX")
echo "Snapshot: ${snap##*/}"
if [[ "$mode" == rollback ]]; then
  cp -a "$src" "$snap/new"
else
  mkdir "$snap/new"
  cp -r LICENSE SKILL.md README.md requirements.txt scripts modules workflows references templates "$snap/new/"
fi
[[ $(stat -c %d "$snap") == $(stat -c %d "$h/skills/health") ]] || exit 2
# Keep trusted installed copies of these extensions, never execute them here.
if [[ "$mode" == --upgrade || "$mode" == --migrate ]]; then
  for rel in scripts/wger_lookup.py scripts/nutrition_search.py references/FORMULAS.md; do
    old="$t/$rel"
    [[ ! -L "$old" && ! -L "${old%/*}" ]] || { echo "Inspect symlink: $rel"; exit 2; }
    [[ -e "$old" ]] || continue
    [[ -s "$old" && -f "$old" ]] || { echo "Inspect invalid extension: $rel"; exit 2; }
    if [[ "$rel" == scripts/wger_lookup.py ]]; then
      hash=$(sha256sum < "$old")
      if [[ ${hash%% *} == 75b4ae3f316c3214563bb0efc761477ad15379c989cdd3cbdf63843506fe9529 ]]; then
        echo "Replace legacy client: $rel"
        continue
      fi
    fi
    cp -p -- "$old" "$snap/new/$rel"
    cmp -- "$old" "$snap/new/$rel"
    echo "Preserve: $rel"
  done
fi
if [[ -d "$t" ]]; then
  echo "${t##*/}" > "$snap/original-name"
  echo "Rollback: bash install.sh rollback ${snap##*/}"
  mv -T "$t" "$snap/previous"
fi
if ! mv -T "$snap/new" "$dest"; then
  if [[ ! -e "$t" && -d "$snap/previous" ]]; then mv -T "$snap/previous" "$t"; fi
  exit 1
fi
echo "Installed: $dest"
