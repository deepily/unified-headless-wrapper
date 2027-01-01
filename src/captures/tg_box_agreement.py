#!/usr/bin/env python3
"""
tg_box_agreement.py: the built box's launch line against planning's reference, word for word (trust-gate row 80).

Zero tokens. It reads the builder's clone and writes nothing there. It proves row B10 of the plan
`src/rnd/v0.0.1/trust-gate/plans/2026.12.16-plan-stage-3-the-box.md`, and is run at stop clause 3. Its kin is
`src/captures/tg_rules_agreement.py`. It prints counts, case names and kinds of difference; a launch line is printed only
by `--show`.

    B=/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder
    $B/.venv/bin/python src/captures/tg_box_agreement.py --build $B --file

    --build <clone>    the builder's clone; the build is `src/uhw_trust_gate/box_line.py` there, as the files stand
    --stand-in         in place of `--build`: a throwaway clone whose `box_line.py` is the reference less the two
                       definitions the contract holds (`BoxFacts`, `BoxRefused`), their import and nothing else, as stop
                       clause 4 allows; its `contract.py` is the builder clone's. A run on it shows the script, not the build
    --commit <sha>     the commit the builder named; the run fails unless the package's last commit, its log aside, is that one
    --file             also write what is printed under `src/captures/out/`, the build's commit in the file's name
    --show <case>      print both lines, or both refusals, of one comparison, and stop
    --self-test        seed one difference of each kind into the build's function and check that each is listed; then run
                       this script once on each seeded kind and check that it lists what was seeded and exits non-zero

Parts:
    head  this checkout's commit; the build's commit and file; the reference's heading, commit and file; the comparisons
    1.    each comparison on which the build's `build_boxed_line` and the reference's differ: in a word of the line, in
          the line's length, in refusing where the other does not, in a refusal's text; or on which either raises any
          error other than `BoxRefused`. There are no settlements: a comparison listed fails the run

The comparisons: each engine line of `ENGINE_LINES` on each fake host case of `list_fake_cases` (a full host, an empty
one, a persona of the other engine, a worktree that is the main checkout, a key file named with `~`, a main repository
whose `.git` holds two of the four work folders, and each refusal the reference names, those of 2026-12-17 among them:
a key file that is not absolute, a name to hide that is a link, a `.git` that is missing or a link; and those of 2026-12-21:
a folder of branches that is missing or a link, a folder of replacements that is a link or a file), and on the test
VM's own home folder, its key file named whole and with `~`, read through each module's own `Host`.

The exit code is 0 only when all of these hold: the typed count of comparisons was made, and the reference refused on
the typed count; the build's module and the reference were loaded from two different files that differ; the reference
is the block the amendment holds at the commit named below; the clone has no uncommitted change under the package (and
its commit is `--commit`'s, when given); and no comparison is listed.
"""
import argparse
import datetime
import importlib
import importlib.util
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True                # nothing is written into the builder's clone, not even a `__pycache__`

HERE_FOLDER = os.path.dirname( os.path.abspath( __file__ ) )
ROOT        = os.path.dirname( os.path.dirname( HERE_FOLDER ) )

COMPARISONS_EXPECTED = 219                    # 71 fake cases and the test VM's own two, each with the three engine lines (216 at midday of 2027-01-01: 70 fake cases; 174 on the morning of 2027-01-01: 56 fake cases; 105 at the file rule's stop: 33 fake cases; 87 at the hold's stop: 27 fake cases; 72 at the box's stop: 22)
REFUSED_EXPECTED     = 179                    # 53 refusing cases with the three engine lines, and the empty line on the 20 others (178 at midday of 2027-01-01: 53 and 19; 140 on the morning of 2027-01-01: 41 and 17; 75 at the file rule's stop: 20 and 15; 61 at the hold's stop: 16 and 13; 48 at the box's stop: 12 and 12)
REFERENCE_COMMIT     = "936fbf4"              # the amendment of 2027-01-01, midday, a key file set with a tilde and more than one slash (trust-gate row 129); `db75104` that morning: the commit that holds the box's reference: the amendment of 2027-01-01, Rick's card rulings, written after the build (`f5dea54` until then: the amendment of 2026-12-30, the rendered places held; `4372801` before that: the hold on the folder of branches)
                                              # (trust-gate row 113; `625b11d` and the amendment of 2026-12-17, "### 6. The reference, repaired", at the box's stop)
REFERENCE_HEAD       = "### 2. The reference, with the key file's slashes"  # the amendment of 2027-01-01, midday, a key file set with a tilde and more than one slash (trust-gate row 129); "### 4. The reference, with the refusals of the morning" before it the same day (trust-gate row 125); "### 7. The reference, with the cards' rulings" that morning (row 124); "### 4. The reference, with the rendered places held" until then
REFERENCE_END        = "\n### 3. "            # the heading after the reference's two blocks ("### 5. " until the amendment of row 129)
SPEC                 = os.path.join( ROOT, "src", "rnd", "v0.0.1", "trust-gate", "specs", "2026.12.16-the-boxs-writable-and-hidden-lists-spec.md" )
PACKAGE              = os.path.join( "src", "uhw_trust_gate" )
LOG_ASIDE            = ":(exclude)src/uhw_trust_gate/BUILD.md"          # the builder's log is in the package; a commit of the log alone is not the build's
BUILDER_CLONE        = "/mnt/lupin-data/unified-headless-wrapper-trust-gate-builder"
ENGINE_LINES         = ( ( "agy", "-p", "hello" ),
                         ( "claude", "--print", "a b; rm -rf / && echo '$HOME'", "--" ),        # spaces, quotes and a `--` of the engine's own
                         () )                                                                  # empty: refused before the host is read
SEEDS                = ( "word", "length", "text", "silent", "raises" )
SECONDS_ALLOWED      = 5                      # for one comparison: a build that does not end is listed as `raised`, and the run goes on


class FakeHost:
    """A host that holds the files and folders it is given (the reference's tests' `FakeHost`, without its base)."""

    def __init__( self, files=(), folders=(), programs=( "bwrap", ), number=1001, links=(), twice=(), closed=(), unlisted=() ):
        """Keep what exists; `twice` are files with a second name, `closed` folders not entered, `unlisted` folders not listed."""
        self.files, self.folders, self.programs, self.number, self.links = set( files ), set( folders ), set( programs ), number, set( links )
        self.twice, self.closed, self.unlisted = set( twice ), set( closed ), set( unlisted )

    def count_names( self, path ):   return 2 if path in self.twice else 1
    def can_enter( self, folder ):   return folder not in self.closed

    def is_file( self, path ):       return path in self.files
    def is_folder( self, path ):     return path in self.folders
    def is_link( self, path ):       return path in self.links
    def exists( self, path ):        return path in self.files or path in self.folders
    def list_names( self, folder ):
        """Return the names directly inside a folder, in order; a folder that is not listed raises as the host does."""
        if folder in self.unlisted: raise PermissionError( 13, "Permission denied" )
        return sorted( os.path.basename( path ) for path in self.files | self.folders | self.links if os.path.dirname( path ) == folder )
    def find_program( self, name ):  return f"/usr/bin/{name}" if name in self.programs else None
    def get_user_number( self ):     return self.number


def list_fake_cases():
    """Return ( name, facts as a dict, host ) for each fake case: the hosts of the reference's tests, and one per refusal."""
    home     = "/home/x"
    writable = [ "/w/own", "/home/x/.gemini/antigravity-cli", "/home/x/.gemini/config", "/home/x/.lupin/kernel/personas/own", "/data/reviews" ]
    git      = [ "/main/.git", "/main/.git/objects", "/main/.git/refs", "/main/.git/logs", "/main/.git/worktrees" ]
    secrets  = [ "/home/x/.lupin/notification-api.key", "/home/x/.lupin/config", "/home/x/.lupin/cron.env", "/home/x/.lupin/cosa-voice-registration-1.json",
                 "/home/x/.lupin/kernel-owner-address", "/home/x/.git-credentials", "/home/x/.claude/.credentials.json",
                 "/home/x/.gemini/antigravity-cli/antigravity-oauth-token", "/run/docker.sock" ]
    hooks    = "/home/x/.gemini/config/hooks.json"                       # the machine-wide hook file: held from the amendment of 2026-12-30, evening
    secrets  = secrets + [ hooks ]                                       # on every host that has files, so that only the cases named for it refuse on it
    others   = [ "/main/.git/hooks", "/main/src/conf/keys", "/home/x/.ssh", "/home/x/.config/gcloud", "/home/x/.docker", "/run/user/1001",
                 "/home/x/.lupin", "/home/x/.lupin/kernel", "/home/x/.claude", "/main", "/srv/u/x/w", "/srv/u/x/s", "/main/.git/refs/heads" ]    # the folder of branches: held from 2026-12-21
    heads, replace = "/main/.git/refs/heads", "/main/.git/refs/replace"
    full     = FakeHost( files=secrets, folders=writable + git + others )
    empty    = FakeHost( folders=writable + git[ :1 ] + [ "/home/x/.claude", "/main" ] )
    young    = FakeHost( files=secrets, folders=writable + git[ :3 ] + others + [ "/main/.git/info" ] )      # a repository with no `logs` and no `worktrees` yet
    places   = ( "/w/own/.agents", "/w/own/AGENTS.md" )
    inside   = [ "/w/own/.agents/hooks.json", "/w/own/.agents/skills/a.md" ]                       # what a protected folder holds, two levels deep
    held     = lambda **more: FakeHost( files=secrets + [ places[ 1 ] ] + inside, folders=writable + git + others + [ places[ 0 ], "/w/own/.agents/skills" ], **more )
    linked   = lambda *links: FakeHost( files=secrets, folders=writable + git + others, links=links )
    rendered = FakeHost( files=secrets + [ places[ 1 ] ], folders=writable + git + others + [ places[ 0 ] ] )
    less     = lambda *paths: [ path for path in writable + git + others if path not in paths ]
    facts    = dict( worktree="/w/own", main_checkout="/main", engine_state="/home/x/.gemini/antigravity-cli", home=home,
                     key_file="/home/x/.lupin/notification-api.key", other_engine_state=( "/home/x/.gemini/config", ),
                     persona_folder="/home/x/.lupin/kernel/personas/own", shared_folders=( "/data/reviews", ) )
    bare     = dict( facts, other_engine_state=(), persona_folder="", shared_folders=() )
    return [
        ( "full-host",                     facts,                                                          full ),
        ( "empty-host",                    facts,                                                          empty ),
        ( "bare-facts-full-host",          bare,                                                           full ),
        ( "other-engine-persona",          dict( bare, engine_state="/home/x/.claude" ),                   full ),
        ( "worktree-is-main-checkout",     dict( bare, worktree="/main" ),                                 full ),
        ( "user-number-other",             facts,                                                          FakeHost( files=secrets, folders=writable + git + others, number=7 ) ),
        ( "key-file-with-tilde",           dict( facts, key_file="~/.lupin/notification-api.key" ),        full ),
        ( "key-file-with-tilde-and-two-slashes", dict( facts, key_file="~//.lupin/notification-api.key" ), full ),          # 2027-01-01 (trust-gate row 129): `~//x` gave `/x`, and the key file stayed readable
        ( "key-file-empty",                dict( facts, key_file="" ),                                     full ),
        ( "git-two-work-folders",          facts,                                                          young ),
        ( "link-not-among-the-hidden",     facts,                                                          FakeHost( files=secrets, folders=writable + git + others, links=[ "/home/x/.lupin/notes" ] ) ),
        ( "refused-no-bubblewrap",         facts,                                                          FakeHost( files=secrets, folders=writable + git + others, programs=() ) ),
        ( "refused-folder-missing",        facts,                                                          FakeHost( files=secrets ) ),
        ( "refused-not-absolute",          dict( facts, worktree="w/own" ),                                full ),
        ( "refused-home-writable",         dict( facts, persona_folder="/home/x" ),                        full ),
        ( "refused-holds-home",            dict( bare, home="/srv/u/x", worktree="/srv/u/x/w", engine_state="/srv/u/x/s", shared_folders=( "/srv/u", ) ), full ),
        ( "refused-system-folder",         dict( facts, shared_folders=( "/etc", ) ),                      full ),
        ( "refused-shared-in-main",        dict( facts, shared_folders=( "/main/sub", ) ),                 full ),
        ( "refused-key-file-not-absolute", dict( facts, key_file="keys/notification-api.key" ),            full ),
        ( "refused-hidden-file-is-link",   facts,                                                          FakeHost( files=secrets, folders=writable + git + others, links=[ "/home/x/.lupin/config" ] ) ),
        ( "refused-hidden-folder-is-link", facts,                                                          FakeHost( files=secrets, folders=less( "/home/x/.ssh" ), links=[ "/home/x/.ssh" ] ) ),
        ( "refused-git-missing",           facts,                                                          FakeHost( files=secrets, folders=less( *git ) ) ),
        ( "refused-git-is-link",           facts,                                                          FakeHost( files=secrets, folders=writable + git + others, links=[ "/main/.git" ] ) ),
        # the hold on the folder of branches and the folder of replacements (the amendment of 2026-12-21): one host where the second exists, and each refusal
        ( "replacements-folder-exists",    facts,                                                          FakeHost( files=secrets, folders=writable + git + others + [ replace ] ) ),
        ( "refused-branches-missing",      facts,                                                          FakeHost( files=secrets, folders=less( heads ) ) ),
        ( "refused-branches-is-link",      facts,                                                          FakeHost( files=secrets, folders=writable + git + others, links=[ heads ] ) ),
        ( "refused-replacements-is-link",  facts,                                                          FakeHost( files=secrets, folders=writable + git + others, links=[ replace ] ) ),
        ( "refused-replacements-is-file",  facts,                                                          FakeHost( files=secrets + [ replace ], folders=writable + git + others ) ),
        # the places the kernel rendered into the worktree (the amendment of 2026-12-30): two hosts where they are held, and each refusal
        ( "rendered-places-held",          dict( facts, rendered_places=places ),                          rendered ),
        ( "rendered-place-named-twice",    dict( bare, rendered_places=( places[ 1 ], places[ 0 ] + "/", places[ 1 ] ) ), rendered ),
        ( "refused-rendered-not-absolute", dict( facts, rendered_places=( ".agents", ) ),                  rendered ),
        ( "refused-rendered-deeper",       dict( facts, rendered_places=( "/w/own/.agents/hooks.json", ) ), rendered ),
        ( "refused-rendered-missing",      dict( facts, rendered_places=places ),                          full ),
        ( "refused-rendered-is-link",      dict( facts, rendered_places=places ),                          FakeHost( files=secrets, folders=writable + git + others + [ places[ 0 ] ], links=[ places[ 1 ] ] ) ),
        # the three of the evening of 2026-12-30: a writable folder that holds the worktree, a linked folder above a hidden name, the machine-wide hook file
        ( "refused-writable-holds-worktree", dict( facts, worktree="/data/reviews/own" ),                  full ),
        ( "refused-linked-above-hidden",   facts,                                                          linked( "/home/x/.config" ) ),
        ( "linked-above-nothing-hidden",   facts,                                                          FakeHost( files=secrets, folders=less( "/home/x/.config/gcloud" ), links=[ "/home/x/.config" ] ) ),
        ( "refused-hook-file-missing",     facts,                                                          FakeHost( files=secrets[ :-1 ], folders=writable + git + others ) ),
        ( "refused-hook-file-is-link",     facts,                                                          linked( hooks ) ),
        ( "refused-hook-file-deeper",      dict( bare, engine_state="/home/x/.claude", shared_folders=( "/home/x/.gemini", ) ), FakeHost( files=secrets, folders=writable + git + others + [ "/home/x/.gemini" ] ) ),
        ( "other-engine-no-hook-file",     dict( bare, engine_state="/home/x/.claude" ),                   FakeHost( files=secrets[ :-1 ], folders=writable + git + others ) ),
        # Rick's card rulings (the amendment of 2027-01-01): links, second names and unread folders in a protected place; a linked writable folder
        ( "protected-content-plain",       dict( facts, rendered_places=places ),                          held() ),
        ( "refused-content-link",          dict( facts, rendered_places=places ),                          held( links=[ "/w/own/.agents/old.json" ] ) ),
        ( "refused-content-link-deep",     dict( facts, rendered_places=places ),                          held( links=[ "/w/own/.agents/skills/deep" ] ) ),
        ( "refused-content-linked-folder", dict( facts, rendered_places=places ),                          held( links=[ "/w/own/.agents/skills" ] ) ),
        ( "refused-content-first-by-name", dict( facts, rendered_places=places ),                          held( links=[ "/w/own/.agents/skills/z", "/w/own/.agents/zz" ], twice=[ inside[ 0 ] ] ) ),
        ( "refused-second-name-place",     dict( facts, rendered_places=places ),                          held( twice=[ places[ 1 ] ] ) ),
        ( "refused-second-name-inside",    dict( facts, rendered_places=places ),                          held( twice=[ inside[ 1 ] ] ) ),
        ( "refused-second-name-hook-file", facts,                                                          FakeHost( files=secrets, folders=writable + git + others, twice=[ hooks ] ) ),
        ( "refused-folder-not-entered",    dict( facts, rendered_places=places ),                          held( closed=[ places[ 0 ] ] ) ),
        ( "refused-folder-not-listed",     dict( facts, rendered_places=places ),                          held( unlisted=[ "/w/own/.agents/skills" ] ) ),
        ( "refused-inner-not-entered",     dict( facts, rendered_places=places ),                          held( closed=[ "/w/own/.agents/skills" ] ) ),
        ( "refused-writable-is-link",      facts,                                                          linked( "/data/reviews" ) ),
        ( "refused-writable-below-link",   facts,                                                          linked( "/data", "/data/reviews" ) ),
        ( "refused-worktree-below-link",   facts,                                                          linked( "/w" ) ),
        ( "refused-home-is-link",          facts,                                                          linked( "/home/x" ) ),
        ( "refused-link-before-compared",  dict( facts, shared_folders=( "/data/reviews", "/etc" ) ),      linked( "/data" ) ),
        # Rick's cards of 2027-01-01, 11:08 and 11:24 (the amendment of midday): the main checkout or the home folder through a link, a linked work folder of `.git`,
        # the machine-wide hook file where the box does not write its folder; and the repair of two leading slashes
        ( "refused-main-checkout-is-link", facts,                                                          linked( "/main" ) ),
        ( "refused-home-below-link",       dict( bare, engine_state="/data/reviews" ),                     linked( "/home" ) ),
        ( "refused-writable-link-first",   facts,                                                          linked( "/main", "/data" ) ),
        ( "refused-work-folder-is-link",   facts,                                                          linked( "/main/.git/logs" ) ),
        ( "refused-work-folder-first",     facts,                                                          linked( "/main/.git/worktrees", "/main/.git/objects" ) ),
        ( "refused-work-folder-broken",    facts,                                                          FakeHost( files=secrets, folders=less( "/main/.git/logs" ), links=[ "/main/.git/logs" ] ) ),
        ( "refused-unheld-hook-is-link",   dict( bare, engine_state="/home/x/.claude" ),                   linked( hooks ) ),
        ( "refused-unheld-hook-broken",    dict( bare, engine_state="/home/x/.claude" ),                   FakeHost( files=secrets[ :-1 ], folders=writable + git + others, links=[ hooks ] ) ),
        ( "refused-unheld-hook-twice",     dict( bare, engine_state="/home/x/.claude" ),                   FakeHost( files=secrets, folders=writable + git + others, twice=[ hooks ] ) ),
        ( "refused-unheld-link-and-twice", dict( bare, engine_state="/home/x/.claude" ),                   FakeHost( files=secrets, folders=writable + git + others, links=[ hooks ], twice=[ hooks ] ) ),
        ( "two-slashes-in-every-fact",     { name: ( tuple( "/" + path for path in value ) if isinstance( value, tuple ) else "/" + value ) for name, value in facts.items() }, full ),
        ( "two-slashes-protected-places",  dict( facts, worktree="//w/own", rendered_places=tuple( "/" + place for place in places ) ), held() ),
        ( "refused-two-slashes-system",    dict( facts, home="//home/x", shared_folders=( "//etc", ) ),    full ),
        ( "refused-two-slashes-home-link", dict( bare, engine_state="//data/reviews", home="//home/x", main_checkout="//main" ), linked( "/home/x" ) ),
    ]


def get_own_facts( key_file=None ):
    """Return the facts of the test VM's own home folder: this checkout as worktree and main checkout, the engine's own folders."""
    home  = os.path.expanduser( "~" )
    other = os.path.join( home, ".gemini", "config" )
    return dict( worktree=ROOT, main_checkout=ROOT, engine_state=os.path.join( home, ".gemini", "antigravity-cli" ), home=home,
                 key_file=key_file or os.path.join( home, ".lupin", "notification-api.key" ), other_engine_state=( other, ) if os.path.isdir( other ) else (),
                 persona_folder="", shared_folders=() )


def run_git( folder, *words ):
    """Return ( exit code, output ) of one read-only git command in a folder."""
    result = subprocess.run( ( "git", "-C", folder ) + words, capture_output=True, text=True )
    return result.returncode, result.stdout.strip()


def extract_blocks( text ):
    """Return the Python blocks the spec's text holds under the reference's heading; empty unless the heading stands exactly once."""
    if text.count( REFERENCE_HEAD ) != 1: return []
    return re.findall( r"^```python\n(.*?)^```", text.split( REFERENCE_HEAD )[ 1 ].split( REFERENCE_END )[ 0 ], flags=re.S | re.M )


def load_reference():
    """Return ( the reference as a module, its file, whether it is the block the amendment holds at the named commit )."""
    blocks = extract_blocks( open( SPEC, encoding="utf-8" ).read() )
    if len( blocks ) != 2: sys.exit( "the box's spec does not hold the reference's amendment once, with its two code blocks" )
    path = os.path.join( tempfile.mkdtemp(), "box_lists_reference.py" )
    open( path, "w", encoding="utf-8" ).write( blocks[ 0 ] )
    specification = importlib.util.spec_from_file_location( "box_lists_reference", path )
    module = importlib.util.module_from_spec( specification ); sys.modules[ "box_lists_reference" ] = module; specification.loader.exec_module( module )
    code, text_then = run_git( ROOT, "show", f"{REFERENCE_COMMIT}:{os.path.relpath( SPEC, ROOT )}" )
    return module, path, code == 0 and extract_blocks( text_then + "\n" )[ :1 ] == blocks[ :1 ]


def derive_stand_in( reference_text ):
    """Return the reference less `BoxFacts`, `BoxRefused` and the `dataclass` import, with the contract's two imported instead."""
    text = reference_text.replace( "from dataclasses import dataclass\n", "from .contract import BoxFacts, BoxRefused\n" )
    text = re.sub( r"^@dataclass\( frozen=True \)\nclass BoxFacts:.*?\n\n\n", "", text, flags=re.S | re.M )
    return re.sub( r"^class BoxRefused\( Exception \):.*?\n\n\n", "", text, flags=re.S | re.M )


def make_stand_in( reference_path ):
    """Return a throwaway clone, committed, whose package holds the builder's `contract.py` and the derived `box_line.py`."""
    clone   = tempfile.mkdtemp( prefix="tg-box-stand-in-" )
    package = os.path.join( clone, PACKAGE ); os.makedirs( package )
    open( os.path.join( package, "__init__.py" ), "w" ).close()
    shutil.copy( os.path.join( BUILDER_CLONE, PACKAGE, "contract.py" ), package )
    open( os.path.join( package, "box_line.py" ), "w", encoding="utf-8" ).write( derive_stand_in( open( reference_path, encoding="utf-8" ).read() ) )
    for words in ( ( "init", "-q" ), ( "add", "." ), ( "-c", "user.name=planning", "-c", "user.email=planning@invalid", "commit", "-qm", "stand-in" ) ):
        subprocess.run( ( "git", "-C", clone ) + words, check=True, capture_output=True )
    return clone


def load_build( clone ):
    """Return ( the build's module, its file ), imported as `uhw_trust_gate.box_line` from the clone's `src`."""
    sys.path.insert( 0, os.path.join( clone, "src" ) )
    if not os.path.isfile( os.path.join( clone, PACKAGE, "box_line.py" ) ): sys.exit( f"the build's module is not in the clone yet: {os.path.join( PACKAGE, 'box_line.py' )}" )
    module = importlib.import_module( "uhw_trust_gate.box_line" )
    return module, os.path.abspath( module.__file__ )


def get_outcome( module, engine_line, facts, host ):
    """Return what one `build_boxed_line` gives: ( "line", words ), ( "refused", text ), or ( "raised", kind, text )."""
    def stop( number, frame ): raise TimeoutError( f"did not end in {SECONDS_ALLOWED} seconds" )      # a walk toward the root that never ends (two leading slashes, 2027-01-01)
    before = signal.signal( signal.SIGALRM, stop ); signal.alarm( SECONDS_ALLOWED )
    try:
        return ( "line", tuple( module.build_boxed_line( list( engine_line ), module.BoxFacts( **facts ), host ) ) )
    except Exception as error:
        if type( error ).__name__ == "BoxRefused": return ( "refused", str( error ) )
        return ( "raised", type( error ).__name__, str( error ) )
    finally:
        signal.alarm( 0 ); signal.signal( signal.SIGALRM, before )


def find_difference( reference, build ):
    """Return the kind of difference between two outcomes, or None."""
    if "raised" in ( reference[ 0 ], build[ 0 ] ): return "raised"
    if reference[ 0 ] != build[ 0 ]:              return "refused by one"
    if reference[ 0 ] == "refused":               return "refusal text" if reference[ 1 ] != build[ 1 ] else None
    if len( reference[ 1 ] ) != len( build[ 1 ] ): return "length"
    return "word" if reference[ 1 ] != build[ 1 ] else None


def list_comparisons( reference, build ):
    """Return ( name, engine line, facts, the reference's host, the build's host ) for every comparison."""
    comparisons = []
    for name, facts, host in list_fake_cases():
        for index, line in enumerate( ENGINE_LINES ): comparisons.append( ( f"{name}/{index}", line, facts, host, host ) )
    for name, key_file in ( ( "own-home", None ), ( "own-home-key-file-with-tilde", "~/.lupin/notification-api.key" ) ):
        for index, line in enumerate( ENGINE_LINES ):
            comparisons.append( ( f"{name}/{index}", line, get_own_facts( key_file ), reference.Host(), getattr( build, "Host", reference.Host )() ) )
    return comparisons


def compare( reference, build ):
    """Return ( the comparisons made, how many the reference refused, [ ( name, kind ) for each difference ] )."""
    comparisons, refused, listed = list_comparisons( reference, build ), 0, []
    for name, line, facts, reference_host, build_host in comparisons:
        expected = get_outcome( reference, line, facts, reference_host )
        refused += expected[ 0 ] == "refused"
        kind = find_difference( expected, get_outcome( build, line, facts, build_host ) )
        if kind: listed.append( ( name, kind ) )
    return len( comparisons ), refused, listed


def seed_build( build, seed ):
    """Replace the build's `build_boxed_line` by one that differs from it in one way."""
    original = build.build_boxed_line

    def seeded( engine_line, facts, host=None ):
        """The build's function, with one difference seeded."""
        try:
            line = original( engine_line, facts, host )
        except build.BoxRefused as error:
            if seed == "text":   raise build.BoxRefused( str( error ) + "." )
            if seed == "silent": return [ "bwrap" ] + list( engine_line )
            raise
        if seed == "word":   return [ "--bind" if word == "--ro-bind" else word for word in line ]
        if seed == "length": return line + [ "--" ]
        if seed == "raises": raise KeyError( "seeded" )
        return line
    build.build_boxed_line = seeded


def test_itself( arguments ):
    """Run this script once on each seeded kind; return whether each run listed its kind and exited non-zero."""
    passed = True
    for seed, kind in zip( SEEDS, ( "word", "length", "refusal text", "refused by one", "raised" ) ):
        words  = [ sys.executable, os.path.abspath( __file__ ), "--seed", seed ] + ( [ "--build", arguments.build ] if arguments.build else [ "--stand-in" ] )
        result = subprocess.run( words, capture_output=True, text=True )
        listed = re.findall( r"^    \S+  (.+)$", result.stdout, flags=re.M )
        ok     = result.returncode != 0 and listed and set( listed ) == { kind }
        print( f"    seeded {seed:<7} exit {result.returncode}, kinds listed {sorted( set( listed ) )}: {'ok' if ok else 'FAILED'}" )
        passed = passed and bool( ok )
    return passed


class Tee:
    """Write to the terminal and keep a copy for `--file`."""

    def __init__( self, stream ):
        """Keep the stream and an empty copy."""
        self.stream, self.copy = stream, []

    def write( self, text ):
        """Write to both."""
        self.stream.write( text ); self.copy.append( text )

    def flush( self ):
        """Flush the stream."""
        self.stream.flush()


def main():
    """Compare, print, and exit 0 only when every condition of the head holds."""
    parser = argparse.ArgumentParser( description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter )
    parser.add_argument( "--build" )
    parser.add_argument( "--stand-in", action="store_true" )
    parser.add_argument( "--commit" )
    parser.add_argument( "--file", action="store_true" )
    parser.add_argument( "--show" )
    parser.add_argument( "--self-test", action="store_true" )
    parser.add_argument( "--seed", choices=SEEDS )
    arguments = parser.parse_args()
    if bool( arguments.build ) == arguments.stand_in: sys.exit( "name the build with --build <clone>, or run on --stand-in" )

    reference, reference_path, is_block = load_reference()
    clone = os.path.abspath( arguments.build ) if arguments.build else make_stand_in( reference_path )
    if arguments.self_test:
        print( "self-test: each seeded kind listed alone, and the run not counted" )
        sys.exit( 0 if test_itself( arguments ) else 1 )
    build, build_path = load_build( clone )
    if arguments.seed: seed_build( build, arguments.seed )

    if arguments.show:
        for name, line, facts, reference_host, build_host in list_comparisons( reference, build ):
            if name == arguments.show:
                print( "reference:", get_outcome( reference, line, facts, reference_host ) )
                print( "build:    ", get_outcome( build, line, facts, build_host ) )
                return
        sys.exit( f"no comparison is named {arguments.show}" )

    tee = Tee( sys.stdout ); sys.stdout = tee
    _, own_commit   = run_git( ROOT, "rev-parse", "--short", "HEAD" )
    _, build_commit = run_git( clone, "log", "-1", "--format=%h", "--", PACKAGE, LOG_ASIDE )
    _, dirty        = run_git( clone, "status", "--porcelain", "--", PACKAGE )
    made, refused, listed = compare( reference, build )
    two_files = build_path != reference_path and open( build_path, "rb" ).read() != open( reference_path, "rb" ).read()

    print( f"tg_box_agreement.py  {datetime.datetime.now( datetime.timezone.utc ):%Y-%m-%d %H:%M} UTC" )
    print( f"head  this checkout {own_commit}; the build {'(stand-in) ' if arguments.stand_in else ''}{build_commit} (the package's last commit, its log aside) {os.path.relpath( build_path, clone )}" )
    print( f"      the reference: '{REFERENCE_HEAD}' at {REFERENCE_COMMIT}, {'the block it holds' if is_block else 'NOT the block it holds'}" )
    print( f"      comparisons {made} (typed {COMPARISONS_EXPECTED}); refused by the reference {refused} (typed {REFUSED_EXPECTED})" )
    print( f"1.    comparisons that differ: {len( listed ) or 'nothing found'}" )
    for name, kind in listed: print( f"    {name}  {kind}" )

    faults = []
    if made != COMPARISONS_EXPECTED:    faults.append( "the comparisons are not the typed count" )
    if refused != REFUSED_EXPECTED:     faults.append( "the reference refused on other than the typed count" )
    if not two_files:                   faults.append( "the build's module and the reference are not two files that differ" )
    if not is_block:                    faults.append( "the reference is not the block the amendment holds at its commit" )
    if dirty:                           faults.append( "the clone has an uncommitted change under the package" )
    if arguments.commit and not build_commit.startswith( arguments.commit[ :7 ] ): faults.append( f"the package's last commit is {build_commit}, not {arguments.commit}" )
    if listed:                          faults.append( "a comparison differs" )
    print( "exit  " + ( "0: every condition holds" if not faults else "1: " + "; ".join( faults ) ) )
    sys.stdout = tee.stream

    if arguments.file and not arguments.seed:
        stamp = datetime.datetime.now( datetime.timezone.utc ).strftime( "%Y.%m.%d-%H%M" )
        path  = os.path.join( HERE_FOLDER, "out", f"tg_box_agreement.{'stand-in' if arguments.stand_in else build_commit}.{stamp}.txt" )
        open( path, "w", encoding="utf-8" ).write( "".join( tee.copy ) ); print( f"written: {os.path.relpath( path, ROOT )}" )
    sys.exit( 1 if faults else 0 )


if __name__ == "__main__":
    main()
