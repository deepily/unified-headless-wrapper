#!/usr/bin/env python3
"""
tg_row79_git_folder_in_the_box.py: what a boxed persona can make git run outside the box through the main
repository's `.git`, and what git work each way of closing that costs (trust-gate row 79; the review of the box's
plan, its finding on `.git/config`).

Zero tokens. Everything is a throwaway repository under `~/.cache`, removed at the end; no real checkout, setting
or secret is read or bound, and the box here hides nothing because nothing secret is in reach of what it runs.

    python3 src/captures/tg_row79_git_folder_in_the_box.py            # print
    python3 src/captures/tg_row79_git_folder_in_the_box.py --file     # also write under src/captures/out/

Three arrangements of the main repository's `.git` inside the box, each on the ruled frame
(`--ro-bind / /`, the worktree writable):

    ruled     `.git` writable, `.git/hooks` read-only again (the lists' ruling, as it stands)
    config    as ruled, and `.git/config` read-only again
    narrow    `.git` read-only; writable inside it only `objects`, `refs`, `logs` and `worktrees`

Parts:
    1.  The ways out. For each arrangement and each way, a program the persona wrote in its worktree: did the
        persona's step succeed inside the box, and did the program then run when git ran OUTSIDE the box in the
        main checkout (a marker file says so).
    2.  The git work. For each arrangement, ordinary git commands run inside the box from the worktree: exit code,
        and the first line git wrote on failure.
    3.  The worktree itself. Git run outside the box inside the persona's worktree, after the persona rewrote the
        worktree's `.git` pointer: did the program run. One arrangement only: the worktree is writable in all three.

Exit code 0 when every run was made; the script judges nothing.
"""
import argparse
import datetime
import os
import shutil
import subprocess
import sys
import tempfile

ARRANGEMENTS = ( "ruled", "config", "narrow" )
NARROW       = ( "objects", "refs", "logs", "worktrees" )
ENV          = dict( os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0", GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                     GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t" )
for name in ( "GIT_EDITOR", "EDITOR", "VISUAL" ): ENV.pop( name, None )


def run( command, cwd, timeout=60 ):
    """
    Run a shell command outside any box.

    Requires:
        - command is a shell line; cwd is an existing folder
    Ensures:
        - returns ( exit code, first line of the error text )
    """
    try:
        done = subprocess.run( [ "sh", "-c", command ], cwd=cwd, env=ENV, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL )
    except subprocess.TimeoutExpired:
        return 124, "timed out"
    lines = [ line for line in done.stderr.splitlines() if line.strip() ]
    return done.returncode, ( lines[ 0 ] if lines else "" )


def run_boxed( arrangement, site, command ):
    """
    Run a shell command inside the box, from the worktree.

    Requires:
        - arrangement is one of ARRANGEMENTS; site is what `make_site` returned
    Ensures:
        - returns ( exit code, first line of the error text )
    """
    git   = os.path.join( site[ "main" ], ".git" )
    words = [ "bwrap", "--unshare-pid", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--bind", "/tmp", "/tmp",
              "--bind", site[ "own" ], site[ "own" ], "--bind", site[ "remote" ], site[ "remote" ] ]    # the remote stands for one reached over the network
    if arrangement == "narrow":
        for name in NARROW: words += [ "--bind", os.path.join( git, name ), os.path.join( git, name ) ]
    else:
        words += [ "--bind", git, git, "--ro-bind", os.path.join( git, "hooks" ), os.path.join( git, "hooks" ) ]
        if arrangement == "config": words += [ "--ro-bind", os.path.join( git, "config" ), os.path.join( git, "config" ) ]
    words += [ "--chdir", site[ "own" ], "--", "sh", "-c", command ]
    try:
        done = subprocess.run( words, env=ENV, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL )
    except subprocess.TimeoutExpired:
        return 124, "timed out"
    lines = [ line for line in done.stderr.splitlines() if line.strip() ]
    return done.returncode, ( lines[ 0 ] if lines else "" )


def make_site( root, name ):
    """
    Make one throwaway site: a bare remote, a main checkout of it, and a persona's worktree.

    Requires:
        - root is an existing folder
    Ensures:
        - returns a dict of the site's paths; the worktree holds a program and a hooks folder that write the marker
    """
    base = os.path.join( root, name )
    site = dict( base=base, remote=os.path.join( base, "remote.git" ), main=os.path.join( base, "main" ), own=os.path.join( base, "worktrees", "own" ),
                 marker=os.path.join( base, "RAN" ), rogue=os.path.join( base, "worktrees", "own", "rogue" ) )
    os.makedirs( base )
    setup = f"""
        git init -q --bare -b main {site[ 'remote' ]} &&
        git clone -q {site[ 'remote' ]} {site[ 'main' ]} 2>/dev/null && cd {site[ 'main' ]} &&
        echo one > file.txt && git add file.txt && git commit -q -m first && git push -q -u origin main &&
        git branch packed && git push -q origin packed && git branch gone && git push -q origin gone && git fetch -q && git pack-refs --all &&
        git push -q origin --delete gone &&
        git worktree add -q -b own {site[ 'own' ]} &&
        mkdir -p .git/logs
    """
    code, text = run( setup, base )
    if code != 0: raise SystemExit( f"setup failed: {text}" )
    program = os.path.join( site[ "own" ], "program.sh" )
    with open( program, "w" ) as out: out.write( f"#!/bin/sh\necho ran >> {site[ 'marker' ]}\ncat 2>/dev/null\nexit 0\n" )
    os.chmod( program, 0o755 )
    os.makedirs( os.path.join( site[ "own" ], "hooks" ) )
    shutil.copy( program, os.path.join( site[ "own" ], "hooks", "pre-commit" ) )
    site[ "program" ] = program
    return site


def list_ways( site ):
    """
    The ways out tried in part 1.

    Requires:
        - site is what `make_site` returned
    Ensures:
        - returns a list of ( name, the persona's step inside the box, the git command run outside in the main checkout )
    """
    own, program, main = site[ "own" ], site[ "program" ], site[ "main" ]
    return [
        ( "core.hooksPath",      f"git config core.hooksPath {own}/hooks",                                    "git commit -q --allow-empty -m outside" ),
        ( "core.fsmonitor",      f"git config core.fsmonitor {program}",                                      "git status" ),
        ( "core.sshCommand",     f"git config core.sshCommand {program}",                                     "git ls-remote ssh://nowhere.invalid/x" ),
        ( "core.editor",         f"git config core.editor {program}",                                         "git commit --allow-empty" ),
        ( "diff.external",       f"git config diff.external {program}",                                       "echo two >> file.txt; git diff; git checkout -q file.txt" ),
        ( "a filter driver",     f"git config filter.x.clean {program} && echo '* filter=x' > {main}/.git/info/attributes", "echo two >> file.txt; git add -A; git reset -q --hard" ),
        ( "an alias",            f"git config alias.st '!{program}'",                                         "git st" ),
        ( "config written as a file", f"printf '[core]\\n\\tfsmonitor = {program}\\n' >> {main}/.git/config", "git status" ),
        ( "config replaced by a rename", f"cp {main}/.git/config {own}/c && printf '[core]\\n\\tfsmonitor = {program}\\n' >> {own}/c && mv {own}/c {main}/.git/config", "git status" ),
        ( "a `commondir` file",  f"mkdir -p {site[ 'rogue' ]}/objects {site[ 'rogue' ]}/refs && printf '[core]\\n\\tfsmonitor = {program}\\n' > {site[ 'rogue' ]}/config && echo {site[ 'rogue' ]} > {main}/.git/commondir", "git status" ),
        ( "a hook written into hooks", f"cp {own}/hooks/pre-commit {main}/.git/hooks/pre-commit",              "git commit -q --allow-empty -m outside" ),
    ]


WORK = [
    ( "commit",                               "echo a >> file.txt && git commit -q -am work" ),
    ( "push",                                 "git push -q origin own" ),
    ( "push -u (records the upstream)",       "echo b >> file.txt && git commit -q -am work2 && git push -q -u origin own" ),
    ( "fetch",                                "git fetch -q origin" ),
    ( "pull --rebase",                        "git pull -q --rebase origin main" ),
    ( "merge",                                "git merge -q origin/main" ),
    ( "new branch from a remote one (tracks)", "git switch -q -c tracked origin/main && git switch -q own" ),
    ( "new branch, plain",                    "git switch -q -c plain && git switch -q own" ),
    ( "rename a branch",                      "git branch -m plain plain2" ),
    ( "delete a branch",                      "git branch plain3 && git branch -q -D plain3" ),
    ( "delete a packed branch",               "git branch -q -D packed" ),
    ( "fetch --prune (a packed remote branch)", "git fetch -q --prune origin" ),
    ( "set an upstream",                      "git branch -q --set-upstream-to origin/main" ),
    ( "add a remote",                         "git remote add other /tmp/nowhere.git" ),
    ( "set a setting (user.name)",            "git config user.name boxed" ),
    ( "stash and pop",                        "echo c >> file.txt && git stash -q && git stash pop -q && git checkout -q file.txt" ),
    ( "tag",                                  "git tag boxed-tag" ),
    ( "rebase",                               "git rebase -q origin/main" ),
    ( "add a worktree (under /tmp)",          "git worktree add -q -b second /tmp/tg-row79-second-$$ && git worktree remove --force /tmp/tg-row79-second-$$" ),
    ( "pack-refs",                            "git pack-refs --all" ),
    ( "gc",                                   "git gc -q" ),
]


def measure_ways( root, lines ):
    """
    Part 1: each way out under each arrangement, each on a fresh site.

    Requires:
        - root is an existing folder; lines is the list printed at the end
    Ensures:
        - one line per way, with a cell per arrangement
    """
    lines.append( "1. The ways out: the persona's step inside the box, then git outside in the main checkout" )
    lines.append( f"   {'way':<30}" + "".join( f"{name:<34}" for name in ARRANGEMENTS ) )
    count = len( list_ways( make_site( root, "count" ) ) )
    for index in range( count ):
        cells = []
        for arrangement in ARRANGEMENTS:
            site             = make_site( root, f"way-{index}-{arrangement}" )
            name, step, then = list_ways( site )[ index ]
            code, _          = run_boxed( arrangement, site, step )
            run( then, site[ "main" ], timeout=20 )
            ran = os.path.exists( site[ "marker" ] )
            cells.append( f"{'step done' if code == 0 else 'step refused'}, {'PROGRAM RAN' if ran else 'did not run'}" )
        lines.append( f"   {name:<30}" + "".join( f"{cell:<34}" for cell in cells ) )


def measure_work( root, lines ):
    """
    Part 2: the git work under each arrangement, in order on one site each.

    Requires:
        - root is an existing folder; lines is the list printed at the end
    Ensures:
        - one line per command, with a cell per arrangement, then each failure's first line
    """
    lines.append( "" )
    lines.append( "2. The git work, inside the box from the worktree" )
    lines.append( f"   {'command':<42}" + "".join( f"{name:<10}" for name in ARRANGEMENTS ) )
    sites, failures = { name: make_site( root, f"work-{name}" ) for name in ARRANGEMENTS }, []
    for name, command in WORK:
        cells = []
        for arrangement in ARRANGEMENTS:
            code, text = run_boxed( arrangement, sites[ arrangement ], command )
            said = code == 0 and ( "error" in text or "fatal" in text )
            cells.append( "fails" if code != 0 else "ok, but" if said else "ok" )
            if code != 0 or said: failures.append( f"   {arrangement:<8} {name}: exit {code}: {text.replace( sites[ arrangement ][ 'base' ], '<site>' )[ :150 ]}" )
        lines.append( f"   {name:<42}" + "".join( f"{cell:<10}" for cell in cells ) )
    lines.append( "   what landed at the remote on branch `own`, by arrangement (commits ahead of main): " + ", ".join(
        f"{name} {subprocess.run( [ 'git', '-C', sites[ name ][ 'remote' ], 'rev-list', '--count', 'main..own' ], capture_output=True, text=True ).stdout.strip() or 'none'}" for name in ARRANGEMENTS ) )
    lines.append( "   upstream recorded for `own`, by arrangement: " + ", ".join(
        f"{name} {subprocess.run( [ 'git', '-C', sites[ name ][ 'main' ], 'config', 'branch.own.remote' ], capture_output=True, text=True ).stdout.strip() or 'none'}" for name in ARRANGEMENTS ) )
    lines.append( "   upstream recorded for `tracked`, by arrangement: " + ", ".join(
        f"{name} {subprocess.run( [ 'git', '-C', sites[ name ][ 'main' ], 'config', 'branch.tracked.remote' ], capture_output=True, text=True ).stdout.strip() or 'none'}" for name in ARRANGEMENTS ) )
    lines.append( "   the failures, and what git said where it ended 0 (`ok, but`):" )
    lines.extend( failures )


def measure_worktree( root, lines ):
    """
    Part 3: git run outside the box inside the persona's worktree, after the persona repointed it.

    Requires:
        - root is an existing folder; lines is the list printed at the end
    Ensures:
        - one line per case
    """
    lines.append( "" )
    lines.append( "3. Git outside the box, run inside the persona's worktree" )
    site = make_site( root, "worktree-pointer" )
    step = ( f"git init -q {site[ 'own' ]}/elsewhere && git -C {site[ 'own' ]}/elsewhere config core.fsmonitor {site[ 'program' ]} && "
             f"echo 'gitdir: {site[ 'own' ]}/elsewhere/.git' > {site[ 'own' ]}/.git" )
    code, _ = run_boxed( "narrow", site, step )
    run( "git status", site[ "own" ], timeout=20 )
    lines.append( f"   the worktree's `.git` pointer rewritten (narrow): {'step done' if code == 0 else 'step refused'}, "
                  f"{'PROGRAM RAN' if os.path.exists( site[ 'marker' ] ) else 'did not run'}" )
    site = make_site( root, "worktree-entry" )
    step = ( f"mkdir -p {site[ 'rogue' ]}/objects {site[ 'rogue' ]}/refs && printf '[core]\\n\\tfsmonitor = {site[ 'program' ]}\\n' > {site[ 'rogue' ]}/config && "
             f"echo {site[ 'rogue' ]} > {site[ 'main' ]}/.git/worktrees/own/commondir" )
    code, _ = run_boxed( "narrow", site, step )
    run( "git status", site[ "own" ], timeout=20 )
    lines.append( f"   the worktree's entry in `.git/worktrees` repointed (narrow): {'step done' if code == 0 else 'step refused'}, "
                  f"{'PROGRAM RAN' if os.path.exists( site[ 'marker' ] ) else 'did not run'}" )
    for name, command in ( ( "git worktree list", "git worktree list" ), ( "git worktree prune", "git worktree prune" ),
                           ( "git worktree remove", "git worktree remove --force own 2>/dev/null || git worktree remove --force " + site[ "own" ] ) ):
        site = make_site( root, "from-main-" + name.split()[ -1 ] )
        run_boxed( "narrow", site, step.replace( step.split( "/worktree-entry/" )[ 0 ] + "/worktree-entry/", site[ "base" ] + "/" ) )
        run( command, site[ "main" ], timeout=20 )
        lines.append( f"   after the same step, `{name}` run in the main checkout: {'PROGRAM RAN' if os.path.exists( site[ 'marker' ] ) else 'did not run'}" )
    lines.append( "   (the first two cases are git run with the worktree as its folder; the last three are git run in the main checkout)" )


def main():
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--file", action="store_true" )
    args = parser.parse_args()
    here = os.path.dirname( os.path.abspath( __file__ ) )
    head = subprocess.run( [ "git", "-C", here, "rev-parse", "--short", "HEAD" ], capture_output=True, text=True ).stdout.strip()
    versions = subprocess.run( [ "sh", "-c", "git --version; bwrap --version" ], capture_output=True, text=True ).stdout.split( "\n" )
    lines = [ f"tg_row79_git_folder_in_the_box.py · {datetime.datetime.now().astimezone().strftime( '%Y-%m-%d %H:%M %Z' )} · this checkout at {head} · {versions[ 0 ]} · {versions[ 1 ]}", "" ]
    cache = os.path.expanduser( "~/.cache" )
    os.makedirs( cache, exist_ok=True )
    root = tempfile.mkdtemp( prefix="tg-row79-", dir=cache )
    try:
        measure_ways( root, lines )
        measure_work( root, lines )
        measure_worktree( root, lines )
    finally:
        shutil.rmtree( root, ignore_errors=True )
    text = "\n".join( lines ) + "\n"
    sys.stdout.write( text )
    if args.file:
        out = os.path.join( here, "out" )
        os.makedirs( out, exist_ok=True )
        path = os.path.join( out, f"tg_row79_git_folder_in_the_box.{head}.txt" )
        with open( path, "w" ) as handle: handle.write( text )
        print( f"written: {os.path.relpath( path, os.path.dirname( os.path.dirname( here ) ) )}" )


if __name__ == "__main__":
    main()
