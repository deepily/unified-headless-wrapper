"""
The stand-in for the four calls the copied ConfigurationManager makes on lupin's `cosa.utils.util`.

The copy of lupin's `configuration_manager.py` stays verbatim and begins `import cosa.utils.util as du`. The
package registers this module in `sys.modules` under that name before the copy is imported, so no `cosa` folder
exists and the copy is untouched. Both are dropped at the move into lupin (turn-end policy spec, ruling 10 and the
amendment of 2026-11-29, row 150).

The function names are lupin's own, because the copy calls them by those names.
"""

import os
import sys
import types

REGISTERED_NAME = "cosa.utils.util"
ENVIRONMENT_VARIABLE = "LUPIN_ROOT"


def get_project_root():
    """
    Answers as lupin's own does: the variable LUPIN_ROOT. The kernel reads and checks the variable itself before it
    builds its reader (`read_lupin_root`), so the fallback below is lupin's own and is not reached by the kernel.

    Ensures:
        - returns the value of LUPIN_ROOT, or lupin's own fallback "/var/lupin" with the same warning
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

    Empty `cosa` and `cosa.utils` parents are made only when no `cosa` is loaded. Where one is already loaded (a
    development host whose interpreter preloads lupin's package), it is left as it is: the copy's
    `import cosa.utils.util as du` finds this module in `sys.modules` all the same.

    Ensures:
        - `import cosa.utils.util as name` answers this module
        - a second call changes nothing

    Raises:
        - RuntimeError if lupin's own `cosa.utils.util` is already loaded: the stand-in would replace it for its other users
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
