# launch_mode.py
"""
Map manifest modes to engine launch words and check engine permission words.

These pure functions are called by the launch renderer and the session task.
The renderer builds its table of admitted modes from this module's two tables.
Permission words from opening frames are trimmed before comparison.
"""
MANIFEST_MODES = ( "auto", )            # the kernel's word in a manifest: runs unattended, the gate decides (D47)

ENGINE_MODE_WORDS = {                   # the manifest's word, as each engine is given it after `--mode`
    "agy":    { "auto": "accept-edits" },   # ruled 2026-11-30: offered to every account, inert under the flag
    "jetski": { "auto": "auto" },           # unchanged until its host runs the probe
    "claude": { "auto": None },             # no such flag: `--dangerously-skip-permissions` alone (D49)
}

UNATTENDED = "always-proceed"           # the permission word of an engine that asks nobody before a tool call


def get_engine_mode_word( engine, manifest_mode ):
    """
    Return the launch-line mode word for an engine and manifest mode.

    Ensures:
        - Returns the word following `--mode` on the engine's launch line.
        - Returns None for an engine without a `--mode` flag.

    Raises:
        - ValueError when `engine` is not launched by the kernel.
        - ValueError when `manifest_mode` is not a valid manifest mode.
    """
    if engine not in ENGINE_MODE_WORDS:
        raise ValueError( f"unknown engine {engine!r}: get_engine_mode_word knows {', '.join( sorted( ENGINE_MODE_WORDS ) )}" )
    if manifest_mode not in MANIFEST_MODES:
        raise ValueError( f"unknown mode {manifest_mode!r}: a manifest's mode is {', '.join( MANIFEST_MODES )}" )
    return ENGINE_MODE_WORDS[ engine ][ manifest_mode ]


def build_mode_arguments( engine, manifest_mode ):
    """
    Build the launch mode arguments for an engine.

    Ensures:
        - returns `[ "--mode", word ]` when the engine supports a mode flag, or `[]` otherwise

    Raises:
        - nothing
    """
    word = get_engine_mode_word( engine, manifest_mode )
    return [] if word is None else [ "--mode", word ]


def read_permission_word( opening_frame ):
    """
    Extract the stripped `init.permission_mode` text from an opening frame.

    Requires:
        - `opening_frame` is the parsed opening frame dict, or any other value.

    Ensures:
        - Returns the stripped string at `init.permission_mode` when present and non-blank.
        - Returns `None` when `opening_frame` or `init` is not a dict, the key is missing, or the value is not a non-blank string.

    Raises:
        - nothing
    """
    init = opening_frame.get( "init" ) if isinstance( opening_frame, dict ) else None
    word = init.get( "permission_mode" ) if isinstance( init, dict ) else None
    return word.strip() if isinstance( word, str ) and word.strip() != "" else None


def is_refused_for_permission( opening_frame ):
    """
    Report whether an opening frame refuses launch due to its permission word.

    When True, the session treats the launch as refused, rejects the frame, and ends the process. An engine stating no permission word is not refused.

    Ensures:
        - True when the frame names a trimmed permission word not matching `UNATTENDED` letter for letter.
        - False when the permission word matches `UNATTENDED` letter for letter or the frame names none.

    Raises:
        - nothing
    """
    word = read_permission_word( opening_frame )
    return word is not None and word != UNATTENDED


def build_permission_sentence( opening_frame ):
    """
    Build the kernel's refusal sentence for a permission-refused opening frame.

    This sentence stands in for the engine's message in `session.launch_refused` and in the line to a manager.

    Requires:
        - `is_refused_for_permission(opening_frame)` is true.

    Ensures:
        - Returns a single-line sentence containing no double quotes.
        - Collapses whitespace in the permission word and truncates it to 40 characters.

    Raises:
        - ValueError when `opening_frame` is not refused for its permission word.
    """
    if not is_refused_for_permission( opening_frame ):
        raise ValueError( "a frame that is not refused for its permission word has no such sentence" )
    word = " ".join( read_permission_word( opening_frame ).split() ).replace( '"', "'" )[ :40 ]
    return f"the engine started in permission mode '{word}', not '{UNATTENDED}'"
