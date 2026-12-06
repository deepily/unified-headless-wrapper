"""
Stand-in for the four `cosa.utils.util` calls made by the copied ConfigurationManager.

The copied `configuration_manager.py` stays verbatim and runs `import cosa.utils.util as du`. This package registers the module in `sys.modules` under that name before importing the copy. No `cosa` folder is needed, and the copied file stays untouched. The function names match lupin's own because the copy calls them by those names. Both this module and the copy are removed when moving into lupin.
"""

import os
import sys
import types

REGISTERED_NAME = "cosa.utils.util"
ENVIRONMENT_VARIABLE = "LUPIN_ROOT"


def get_project_root():
    """
    Return the project root from `LUPIN_ROOT` or the default fallback path.

    Mirrors lupin's own helper. The kernel validates `LUPIN_ROOT` via `read_lupin_root` before building its reader, so the kernel never reaches the fallback.

    Ensures:
        - returns the value of `LUPIN_ROOT` when set in the environment
        - prints a warning and returns `"/var/lupin"` when `LUPIN_ROOT` is unset

    Raises:
        - nothing
    """
    if ENVIRONMENT_VARIABLE in os.environ: return os.environ[ ENVIRONMENT_VARIABLE ]
    path = "/var/lupin"
    print( f"WARNING: {ENVIRONMENT_VARIABLE} not found in environment variables. Returning default path '{path}'" )
    return path


def print_banner( msg, expletive=False, chunk="¡@#!-$?%^_¿", end="\n\n", prepend_nl=False, flex=False ):
    """
    Requires:
        - msg is a string

    Ensures:
        - prints the message between two rules, as lupin's does; the decoration options are accepted and ignored
    """
    if prepend_nl: print()
    print( "-" * 120 )
    print( "-", msg )
    print( "-" * 120, end=end )


def sanity_check_file_path( file_path, silent=False ):
    """
    Requires:
        - file_path is a string

    Ensures:
        - returns None when the file exists

    Raises:
        - AssertionError if the file does not exist, with lupin's sentence
    """
    assert os.path.isfile( file_path ), f"That file doesn't exist: [{file_path}] Please correct path to file"
    if not silent: print( f"File exists! [{file_path}]" )


def get_name_value_pairs( arg_list, debug=False, verbose=False ):
    """
    Requires:
        - arg_list is a list of strings

    Ensures:
        - returns { name: value } for each element holding "=", split at the first one; {} for a list of one or none
    """
    if len( arg_list ) <= 1: return {}
    pairs = {}
    for argument in arg_list:
        if "=" in argument:
            name, value = argument.split( "=", 1 )
            pairs[ name ] = value
    return pairs


def register_stand_in():
    """
    Register this module as `cosa.utils.util` in `sys.modules`.

    Empty `cosa` and `cosa.utils` parents are created only when `cosa` is not loaded.
    If `cosa` is already loaded, such as on a host that preloads lupin's package, it is left untouched.
    Importing `cosa.utils.util` still resolves to this module in `sys.modules`.

    Ensures:
        - `import cosa.utils.util as name` resolves to this module
        - a second call changes nothing

    Raises:
        - RuntimeError when lupin's own `cosa.utils.util` is already loaded, since the stand-in would replace it for other users
    """
    present = sys.modules.get( REGISTERED_NAME )
    if present is sys.modules[ __name__ ]: return
    if present is not None:
        raise RuntimeError( f"{REGISTERED_NAME} is already loaded from {present.__file__}; the stand-in would replace it" )
    if "cosa" not in sys.modules:
        package = types.ModuleType( "cosa" )
        utils   = types.ModuleType( "cosa.utils" )
        package.__path__ = []
        utils.__path__   = []
        package.utils    = utils
        utils.util       = sys.modules[ __name__ ]
        sys.modules[ "cosa" ]       = package
        sys.modules[ "cosa.utils" ] = utils
    sys.modules[ REGISTERED_NAME ] = sys.modules[ __name__ ]
