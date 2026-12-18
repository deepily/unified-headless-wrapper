#!/usr/bin/env bash
# Counts the narrative of 2026-12-18 states (rows 399, 168 and 352, before the convention-kit port). Zero tokens, read-only.
# Usage: src/captures/row168_counts_before_the_convention_kit_port.sh [--check]
#   --check exits 1 when a count differs from the figure the narrative states.
set -u
here="$( cd "$( dirname "${BASH_SOURCE[0]}" )/../.." && pwd )"
kernel="$here/src/uhw_kernel"; gate="$here/src/uhw_trust_gate"; specs="$here/src/rnd/v0.0.1/specs"
pip_scripts="${PIP_ROOT:-/mnt/lupin-data/planning-is-prompting}/workflow/scripts"
guards="memento_record_guard rnd_write_guard worktree_creation_guard"
faults=0
say() { # name, found, stated
    local verdict=ok; [ "$2" = "$3" ] || { verdict="DIFFERS (the narrative states $3)"; faults=$(( faults + 1 )); }
    printf '%-58s %-4s %s\n' "$1" "$2" "$verdict"
}
count_names() { # the count of string keys a module-level tuple or dictionary of control_api.py holds, read without importing it
    python3 - "$kernel/control_api.py" "$1" "${2:-}" <<'PY'
import ast, sys
tree   = ast.parse( open( sys.argv[ 1 ] ).read() )
wanted = sys.argv[ 2 ].split( "," )
keys   = []
for node in tree.body:
    if isinstance( node, ast.Assign ) and isinstance( node.targets[ 0 ], ast.Name ) and node.targets[ 0 ].id in wanted:
        items = node.value.keys if isinstance( node.value, ast.Dict ) else node.value.elts
        keys += [ item.value for item in items ]
print( sum( 1 for key in keys if sys.argv[ 3 ] in key ) )
PY
}
say "allow_launch: call sites outside tests"            "$( grep -rn '\.allow_launch(' --include=*.py "$kernel" | grep -vc '/tests/' )" 0
say "allow_launch: call sites in tests"                 "$( grep -rn '\.allow_launch(' --include=*.py "$kernel/tests" | wc -l | tr -d ' ' )" 9
say "list_holds_to_lift: modules outside tests naming it" "$( grep -rl 'list_holds_to_lift' --include=*.py "$kernel" | grep -vc '/tests/' )" 0
say "persona patch: top-level keys (PATCHABLE)"         "$( count_names PATCHABLE )" 3
say "persona patch: settings keys (SETTINGS)"           "$( count_names SETTINGS )" 6
say "persona patch: keys that name the model"           "$( count_names PATCHABLE,SETTINGS model )" 0
found=0; for guard in $guards; do [ -f "$pip_scripts/$guard.py" ] && found=$(( found + 1 )); done
say "the three guards: scripts present in PiP"          "$found" 3
say "the three guards: kernel modules naming one"       "$( grep -rlE 'memento_record_guard|rnd_write_guard|worktree_creation_guard' --include=*.py "$kernel" 2>/dev/null | wc -l | tr -d ' ' )" 0
say "the three guards: trust-gate modules naming one"   "$( grep -rlE 'memento_record_guard|rnd_write_guard|worktree_creation_guard' --include=*.py "$gate" 2>/dev/null | wc -l | tr -d ' ' )" 0
say "Bootstrap tests in the persona bootstrap spec"     "$( grep -c '^| Bootstrap-[0-9]' "$specs/2026.11.06-t18-persona-bootstrap-spec.md" )" 7
say "Convention tests in the convention parity spec"    "$( grep -c '^| Convention-[0-9]' "$specs/2026.11.06-t37-convention-parity-spec.md" )" 9
say "bootstrap modules already in the kernel (of 3)"    "$( ls "$kernel"/provision.py "$kernel"/first_turn.py "$kernel"/respin.py 2>/dev/null | wc -l | tr -d ' ' )" 0
[ "${1:-}" = "--check" ] && [ "$faults" -gt 0 ] && exit 1
exit 0
