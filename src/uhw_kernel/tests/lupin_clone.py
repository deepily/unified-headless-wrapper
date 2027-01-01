"""
A local clone of lupin's checkout for each test VM test that starts a kernel.

Rick ruled open decision 12 as option a. A test kernel cuts each persona's tree from its main checkout, which defaults to `LUPIN_ROOT`.
It also spills its reply documents under `LUPIN_ROOT/io`. So every test VM test starts its kernel on a clone in its own folder.
A plain-process kernel gets `LUPIN_ROOT=<clone>` in its environment.
A kernel under the unit gets it through `install-lupin-kernel.sh`, which renders `Environment=LUPIN_ROOT=` from its own environment.

The clone is `git clone --local --shared`, though the ruling names `git clone --local`.
On the test VM the deployed tree's objects belong to another user, so the hard links of `--local` are refused.
And `--no-hardlinks` copies 3.2 GB in about 23 seconds per clone.
With `--shared` the clone reads the source's objects through `objects/info/alternates`: about 2 seconds and 170 MB.
Like `--local`, it writes nothing in the source. The flag is open to planning (`.scratch/k7-clone/report.md`).

Nothing here writes under the source checkout: the clone and the settings copy only read it.
And `read_checkout_state` runs `git status` with `--no-optional-locks`, so git does not refresh the source's index.
"""
import contextlib
import hashlib
import json
import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

from uhw_kernel.lifecycle import MEMENTO_ROOT
from uhw_kernel.planning_is_prompting import CHECKOUT_FOLDER, LOCK_PATH
from uhw_kernel.scope_ending import SCOPE_PREFIX

from uhw_kernel.tests.start_support import LAUNCH_VALUE, LUPIN_CHECKOUT, replace_setting

ACCOUNT_REGISTRY = Path.home() / ".lupin" / "kernel" / "registry.json"      # the account kernel's registry: a testvm test that leaves a row open there fails

HOME_PATHS           = ( LOCK_PATH, CHECKOUT_FOLDER, MEMENTO_ROOT )            # the home's own, which no test kernel may write

CLONE_FLAGS          = ( "--local", "--shared" )
SETTINGS_FILES       = ( "src/conf/lupin-app.ini", "src/conf/lupin-app-splainer.ini" )
DOCUMENT_FOLDERS     = ( "io/tmp", "io/write-ups" )
WORKTREE_ROOT_NAME   = "kernel fleet worktree root"
CLONE_NAME           = "lupin"
TREES_NAME           = "trees"
GIT_SECONDS          = 300
WORKTREE_PATH_PREFIX = "worktree "


def write_clone_git_configuration( work, source ):
    """
    Write a git configuration of the test's own that names the source checkout safe.

    The deployed tree is owned by another user. The host's global configuration names its folder safe, but not its `.git`.
    That `.git` is the path `git clone` opens, and git 2.34 reads `safe.directory` only from a global or system file.
    So the clone alone runs with `GIT_CONFIG_GLOBAL` naming this file. The host's own configuration is never written.

    Requires:
        - work is an existing folder owned by the test.
        - source is the path of the checkout to clone.

    Ensures:
        - Returns the path of a file under work holding `safe.directory` for the source and for its `.git`.

    Raises:
        - OSError when the file cannot be written.
    """
    path = Path( work ) / "clone-git-configuration"
    path.write_text( f"[safe]\n\tdirectory = {source}\n\tdirectory = {source}/.git\n", encoding="utf-8" )
    return path


def clone_lupin_checkout( work, source=LUPIN_CHECKOUT, edits=None ):
    """
    Clone lupin's checkout into the test's folder and copy its settings files over the clone.

    Requires:
        - work is a folder owned by the test, without a `lupin` or `trees` entry.
        - source is a git checkout holding both files of SETTINGS_FILES.
        - edits maps setting names to new values, or None to remove a setting, for the clone's settings copy.

    Ensures:
        - Returns the clone's path, `<work>/lupin`, a git checkout at the source's `HEAD` whose objects are read from the source.
        - The clone's two settings files are byte copies of the source's working files, including changes not committed.
        - `kernel fleet worktree root` in the copy names `<work>/trees`, so the personas' trees go with the test's folder; edits
          are applied after it.
        - The clone holds both documents folders, `io/tmp` and `io/write-ups`.
        - Writes nothing under source.

    Raises:
        - subprocess.CalledProcessError when `git clone` fails.
        - FileNotFoundError when a settings file is absent from source.
    """
    work, source = Path( work ), Path( source )
    work.mkdir( parents=True, exist_ok=True )
    clone         = work / CLONE_NAME
    configuration = write_clone_git_configuration( work, source )
    subprocess.run( [ "git", "clone", "-q", *CLONE_FLAGS, str( source ), str( clone ) ], check=True, capture_output=True, text=True,
                    timeout=GIT_SECONDS, env={ **os.environ, "GIT_CONFIG_GLOBAL": str( configuration ) } )
    for relative in SETTINGS_FILES:
        shutil.copyfile( source / relative, clone / relative )
    settings = { WORKTREE_ROOT_NAME: str( work / TREES_NAME ), **( edits or {} ) }
    ini_path = clone / SETTINGS_FILES[ 0 ]
    ini      = ini_path.read_text( encoding="utf-8" )
    for name, value in settings.items():
        ini = replace_setting( ini, name, value )
    ini_path.write_text( ini, encoding="utf-8" )
    for relative in DOCUMENT_FOLDERS:
        ( clone / relative ).mkdir( parents=True, exist_ok=True )
    return clone


def build_clone_environment( clone ):
    """
    Return the two variables a kernel started on the clone needs.

    Requires:
        - clone is the path `clone_lupin_checkout` returned.

    Ensures:
        - Returns a dict with `LUPIN_ROOT` naming the clone and `LUPIN_CONFIG_MGR_CLI_ARGS` naming its settings under `Lupin: Testing`.
        - Is the same environment the installer is run with for a kernel under the unit.
    """
    return { "LUPIN_ROOT": str( clone ), "LUPIN_CONFIG_MGR_CLI_ARGS": LAUNCH_VALUE }


def read_checkout_state( checkout ):
    """
    Read what a test could change in a checkout: its files' status and its worktrees' paths.

    A deploy moves the HEAD or branch of a worktree while a test runs; that is not a test writing the checkout.
    So only the `worktree <path>` lines of the listing are kept: a tree added or removed shows, a HEAD that moves does not.

    Requires:
        - checkout is a git checkout this user may read (lupin's is named safe by the host's global configuration).

    Ensures:
        - Returns a tuple of the output of `git status --porcelain` and the `worktree <path>` lines of
          `git worktree list --porcelain`, one per line; the `HEAD`, `branch`, `detached`, `locked` and `prunable` lines are dropped.
        - Runs `git status` with `--no-optional-locks`, so the checkout's index is not refreshed and nothing is written.

    Raises:
        - subprocess.CalledProcessError when either command fails.
    """
    status    = subprocess.run( [ "git", "--no-optional-locks", "-C", str( checkout ), "status", "--porcelain" ],
                                check=True, capture_output=True, text=True, timeout=GIT_SECONDS ).stdout
    worktrees = subprocess.run( [ "git", "--no-optional-locks", "-C", str( checkout ), "worktree", "list", "--porcelain" ],
                                check=True, capture_output=True, text=True, timeout=GIT_SECONDS ).stdout
    paths     = "".join( line + "\n" for line in worktrees.splitlines() if line.startswith( WORKTREE_PATH_PREFIX ) )
    return status, paths


def describe_state_change( before, after ):
    """
    Describe how a checkout's state changed, line by line.

    Requires:
        - before and after are tuples `read_checkout_state` returned.

    Ensures:
        - Returns an empty string when both are equal.
        - Otherwise returns one line per added or removed line, prefixed `status +`, `status -`, `worktree +` or `worktree -`.
    """
    lines = []
    for label, old, new in ( ( "status", before[ 0 ], after[ 0 ] ), ( "worktree", before[ 1 ], after[ 1 ] ) ):
        old_lines, new_lines = old.splitlines(), new.splitlines()
        lines += [ f"{label} + {line}" for line in new_lines if line not in old_lines ]
        lines += [ f"{label} - {line}" for line in old_lines if line not in new_lines ]
    return "\n".join( lines )


@contextlib.contextmanager
def require_checkout_unchanged( checkout=LUPIN_CHECKOUT ):
    """
    Assert that a checkout's status and worktrees are the same after the block as before it.

    Requires:
        - checkout is a git checkout this user may read.

    Ensures:
        - Reads the checkout's state on entry and again when the block ends without an exception.
        - Leaves an exception raised in the block to propagate unchanged.

    Raises:
        - AssertionError naming every changed line when the state differs.
    """
    before = read_checkout_state( checkout )
    yield
    change = describe_state_change( before, read_checkout_state( checkout ) )
    assert not change, f"the run changed {checkout}:\n{change}"


# ---- the host as a test found it: rows, scopes and stray files, beside the checkout's state

UNREACHABLE_SETTING = "kernel gate unreachable decision"
SETTING_ROW         = "320"
SCOPE_SUFFIX        = ".scope"


def read_scope_names( run=None ):
    """
    List the persona scopes the user's service manager holds, loaded or not.

    Requires:
        - run( argv ) returns ( exit code, standard output ) and may be None, which runs the real command

    Ensures:
        - returns the sorted unit names that start with the persona scope prefix and end in `.scope`
        - returns an empty list when the command cannot run: a host with no service manager holds no scope

    Raises:
        - nothing
    """
    argv = [ "systemctl", "--user", "list-units", "--type=scope", "--all", "--plain", "--no-legend", "--no-pager" ]
    try:
        if run is None:
            done = subprocess.run( argv, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=GIT_SECONDS )
            code, text = done.returncode, done.stdout
        else: code, text = run( argv )
    except ( OSError, subprocess.TimeoutExpired ):
        return []
    if code != 0: return []
    names = [ line.split()[ 0 ] for line in text.splitlines() if line.strip() ]
    return sorted( name for name in names if name.startswith( SCOPE_PREFIX ) and name.endswith( SCOPE_SUFFIX ) )


def read_open_rows( registry_paths ):
    """
    List the persona rows that are not closed in each registry file.

    Requires:
        - registry_paths is an iterable of paths of registry files; a path with no file holds no row

    Ensures:
        - returns the sorted `persona_id` of every row whose state is not `closed`, from `Registry.count_census`'s own definition of live
        - the registry is read, never written: the file is parsed as it stands, since `Registry.load` migrates an older file and writes it back

    Raises:
        - nothing
    """
    found = []
    for path in registry_paths:
        if not Path( path ).is_file(): continue
        document = json.loads( Path( path ).read_text( encoding="utf-8" ) )
        found += [ row[ "persona_id" ] for row in document[ "rows" ] if row.get( "state" ) != "closed" ]
    return sorted( found )


def read_stray_files( watched, allowed=() ):
    """
    List the files under the watched folders that are not inside an allowed folder.

    Requires:
        - watched is an iterable of folders; allowed is an iterable of folders (a clone, a temporary folder) whose files do not count

    Ensures:
        - returns the sorted paths of every file under a watched folder and under no allowed folder; a missing folder holds none

    Raises:
        - nothing
    """
    allowed = [ Path( folder ).resolve() for folder in allowed ]
    found   = []
    for folder in watched:
        for path in Path( folder ).rglob( "*" ):
            resolved = path.resolve()
            if not path.is_file() or any( place == resolved or place in resolved.parents for place in allowed ): continue
            found.append( str( path ) )
    return sorted( found )


def read_host_state( checkout=LUPIN_CHECKOUT, registry_paths=(), watched=(), allowed=(), run=None ):
    """
    Read what a test could leave on the host: checkout, open rows, scopes and stray files.

    Requires:
        - checkout is a git checkout this user may read; the rest are as `read_open_rows`, `read_stray_files` and `read_scope_names` take them

    Ensures:
        - returns a tuple of the two parts of `read_checkout_state`, then the open row ids, the scope names and the stray files
        - writes nothing

    Raises:
        - subprocess.CalledProcessError when the checkout cannot be read
    """
    status, trees = read_checkout_state( checkout )
    return status, trees, read_open_rows( registry_paths ), read_scope_names( run ), read_stray_files( watched, allowed )


def describe_host_change( before, after ):
    """
    Describe how the host's state changed, line by line.

    Requires:
        - before and after are tuples `read_host_state` returned

    Ensures:
        - returns an empty string when both are equal
        - otherwise the checkout's lines as `describe_state_change` gives them, then one line per added or removed row, scope or file,
          prefixed `row +`, `row -`, `scope +`, `scope -`, `file +` or `file -`
    """
    lines = [ describe_state_change( before[ :2 ], after[ :2 ] ) ] if before[ :2 ] != after[ :2 ] else []
    for label, old, new in ( ( "row", before[ 2 ], after[ 2 ] ), ( "scope", before[ 3 ], after[ 3 ] ), ( "file", before[ 4 ], after[ 4 ] ) ):
        lines += [ f"{label} + {item}" for item in new if item not in old ]
        lines += [ f"{label} - {item}" for item in old if item not in new ]
    return "\n".join( lines )


@contextlib.contextmanager
def require_host_unchanged( checkout=LUPIN_CHECKOUT, registry_paths=(), watched=(), allowed=(), run=None ):
    """
    Assert that the block leaves the host as it found it.

    Requires:
        - the arguments are those of `read_host_state`; `registry_paths` may name files a test creates during the block

    Ensures:
        - reads the host's state on entry and again when the block ends without an exception
        - leaves an exception raised in the block to propagate unchanged

    Raises:
        - AssertionError naming every row, scope, file and checkout line that differs
    """
    before = read_host_state( checkout, registry_paths, watched, allowed, run )
    yield
    change = describe_host_change( before, read_host_state( checkout, registry_paths, watched, allowed, run ) )
    assert not change, f"the run left the host changed:\n{change}"


def read_preconditions( pairs ):
    """
    Read the settings a test VM test needs, `kernel gate unreachable decision` first.

    Requires:
        - pairs maps the settings of the server under test to their text

    Ensures:
        - returns { setting: value } with the decision's word
        - skips the test, naming row 320, when the setting's line is absent, instead of letting a refused start report it

    Raises:
        - pytest.skip.Exception when the setting is absent
    """
    if UNREACHABLE_SETTING not in pairs: pytest.skip( f"not run: row {SETTING_ROW}, {UNREACHABLE_SETTING} absent" )
    return { UNREACHABLE_SETTING: pairs[ UNREACHABLE_SETTING ] }


def read_home_state( home ):
    """
    Read the home's lock, checkout and memento root, each entry with what it holds.

    Requires:
        - home is a folder.

    Ensures:
        - returns { path below home: description } of each of the three paths and all under it
        - a file is described by its mode and digest, a link by its target and not followed, a folder by its mode
        - an absent path has no entry; an entry that cannot be read is described as unreadable

    Raises:
        - nothing
    """
    found, waiting = {}, [ os.path.join( home, name ) for name in HOME_PATHS ]
    while waiting:
        path = waiting.pop()
        name = os.path.relpath( path, home )
        try:
            entry = os.lstat( path )
            if stat.S_ISLNK( entry.st_mode ):   found[ name ] = f"link to {os.readlink( path )}"
            elif stat.S_ISDIR( entry.st_mode ):
                found[ name ] = f"folder {stat.S_IMODE( entry.st_mode ):o}"
                waiting += [ os.path.join( path, child ) for child in os.listdir( path ) ]
            elif stat.S_ISREG( entry.st_mode ):
                with open( path, "rb" ) as handle: found[ name ] = f"file {stat.S_IMODE( entry.st_mode ):o} {hashlib.sha256( handle.read() ).hexdigest()}"
            else:                               found[ name ] = f"other {entry.st_mode:o}"
        except FileNotFoundError: continue
        except OSError:           found[ name ] = "unreadable"
    return found


def describe_home_change( before, after ):
    """
    Describe how two readings of `read_home_state` differ.

    Ensures:
        - empty for equal readings; else one line for each path added (`home +`), removed (`home -`) or changed (`home ~`)

    Raises:
        - nothing
    """
    lines  = [ f"home + {name}" for name in sorted( set( after ) - set( before ) ) ]
    lines += [ f"home - {name}" for name in sorted( set( before ) - set( after ) ) ]
    lines += [ f"home ~ {name}" for name in sorted( set( before ) & set( after ) ) if before[ name ] != after[ name ] ]
    return "\n".join( lines )


class HostGuard:
    """A test's own record of the host as it found it, told what to watch as the test goes."""

    def __init__( self, checkout=LUPIN_CHECKOUT, run=None, registry=None, home=None ):
        """
        Read the host's state at once.

        Requires:
            - checkout is a git checkout this user may read; registry is the path of a registry file to watch from the start, or None

        Ensures:
            - `self.before` is the state with nothing yet watched; `watched` and `allowed` start empty
            - `registry_paths` holds `registry` when given, and `self.before` holds the rows it had open, so only a row left open by the test counts

        Raises:
            - subprocess.CalledProcessError when the checkout cannot be read
        """
        self.checkout, self.run = checkout, run
        self.registry_paths, self.watched, self.allowed = ( [] if registry is None else [ registry ] ), [], []
        self.before = read_host_state( checkout, self.registry_paths, (), (), run )
        self.home, self.home_before = home, {} if home is None else read_home_state( home )

    def check( self ):
        """
        Compare the host's state now with the state found.

        Ensures:
            - passes silently when nothing differs, counting a watched registry that did not exist before as holding no row
            - under the memento root, a record `-<id>.md` of a persona open before the test does not count, nor a new
              folder holding only such records: a live kernel writes them while a test runs

        Raises:
            - AssertionError naming every row, scope, file and checkout line that differs
        """
        after = read_host_state( self.checkout, self.registry_paths, self.watched, self.allowed, self.run )
        base  = ( *self.before[ :2 ], self.before[ 2 ], self.before[ 3 ], [] )
        home_change = ""
        if self.home is not None:
            now    = read_home_state( self.home )
            theirs = tuple( f"-{persona_id}.md" for persona_id in self.before[ 2 ] )
            live   = { name for name in { *self.home_before, *now } if name.startswith( MEMENTO_ROOT + os.sep ) and name.endswith( theirs ) }
            live  |= { os.path.dirname( name ) for name in live if os.path.dirname( name ) not in ( MEMENTO_ROOT, *self.home_before )
                       and all( other in live for other in now if os.path.dirname( other ) == os.path.dirname( name ) ) }
            home_change = describe_home_change( { name: held for name, held in self.home_before.items() if name not in live },
                                                { name: held for name, held in now.items() if name not in live } )
        change      = "\n".join( part for part in ( describe_host_change( base, after ), home_change ) if part )
        assert not change, f"the run left the host changed:\n{change}"


def read_test_server_settings( checkout=LUPIN_CHECKOUT ):
    """
    Read the test server's settings: the testing block over every block it inherits.

    The rules are those of lupin's ConfigurationManager for a block that inherits from blocks of the same file.
    Its other form, `inherits` naming a second file, is not read: lupin's settings file does not use it.

    Requires:
        - checkout holds the settings file under `src/conf`

    Ensures:
        - returns a dict of each setting's name to its text for `Lupin: Testing`
        - a block's value wins over the value of any block it inherits
        - a name starting `@_` is read from the `[default]` block only
        - a `[default]` block's settings win over all others
        - writes nothing

    Raises:
        - OSError when the file cannot be read
        - configparser.NoSectionError when `Lupin: Testing` or a block named by `inherits` is absent
        - ValueError when the `inherits` chain returns to a block already read
    """
    import configparser
    parser = configparser.ConfigParser( interpolation=None )
    with open( Path( checkout ) / SETTINGS_FILES[ 0 ], encoding="utf-8" ) as settings_file: parser.read_file( settings_file )
    chain = [ "Lupin: Testing" ]
    while parser.has_option( chain[ -1 ], "inherits" ):
        parent = parser.get( chain[ -1 ], "inherits" )
        if parent in chain: raise ValueError( f"`inherits` returns to [{parent}]: {' -> '.join( chain )}" )
        chain.append( parent )
    pairs = {}
    for block in reversed( chain ): pairs.update( ( name, value ) for name, value in parser.items( block ) if not name.startswith( "@_" ) )
    if parser.has_section( "default" ): pairs.update( parser.items( "default" ) )
    return pairs
