#!/usr/bin/env bash
# Row 441 (2026-12-30): which sign-in file AGY reads, by whether its environment holds an SSH variable.
#
# Zero tokens: every call is `agy -p "/usage"`, which spends none. Reads no token's content; prints file names only.
# Run it on any host that runs the kernel, and again after every AGY upgrade: the kernel's pin of the sign-in
# (the engine sign-in and quota spec, the amendment of 2026-12-30) rests on what this prints.
#
#   src/captures/row441_agy_sign_in_file_by_session.sh            # prints, and keeps a copy under src/captures/out/
#
# What the pin needs: the line "marker alone" answers SUCCESS and opens the same file as "SSH_CONNECTION, real".
# If "bare" and "marker alone" open the same file, AGY no longer tells the two apart and the pin does nothing.
set -u
agy_program="$( command -v agy )" || { echo "agy is not on PATH"; exit 2; }
marker="kernel-pinned-sign-in"
out_folder="$( cd "$( dirname "$0" )" && pwd )/out"
out_file="$out_folder/row441-agy-sign-in-file-$( "$agy_program" --version 2>/dev/null | head -1 | tr -c 'A-Za-z0-9.\n' '-' )-$( hostname )-$( date +%Y%m%dT%H%M%S ).txt"
trace_file="$( mktemp )"
trap 'rm -f "$trace_file"' EXIT

run_case() {      # $1 = label; the rest = NAME=value pairs added to a bare environment
    local label="$1"; shift
    local answer opened
    if command -v strace >/dev/null; then
        answer="$( env -i HOME="$HOME" PATH="$PATH" USER="${USER:-$( id -un )}" GEMINI_FORCE_FILE_STORAGE=true "$@" timeout 90 strace -f -qq -e trace=openat -o "$trace_file" "$agy_program" -p "/usage" --output-format json 2>&1 | head -c 300 | grep -o 'SUCCESS\|authentication required' | head -1 )"
        opened="$( grep -o '"[^"]*oauth-token[^"]*"' "$trace_file" | sed "s#$HOME#~#" | sort -u | tr '\n' ' ' )"
    else
        answer="$( env -i HOME="$HOME" PATH="$PATH" USER="${USER:-$( id -un )}" GEMINI_FORCE_FILE_STORAGE=true "$@" timeout 90 "$agy_program" -p "/usage" --output-format json 2>&1 | head -c 300 | grep -o 'SUCCESS\|authentication required' | head -1 )"
        opened="(strace is not installed)"
    fi
    printf '%-28s %-24s %s\n' "$label" "${answer:-no answer}" "$opened"
}

{
    echo "row 441 · AGY's sign-in file by session · $( hostname ) · $( date '+%Y-%m-%d %H:%M:%S %Z' ) · agy $( "$agy_program" --version 2>/dev/null | head -1 )"
    echo "token files (size, time, name; contents not read):"
    ls -la --time-style='+%Y-%m-%d %H:%M' "$HOME/.gemini/antigravity-cli/" 2>/dev/null | awk '/oauth-token/ { print "  " $5, $6, $7, $8 }'
    echo
    printf '%-28s %-24s %s\n' "case" "answer" "sign-in files opened"
    run_case "bare"                    ROW441_NOTHING=1
    run_case "SSH_CONNECTION, real"    SSH_CONNECTION="${SSH_CONNECTION:-10.0.0.1 1 10.0.0.2 22}"
    run_case "SSH_CLIENT alone"        SSH_CLIENT="10.0.0.1 1 22"
    run_case "SSH_TTY alone"           SSH_TTY="/dev/pts/0"
    run_case "marker alone"            SSH_CONNECTION="$marker"
} | tee "$out_file"
echo "kept: ${out_file#"$( cd "$( dirname "$0" )/../.." && pwd )/"}"
