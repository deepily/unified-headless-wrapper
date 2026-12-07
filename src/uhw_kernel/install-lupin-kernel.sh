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
