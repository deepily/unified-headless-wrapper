"""
Read and validate lupin's root and launch variables before loading settings.

The kernel reads `LUPIN_ROOT` and `LUPIN_CONFIG_MGR_CLI_ARGS` at startup, before
constructing its settings reader. `LUPIN_ROOT` locates lupin's checkout, settings
files, persona documents, and the tool server's interpreter and import path. Unset
or invalid values raise `ConfigurationError` immediately instead of falling back
to lupin's `/var/lupin` container default. Launch words are validated as held so
missing or empty assignments report clear errors before the reader runs. This
module depends only on `ConfigurationError`.
"""
import os

from uhw_kernel.config.configuration_tables import ConfigurationError

ROOT_VARIABLE   = "LUPIN_ROOT"
LAUNCH_VARIABLE = "LUPIN_CONFIG_MGR_CLI_ARGS"
LAUNCH_WORDS    = ( "config_path", "splainer_path", "config_block_id" )
DEFAULT_BLOCK   = "Lupin:+Testing"                                   # the block the installer writes for the destructive-test server
DEFAULT_LAUNCH  = f"config_path=/src/conf/lupin-app.ini splainer_path=/src/conf/lupin-app-splainer.ini config_block_id={DEFAULT_BLOCK}"   # the unit's value, filled: a person's watch has no unit (Rick, 2026-12-07)
UNIT_LINES      = { ROOT_VARIABLE: f"Environment={ROOT_VARIABLE}=…", LAUNCH_VARIABLE: f"Environment=\"{LAUNCH_VARIABLE}=…\"" }

def read_lupin_root( environment, is_folder=os.path.isdir ):
    """
    Read and validate the lupin checkout root path from the environment.

    Leading and trailing spaces are kept to match lupin's own reader. A leading space fails the absolute path check, and a trailing space fails the folder check.

    Requires:
        - environment maps variable names to their values, such as os.environ at kernel start.

    Ensures:
        - Returns the absolute path to lupin's checkout without a trailing slash, or "/" for root.

    Raises:
        - ConfigurationError with the variable name as its key when the variable is unset or blank.
        - ConfigurationError when the value is not an absolute path or does not name an existing folder.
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
    Read the three required words from the launch environment variable.

    Extra words are lupin's overrides and are left to the reader. No file or block is inspected here.

    Requires:
        - `environment` maps variable names to their values.

    Ensures:
        - Returns the launch variable's three words by name, each as held.
        - Preserves `+` for spaces in `config_block_id`.

    Raises:
        - `ConfigurationError` keyed by the variable's name when unset or blank.
        - `ConfigurationError` when any required word is missing or empty after `=`.
        - Reports a missing word before an empty one.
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
    Decode the lupin settings block name from launch words.

    The decoded name matches lupin's settings file format, such as `Lupin: Testing`, for the `kernel.started` field `settings_block`. The reader decodes the plus sign the same way.

    Requires:
        - `words` is the mapping returned by `read_launch_words`.

    Ensures:
        - Returns `words["config_block_id"]` with every `+` replaced by a space.

    Raises:
        - nothing
    """
    return words[ "config_block_id" ].replace( "+", " " )

def build_launch_refusal_text( error ):
    """
    Build the operator message shown when kernel launch is refused.

    A variable has no splainer line, so the message names where it is set instead.
    It formats the location as the service unit line or the shell.

    Requires:
        - `error` has `key` and `reason` attributes, with `error.key` in `UNIT_LINES`.

    Ensures:
        - Returns a two-line string with the key, reason, and where to set the variable.

    Raises:
        - KeyError when `error.key` is not in `UNIT_LINES`.
    """
    return f"{error.key}: {error.reason}\nSet it where the kernel is launched: the service unit's `{UNIT_LINES[ error.key ]}` line, or the shell."
