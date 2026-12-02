# install-lupin-kernel.sh: the word that fills __SETTINGS_BLOCK__ (row 157, ruling 5; row 160, rulings 4 to 6).
# Requires: $1 = the block's name as lupin's settings file writes it ("Lupin: Testing"); $2 = lupin's root
# Ensures : prints the name with a plus sign for each space and returns 0; returns 1 with one line on standard
#           error when the root holds no settings file, when no name is given, or when the settings file holds
#           no such block (its whole header line is matched, so half a name is refused). No default.
build_settings_block_word() {
    local block="$1" settings="$2/src/conf/lupin-app.ini"
    if [ ! -f "${settings}" ]; then
        echo "ERROR: settings file not found: ${settings}" >&2
        return 1
    fi
    if [ -z "${block}" ]; then
        echo "ERROR: no settings block given: name one as ${settings} writes it, for example \"Lupin: Testing\"" >&2
        return 1
    fi
    if ! grep -Fxq "[${block}]" "${settings}"; then
        echo "ERROR: ${settings} holds no block [${block}]" >&2
        return 1
    fi
    printf '%s' "${block// /+}"
}
