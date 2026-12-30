#!/usr/bin/env bash
# One-time installer for the Lupin kernel's systemd user unit (kernel lifecycle spec, Section 2 and its amendments of
# 2026-11-29, rows 150 to 160), modelled on lupin's install-bounce-watcher.sh.
#
# Renders ~/.config/systemd/user/lupin-kernel.service from lupin-kernel.service next to this file, replacing four
# placeholders, runs `loginctl enable-linger` and `systemctl --user daemon-reload`. It NEVER enables or starts the unit:
# that is asked for separately (the arbiter unit's rule).
#
# The settings block is required and has no default: no host is assumed to be a test or a production host. It is given
# as lupin's settings file writes it, and checked against that file; the plus sign for each space is written here.
#
# USAGE:
#   LUPIN_ROOT=/path/to/lupin ./install-lupin-kernel.sh "Lupin: Testing" [python]
#   python is the interpreter the unit runs. Default: the active virtual environment's (VIRTUAL_ENV), else the first python3
#   on the path. The unit's WorkingDirectory is the folder holding the package.
#
# The host is checked for the box too (row 439): `bwrap` with `--as-pid-1` and `env` with `--ignore-signal`, both as found on the unit's search
# path, and no name of the box's hidden list a symbolic link (the list is the trust gate's, asked through box_host_check.py). Every one of these
# that fails is named, one `ERROR:` line each, and nothing is written.
#
# Requires: LUPIN_ROOT set; $1 = the block's name; optional $2 = the interpreter that imports the kernel. That interpreter must
#           import `fastapi` and `websockets` (requirements.txt; the row 217 amendment wants websockets "in the interpreter the
#           unit runs"), or the install is refused in one sentence before anything is written.
# Ensures : on success the unit is rendered and daemon-reload run, nothing enabled or started; on any refusal one line on
#           standard error, exit 1, and no unit written.

set -euo pipefail

HERE="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
# shellcheck source=settings_block.sh
source "${HERE}/settings_block.sh"

TEMPLATE="${HERE}/lupin-kernel.service"
UNIT_NAME="lupin-kernel.service"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
UNIT="${UNIT_DIR}/${UNIT_NAME}"

# One sentence on standard error and a failure when the interpreter cannot import a package the kernel needs, or holds a websockets
# older than 15.0.1 (row 217). The probe is run from `/`, so that a file named for a package in the operator's folder is never imported,
# and never run, by the check; `-E` drops the PYTHON* variables and leaves the user site, which the unit's interpreter uses too.
check_interpreter() {
    local python="$1" module
    for module in fastapi websockets; do
        if ! ( cd / && "${python}" -E -c "import ${module}" ) >/dev/null 2>&1; then
            echo "ERROR: ${python} cannot import ${module}: install requirements.txt into it, or give the interpreter that has them as the second argument" >&2
            return 1
        fi
    done
    if ! ( cd / && "${python}" -E -c 'import re, sys, websockets; sys.exit( 0 if tuple( int( part ) for part in re.findall( r"[0-9]+", websockets.__version__ )[ :3 ] ) >= ( 15, 0, 1 ) else 1 )' ) >/dev/null 2>&1; then
        echo "ERROR: ${python} holds a websockets older than 15.0.1: install requirements.txt into it, or give the interpreter that has it as the second argument" >&2
        return 1
    fi
}

# The engines the kernel runs by their bare names, looked for on the unit's own search path (kernel lifecycle spec, amendment of 2026-12-07,
# row 284 item 1). The folders are read from the template's `Environment=PATH=` line, with systemd's `%h` read as the home given, so the line
# in the template is their one source.
UNIT_ENGINES=( agy jetski claude )

# Requires: $1 = the account's home. Ensures: prints the folders of the template's `Environment=PATH=` line, one per line, `%h` replaced by $1;
# prints nothing when the template holds no such line.
read_unit_path_folders() {
    local home="$1" line
    line="$( grep -m 1 '^Environment=PATH=' "${TEMPLATE}" || true )"
    [ -n "${line}" ] || return 0
    printf '%s\n' "${line#Environment=PATH=}" | tr ':' '\n' | sed -e "s#%h#${home}#g"
}

# Requires: $1 = the account's home; $2.. = the folders to search, when given (a test's); else the template's own.
# Ensures: prints, one per line and in the order agy, jetski, claude, each engine found as an executable file in one of the folders.
find_engines_on_unit_path() {
    local home="$1" engine folder
    shift
    local folders=( "$@" )
    [ "${#folders[@]}" -gt 0 ] || mapfile -t folders < <( read_unit_path_folders "${home}" )
    for engine in "${UNIT_ENGINES[@]}"; do
        for folder in "${folders[@]}"; do
            if [ -f "${folder}/${engine}" ] && [ -x "${folder}/${engine}" ]; then echo "${engine}"; break; fi
        done
    done
}

# Requires: $1 = the engines found, as `find_engines_on_unit_path` prints them. Ensures: prints nothing when one was found, else the installer's
# one warning line; the install goes on either way, since an engine may be installed after the kernel.
build_install_warning() {
    [ -n "$1" ] && return 0
    echo "warning: no engine (agy, jetski, claude) is on the unit's search path (~/.local/bin, /usr/local/bin, /usr/bin, /bin); the kernel will read the sign-in as lapsed until one is."
}

# Requires: $1 = a search path, colon-separated. Ensures: fails with one `ERROR:` line when it holds no `bwrap`, or when that `bwrap` cannot run with
# the box frame's two options (detail 317); the line carries bwrap's own last words.
check_box_bwrap() {
    local search_path="$1" program said
    program="$( PATH="${search_path}" command -v bwrap || true )"
    if [ -z "${program}" ]; then
        echo "ERROR: bwrap is not on the unit's search path (${search_path}): install bubblewrap, which the box needs" >&2
        return 1
    fi
    if ! said="$( PATH="${search_path}" "${program}" --unshare-pid --as-pid-1 --ro-bind / / -- true 2>&1 )"; then
        echo "ERROR: ${program} cannot run with --as-pid-1, which the box needs: ${said##*$'\n'}" >&2
        return 1
    fi
}

# Requires: $1 = a search path, colon-separated. Ensures: fails with one `ERROR:` line when the `env` on it cannot run with `--ignore-signal` (detail 317).
check_box_env() {
    local search_path="$1" said
    if ! said="$( PATH="${search_path}" env --ignore-signal=INT,TERM true 2>&1 )"; then
        echo "ERROR: env on the unit's search path (${search_path}) does not accept --ignore-signal, which the box needs: ${said##*$'\n'}" >&2
        return 1
    fi
}

# Requires: $1 = the unit's interpreter; $2 = the folder holding the packages; $3 = lupin's checkout; $4 = the settings block; $5 = the account's home.
# Ensures: fails with one `ERROR:` line when a name of the box's hidden list is a link, naming each, or when that cannot be asked. Run from `/`
# with `-E`, as `check_interpreter` probes, and with `-B`, so that no bytecode is written into the source tree. The module's own failure ends
# with status 3 and words itself; any other end is a check that could not be made.
check_hidden_names() {
    local python="$1" source_dir="$2" said status=0
    said="$( cd / && "${python}" -B -E -c 'import runpy, sys; sys.path.insert( 0, sys.argv.pop( 1 ) ); runpy.run_module( "uhw_kernel.box_host_check", run_name="__main__" )' \
                "${source_dir}" "$3" "$4" "$5" 2>&1 >/dev/null )" || status=$?
    [ "${status}" -ne 0 ] || return 0
    said="${said##*$'\n'}"
    [ "${status}" -eq 3 ] || said="cannot check the box's hidden names, the probe ended with status ${status}: ${said:-it said nothing}"
    echo "ERROR: ${said}" >&2
    return 1
}

# Requires: as `check_hidden_names`. Ensures: runs the three checks of the host for the box, all of them, and fails when any did.
check_box_host() {
    local search_path failed=0
    search_path="$( read_unit_path_folders "$5" | paste -sd: - )"
    check_box_bwrap "${search_path}" || failed=1
    check_box_env "${search_path}" || failed=1
    check_hidden_names "$@" || failed=1
    return "${failed}"
}

main() {
    if [ -z "${LUPIN_ROOT:-}" ]; then
        echo "ERROR: LUPIN_ROOT is not set — export LUPIN_ROOT=/path/to/lupin" >&2
        return 1
    fi
    [ -f "${TEMPLATE}" ] || { echo "ERROR: template not found: ${TEMPLATE}" >&2; return 1; }
    local block_word python source_dir rendered
    block_word="$( build_settings_block_word "${1:-}" "${LUPIN_ROOT}" )" || return 1
    python="${2:-}"
    [ -n "${python}" ] || { [ -n "${VIRTUAL_ENV:-}" ] && python="${VIRTUAL_ENV}/bin/python"; }
    [ -n "${python}" ] || python="$( command -v python3 || true )"
    [ -n "${python}" ] || { echo "ERROR: no python3 found; give the interpreter as the second argument" >&2; return 1; }
    check_interpreter "${python}" || return 1
    source_dir="$( dirname "${HERE}" )"
    check_box_host "${python}" "${source_dir}" "${LUPIN_ROOT}" "$1" "${HOME}" || return 1

    rendered="$( sed -e "s#__LUPIN_ROOT__#${LUPIN_ROOT}#g" -e "s#__SETTINGS_BLOCK__#${block_word}#g" \
                     -e "s#__KERNEL_SOURCE__#${source_dir}#g" -e "s#__PYTHON__#${python}#g" "${TEMPLATE}" )"
    # A leftover placeholder would give systemd a unit it cannot run: refuse before anything is written. Only the four names this script
    # fills are looked for: a pattern for any `__X__` refused a good install whose path held a run of underscores (row 05efe419).
    if printf '%s\n' "${rendered}" | grep -q -e '__LUPIN_ROOT__' -e '__SETTINGS_BLOCK__' -e '__KERNEL_SOURCE__' -e '__PYTHON__'; then
        echo "ERROR: placeholder substitution failed — the rendered unit still holds a placeholder" >&2
        return 1
    fi
    mkdir -p "${UNIT_DIR}"
    printf '%s\n' "${rendered}" > "${UNIT}"
    local warning
    warning="$( build_install_warning "$( find_engines_on_unit_path "${HOME}" )" )"
    [ -z "${warning}" ] || echo "${warning}" >&2

    systemctl --user daemon-reload
    if command -v loginctl >/dev/null 2>&1; then
        loginctl enable-linger "${USER}" || \
            echo "WARNING: could not enable lingering — run 'sudo loginctl enable-linger ${USER}' so the kernel starts at boot." >&2
    fi
    echo "Installed (not enabled, not started): ${UNIT_NAME}"
    echo "  start:  systemctl --user enable --now ${UNIT_NAME}"
    echo "  logs:   journalctl --user -u ${UNIT_NAME} -f"
}

# Run main only when executed, so a test can source the file.
if [ "${BASH_SOURCE[0]}" = "${0}" ]; then
    main "$@"
fi
