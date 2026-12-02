"""Where lupin's checkout is on this host, and which of its settings files the kernel reads: two variables, read
by the kernel before it builds its settings reader.

Ruled 2026-11-29 (row 150, ruling 7): the setting `kernel lupin root` is withdrawn. The root is stated once, by
the variable every part of lupin already reads (`cosa.utils.util.get_project_root`), which the kernel's service
unit sets. The reader finds lupin's two settings files under it; a persona's documents (io/tmp, io/write-ups) and
the tool server's interpreter and import path come from the same value.

Ruled 2026-11-29 (row 154): the root is taken as the variable holds it, since the reader's own answer for the
root is the variable as held; a value the reader could not use is refused here. The launch variable, lupin's own,
is read here first, so a start without it, or with one word of its three (an unquoted line of a service unit), is
refused in the kernel's words and not in a `KeyError`.

Ruled 2026-11-29 (row 157): a word with nothing after its `=` is refused in a reason of its own, since the word
is on the line and the cure is not the cure for a missing one (lupin's preflight keeps the two apart for the same
reason). The block's name, as lupin's settings file writes it, goes into the kernel's start record.

Lupin's own function answers `/var/lupin` when the root's variable is unset, which is right inside lupin's
container and wrong for a kernel on a host. The kernel refuses to start instead, so that answer is never reached.

Dependency-free but for the error every kernel setting is refused with.
"""
import os

from uhw_kernel.config.configuration_tables import ConfigurationError

ROOT_VARIABLE   = "LUPIN_ROOT"
LAUNCH_VARIABLE = "LUPIN_CONFIG_MGR_CLI_ARGS"
LAUNCH_WORDS    = ( "config_path", "splainer_path", "config_block_id" )
UNIT_LINES      = { ROOT_VARIABLE: f"Environment={ROOT_VARIABLE}=…", LAUNCH_VARIABLE: f"Environment=\"{LAUNCH_VARIABLE}=…\"" }

def read_lupin_root( environment, is_folder=os.path.isdir ):
    """
    Requires: environment maps variable names to their values (`os.environ` at the kernel's start)
    Ensures : the full path of lupin's checkout, as the variable holds it, without a closing slash
    Raises  : ConfigurationError, its key the variable's name, when the variable is unset, blank, not a full
              path, or names no folder. No space is dropped: a space before the value makes it no full path, a
              space after it no folder, as it would for lupin's own reader
    """
    if ROOT_VARIABLE not in environment:
        raise ConfigurationError( ROOT_VARIABLE, "missing: the variable is required" )
    root = environment[ ROOT_VARIABLE ]
    if root.strip() == "":
        raise ConfigurationError( ROOT_VARIABLE, "blank: the variable is required" )
    if not os.path.isabs( root ):
        raise ConfigurationError( ROOT_VARIABLE, f"not a full path: {root!r}" )
    if not is_folder( root ):
        raise ConfigurationError( ROOT_VARIABLE, f"not a folder on this host: {root!r}" )
    return root.rstrip( "/" ) or "/"

def read_launch_words( environment ):
    """
    Requires: environment maps variable names to their values
    Ensures : the launch variable's three words by name, each as held (`config_block_id` still with `+` for its
              space). Words beyond the three are lupin's overrides and are left to the reader
    Raises  : ConfigurationError, its key the variable's name, when the variable is unset, blank, lacks one of
              its three words, or holds one with nothing after its `=`. A missing word is reported before an
              empty one. No file and no block is looked at: the reader refuses those, by path and by name
    """
    if LAUNCH_VARIABLE not in environment:
        raise ConfigurationError( LAUNCH_VARIABLE, "missing: the variable is required" )
    value = environment[ LAUNCH_VARIABLE ]
    if value.strip() == "":
        raise ConfigurationError( LAUNCH_VARIABLE, "blank: the variable is required" )
    held  = dict( word.split( "=", 1 ) for word in value.split( " " ) if "=" in word )     # lupin splits on one space; of a word written twice the last counts
    words = { name: held[ name ] for name in LAUNCH_WORDS if name in held }
    for name in LAUNCH_WORDS:
        if name not in words:
            raise ConfigurationError( LAUNCH_VARIABLE, f"no word `{name}=`: the variable holds {len( words )} of its {len( LAUNCH_WORDS )} words (in a service unit the whole assignment is written in quotes)" )
    for name in LAUNCH_WORDS:
        if words[ name ] == "":
            raise ConfigurationError( LAUNCH_VARIABLE, f"empty word `{name}=`: nothing follows its `=`" )
    return words

def get_settings_block( words ):
    """
    Requires: words is what `read_launch_words` returned
    Ensures : the block's name as lupin's settings file writes it (`Lupin: Testing`), for `kernel.started`'s
              field `settings_block`. The reader decodes the plus sign the same way
    """
    return words[ "config_block_id" ].replace( "+", " " )

def build_launch_refusal_text( error ):
    """Ensures: what the operator reads at a refused start. A variable has no splainer line, so the sentence says
    where the variable is set instead, in the form the unit's line takes."""
    return f"{error.key}: {error.reason}\nSet it where the kernel is launched: the service unit's `{UNIT_LINES[ error.key ]}` line, or the shell."
