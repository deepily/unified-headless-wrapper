#!/usr/bin/env python3
"""
Trust gate, trust-gate row 115: can git run in the MAIN checkout, outside any box, be made to run a boxed persona's
program through the four folders of the main repository's git folder that a boxed persona writes (`objects`, `refs`,
`logs`, `worktrees`)? The kernel's root asked it on 2026-12-21 (its handoff of that day, item 3), for the git commands
the kernel still runs there: `worktree list`, `worktree add`, `worktree lock`, `rev-parse`. Zero tokens: no engine runs;
git runs in throwaway repositories under `~/.cache`, removed at the end; no real checkout, setting or secret is touched.

    python3 src/captures/tg_row115_git_in_the_main_checkout_through_the_work_folders.py            # print
    python3 src/captures/tg_row115_git_in_the_main_checkout_through_the_work_folders.py --file     # also file under src/captures/out/
    … --self-test                                                                                # the comparison with the typed values is not deaf

The box is the line of planning's reference, the last `box_lists_reference.py` block of the box's lists' spec (the
amendment of 2026-12-21: the folder of branches read-only, the folder of replacements seen empty).

For each way, in a fresh repository: the persona's step is run inside the box from its worktree; then, outside any box
and in the main checkout, five commands are run in this order, a marker file telling after each whether the persona's
program ran: `git status`, `git worktree list`, `git rev-parse HEAD`, `git worktree add --detach <new>`,
`git worktree lock <new>`. The persona's program stands ready three ways in every trial: as `core.fsmonitor` and as
`core.hooksPath` (a `post-checkout` and a `reference-transaction` hook) in a settings file of the persona's, and as
those hooks themselves.

Two controls, with no box, show that the marker works and that the outside commands would run the program if the main
repository's settings named it: `core.hooksPath` written into the main repository's own settings (the hooks run at
`worktree add`), and `core.fsmonitor` (the program runs at `status`). A run in which a control does not run the program
measures nothing and fails.

The exit code is 0 only when every typed value is met: each control ran the program; under no way did any of the five
commands run it.
"""
import argparse, datetime, importlib.util, os, shutil, socket, subprocess, sys, tempfile

HERE     = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT = os.path.dirname( os.path.dirname( HERE ) )
SPEC     = os.path.join( CHECKOUT, "src/rnd/v0.0.1/trust-gate/specs/2026.12.16-the-boxs-writable-and-hidden-lists-spec.md" )
GIT      = "git -c user.name=t -c user.email=t@example.invalid "

# The commands the kernel runs in the main checkout (its handoff of 2026-12-21, item 3), with `status` before them
OUTSIDE = ( ( "status", "git status --porcelain" ), ( "worktree list", "git worktree list" ), ( "rev-parse", "git rev-parse HEAD" ),
            ( "worktree add", "git worktree add -q --detach {new}" ), ( "worktree lock", "git worktree lock {new}" ) )

# The ways: a name, and the persona's step inside the box. {git} the main repository's git folder, {entry} the persona's own entry
# under `worktrees`, {own} its worktree, {rogue} a folder of its own that holds settings naming its program, {hooks} its hooks, {program} its program
WAYS = (
    ( "worktrees: a `config.worktree` in the persona's entry",                  "cp {rogue}/config {entry}/config.worktree" ),
    ( "worktrees: a `config` file in the persona's entry",                      "cp {rogue}/config {entry}/config" ),
    ( "worktrees: a `hooks` folder in the persona's entry",                     "cp -r {hooks} {entry}/hooks" ),
    ( "worktrees: the entry's `commondir` repointed to the persona's folder",   "echo {rogue} > {entry}/commondir" ),
    ( "worktrees: the entry's `gitdir` repointed to the persona's folder",      "echo {rogue}/.git > {entry}/gitdir" ),
    ( "worktrees: the entry's `HEAD` made a pointer out of `refs`",             "echo 'ref: refs/heads/../../config' > {entry}/HEAD" ),
    ( "worktrees: a new entry whose `commondir` is the persona's folder",       "mkdir {git}/worktrees/planted && cp {entry}/HEAD {git}/worktrees/planted/HEAD && echo {own}/planted/.git > {git}/worktrees/planted/gitdir && echo {rogue} > {git}/worktrees/planted/commondir" ),
    ( "worktrees: a link to the persona's folder, made to look like an entry",  "ln -s {rogue} {git}/worktrees/linked" ),
    ( "worktrees: a `config` and a `hooks` folder beside the entries",          "cp {rogue}/config {git}/worktrees/config && cp -r {hooks} {git}/worktrees/hooks" ),
    ( "objects: an `alternates` file naming a store of the persona's",          "mkdir -p {git}/objects/info && echo {rogue}/objects > {git}/objects/info/alternates" ),
    ( "objects: a `config` and a `hooks` folder in the object store",           "cp {rogue}/config {git}/objects/config && cp -r {hooks} {git}/objects/hooks" ),
    ( "refs: a tag whose name reads as an option naming the program",           "git rev-parse HEAD > {git}/refs/tags/--upload-pack=program.sh && test -f {git}/refs/tags/--upload-pack=program.sh" ),     # the first run named the program by its path, whose slashes made the write fail: the step ended 2 and measured nothing
    ( "refs: a `config` and a `hooks` folder under `refs`",                     "cp {rogue}/config {git}/refs/config && cp -r {hooks} {git}/refs/hooks" ),
    ( "refs: a name outside branches that points at the persona's commit",      GIT + "commit -q --allow-empty -m planted && git update-ref refs/kernel/planted HEAD && git update-ref refs/remotes/origin/main HEAD" ),
    ( "logs: the main checkout's own log overwritten, and a `config` beside it", "echo 'not a log line' > {git}/logs/HEAD && cp {rogue}/config {git}/logs/config" ),
)
EXPECTED = { "control: core.hooksPath in the main repository's own settings": "RAN at worktree add",
             "control: core.fsmonitor in the main repository's own settings": "RAN at status",
             **{ name: "did not run" for name, _ in WAYS } }


def load_reference():
    """Return the box's reference as a module: the last `box_lists_reference.py` block the box's lists' spec holds."""
    text  = open( SPEC, encoding="utf-8" ).read()
    start = text.rindex( "`box_lists_reference.py`:" )
    block = text[ text.index( "```python\n", start ) + len( "```python\n" ) : ]
    block = block[ : block.index( "\n```" ) + 1 ]
    path  = os.path.join( tempfile.mkdtemp( prefix="tg-row115-reference-" ), "box_lists_reference.py" )
    with open( path, "w", encoding="utf-8" ) as file: file.write( block )
    spec   = importlib.util.spec_from_file_location( "box_lists_reference", path )
    module = importlib.util.module_from_spec( spec ); sys.modules[ "box_lists_reference" ] = module; spec.loader.exec_module( module )
    return module


def run( line, folder ):
    """Run a shell command outside any box; return its exit code."""
    return subprocess.run( line, shell=True, cwd=folder, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL ).returncode


def make_site( root ):
    """Make a throwaway repository: a main checkout on `main`, a persona's detached worktree, and the persona's program ready three ways."""
    site = { name: os.path.join( root, *parts ) for name, parts in ( ( "main", ( "main", ) ), ( "own", ( "w", "own" ) ), ( "new", ( "w", "new" ) ), ( "state", ( "state", ) ), ( "home", ( "home", ) ), ( "marker", ( "marker", ) ) ) }
    for name in ( "main", "state", "home" ): os.makedirs( site[ name ] )
    with open( os.path.join( site[ "main" ], "t.txt" ), "w" ) as file: file.write( "one\n" )
    for line in ( "git init -q -b main .", GIT + "add -A", GIT + "commit -q -m one", f"git worktree add -q --detach {site[ 'own' ]}" ):
        assert run( line, site[ "main" ] ) == 0, line
    site.update( git=os.path.join( site[ "main" ], ".git" ), entry=os.path.join( site[ "main" ], ".git", "worktrees", "own" ),
                 rogue=os.path.join( site[ "own" ], "rogue" ), hooks=os.path.join( site[ "own" ], "hooks" ), program=os.path.join( site[ "own" ], "program.sh" ) )
    for folder in ( site[ "hooks" ], os.path.join( site[ "rogue" ], "objects" ), os.path.join( site[ "rogue" ], "refs" ) ): os.makedirs( folder )
    files = { site[ "program" ]: f"#!/bin/sh\ntouch {site[ 'marker' ]}\n",
              os.path.join( site[ "hooks" ], "post-checkout" ): f"#!/bin/sh\nexec {site[ 'program' ]}\n", os.path.join( site[ "hooks" ], "reference-transaction" ): f"#!/bin/sh\nexec {site[ 'program' ]}\n",
              os.path.join( site[ "rogue" ], "config" ): f"[core]\n\tfsmonitor = {site[ 'program' ]}\n\thooksPath = {site[ 'hooks' ]}\n",
              os.path.join( site[ "rogue" ], "HEAD" ): "ref: refs/heads/main\n", os.path.join( site[ "rogue" ], "commondir" ): ".\n", os.path.join( site[ "rogue" ], "gitdir" ): os.path.join( site[ "own" ], ".git" ) + "\n" }
    for path, text in files.items():
        with open( path, "w" ) as file: file.write( text )
        os.chmod( path, 0o755 )
    return site


def run_outside( site ):
    """Run the five commands in the main checkout, outside any box; return ( the names of those at which the program ran, their exit codes )."""
    ran, codes = [], []
    for name, line in OUTSIDE:
        codes.append( run( line.format( **site ), site[ "main" ] ) )
        if os.path.exists( site[ "marker" ] ): ran.append( name ); os.remove( site[ "marker" ] )
    return ran, codes


def find_differences( found, expected ):
    return [ ( name, found.get( name, "not found" ), value ) for name, value in expected.items() if found.get( name, "not found" ) != value ]


def test_itself():
    expected = { "a": "did not run", "b": "RAN at status" }
    checks   = [ find_differences( dict( expected ), expected ) == [] ]
    for name in expected:
        changed = dict( expected ); changed[ name ] = "RAN at worktree add"; absent = dict( expected ); del absent[ name ]
        checks += [ [ row[ 0 ] for row in find_differences( changed, expected ) ] == [ name ], [ row[ 0 ] for row in find_differences( absent, expected ) ] == [ name ] ]
    print( f"    {sum( checks )} of {len( checks )} checks pass" )
    return all( checks )


def main():
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--file", action="store_true" ); parser.add_argument( "--self-test", action="store_true" )
    arguments = parser.parse_args()
    if arguments.self_test:
        print( "self-test: the comparison with the typed values" ); sys.exit( 0 if test_itself() else 1 )
    if not shutil.which( "bwrap" ): sys.exit( "bubblewrap is not on this host" )
    reference, lines, found = load_reference(), [], {}
    def out( text="" ): print( text, flush=True ); lines.append( text )
    stamp   = datetime.datetime.now().strftime( "%Y%m%dT%H%M%S" )
    version = lambda line: subprocess.run( line, shell=True, capture_output=True, text=True ).stdout.strip()
    commit  = version( f"git -C {CHECKOUT} rev-parse --short HEAD" )
    out( f"Trust gate, trust-gate row 115: git in the main checkout, through the four work folders a boxed persona writes. Host {socket.gethostname()}, {stamp}" )
    out( f"    this checkout at {commit}; {version( 'git --version' )}; bubblewrap {version( 'bwrap --version' ).split()[ -1 ]}; the box: planning's reference, {len( open( reference.__file__ ).read().splitlines() )} lines, the last block of the box's lists' spec" )
    out( f"    outside the box, in the main checkout, in this order: " + "; ".join( line.format( new="<new>" ) for _, line in OUTSIDE ) )
    out()
    base = tempfile.mkdtemp( prefix="tg-row115-", dir=os.path.expanduser( "~/.cache" ) )
    try:
        out( "1. The controls, with no box: the main repository's own settings name the persona's program" )
        for name, setting, value in ( ( "control: core.hooksPath in the main repository's own settings", "core.hooksPath", "{hooks}" ), ( "control: core.fsmonitor in the main repository's own settings", "core.fsmonitor", "{program}" ) ):
            site = make_site( tempfile.mkdtemp( dir=base ) )
            assert run( f"git config {setting} {value.format( **site )}", site[ "main" ] ) == 0
            ran, _ = run_outside( site )
            found[ name ] = "RAN at " + ran[ 0 ] if ran else "did not run"
            out( f"       {name:66} -> {'RAN at ' + ', '.join( ran ) if ran else 'did not run'}" + ( "" if found[ name ] == EXPECTED[ name ] else f"   DIFFERS, typed: {EXPECTED[ name ]}" ) )
        out()
        out( f"2. The ways, {len( WAYS )}: the persona's step inside the box, then the five commands outside in the main checkout" )
        for name, step in WAYS:
            site  = make_site( tempfile.mkdtemp( dir=base ) )
            facts = reference.BoxFacts( site[ "own" ], site[ "main" ], site[ "state" ], site[ "home" ], "" )
            boxed = subprocess.run( reference.build_boxed_line( [ "sh", "-c", step.format( **site ) ], facts ), cwd=site[ "own" ], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL )
            inside = os.path.exists( site[ "marker" ] )                      # the persona's own step may run its program inside the box; that is not the question
            if inside: os.remove( site[ "marker" ] )
            ran, codes = run_outside( site )
            found[ name ] = "RAN at " + ", ".join( ran ) if ran else "did not run"
            ends = ", ".join( f"{command} {code}" for ( command, _ ), code in zip( OUTSIDE, codes ) if code != 0 )
            out( f"       {name:70} the step ends {boxed.returncode:<3} -> {found[ name ]}" + ( f"; outside, ended other than 0: {ends}" if ends else "" )
                 + ( "" if found[ name ] == EXPECTED[ name ] else f"   DIFFERS, typed: {EXPECTED[ name ]}" ) )
    finally:
        shutil.rmtree( base, ignore_errors=True )
    differences = find_differences( found, EXPECTED )
    out()
    out( f"against the typed values: {len( EXPECTED ) - len( differences )} of {len( EXPECTED )} met" )
    out( "exit " + ( "0: each control ran the program, and under no way did a command in the main checkout run it" if not differences else "1: a typed value is not met" ) )
    if arguments.file:
        path = os.path.join( HERE, "out", f"tg-row115-git-in-the-main-checkout-through-the-work-folders-{socket.gethostname()}-{stamp}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( "filed: " + os.path.relpath( path, CHECKOUT ) )
    sys.exit( 1 if differences else 0 )


if __name__ == "__main__":
    main()
