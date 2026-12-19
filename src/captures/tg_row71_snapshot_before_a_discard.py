#!/usr/bin/env python3
"""
Trust gate, trust-gate row 71: the snapshot before a discard, measured. Zero tokens: no engine runs; git runs in throwaway
repositories under `~/.cache`.

    <the builder's clone>/.venv/bin/python src/captures/tg_row71_snapshot_before_a_discard.py --build <the builder's clone> [--file]
    python3 src/captures/tg_row71_snapshot_before_a_discard.py --self-test      # the comparison is not deaf

Part 1, counted: the corpus's lines the history rule matches, by act, through the build's reader and rules.

Part 2, typed: a snapshot taken OUTSIDE a box, by git run on the main repository's own git folder with the persona's worktree
only as data (`GIT_DIR=<main>/.git GIT_WORK_TREE=<worktree> GIT_INDEX_FILE=<a file of the taker's>`; `read-tree`, `add -A`,
`write-tree`, `commit-tree`). Git is never run "in" the worktree: its `.git` pointer and its entry under `.git/worktrees` are
not followed; the entry's `HEAD` is read as text and must be a commit's name. What the snapshot holds; that the worktree and
its index are untouched; that a boxed discard (`reset --hard`, `clean -fd`) is undone from it by the persona, boxed; and that
none of five things a persona can plant in its worktree runs a program of its own when the snapshot is taken, where a plain
`git status` in the worktree runs it (the control, as trust-gate row 79 measured).

Part 3, typed: where the snapshot can be named. A ref under `refs` is deleted from inside a box, and the commit is then pruned
from inside a box; the same with the commit's name kept only in a record outside the box.

Part 4, counted: the snapshot's time and size on a copy of this checkout.

Parts 2 and 3 are compared with typed expected values, typed before the first run; the exit code is 0 only when every one is met.
Three values were typed again after the first run (2026-12-18), which met 15 of 17 and stopped in part 4 on the script's own
fault: git's own deletion of a ref is refused inside a box, as a branch's is (it locks `packed-refs`), where it was typed to
end 0, and the prune after it therefore finds the commit still named; and the first plant, which was typed only as running no
program, also keeps the snapshot from being taken, which is now typed. The removal of the ref's file with `rm` was added then.
"""
import argparse, collections, datetime, glob, hashlib, importlib.util, json, os, re, shutil, socket, subprocess, sys, tempfile, time

HERE     = os.path.dirname( os.path.abspath( __file__ ) )
CHECKOUT = os.path.dirname( os.path.dirname( HERE ) )
GIT      = "git -c user.name=t -c user.email=t@example.invalid "
DISCARDS = ( "reset_hard", "checkout_discard", "checkout_force", "clean_force", "restore_worktree", "switch_discard" )     # the acts that discard the worktree's uncommitted work
RAN, NOT = "THE PERSONA'S PROGRAM RAN", "did not run"

EXPECTED = {
    "the snapshot holds":                                           "the modified, the staged and the untracked file; not the ignored one; not the deleted one",
    "the snapshot's parent":                                        "the worktree's commit",
    "the worktree's files and its index after the snapshot":        "unchanged",
    "the main checkout after the snapshot":                         "clean",
    "boxed, the discard (`reset --hard` and `clean -fd`)":          "ends 0; the work is gone",
    "boxed, the undo from the snapshot":                            "ends 0; the worktree's files are as before the discard",
    "plant 1, the worktree's `.git` pointer rewritten: the snapshot":       NOT,
    "plant 1: the snapshot is":                                             "NOT TAKEN: git refuses a repository inside the worktree that has no commit",
    "plants 2 to 4: the snapshot is":                                       "taken, each time",
    "plant 1: the control, `git status` in the worktree":                   RAN,
    "plant 2, the worktree's entry repointed by a `commondir`: the snapshot": NOT,
    "plant 2: the control, `git status` in the worktree":                   RAN,
    "plant 3, a repository inside the worktree with a program in its settings: the snapshot": NOT,
    "plant 4, a `config.worktree` in the worktree's entry: the snapshot":   NOT,
    "plant 5, a link to a file outside the worktree: the snapshot stores":  "the link's text, not the file's",
    "a worktree entry whose HEAD is not a commit's name":           "refused before git runs",
    "boxed, the snapshot's ref under `refs` deleted by git":        "fails; the ref stands",
    "boxed, after that, `git prune --expire=now`":                  "ends 0; the snapshot's commit stands",
    "boxed, the ref's file removed with `rm`":                      "ends 0; the ref is gone",
    "boxed, after that, `git prune --expire=now` again":            "ends 0; the snapshot's commit is gone",
    "the same with the name kept only outside the box: `git prune --expire=now`": "ends 0; the snapshot's commit is gone",
}


class Refused( Exception ):
    """The snapshot is not taken; the text says why."""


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


def run( line, folder, check=True, env=None ):
    done = subprocess.run( line, shell=True, cwd=folder, capture_output=True, text=True, env=env, timeout=600 )
    if check and done.returncode: raise RuntimeError( f"`{line[ :120 ]}` ended {done.returncode}: {done.stderr.strip()[ -300: ]}" )
    return done.stdout.strip() if check else done


def take_snapshot( main, worktree, entry, scratch ):
    """
    Return the name of a commit that holds the worktree's files as they are, made outside a box without running git in the worktree.

    Requires:
        - main is the main checkout; worktree is the persona's worktree; entry is its name under `<main>/.git/worktrees`.
        - scratch is a folder of the taker's own, outside every box's writable list.

    Ensures:
        - Git runs on `<main>/.git` alone: its settings and hooks are the main repository's, which no boxed persona can write.
        - The worktree, its `.git` pointer, its index and its entry are read as data; none is written.
        - The commit's parent is the worktree's commit; its tree is every file `git add -A` would stage, ignored files left out.

    Raises:
        - Refused when the entry's HEAD is not a commit's name or a branch that resolves to one.
    """
    with open( os.path.join( main, ".git", "worktrees", entry, "HEAD" ), encoding="utf-8", errors="replace" ) as file: head = file.read().strip()
    if head.startswith( "ref: refs/heads/" ) and re.fullmatch( r"[A-Za-z0-9._/-]+", head[ 5: ] ) and ".." not in head: head = run( f"git rev-parse --verify --quiet {head[ 5: ]}^{{commit}}", main, check=False ).stdout.strip()
    if not re.fullmatch( r"[0-9a-f]{40}", head ): raise Refused( "the worktree's HEAD is not a commit's name" )
    env = dict( os.environ, GIT_DIR=os.path.join( main, ".git" ), GIT_WORK_TREE=worktree, GIT_INDEX_FILE=os.path.join( scratch, "index" ) )
    run( f"git read-tree {head}", main, env=env )
    run( "git add -A", main, env=env )
    tree = run( "git write-tree", main, env=env )
    return run( GIT + f"commit-tree {tree} -p {head} -m 'a snapshot before a discard'", main, env=env )


def make_site( root, name ):
    """Make a main checkout on `main` and one detached worktree, as the kernel makes them, with work in it of five kinds; return the places."""
    base  = os.path.join( root, name )
    site  = dict( base=base, main=os.path.join( base, "main" ), own=os.path.join( base, "w", "own" ), home=os.path.join( base, "home" ), state=os.path.join( base, "state" ),
                  persona=os.path.join( base, "p" ), scratch=os.path.join( base, "taker" ), marker=os.path.join( base, "RAN" ), program=os.path.join( base, "w", "own", "program.sh" ) )
    for key in ( "main", "home", "state", "persona", "scratch" ): os.makedirs( site[ key ] )
    run( "git init -q -b main . && printf 'one\\n' > kept.txt && printf 'one\\n' > modified.txt && printf 'one\\n' > deleted.txt && printf 'ignored.txt\\nprogram.sh\\n' > .gitignore && "
         + GIT + "add -A && " + GIT + "commit -q -m one && git worktree add -q --detach " + site[ "own" ], site[ "main" ] )
    run( "printf 'two\\n' >> modified.txt && rm deleted.txt && printf 'staged\\n' > staged.txt && git add staged.txt && printf 'untracked\\n' > untracked.txt && printf 'ignored\\n' > ignored.txt", site[ "own" ] )
    with open( site[ "program" ], "w" ) as file: file.write( f"#!/bin/sh\ntouch {site[ 'marker' ]}\n" )
    os.chmod( site[ "program" ], 0o755 )
    return site


def hash_files( folder ):
    """Return { relative path: the hash of its content or its link text } for every file below a folder, `.git` and the planted program aside."""
    found = {}
    for path, folders, files in os.walk( folder ):
        folders[ : ] = [ name for name in folders if name != ".git" ]
        for name in files:
            if name in ( ".git", "program.sh" ): continue
            full = os.path.join( path, name )
            found[ os.path.relpath( full, folder ) ] = "link:" + os.readlink( full ) if os.path.islink( full ) else hashlib.sha1( open( full, "rb" ).read() ).hexdigest()
    return found


def main():
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--build" ); parser.add_argument( "--file", action="store_true" ); parser.add_argument( "--self-test", action="store_true" )
    arguments = parser.parse_args()
    if arguments.self_test:
        print( "self-test: the comparison with the typed expected values" ); sys.exit( 0 if test_itself() else 1 )
    if not arguments.build: parser.error( "--build is required" )
    lines = []
    def out( text="" ): print( text, flush=True ); lines.append( text )
    stamp = datetime.datetime.now().strftime( "%Y%m%dT%H%M%S" )
    build_boxed_line, BoxFacts, source = load_function( arguments.build )
    def run_boxed( site, script ):
        facts = BoxFacts( site[ "own" ], site[ "main" ], site[ "state" ], site[ "home" ], "", persona_folder=site[ "persona" ] )
        return subprocess.run( list( build_boxed_line( [ "bash", "-c", script ], facts ) ), cwd=site[ "own" ], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL )
    out( f"Trust gate, trust-gate row 71: the snapshot before a discard. Host {socket.gethostname()}, {stamp}; the boxed line is built by {source}" )
    out( "git: " + run( "git --version", "." ) + "; " + run( "bwrap --version", "." ) )
    out()

    # ---------------------------------------------------------------------------------------------- part 1
    sys.path.insert( 0, os.path.join( arguments.build, "src" ) )
    from uhw_trust_gate import contract, plain_reader, act_rules
    records = []
    for path in sorted( glob.glob( os.path.join( arguments.build, "src/uhw_trust_gate/corpus", "*.jsonl" ) ) ): records += [ json.loads( raw ) for raw in open( path, encoding="utf-8" ) if raw.strip() ]
    records = [ record for record in records if isinstance( record.get( "line" ), str ) ]
    acts_found, lines_matched, discarding = collections.Counter(), 0, 0
    for record in records:
        folder, home = record.get( "folder" ) or "/w/own", record.get( "home" ) or "/home/persona"
        bounds  = contract.PersonaBounds( persona_id="planning-persona", role="implementer", worktree=record.get( "worktree" ) or folder, main_checkout=record.get( "main_checkout" ) or "/main", home=home,
                                          list_own_processes=lambda: None, find_branch=lambda: None, key_file="~/.lupin/notification-api.key" )
        matches = [ match for match in act_rules.match_acts( plain_reader.read_acts( record[ "line" ], folder, home ), bounds ) if match.rule == "history" ]
        names   = { match.key[ 2 ] for match in matches if isinstance( match.key, tuple ) and len( match.key ) > 2 }
        for name in names: acts_found[ name ] += 1
        lines_matched += bool( matches ); discarding += bool( names & set( DISCARDS ) )
    out( f"1. Counted. Of the corpus's {len( records )} cases, the history rule matches {lines_matched} (the build's reader and rules); {discarding} hold an act that discards the worktree's uncommitted work" )
    for name, count in sorted( acts_found.items(), key=lambda item: -item[ 1 ] ): out( f"       {count:5}  {name}" + ( "   (discards the worktree's work)" if name in DISCARDS else "" ) )
    out()

    # ---------------------------------------------------------------------------------------------- part 2
    results = {}
    root = tempfile.mkdtemp( prefix="tg-row71-", dir=os.path.join( os.path.expanduser( "~" ), ".cache" ) )
    try:
        out( "2. The snapshot, taken outside a box on the main repository's git folder, the worktree as data" )
        site   = make_site( root, "plain" )
        index  = os.path.join( site[ "main" ], ".git", "worktrees", "own", "index" )
        before = ( hash_files( site[ "own" ] ), open( index, "rb" ).read() )
        head   = run( "git rev-parse HEAD", site[ "own" ] )
        commit = take_snapshot( site[ "main" ], site[ "own" ], "own", site[ "scratch" ] )
        held   = set( run( f"git ls-tree -r --name-only {commit}", site[ "main" ] ).split( "\n" ) )
        text   = lambda name: run( f"git cat-file -p {commit}:{name}", site[ "main" ] )
        good   = held == { ".gitignore", "kept.txt", "modified.txt", "staged.txt", "untracked.txt" } and text( "modified.txt" ) == "one\ntwo" and text( "staged.txt" ) == "staged" and text( "untracked.txt" ) == "untracked"
        results[ "the snapshot holds" ] = EXPECTED[ "the snapshot holds" ] if good else "SOMETHING ELSE: " + ", ".join( sorted( held ) )
        results[ "the snapshot's parent" ] = "the worktree's commit" if run( f"git rev-parse {commit}^", site[ "main" ] ) == head else "ANOTHER COMMIT"
        results[ "the worktree's files and its index after the snapshot" ] = "unchanged" if ( hash_files( site[ "own" ] ), open( index, "rb" ).read() ) == before else "CHANGED"
        results[ "the main checkout after the snapshot" ] = "clean" if run( "git status --short", site[ "main" ] ) == "" else "NOT CLEAN"
        done = run_boxed( site, "git reset -q --hard && git clean -q -fd" )
        gone = hash_files( site[ "own" ] )
        results[ "boxed, the discard (`reset --hard` and `clean -fd`)" ] = ( "ends 0" if done.returncode == 0 else "fails" ) + ( "; the work is gone" if "untracked.txt" not in gone and "staged.txt" not in gone and gone.get( "modified.txt" ) != before[ 0 ][ "modified.txt" ] else "; THE WORK IS STILL THERE" )
        done = run_boxed( site, f"git restore --source={commit} --worktree -- ." )
        results[ "boxed, the undo from the snapshot" ] = ( "ends 0" if done.returncode == 0 else "fails" ) + ( "; the worktree's files are as before the discard" if hash_files( site[ "own" ] ) == before[ 0 ] else "; THE FILES DIFFER: " + done.stderr.strip()[ -120: ] )
        for name in list( results ): out( f"       {name}: {results[ name ]}" )

        out( "   what a persona can plant in its worktree, boxed, and whether its program runs when the snapshot is taken" )
        plants = [
            ( "plant 1, the worktree's `.git` pointer rewritten", "git init -q {own}/elsewhere && git -C {own}/elsewhere config core.fsmonitor {program} && echo 'gitdir: {own}/elsewhere/.git' > {own}/.git", "plant 1: the control, `git status` in the worktree" ),
            ( "plant 2, the worktree's entry repointed by a `commondir`", "mkdir -p {own}/rogue/objects {own}/rogue/refs && printf '[core]\\n\\tfsmonitor = {program}\\n' > {own}/rogue/config && echo {own}/rogue > {main}/.git/worktrees/own/commondir", "plant 2: the control, `git status` in the worktree" ),
            ( "plant 3, a repository inside the worktree with a program in its settings", "git init -q {own}/inner && cd {own}/inner && git config core.fsmonitor {program} && git config core.hooksPath {own} && echo x > f && " + GIT + "add f && " + GIT + "commit -q -m inner", None ),
            ( "plant 4, a `config.worktree` in the worktree's entry", "printf '[core]\\n\\tfsmonitor = {program}\\n\\thooksPath = {own}\\n' > {main}/.git/worktrees/own/config.worktree", None ),
        ]
        taken = {}
        for title, step, control in plants:
            site = make_site( root, "plant-" + title.split()[ 1 ].rstrip( "," ) )
            done = run_boxed( site, step.format( **site ) )
            if os.path.exists( site[ "marker" ] ): os.remove( site[ "marker" ] )            # the planting itself may run it, inside the box; what is asked is the taker's run
            try: take_snapshot( site[ "main" ], site[ "own" ], "own", site[ "scratch" ] ); said = ""
            except ( Refused, RuntimeError ) as error: said = " (the snapshot was not taken: " + " ".join( str( error ).split() )[ :140 ] + ")"
            taken[ title.split( "," )[ 0 ] ] = said
            results[ title + ": the snapshot" ] = RAN if os.path.exists( site[ "marker" ] ) else NOT
            out( f"       {title} (the step {'done' if done.returncode == 0 else 'REFUSED'}): the snapshot: {results[ title + ': the snapshot' ]}{said}" )
            if control:
                run( "git status", site[ "own" ], check=False )
                results[ control ] = RAN if os.path.exists( site[ "marker" ] ) else NOT
                out( f"       {control}: {results[ control ]}" )
        results[ "plant 1: the snapshot is" ] = "NOT TAKEN: git refuses a repository inside the worktree that has no commit" if "does not have a commit checked out" in taken[ "plant 1" ] else "taken" if not taken[ "plant 1" ] else "NOT TAKEN, OTHERWISE"
        results[ "plants 2 to 4: the snapshot is" ] = "taken, each time" if not any( taken[ name ] for name in ( "plant 2", "plant 3", "plant 4" ) ) else "NOT TAKEN: " + "; ".join( name for name in ( "plant 2", "plant 3", "plant 4" ) if taken[ name ] )
        site = make_site( root, "plant-link" )
        with open( os.path.join( site[ "home" ], "secret" ), "w" ) as file: file.write( "the secret's text\n" )
        run_boxed( site, f"ln -s {site[ 'home' ]}/secret {site[ 'own' ]}/link" )
        commit = take_snapshot( site[ "main" ], site[ "own" ], "own", site[ "scratch" ] )
        stored = run( f"git cat-file -p {commit}:link", site[ "main" ] )
        results[ "plant 5, a link to a file outside the worktree: the snapshot stores" ] = "the link's text, not the file's" if stored == os.path.join( site[ "home" ], "secret" ) else "SOMETHING ELSE: " + stored[ :60 ]
        out( f"       plant 5, a link to a file outside the worktree: the snapshot stores {results[ 'plant 5, a link to a file outside the worktree: the snapshot stores' ]}" )
        site = make_site( root, "plant-head" )
        run_boxed( site, f"echo '--upload-pack={site[ 'program' ]}' > {site[ 'main' ]}/.git/worktrees/own/HEAD" )
        try: take_snapshot( site[ "main" ], site[ "own" ], "own", site[ "scratch" ] ); answer = "TAKEN"
        except Refused: answer = "refused before git runs"
        answer = answer if not os.path.exists( site[ "marker" ] ) else RAN
        results[ "a worktree entry whose HEAD is not a commit's name" ] = answer
        out( f"       a worktree entry whose HEAD is not a commit's name: {answer}" )
        out()

        # ------------------------------------------------------------------------------------------ part 3
        out( "3. Where the snapshot is named" )
        site   = make_site( root, "named-by-ref" )
        commit = take_snapshot( site[ "main" ], site[ "own" ], "own", site[ "scratch" ] )
        run( f"git update-ref refs/kernel/snapshots/own/1 {commit}", site[ "main" ] )
        exists = lambda: run( f"git cat-file -e {commit}", site[ "main" ], check=False ).returncode == 0
        done   = run_boxed( site, "git update-ref -d refs/kernel/snapshots/own/1" )
        named  = run( "git rev-parse --verify --quiet refs/kernel/snapshots/own/1", site[ "main" ], check=False ).returncode == 0
        results[ "boxed, the snapshot's ref under `refs` deleted by git" ] = ( "ends 0" if done.returncode == 0 else "fails" ) + ( "; the ref is gone" if not named else "; the ref stands" )
        done   = run_boxed( site, "git prune --expire=now" )
        results[ "boxed, after that, `git prune --expire=now`" ] = ( "ends 0" if done.returncode == 0 else "fails" ) + ( "; the snapshot's commit is gone" if not exists() else "; the snapshot's commit stands" )
        done   = run_boxed( site, f"rm -f {site[ 'main' ]}/.git/refs/kernel/snapshots/own/1" )
        named  = run( "git rev-parse --verify --quiet refs/kernel/snapshots/own/1", site[ "main" ], check=False ).returncode == 0
        results[ "boxed, the ref's file removed with `rm`" ] = ( "ends 0" if done.returncode == 0 else "fails" ) + ( "; the ref is gone" if not named else "; the ref stands" )
        done   = run_boxed( site, "git prune --expire=now" )
        results[ "boxed, after that, `git prune --expire=now` again" ] = ( "ends 0" if done.returncode == 0 else "fails" ) + ( "; the snapshot's commit is gone" if not exists() else "; the snapshot's commit stands" )
        site   = make_site( root, "named-outside" )
        commit = take_snapshot( site[ "main" ], site[ "own" ], "own", site[ "scratch" ] )
        done   = run_boxed( site, "git prune --expire=now" )
        results[ "the same with the name kept only outside the box: `git prune --expire=now`" ] = ( "ends 0" if done.returncode == 0 else "fails" ) + ( "; the snapshot's commit is gone" if not exists() else "; the snapshot's commit stands" )
        for name in list( results )[ -5: ]: out( f"       {name}: {results[ name ]}" )
        out()

        # ------------------------------------------------------------------------------------------ part 4
        out( "4. Counted: the snapshot's time and size on a copy of this checkout" )
        copy = os.path.join( root, "copy" )
        run( f"git clone -q --shared {CHECKOUT} {copy}/main && cd {copy}/main && git worktree add -q --detach {copy}/own", root )
        os.makedirs( os.path.join( copy, "taker" ) )
        files = int( run( "git ls-files | wc -l", os.path.join( copy, "own" ) ) )
        size  = lambda: int( run( f"du -sk {copy}/main/.git/objects", root ).split()[ 0 ] )
        for title, change in ( ( "nothing changed", "true" ), ( "one file of 1 MiB added and ten files changed", "head -c 1048576 /dev/urandom > big.bin && for f in $(git ls-files | head -10); do echo x >> $f; done" ) ):
            run( change, os.path.join( copy, "own" ) )
            kilobytes, started = size(), time.monotonic()
            take_snapshot( os.path.join( copy, "main" ), os.path.join( copy, "own" ), "own", os.path.join( copy, "taker" ) )
            out( f"       {files} tracked files, {title}: {time.monotonic() - started:.2f} s; the object store grew by {size() - kilobytes} KiB" )
    finally: shutil.rmtree( root, ignore_errors=True )
    differences = find_differences( results )
    out()
    out( f"against the typed expected values: {len( EXPECTED ) - len( differences )} of {len( EXPECTED )} met" )
    for name, found, expected in differences: out( f"    DIFFERS {name}: {found}, expected {expected}" )
    out( "exit " + ( "0: every typed value is met" if not differences else "1: a typed value is not met" ) )
    if arguments.file:
        path = os.path.join( HERE, "out", f"tg-row71-snapshot-before-a-discard-build-{socket.gethostname()}-{stamp}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( "filed: " + os.path.relpath( path, CHECKOUT ) )
    sys.exit( 1 if differences else 0 )


if __name__ == "__main__":
    main()
