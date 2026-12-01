# launch_mode.py
"""The mode word the kernel passes to an engine, and the permission word the engine answers with.

Row 165 of "Outstanding actions", ruled 2026-11-30; its details by row 170, the same day: the permission word is
trimmed before it is compared. Pure functions; the launch renderer and the session task call them. The renderer's
table of admitted modes is built from this file's two tables.

What was measured (AGY 1.5.20, test VM, 2026-11-30, `src/captures/t11_mode_fallback_probe.py`): `--mode auto` is
answered "not available for this account; continuing in the default mode"; `--mode accept-edits` draws no warning;
under `--dangerously-skip-permissions` the opening frame's `init.permission_mode` is `always-proceed` and a persona's
tool calls pass whatever the mode word; without the flag and under the tool permission `strict` the frame says
`strict`, the first tool call is denied, and the turn ends `SUCCESS` with an empty reply.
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
    Ensures: the word that follows `--mode` on that engine's launch line, or None for an engine with no such flag
    Raises:  ValueError for an engine the kernel does not launch, or a mode no manifest may carry
    """
    if engine not in ENGINE_MODE_WORDS:
        raise ValueError( f"unknown engine {engine!r}: get_engine_mode_word knows {', '.join( sorted( ENGINE_MODE_WORDS ) )}" )
    if manifest_mode not in MANIFEST_MODES:
        raise ValueError( f"unknown mode {manifest_mode!r}: a manifest's mode is {', '.join( MANIFEST_MODES )}" )
    return ENGINE_MODE_WORDS[ engine ][ manifest_mode ]


def build_mode_arguments( engine, manifest_mode ):
    """Ensures: the launch line's words for the mode: `[ "--mode", word ]`, or `[]` for an engine with no such flag."""
    word = get_engine_mode_word( engine, manifest_mode )
    return [] if word is None else [ "--mode", word ]


def read_permission_word( opening_frame ):
    """
    Requires: opening_frame is the engine's opening frame as parsed, or anything else
    Ensures:  the text at `init.permission_mode` with the whitespace around it removed, or None when the frame
              carries no such text (no `init`, no such key, a value that is not text, a blank)
    """
    init = opening_frame.get( "init" ) if isinstance( opening_frame, dict ) else None
    word = init.get( "permission_mode" ) if isinstance( init, dict ) else None
    return word.strip() if isinstance( word, str ) and word.strip() != "" else None


def is_refused_for_permission( opening_frame ):
    """
    Ensures: True when the frame names a permission word and it is not UNATTENDED, letter for letter once trimmed:
             the session decides the launch refused on reading it, does not take the frame for an opening frame, and
             ends the process. False when the word is UNATTENDED, and
             False when the frame names none: an engine that says nothing of permissions is not refused for it
    """
    word = read_permission_word( opening_frame )
    return word is not None and word != UNATTENDED


def build_permission_sentence( opening_frame ):
    """
    Requires: is_refused_for_permission( opening_frame )
    Ensures:  the kernel's sentence, which stands where the engine's would in `session.launch_refused` and in the
              line to a manager; one line, no double quote, the word cut at 40 characters
    Raises:   ValueError for a frame that is not refused
    """
    if not is_refused_for_permission( opening_frame ):
        raise ValueError( "a frame that is not refused for its permission word has no such sentence" )
    word = " ".join( read_permission_word( opening_frame ).split() ).replace( '"', "'" )[ :40 ]
    return f"the engine started in permission mode '{word}', not '{UNATTENDED}'"
