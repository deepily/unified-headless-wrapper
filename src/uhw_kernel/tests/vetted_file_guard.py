"""
Fail the test that touches the account's own vetted-versions file.

An audit hook, installed once in the test's own process, records the events `open`, `os.rename` and `os.remove`.
It records any that name `~/.lupin/kernel/engines/vetted-engines.json` under the account's real home.
The real home is taken from the password database, because the tests set `HOME`.
The hook sees reads, writes and deletes in this process.
It does not see a child process, and a write by another process (the account's kernel on the test VM) cannot fail an innocent test.
"""
import os
import pwd
import sys

from uhw_kernel.vetting import find_vetted_engines_path

WATCHED_EVENTS = frozenset( { "open", "os.rename", "os.remove" } )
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
    if event not in WATCHED_EVENTS or not state[ "recording" ]: return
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
    state[ "watched" ]   = find_account_file()
    state[ "installed" ] = True
    sys.addaudithook( audit )
