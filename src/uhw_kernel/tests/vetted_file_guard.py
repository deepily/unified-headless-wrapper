"""
Fail a test that touches the account's vetted-versions file or writes its `~/.gemini`.

An audit hook, installed once in the test's own process, records the events `open`, `os.rename` and `os.remove`.
It records any that name `~/.lupin/kernel/engines/vetted-engines.json` under the account's real home.
Under the real home's `~/.gemini` it records writes alone: an open for writing, and the calls that make, link, rename or remove a name.
The real home is taken from the password database, because the tests set `HOME`.
The hook sees reads, writes and deletes in this process.
It does not see a child process, and a write by another process (the account's kernel on the test VM) cannot fail an innocent test.
"""
import os
import pwd
import sys

from uhw_kernel.vetting import find_vetted_engines_path

WATCHED_EVENTS = frozenset( { "open", "os.rename", "os.remove" } )
FOLDER_EVENTS  = frozenset( { "open", "os.rename", "os.remove", "os.mkdir", "os.rmdir", "os.link", "os.symlink" } )
WRITE_FLAGS    = os.O_WRONLY | os.O_RDWR | os.O_CREAT
state          = { "installed": False, "recording": False, "touched": [] }


def find_account_file():
    """
    Return the account's vetted-versions file under the real home.

    Ensures:
        - the home is `pwd.getpwuid( os.getuid() ).pw_dir`, never `HOME` and never `Path.home()`
        - returns the path as text

    Raises:
        - KeyError when the account has no password entry
    """
    return find_vetted_engines_path( pwd.getpwuid( os.getuid() ).pw_dir )


def find_account_engine_folder():
    """
    Return the account's `~/.gemini` under the real home.

    Ensures:
        - the home is the password database's, as `find_account_file` takes it

    Raises:
        - KeyError when the account has no password entry
    """
    return os.path.join( pwd.getpwuid( os.getuid() ).pw_dir, ".gemini" )


def find_written_paths( event, arguments, folder ):
    """
    Return the paths an audit event writes that stand in a folder.

    Requires:
        - folder is absolute

    Ensures:
        - an open counts only with a flag that writes or makes; a link and a symbolic link count by the name they make
        - a name given relative to an open folder is not seen

    Raises:
        - nothing
    """
    if event not in FOLDER_EVENTS: return []
    if event == "open" and not ( isinstance( arguments[ 2 ], int ) and arguments[ 2 ] & WRITE_FLAGS ): return []
    named = arguments[ : 2 ] if event == "os.rename" else arguments[ 1 : 2 ] if event in ( "os.link", "os.symlink" ) else arguments[ : 1 ]
    paths = [ os.path.abspath( os.fsdecode( name ) ) for name in named if isinstance( name, ( str, bytes, os.PathLike ) ) ]
    return [ path for path in paths if path == folder or path.startswith( folder + os.sep ) ]


def does_name_file( argument, watched ):
    """
    Say whether one argument of an audit event names the watched file.

    Ensures:
        - returns True for a text or bytes path whose absolute form is `watched`; False for anything else, a file descriptor included
    """
    if not isinstance( argument, ( str, bytes, os.PathLike ) ): return False
    try: return os.path.abspath( os.fsdecode( argument ) ) == watched
    except ( TypeError, ValueError ): return False


def audit( event, arguments ):
    """
    Record an event that names the account's file while a test is recording.

    Ensures:
        - an `open` or `os.remove` event is checked on its first argument and an `os.rename` event on both of its paths
        - records ( event, path ) in `state[ "touched" ]` and raises nothing
    """
    if not state[ "recording" ]: return
    for path in find_written_paths( event, arguments, state[ "watched_folder" ] ): state[ "touched" ].append( ( event, path ) )
    if event not in WATCHED_EVENTS: return
    watched = state[ "watched" ]
    for argument in arguments[ : 2 ] if event == "os.rename" else arguments[ : 1 ]:
        if does_name_file( argument, watched ): state[ "touched" ].append( ( event, watched ) )


def install_audit_hook():
    """
    Install the audit hook once for the process.

    Ensures:
        - a second call installs nothing; the hook cannot be removed, so it only records while `state[ "recording" ]` is True
    """
    if state[ "installed" ]: return
    state[ "watched" ]        = find_account_file()
    state[ "watched_folder" ] = find_account_engine_folder()
    state[ "installed" ]      = True
    sys.addaudithook( audit )
