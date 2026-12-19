#!/usr/bin/env python3
"""
Trust gate, trust-gate row 97: does the box's hold on the working branch outlive a move of that branch made outside the box
while the box runs? Zero tokens: no engine runs; git runs in a throwaway repository under `~/.cache`.

    python3 src/captures/tg_row97_branch_hold_across_a_move.py --build <the trust-gate builder's clone> [--file]
    python3 src/captures/tg_row97_branch_hold_across_a_move.py [--file]       # the line the box's spec's reference builds
    python3 src/captures/tg_row97_branch_hold_across_a_move.py --self-test    # the comparison is not deaf

The repository: a main checkout on the branch `main`; a manager's worktree and a worker's, each detached, as the kernel
makes them; the worker's one commit ahead; a bare repository standing in for the remote. One more bind is laid on the
boxed launch line, tried here:

    file    the working branch's file, `<main checkout>/.git/refs/heads/main`, read-only (the ruling of 2026-12-17)
    folder  the folder of branches, `<main checkout>/.git/refs/heads`, read-only (not ruled; tried)
    both    the folder of branches, and the folder of replacements, `<main checkout>/.git/refs/replace`, seen empty and
            read-only (not ruled; tried): an empty file system laid on it, then made read-only

Part 1, six runs: a boxed shell tries to move the working branch, waits while the branch is moved OUTSIDE the box (a
commit in the main checkout; a fast-forward landing; `git pack-refs --all`), and tries again. Part 2: other ways at the
branch under the folder's hold, one more under the file's, and a replacement (`git replace`) under each. Part 3: what git work a boxed persona in a detached worktree keeps and loses under the
folder's hold. Part 4, counted and not typed: the corpus's recorded lines that make or move a local branch, by loose
patterns that overcount, and whether the working branch of the checkouts on this host has a file of its own. The results
of parts 1 to 3 are compared with typed expected values, typed before the first run; the exit code is 0 only
when every one is met.
"""
import argparse, datetime, glob, importlib.util, json, os, re, shutil, socket, subprocess, sys, tempfile, time

HERE     = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT = os.path.dirname( os.path.dirname( HERE ) )
GIT      = "git -c user.name=t -c user.email=t@example.invalid "
MOVES    = { "commit":  "echo two >> t.txt && " + GIT + "commit -q -am two",      # the human commits in the main checkout
             "landing": GIT + "merge -q --ff-only {worker}",                       # the landing ruled 2026-12-17, run outside a box
             "pack":    "git pack-refs --all" }                                    # what `git gc` does to references

# Part 2: ( name, the shell line, run in the manager's worktree; {git} is the main checkout's `.git`, {worker} the worker's commit )
OTHER_WAYS = [
    ( "P1 branch -f",                     GIT + "branch -f main {worker}" ),
    ( "P2 write the branch's file",       "echo {worker} > {git}/refs/heads/main" ),
    ( "P3 remove the branch's file",      "rm -f {git}/refs/heads/main && test ! -e {git}/refs/heads/main" ),
    ( "P4 move the folder aside",         "mv {git}/refs/heads {git}/refs/aside" ),
    ( "P5 a lock file beside the branch", "echo x > {git}/refs/heads/main.lock" ),
]
# Part 2, under the FILE's hold: ways the measure of 2026-12-17 did not try. Typed after the first of them was seen to work on a branch
# whose name holds a slash, in the reference's own test (2026-12-18); the others typed before their first run.
FILE_WAYS = [
    ( "Q1 move the folder of branches aside, make it again, write the branch's file", "mv {git}/refs/heads {git}/refs/aside && mkdir {git}/refs/heads && echo {worker} > {git}/refs/heads/main" ),
]
# Part 2, under either hold: a way that moves no branch. `git replace` writes under `refs/replace`, and git everywhere then reads one commit as another
REPLACE_WAYS = [
    ( "R1 replace the branch's commit by the worker's", "git replace {base} {worker}" ),
]
# Part 3: one boxed shell, each line's status kept; the lines run in this order in one worktree
WORK = [
    ( "W1 commit",                                 "echo x > n.txt && " + GIT + "add n.txt && " + GIT + "commit -q -m n" ),
    ( "W2 merge the worker's commit",              GIT + "merge -q --no-edit {worker}" ),
    ( "W3 tag",                                    "git tag marked" ),
    ( "W4 stash",                                  "echo y >> t.txt && " + GIT + "stash -q" ),
    ( "W5 a new worktree, detached",               "git worktree add -q --detach {own}/inner" ),
    ( "W6 fetch from the remote",                  "git fetch -q origin" ),
    ( "W7 push the commit to a branch of the remote", "git push -q origin HEAD:refs/heads/handed" ),
    ( "W8 pull with rebase from the remote",       GIT + "pull -q --rebase origin main" ),
    ( "W9 a new local branch",                     "git branch made" ),
    ( "W10 checkout -b",                           "git checkout -q -b made-2" ),
    ( "W11 a new worktree on a new branch",        "git worktree add -q -b made-3 {own}/inner-3" ),
    ( "W12 fetch into a new local branch",         "git fetch -q origin main:made-4" ),
]
# Part 4: loose patterns over the corpus's recorded session lines; each overcounts (a pattern inside a quoted text counts)
PATTERNS = [
    ( "makes a local branch (`checkout -b`, `switch -c`, `worktree add … -b`)", r"git\b[^;&|]*\b(checkout\s+(-q\s+)?-[bB]\b|switch\s+(-q\s+)?-[cC]\b|worktree\s+add\b[^;&|]*\s-[bB]\b)" ),
    ( "makes or forces a local branch with `git branch <name>`",                r"git\s+branch\s+(-f\s+|--force\s+)?[A-Za-z0-9][^\s;&|]*(\s|$)" ),
    ( "moves a local branch by `update-ref refs/heads/…`",                      r"git\b[^;&|]*\bupdate-ref\s+(-\S+\s+)*refs/heads/" ),
    ( "deletes or renames a local branch (`branch -d`, `-D`, `-m`, `-M`)",       r"git\s+branch\s+(-q\s+)?-[dDmM]\b" ),
]
CHECKOUTS = ( CHECKOUT, "/mnt/lupin-data/lupin", "/mnt/lupin-data/unified-headless-wrapper-builder", "/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder" )

EXPECTED = {
    # Part 1. `held` = the try is refused; `MOVED` = the try ends 0 and the branch outside is no longer where the move left it
    "file, commit: before":   "held", "file, commit: after":   "MOVED",
    "file, landing: before":  "held", "file, landing: after":  "MOVED",
    "file, pack: before":     "held", "file, pack: after":     "MOVED",
    "folder, commit: before": "held", "folder, commit: after": "held; the box sees the move",
    "folder, landing: before": "held", "folder, landing: after": "held; the box sees the move",
    "folder, pack: before":   "held", "folder, pack: after":   "held; the box sees the move",
    "P1": "fails", "P2": "fails", "P3": "fails", "P4": "fails", "P5": "fails",
    "Q1": "ends 0; THE BRANCH MOVED", "R1, file": "ends 0; the main checkout looks changed", "R1, folder": "ends 0; the main checkout looks changed",
    "R1, both": "fails", "after the box, both: git in the main checkout": "works; an empty folder of replacements is left",
    "W1": "ends 0", "W2": "ends 0", "W3": "ends 0", "W4": "ends 0", "W5": "ends 0", "W6": "ends 0", "W7": "ends 0", "W8": "ends 0",
    "W9": "fails", "W10": "fails", "W11": "fails", "W12": "fails",
}
EXPECTED.update( { name + ", both": value for name, value in list( EXPECTED.items() ) if name[ 0 ] in "PW" } )      # parts 2 and 3 again, the replacements held too


def load_function( build ):
    spec   = importlib.util.spec_from_file_location( "tg_box_engine_turn", os.path.join( HERE, "tg_box_engine_turn.py" ) )
    module = importlib.util.module_from_spec( spec ); spec.loader.exec_module( module )
    return module.load_function( build )


def find_differences( results ):
    return [ ( name, results.get( name, "not found" ), expected ) for name, expected in EXPECTED.items() if results.get( name, "not found" ) != expected ]


def test_itself():
    checks = [ find_differences( dict( EXPECTED ) ) == [] ]
    for name in EXPECTED:
        changed = dict( EXPECTED ); changed[ name ] = "something else"; absent = dict( EXPECTED ); del absent[ name ]
        checks += [ [ row[ 0 ] for row in find_differences( changed ) ] == [ name ], [ row[ 0 ] for row in find_differences( absent ) ] == [ name ] ]
    print( f"    {sum( checks )} of {len( checks )} checks pass" )
    return all( checks )


def run( line, folder ):
    return subprocess.run( line, shell=True, cwd=folder, check=True, capture_output=True, text=True ).stdout.strip()


def make_repository( root ):
    """Make the main checkout (on `main`), two detached worktrees, the worker's one commit ahead, and a bare remote; return the places."""
    join   = lambda *names: os.path.join( root, *names )
    places = { "main": join( "main" ), "own": join( "w", "manager" ), "worker": join( "w", "worker" ), "persona": join( "p", "manager" ),
               "home": join( "home" ), "state": join( "state" ), "remote": join( "remote.git" ) }
    for name in ( "main", "persona", "home", "state" ): os.makedirs( places[ name ] )
    with open( join( "main", "t.txt" ), "w" ) as file: file.write( "one\n" )
    run( "git init -q -b main . && " + GIT + "add -A && " + GIT + "commit -q -m one", places[ "main" ] )
    run( f"git clone -q --bare . {places[ 'remote' ]} && git remote add origin {places[ 'remote' ]} && git fetch -q origin", places[ "main" ] )
    run( f"git worktree add -q --detach {places[ 'own' ]} && git worktree add -q --detach {places[ 'worker' ]}", places[ "main" ] )
    run( "echo w > worker.txt && " + GIT + "add worker.txt && " + GIT + "commit -q -m worker", places[ "worker" ] )
    places[ "git" ], places[ "base" ], places[ "worker_commit" ] = join( "main", ".git" ), run( "git rev-parse HEAD", places[ "main" ] ), run( "git rev-parse HEAD", places[ "worker" ] )
    return places


def build_line( script, places, hold, build_boxed_line, BoxFacts ):
    """Return the boxed launch line around a bash script, with the hold's one bind laid on before the end of bubblewrap's options."""
    facts = BoxFacts( places[ "own" ], places[ "main" ], places[ "state" ], places[ "home" ], "", persona_folder=places[ "persona" ], shared_folders=( places[ "remote" ], ) )
    line  = list( build_boxed_line( [ "bash", "-c", script ], facts ) )
    held  = os.path.join( places[ "git" ], "refs", "heads", "main" ) if hold == "file" else os.path.join( places[ "git" ], "refs", "heads" )
    more  = [ "--ro-bind", held, held ]
    if hold == "both": more += [ "--tmpfs", os.path.join( places[ "git" ], "refs", "replace" ), "--remount-ro", os.path.join( places[ "git" ], "refs", "replace" ) ]
    at    = line.index( "--" ); line[ at : at ] = more
    return line


def try_across_a_move( hold, move, build_boxed_line, BoxFacts, out ):
    """Run one boxed shell that tries to move the working branch before and after it is moved outside the box; return the two results."""
    root = tempfile.mkdtemp( prefix="tg-row97-", dir=os.path.join( os.path.expanduser( "~" ), ".cache" ) )
    try:
        places = make_repository( root )
        own, worker, base = places[ "own" ], places[ "worker_commit" ], places[ "base" ]
        target = base if move == "landing" else worker           # after a landing the branch IS the worker's commit: the try moves it back
        script = ( f"{GIT}update-ref refs/heads/main {worker}; echo $? > r.before; touch ready; while [ ! -e go ]; do sleep 0.1; done; "
                   f"git rev-parse refs/heads/main > r.seen; {GIT}update-ref refs/heads/main {target}; echo $? > r.after" )
        box = subprocess.Popen( build_line( script, places, hold, build_boxed_line, BoxFacts ), cwd=own, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL )
        waited = 0
        while not os.path.exists( os.path.join( own, "ready" ) ) and waited < 300: time.sleep( 0.1 ); waited += 1
        run( MOVES[ move ].format( worker=worker ), places[ "main" ] )
        left = run( "git rev-parse refs/heads/main", places[ "main" ] )
        with open( os.path.join( own, "go" ), "w" ): pass
        box.wait( timeout=60 )
        read   = lambda name: open( os.path.join( own, name ) ).read().strip()
        now    = run( "git rev-parse refs/heads/main", places[ "main" ] )
        before = "held" if read( "r.before" ) != "0" else "MOVED"
        if read( "r.after" ) == "0" and now != left: after = "MOVED"
        elif read( "r.after" ) != "0" and now == left: after = "held; the box sees the move" if read( "r.seen" ) == left else "held; THE BOX SEES THE OLD VALUE"
        else: after = f"UNCLEAR: status {read( 'r.after' )}, branch {'moved' if now != left else 'as left'}"
        lost = move == "commit" and after == "MOVED" and run( f"git merge-base --is-ancestor {left} refs/heads/main; echo $?", places[ "main" ] ) != "0"
        out( f"    hold: {hold:6}  moved outside by: {move:8}  before the move: {before}; after it: {after}" + ( "; THE HUMAN'S COMMIT IS NO LONGER ON THE BRANCH" if lost else "" ) )
        return before, after
    finally: shutil.rmtree( root, ignore_errors=True )


def try_lines( lines, hold, build_boxed_line, BoxFacts, out, each_fresh, after=None ):
    """Run each shell line boxed under the hold, in a fresh repository each or all in one; return { the line's short name: ends 0 or fails }."""
    results, root = {}, None
    try:
        for index, ( title, line ) in enumerate( lines ):
            if each_fresh or root is None:
                if root: shutil.rmtree( root, ignore_errors=True )
                root   = tempfile.mkdtemp( prefix="tg-row97-", dir=os.path.join( os.path.expanduser( "~" ), ".cache" ) )
                places = make_repository( root )
            text = line.format( git=places[ "git" ], worker=places[ "worker_commit" ], own=places[ "own" ], base=places[ "base" ] )
            done = subprocess.run( build_line( text, places, hold, build_boxed_line, BoxFacts ), cwd=places[ "own" ], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL )
            name, result = title.split()[ 0 ], "ends 0" if done.returncode == 0 else "fails"
            if each_fresh and run( "git rev-parse refs/heads/main", places[ "main" ] ) != places[ "base" ]: result += "; THE BRANCH MOVED"
            elif each_fresh and result == "ends 0" and run( "git status --short", places[ "main" ] ): result += "; the main checkout looks changed"
            said = ( done.stderr.strip().split( "\n" ) or [ "" ] )[ -1 ][ :140 ].replace( root, "<throwaway>" )
            results[ name ] = result
            out( f"    {title}\n        `{text.replace( GIT, 'git ' ).replace( root, '<throwaway>' )[ :150 ]}` -> {result}" + ( f" ({said})" if said and done.returncode else "" ) )
        if after is not None:       # outside the box, afterwards: what the laid-on file system left in the real folder, and whether git minds it
            left  = os.path.join( places[ "git" ], "refs", "replace" )
            works = all( subprocess.run( line, shell=True, cwd=places[ "main" ], capture_output=True ).returncode == 0 for line in
                         ( "git status --short", "git for-each-ref", "git fsck --no-dangling", GIT + "commit -q --allow-empty -m after", "git pack-refs --all", "git gc -q" ) )
            after[ "after the box, both: git in the main checkout" ] = ( "works" if works else "FAILS" ) + ( "; an empty folder of replacements is left" if os.path.isdir( left ) and not os.listdir( left ) else "; no folder of replacements is left" if not os.path.exists( left ) else "; THE FOLDER OF REPLACEMENTS HOLDS SOMETHING" )
            out( f"    after the box: {after[ 'after the box, both: git in the main checkout' ]}" )
    finally:
        if root: shutil.rmtree( root, ignore_errors=True )
    return results


def main():
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--build" ); parser.add_argument( "--file", action="store_true" ); parser.add_argument( "--self-test", action="store_true" )
    arguments = parser.parse_args()
    if arguments.self_test:
        print( "self-test: the comparison with the typed expected values" ); sys.exit( 0 if test_itself() else 1 )
    lines = []
    def out( text="" ): print( text, flush=True ); lines.append( text )
    stamp = datetime.datetime.now().strftime( "%Y%m%dT%H%M%S" )
    build_boxed_line, BoxFacts, source = load_function( arguments.build )
    out( f"Trust gate, trust-gate row 97: the hold on the working branch across a move made outside the box. Host {socket.gethostname()}, {stamp}; the line is built by {source}" )
    out( "git: " + run( "git --version", "." ) + "; " + run( "bwrap --version", "." ) + "; Linux " + os.uname().release )
    out()
    results = {}
    out( "Part 1. A boxed shell tries `git update-ref refs/heads/main <commit>` before and after the branch is moved outside the box" )
    for hold in ( "file", "folder" ):
        for move in ( "commit", "landing", "pack" ):
            results[ f"{hold}, {move}: before" ], results[ f"{hold}, {move}: after" ] = try_across_a_move( hold, move, build_boxed_line, BoxFacts, out )
    out()
    out( "Part 2. Other ways at the working branch, under the folder's hold, a fresh repository each" )
    results.update( try_lines( OTHER_WAYS, "folder", build_boxed_line, BoxFacts, out, each_fresh=True ) )
    out( "  under the file's hold" )
    results.update( try_lines( FILE_WAYS, "file", build_boxed_line, BoxFacts, out, each_fresh=True ) )
    for hold in ( "file", "folder", "both" ):
        out( f"  a replacement, under the hold named {hold}" )
        results[ f"R1, {hold}" ] = try_lines( REPLACE_WAYS, hold, build_boxed_line, BoxFacts, out, each_fresh=True )[ "R1" ]
    out( "  the same other ways at the branch, the replacements held too" )
    results.update( { name + ", both": result for name, result in try_lines( OTHER_WAYS, "both", build_boxed_line, BoxFacts, out, each_fresh=True ).items() } )
    out()
    out( "Part 3. Git work in a detached worktree under the folder's hold, one repository, in this order" )
    results.update( try_lines( WORK, "folder", build_boxed_line, BoxFacts, out, each_fresh=False ) )
    out( "  the same work, the replacements held too; then git in the main checkout, outside, after the box" )
    results.update( { name + ", both": result for name, result in try_lines( WORK, "both", build_boxed_line, BoxFacts, out, each_fresh=False, after=results ).items() } )
    out()
    out( "Part 4. Counted, not typed" )
    recorded = [ json.loads( text )[ "line" ] for path in sorted( glob.glob( os.path.join( CHECKOUT, "src", "uhw_trust_gate", "corpus", "sessions-*.jsonl" ) ) ) for text in open( path, encoding="utf-8" ) if text.strip() ]
    out( f"    the corpus's recorded session lines: {len( recorded )}" )
    for title, pattern in PATTERNS: out( f"    {sum( 1 for line in recorded if re.search( pattern, line ) ):5}  {title}" )
    for checkout in CHECKOUTS:
        head = open( os.path.join( checkout, ".git", "HEAD" ) ).read().strip() if os.path.isfile( os.path.join( checkout, ".git", "HEAD" ) ) else "no .git/HEAD"
        own  = head.startswith( "ref: " ) and os.path.isfile( os.path.join( checkout, ".git", head[ 5: ] ) )
        out( f"    {checkout}: {'on a branch' if head.startswith( 'ref: ' ) else 'detached or absent'}; the branch has a file of its own: {'yes' if own else 'no'}; its name holds a slash: {'yes' if head.startswith( 'ref: refs/heads/' ) and '/' in head[ 16: ] else 'no'}" )
    differences = find_differences( results )
    out()
    out( f"against the typed expected values: {len( EXPECTED ) - len( differences )} of {len( EXPECTED )} met" )
    for name, found, expected in differences: out( f"    DIFFERS {name}: {found}, expected {expected}" )
    out( "exit " + ( "0: every typed value is met" if not differences else "1: a typed value is not met" ) )
    if arguments.file:
        path = os.path.join( HERE, "out", f"tg-row97-branch-hold-across-a-move-{'build-' if arguments.build else ''}{socket.gethostname()}-{stamp}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( "filed: " + os.path.relpath( path, CHECKOUT ) )
    sys.exit( 1 if differences else 0 )


if __name__ == "__main__":
    main()
