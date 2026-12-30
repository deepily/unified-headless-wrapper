#!/usr/bin/env bash
# Row 441 (2026-12-30): which sign-in file AGY reads, by whether its environment holds an SSH variable.
#
# Zero tokens: every call is `agy -p "/usage"`, which spends none. Reads no token's content; prints file names only.
# Run it on any host that runs the kernel, and again after every AGY upgrade: the kernel's file-storage variable
# (the engine sign-in and quota spec, the second amendment of 2026-12-30) rests on what this prints.
#
#   src/captures/row441_agy_sign_in_file_by_session.sh            # prints, and keeps a copy under src/captures/out/
#
# What the kernel needs: the line "token variable alone" answers SUCCESS and opens the same file as
# "SSH_CONNECTION, real", which is the file a sign-in at a terminal writes. If it opens another file, or fails,
# AGY has changed how it chooses and the kernel's service no longer reads the terminal's sign-in.
# The line "marker alone" is the remedy ruled first and withdrawn the same day (an SSH variable the kernel would
# have set itself); it is kept as a second way, should the token variable stop being taken.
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
        answer="$( env -i HOME="$HOME" PATH="$PATH" USER="${USER:-$( id -un )}" "$@" timeout 90 strace -f -qq -e trace=openat -o "$trace_file" "$agy_program" -p "/usage" --output-format json 2>&1 | head -c 300 | grep -o 'SUCCESS\|authentication required' | head -1 )"
        opened="$( grep -o '"[^"]*oauth-token[^"]*"' "$trace_file" | sed "s#$HOME#~#" | sort -u | tr '\n' ' ' )"
    else
        answer="$( env -i HOME="$HOME" PATH="$PATH" USER="${USER:-$( id -un )}" "$@" timeout 90 "$agy_program" -p "/usage" --output-format json 2>&1 | head -c 300 | grep -o 'SUCCESS\|authentication required' | head -1 )"
        opened="(strace is not installed)"
    fi
    printf '%-34s %-24s %s\n' "$label" "${answer:-no answer}" "$opened"
}

{
    echo "row 441 · AGY's sign-in file by session · $( hostname ) · $( date '+%Y-%m-%d %H:%M:%S %Z' ) · agy $( "$agy_program" --version 2>/dev/null | head -1 )"
    echo "token files (size, time, name; contents not read):"
    ls -la --time-style='+%Y-%m-%d %H:%M' "$HOME/.gemini/antigravity-cli/" 2>/dev/null | awk '/oauth-token/ { print "  " $5, $6, $7, $8 }'
    echo
    printf '%-34s %-24s %s\n' "case" "answer" "sign-in files opened"
    run_case "bare"                    ROW441_NOTHING=1
    run_case "old variable alone"      GEMINI_FORCE_FILE_STORAGE=true
    run_case "token variable alone"    AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1
    run_case "both variables, as the kernel" GEMINI_FORCE_FILE_STORAGE=true AGY_CLI_FORCE_FILE_TOKEN_STORAGE=1
    run_case "SSH_CONNECTION, real"    SSH_CONNECTION="${SSH_CONNECTION:-10.0.0.1 1 10.0.0.2 22}"
    run_case "SSH_CLIENT alone"        SSH_CLIENT="10.0.0.1 1 22"
    run_case "SSH_TTY alone"           SSH_TTY="/dev/pts/0"
    run_case "marker alone"            SSH_CONNECTION="$marker"
} | tee "$out_file"
echo "kept: ${out_file#"$( cd "$( dirname "$0" )/../.." && pwd )/"}"
