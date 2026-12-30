"""
The install script's check that no name the box hides is a symbolic link.

Bubblewrap cannot bind over a link, so every boxed launch would be refused. This module asks the trust gate's own
`list_hidden_paths` at install time. The list is never copied here.

A host has no persona yet at install. The facts are those the kernel would fill for any persona (`PersonaHost.build_box`):

- home is the installing account's home folder, the unit's own;
- main checkout is `LUPIN_ROOT`, which is what the kernel takes for every project;
- worktree is `LUPIN_ROOT` too, there being none yet;
- the key file is `kernel lupin key file` of the block given, read by the kernel's own settings reader;
- engine state and the other state folder are the kernel's two constants, the same for both engines.

Not seen by this check, and still refused by the launch:

- a link in the key folder of a persona's worktree;
- a name that does not exist yet;
- a link made after the install.

A link at a parent folder of a hidden name, such as `~/.config`, is seen by neither this check nor the launch.
"""
import configparser
import importlib
import os
import sys
from uhw_kernel.config.configuration_manager import ConfigurationManager
from uhw_kernel.config.configuration_tables import ConfigurationError
from uhw_kernel.engine_account_host import CONFIG_FOLDER, TOKEN_FOLDER
from uhw_kernel.gate_reader import BoxFacts
from uhw_kernel.launch import BOX_MODULE
from uhw_kernel.lupin_connection import read_key_file_path

SETTINGS_FILE = "/src/conf/lupin-app.ini"            # as the unit's `LUPIN_CONFIG_MGR_CLI_ARGS` line names the two, under `LUPIN_ROOT`
SPLAINER_FILE = "/src/conf/lupin-app-splainer.ini"
FAULT_STATUS  = 3                                     # this module's own failure; the script words any other status itself


def read_key_file_setting( root, block ):
    """
    Read `kernel lupin key file` of one settings block, as the kernel's reader reads it.

    Requires:
        - root is lupin's checkout; block is the settings block's name, with spaces

    Ensures:
        - returns the full path the kernel would pass to the box, by its own `read_key_file_path`

    Raises:
        - ConfigurationError when the block names no key file, a blank one, or one that is not absolute
        - AssertionError, OSError, ValueError, KeyError or configparser.Error when the settings cannot be read
    """
    manager = ConfigurationManager( config_path=root + SETTINGS_FILE, splainer_path=root + SPLAINER_FILE, config_block_id=block,
                                    silent=True, _reset_singleton=True )
    pairs = { key: manager.get( key, silent=True ) for key in manager.get_keys() }
    return read_key_file_path( pairs )


def find_hidden_name_fault( root, block, home ):
    """
    Ask the trust gate whether a name of the box's hidden list cannot be hidden on this host.

    Requires:
        - root is lupin's checkout; block is the settings block's name; home is the account's home folder

    Ensures:
        - returns None when the trust gate lists the hidden paths
        - else returns one line of words: the trust gate's own refusal, which names every link, or why the check could not be made

    Raises:
        - nothing
    """
    try:
        key_file = read_key_file_setting( root, block )
    except ( ConfigurationError, AssertionError, OSError, ValueError, KeyError, configparser.Error ) as error:
        return f"cannot check the box's hidden names, the settings do not give the key file: {' '.join( str( error ).split() )}"
    try:
        box = importlib.import_module( BOX_MODULE )
    except ImportError as error:
        return f"cannot check the box's hidden names, the trust gate's box module does not load: {error}"
    facts = BoxFacts( root, root, os.path.join( home, TOKEN_FOLDER ), home, key_file, ( os.path.join( home, CONFIG_FOLDER ), ) )
    try:
        box.list_hidden_paths( facts, box.Host() )
    except box.BoxRefused as refusal:
        return str( refusal )
    except OSError as error:
        return f"cannot check the box's hidden names: {error}"
    return None


if __name__ == "__main__":
    fault = find_hidden_name_fault( *sys.argv[ 1: ] )
    if fault is not None:
        print( fault, file=sys.stderr )
        sys.exit( FAULT_STATUS )
