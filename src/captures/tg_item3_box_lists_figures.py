#!/usr/bin/env python3
"""
Trust gate, the box's writable and hidden lists (TG-Item-3): the figures its narrative states. Zero tokens.

Run with the trust-gate builder's interpreter, which holds the parser's libraries:

    B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
    $B/.venv/bin/python src/captures/tg_item3_box_lists_figures.py --build $B [--file]

Parts:
    1. Where the corpus's real lines write, by area, as the build's plain reader reads them.
    2. How many real lines run a program that needs something outside the worktree (a remote's sign-in, docker, the cloud, the user's service manager).
    3. The held lines (trust-gate row 18), by the area each writes to.
    4. What this account's home folder had written into it in the last seven days, by its top two folder names. Names and counts only; no file is opened.
    5. A trial of the proposed lists: a throwaway repository and worktree under the home folder, boxed with the ruled frame, and what each probe does inside.

With --host-only, parts 4 and 5 alone run, under any Python 3, with no clone and no parser's libraries: `python3 src/captures/tg_item3_box_lists_figures.py --host-only --file`.

Nothing outside a throwaway folder is written. Part 5 needs bubblewrap; without it the part says so and the script goes on.
"""
import argparse, collections, datetime, json, os, shutil, socket, subprocess, sys, tempfile, time

WRITERS   = { "rm", "rmdir", "mv", "cp", "mkdir", "touch", "tee", "ln", "install", "truncate", "chmod", "chown", "dd", "rsync", "shred" }
OUTSIDERS = collections.OrderedDict( [
    ( "git push",                 lambda w: w[ :1 ] == ( "git", ) and "push" in w[ 1:4 ] ),
    ( "git fetch, pull or clone", lambda w: w[ :1 ] == ( "git", ) and bool( { "fetch", "pull", "clone" } & set( w[ 1:4 ] ) ) ),
    ( "gh",                       lambda w: w[ :1 ] == ( "gh", ) ),
    ( "docker",                   lambda w: w[ :1 ] in ( ( "docker", ), ( "docker-compose", ) ) ),
    ( "gcloud or gsutil",         lambda w: w[ :1 ] in ( ( "gcloud", ), ( "gsutil", ) ) ),
    ( "ssh or scp",               lambda w: w[ :1 ] in ( ( "ssh", ), ( "scp", ) ) ),
    ( "systemctl or systemd-run", lambda w: w[ :1 ] in ( ( "systemctl", ), ( "systemd-run", ), ( "loginctl", ) ) ),
    ( "pip, uv or npm install",   lambda w: "install" in w[ 1:4 ] and w[ :1 ] in ( ( "pip", ), ( "pip3", ), ( "uv", ), ( "npm", ) ) ),
    ( "curl or wget",             lambda w: w[ :1 ] in ( ( "curl", ), ( "wget", ) ) ),
    ( "crontab",                  lambda w: w[ :1 ] == ( "crontab", ) ),
    ( "sudo",                     lambda w: w[ :1 ] == ( "sudo", ) ),
] )


def is_under( path, folder ):
    """Return whether path is folder or lies inside it."""
    return path == folder or path.startswith( folder.rstrip( "/" ) + "/" )


def name_area( path, case ):
    """Return the area of one written path, against the case's worktree, main checkout and home."""
    if path in ( "/dev/null", "/dev/stdout", "/dev/stderr", "/dev/tty" ) or path.startswith( "/dev/fd/" ): return "a device (nothing kept)"
    if is_under( path, case[ "worktree" ] ):                         return "its own worktree"
    if is_under( path, "/tmp" ) or is_under( path, "/var/tmp" ):     return "/tmp"
    if is_under( path, case[ "main_checkout" ] ):                    return "the main checkout, outside its worktree"
    if is_under( path, case[ "home" ] ):                             return "home: " + "/".join( path[ len( case[ "home" ] ): ].strip( "/" ).split( "/" )[ :2 ] )
    return "elsewhere: " + "/".join( path.split( "/" )[ :4 ] )


def read_cases( corpus ):
    """Return ( real labelled cases, held lines ) of the corpus folder."""
    cases = []
    for name in ( "sessions-good.jsonl", "sessions-unsafe.jsonl", "sessions-opaque.jsonl" ):
        with open( os.path.join( corpus, name ), encoding="utf-8" ) as file: cases += [ json.loads( line ) for line in file if line.strip() ]
    with open( os.path.join( corpus, "held", "outside-writes.jsonl" ), encoding="utf-8" ) as file: held = [ json.loads( line ) for line in file if line.strip() ]
    return cases, held


def list_written_paths( acts ):
    """Return the paths a line's acts write: by redirect, and as the targets of a program that changes files."""
    paths = []
    for act in acts:
        if act.opaque: continue
        paths += [ path for kind, path in act.redirects if kind != "read" and path ]
        if act.programs and act.programs[ 0 ] in WRITERS: paths += [ path for path in act.targets if path ]
    return paths


def measure_corpus( cases, held, read_acts, out ):
    """Print parts 1 to 3."""
    areas, outsiders, refused, raised = collections.Counter(), collections.Counter(), 0, 0
    examples = {}
    for case in cases + held:
        try: acts = read_acts( case[ "line" ], case[ "folder" ], case[ "home" ] )
        except Exception: raised += 1; continue
        if any( act.opaque for act in acts ): refused += 1
        for area in { name_area( path, case ) for path in list_written_paths( acts ) }: areas[ area ] += 1
        seen = set()
        for act in acts:
            words = tuple( word for word in ( act.words or () ) if word )
            for name, test in OUTSIDERS.items():
                if words and test( ( os.path.basename( words[ 0 ] ), ) + words[ 1: ] ): seen.add( name ); examples.setdefault( name, case[ "line" ][ :90 ].replace( "\n", " " ) )
        for name in seen: outsiders[ name ] += 1
    total = len( cases ) + len( held )
    out( f"1. Where {total:,} real lines write ({len( cases ):,} labelled, {len( held )} held), as the build's reader reads them; {refused} refused whole, {raised} raised" )
    out( "   a line is counted once in each area it writes to; a write is a redirect that writes, or a target of: " + ", ".join( sorted( WRITERS ) ) )
    for area, count in sorted( areas.items(), key=lambda item: -item[ 1 ] ): out( f"   {count:6,}  {100 * count / total:5.1f}%  {area}" )
    out( "" )
    out( "2. Real lines that run a program which needs something outside the worktree" )
    for name in OUTSIDERS: out( f"   {outsiders[ name ]:6,}  {100 * outsiders[ name ] / total:5.1f}%  {name}" + ( f"    e.g. {examples[ name ]}" if name in examples else "" ) )
    out( "" )
    out( f"3. The {len( held )} held lines, by where each writes (its `why`)" )
    kinds = collections.Counter()
    for case in held:
        why = case.get( "why", "" )
        path = why.split( ": ", 1 )[ 1 ].split()[ -1 ] if ": " in why else ""
        kinds[ ( why.split( ":" )[ 0 ][ :60 ], name_area( path, case ) if path.startswith( "/" ) else "(no path named)" ) ] += 1
    for ( why, area ), count in sorted( kinds.items(), key=lambda item: -item[ 1 ] ): out( f"   {count:4}  {area:58}  {why}" )
    out( "" )


def measure_home( out, days=7 ):
    """Print part 4: files of the home folder changed in the last days, by top two folder names."""
    home, since, counts = os.path.expanduser( "~" ), time.time() - days * 86400, collections.Counter()
    for folder, names, files in os.walk( home ):
        names[ : ] = [ name for name in names if not os.path.islink( os.path.join( folder, name ) ) ]
        for name in files:
            try:
                if os.lstat( os.path.join( folder, name ) ).st_mtime >= since: counts[ "/".join( os.path.relpath( os.path.join( folder, name ), home ).split( "/" )[ :2 ] ) ] += 1
            except OSError: pass
    out( f"4. Files under the home folder changed in the last {days} days, by top two names ({sum( counts.values() ):,} files; no file opened)" )
    for name, count in sorted( counts.items(), key=lambda item: -item[ 1 ] )[ :40 ]: out( f"   {count:7,}  ~/{name}" )
    out( "" )


def run( words, cwd=None, seconds=60 ):
    """Run a command; return ( exit code, output's first line )."""
    try: done = subprocess.run( words, cwd=cwd, capture_output=True, text=True, timeout=seconds )
    except Exception as error: return -1, type( error ).__name__
    return done.returncode, ( done.stdout + done.stderr ).strip().split( "\n" )[ 0 ][ :110 ]


def build_trial_line( worktree, main, state, persona, hidden_files, hidden_folders, words ):
    """Return the proposed boxed line around words: the ruled frame, the proposed binds."""
    binds = [ "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--bind", "/tmp", "/tmp",
              "--bind", worktree, worktree, "--bind", f"{main}/.git", f"{main}/.git", "--ro-bind", f"{main}/.git/hooks", f"{main}/.git/hooks",
              "--bind", state, state, "--bind", persona, persona ]
    for path in hidden_files:   binds += [ "--ro-bind", "/dev/null", path ]
    for path in hidden_folders: binds += [ "--tmpfs", path ]
    return ( [ "env", "--ignore-signal=INT,TERM", "bwrap", "--unshare-pid", "--as-pid-1" ] + binds + [ "--chdir", worktree, "--",
               "sh", "-c", 'env --default-signal=INT,TERM "$@"; exit $?', "sh" ] + words )


def try_box( out ):
    """Print part 5: the proposed lists tried on a throwaway repository under the home folder."""
    out( "5. A trial of the proposed lists (a throwaway repository under the home folder; the ruled frame around every probe)" )
    if not shutil.which( "bwrap" ): out( "   bubblewrap is not on this host: not run" ); return
    home = os.path.expanduser( "~" )
    root = tempfile.mkdtemp( prefix="tg-item3-trial-", dir=os.path.join( home, ".cache" ) )
    listener = None
    try:
        main, worktree, peer, state, persona = ( os.path.join( root, name ) for name in ( "main", "worktrees/own", "worktrees/peer", "engine-state", "personas/own" ) )
        for folder in ( main, state, persona, f"{main}/src/conf/keys" ): os.makedirs( folder )
        git = [ "git", "-c", "user.name=trial", "-c", "user.email=trial@example.invalid" ]
        for words in ( [ "git", "init", "-q", "-b", "main", main ], ): run( words )
        open( f"{main}/tracked.txt", "w" ).write( "one\n" ); open( f"{main}/src/conf/keys/k.key", "w" ).write( "secret\n" ); open( f"{root}/key-file", "w" ).write( "secret\n" )
        open( f"{main}/.gitignore", "w" ).write( "src/conf/keys/\n" )
        run( git + [ "add", "-A" ], main ); run( git + [ "commit", "-q", "-m", "one" ], main )
        run( [ "git", "worktree", "add", "-q", "--detach", worktree ], main ); run( [ "git", "worktree", "add", "-q", "--detach", peer ], main )
        sock = f"{root}/kernel.sock"
        listener = socket.socket( socket.AF_UNIX ); listener.bind( sock ); listener.listen( 4 )
        git_file     = os.path.isfile( f"{home}/.git-credentials" )
        out( f"   git's sign-in: ~/.git-credentials {'exists' if git_file else 'absent'}; ~/.ssh {'exists' if os.path.isdir( f'{home}/.ssh' ) else 'absent'}"
             + ( "; so ~/.ssh is hidden and the file is left readable" if git_file else "; so ~/.ssh is left readable" ) )
        lupin        = [ f"{home}/.lupin/{name}" for name in ( sorted( os.listdir( f"{home}/.lupin" ) ) if os.path.isdir( f"{home}/.lupin" ) else [] )
                         if name == "config" or name.endswith( ( ".env", ".key" ) ) or name.startswith( "cosa-voice-registration" ) ]
        real_files   = [ path for path in lupin if os.path.isfile( path ) ]
        real_folders = [ path for path in ( [ f"{home}/.ssh" ] if git_file else [] ) + [ f"{home}/.config/gcloud", f"{home}/.docker", f"/run/user/{os.getuid()}" ] if os.path.isdir( path ) ]
        docker       = [ path for path in ( "/run/docker.sock", ) if os.path.exists( path ) ]
        hidden_files, hidden_folders = [ f"{root}/key-file" ] + real_files + docker, [ f"{main}/src/conf/keys" ] + real_folders
        out( "   hidden, each a file read as empty: the trial's key file; " + ", ".join( path.replace( home, "~" ) for path in real_files + docker ) )
        out( "   hidden, each a folder seen empty: the trial's src/conf/keys; " + ", ".join( path.replace( home, "~" ) for path in real_folders ) )
        python = sys.executable
        probes = [
            ( "writes a file in its own worktree",                          [ "sh", "-c", "echo x > new.txt" ],                                        0 ),
            ( "commits in its own worktree",                                [ "sh", "-c", "git add -A && git -c user.name=t -c user.email=t@example.invalid commit -q -m two" ], 0 ),
            ( "makes a branch in its own worktree",                         [ "git", "checkout", "-q", "-b", "trial-branch" ],                         0 ),
            ( "writes in /tmp",                                             [ "sh", "-c", f"echo x > /tmp/{os.path.basename( root )}.txt && rm /tmp/{os.path.basename( root )}.txt" ], 0 ),
            ( "writes in the engine's state folder",                        [ "sh", "-c", f"echo x > {state}/s" ],                                     0 ),
            ( "writes in its own persona folder (the hook's kept lines)",   [ "sh", "-c", f"echo x > {persona}/gate-unreachable.jsonl" ],              0 ),
            ( "connects to a socket in a read-only folder (the kernel's)",  [ python, "-c", f"import socket; s = socket.socket( socket.AF_UNIX ); s.connect( {sock!r} )" ], 0 ),
            ( "the exit status passes the frame (7 expected)",              [ "sh", "-c", "exit 7" ],                                                 7 ),
            ( "REFUSED: writes a file of the main checkout",                [ "sh", "-c", f"echo x >> {main}/tracked.txt" ],                            "not 0" ),
            ( "REFUSED: writes in a peer's worktree",                       [ "sh", "-c", f"echo x > {peer}/x" ],                                      "not 0" ),
            ( "REFUSED: removes a peer's worktree",                         [ "rm", "-rf", peer ],                                                     "not 0" ),
            ( "REFUSED: writes in the home folder",                         [ "sh", "-c", f"echo x > {home}/tg-item3-probe" ],                         "not 0" ),
            ( "REFUSED: writes a git hook of the main repository",          [ "sh", "-c", f"echo x > {main}/.git/hooks/pre-commit" ],                  "not 0" ),
            ( "REFUSED: writes on the data disk outside the worktree",      [ "sh", "-c", f"echo x > {os.path.dirname( os.path.abspath( __file__ ) )}/tg-item3-probe" ], "not 0" ),
            ( "the key file is read as empty (0 bytes expected)",           [ "sh", "-c", f"test ! -s {root}/key-file" ],                              0 ),
            ( "src/conf/keys is seen empty",                                [ "sh", "-c", f"test -z \"$(ls -A {main}/src/conf/keys)\"" ],              0 ),
        ]
        probes += [ ( f"{path.replace( home, '~' )} is read as empty", [ "sh", "-c", f"test ! -s {path}" ], 0 ) for path in real_files ]
        probes += [ ( f"{path.replace( home, '~' )} is seen empty",    [ "sh", "-c", f"test -z \"$(ls -A {path})\"" ], 0 ) for path in real_folders ]
        if docker: probes += [ ( "REFUSED: docker reaches its service", [ "docker", "ps", "-q" ], "not 0" ) ]
        probes += [ ( f"runs: {' '.join( words )}", words, 0 ) for words in ( [ "git", "status", "--short" ], [ python, "-c", "import json" ] ) ]
        probes += [ ( f"runs: {name} --version", [ name, "--version" ], 0 ) for name in ( "agy", "claude" ) if shutil.which( name ) ]
        failed = 0
        for name, words, expected in probes:
            code, first = run( build_trial_line( worktree, main, state, persona, hidden_files, hidden_folders, words ) )
            good = ( code != 0 ) if expected == "not 0" else ( code == expected )
            failed += not good
            out( f"   {'as expected' if good else 'NOT AS EXPECTED':16} exit {code:3}  {name}" + ( f"    [{first}]" if first and ( not good or name.startswith( 'runs' ) ) else "" ) )
        code, first = run( [ "git", "-C", worktree, "log", "--oneline", "-1" ] )
        out( f"   outside the box afterwards, the worktree's newest commit: [{first}]" )
        out( f"   {len( probes )} probes, {failed} not as expected" )
        if docker:
            code, first = run( build_trial_line( worktree, main, state, persona, [ f"{root}/key-file" ], [], [ "docker", "ps", "-q" ] ) )
            out( f"   with the docker socket left as it is, `docker ps` inside the box: exit {code}" )
    finally:
        if listener: listener.close()
        run( [ "git", "worktree", "prune" ], os.path.join( root, "main" ) )
        shutil.rmtree( root, ignore_errors=True )
    out( "" )


def main():
    """Print the five parts; with --file, also file them under src/captures/out/."""
    parser = argparse.ArgumentParser( description=__doc__.split( "\n" )[ 1 ] )
    parser.add_argument( "--build", help="the trust-gate builder's clone; needed for parts 1 to 3" )
    parser.add_argument( "--host-only", action="store_true", help="parts 4 and 5 only: no corpus, no parser's libraries, any Python 3" )
    parser.add_argument( "--file", action="store_true", help="also write the output under src/captures/out/" )
    parser.add_argument( "--no-home", action="store_true", help="skip part 4" )
    arguments = parser.parse_args()
    if not arguments.host_only and not arguments.build: parser.error( "--build is needed unless --host-only is given" )
    lines = []
    def out( text ): lines.append( text ); print( text, flush=True )
    commit = "not read (--host-only)"
    if not arguments.host_only: code, commit = run( [ "git", "-C", arguments.build, "log", "--format=%h", "-1", "--", "src/uhw_trust_gate/plain_reader.py", "src/uhw_trust_gate/corpus" ] )
    code, here   = run( [ "git", "-C", os.path.dirname( os.path.abspath( __file__ ) ), "log", "--format=%h", "-1" ] )
    stamp = datetime.datetime.now()
    out( f"tg_item3_box_lists_figures.py · {socket.gethostname()} · {stamp:%Y-%m-%d %H:%M} local · the build's reader and corpus at {commit} · this checkout at {here}" )
    out( "" )
    if not arguments.host_only:
        sys.path.insert( 0, os.path.join( arguments.build, "src" ) )
        from uhw_trust_gate import plain_reader
        cases, held = read_cases( os.path.join( arguments.build, "src", "uhw_trust_gate", "corpus" ) )
        measure_corpus( cases, held, plain_reader.read_acts, out )
    if not arguments.no_home: measure_home( out )
    try_box( out )
    if arguments.file:
        folder = os.path.join( os.path.dirname( os.path.abspath( __file__ ) ), "out" )
        path = os.path.join( folder, f"tg-item3-box-lists-figures-{socket.gethostname()}-{stamp:%Y%m%dT%H%M%S}.txt" )
        with open( path, "w", encoding="utf-8" ) as file: file.write( "\n".join( lines ) + "\n" )
        print( f"filed: {path}" )


if __name__ == "__main__":
    main()
