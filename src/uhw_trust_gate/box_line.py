"""
The box's launch line: `build_boxed_line`, the one function the kernel gets it by.

Copied from planning's reference at commit `86a2e66`: the last `box_lists_reference.py` in the spec of the box's
writable and hidden lists. It is in Section 6 of the last amendment there.

Dropped from the copy, and imported under the same names, as the plan of the third stage allows (its row on the module):
- `BoxFacts` and `BoxRefused`, from `contract.py`; with them goes the `dataclass` import, which then has no use.

Added here on Rick's word, and not in the reference:
- A protected folder that holds a link, at any depth, refuses the launch: `find_content_fault`, which
  `find_rendered_holds` calls after its own checks.
- The refusals of `find_rendered_holds` say "a protected file or folder" where the reference says "a rendered place".
  The names in the code and in the contract stay.

Added on Rick's later card for the same task, and not in the reference:
- A writable folder that is a link, or lies below one, refuses the launch: `find_writable_fault`, before it compares any
  paths.
- A protected file, or a machine-wide hook file, that has a second name (a hard link) refuses the launch:
  `find_content_fault` and `find_machine_wide_holds`, through `Host.count_names`.
- A protected folder that cannot be listed or entered, at any depth, refuses the launch: `find_content_fault`, through
  `Host.list_names` and `Host.can_enter`.

Added on Rick's third card for the same task, and not in the reference:
- A main checkout or a home folder that is a link, or lies below one, refuses the launch: `find_writable_fault`, right
  after the writable folders' links and before it compares any paths.
- A machine-wide hook file that has a second name refuses the launch also where no box folder holds it:
  `find_machine_wide_holds`. An absent file there still launches.
- A machine-wide hook file that is a link, a broken link included, refuses the launch also where no box folder holds it:
  `find_machine_wide_holds`, before the second name (Rick's fourth card).
- A work folder of the main checkout's `.git` that is a link, a broken link included, refuses the launch:
  `find_writable_fault`, after its check of `.git`. Nothing inside the four folders is read.

Added on Rick's word so that no boxed persona writes the host's engine settings, and not in the reference:
- Where a folder of the facts is the home folder's `.gemini/config`, the writable list names its `projects` folder in
  its place: `list_writable_folders`. The other Antigravity sessions of the host load the rest of that folder, which the
  read-only root holds, the machine-wide hook file with it. `find_machine_wide_holds` still refuses a link or a second
  name of that file, and an absent one launches.

Added on Rick's card for the box's second part, and not in the reference:
- Where the box writes `projects` inside `~/.gemini/config`, all else there is judged as a protected folder is: a link at
  any depth, a file with a second name or a folder not read refuses the launch: `find_config_fault`, through
  `find_content_fault`, which takes `skip` for `projects`.
- A writable folder that lies inside `~/.gemini/config` refuses the launch, whichever field of the facts names it. Only
  `config` itself and `projects` are excepted: `find_writable_fault`. The text calls each a shared folder, as ruled.

- The tmux folder, `/tmp/tmux-<user number>`, joins the hidden folders, so it is seen empty: `list_hidden_paths`. It is
  hidden only where it exists at launch.

- Inside the main checkout's `.git`, `worktrees` is read-only but for the worktree's own entry: `find_own_git_entry`,
  through `Host.read_text`. The entry is named in the worktree's `.git` file. It is believed only where it lies directly
  inside `.git/worktrees`, is a folder and no link, and its `gitdir` file names this worktree back.
  Where it is not believed, the launch is refused: `find_writable_fault`, judged last in the writable list. The refusals
  of the git holds, the protected folders, the hook file and the settings folder come after it. The main checkout as
  the worktree is refused too (Rick). Nothing else in `worktrees` is ever writable.

Added for a path of two slashes, which Linux reads as one, and not in the reference:
- Every path is normalised by the contract's `normalize_path`.
- `find_linked_parents` ends on any path.
- `expand_home` keeps the home folder when more slashes follow `~/`.

Every other place where the copy's words differ from the reference:
- The reference's own head below is rewrapped into shorter sentences.
- The summary lines of `find_git_holds`, `find_rendered_holds`, `find_machine_wide_holds` and `find_linked_parents` are
  reworded.
- `find_linked_parents` has its Requires, Ensures and Raises written out.
- `find_rendered_holds` has two more lines for the link rule.
- The Ensures and Raises of the functions above name the added refusals.
- The summary line of `list_git_work_folders` is reworded, and its Ensures says where a linked work folder is judged.
- `build_box_options` and `build_boxed_line` name the `OSError` of a `~/.lupin` that cannot be listed.

The reference's own head follows.
The box's launch line, whole: reference implementation (the box's writable and hidden lists, ruled 2026-12-16).

`build_boxed_line( engine_line, facts )` of the contract returns the line the kernel launches when `kernel gate box
enabled = true`: the ruled stopping frame (how a boxed engine is stopped) around the binds ruled here. Inside the box
the whole file system is read-only; a short list of folders is writable; a list of secrets, by name, is hidden: a
hidden file cannot be opened and a hidden folder is seen empty (Rick, 2026-12-16, evening); the docker socket and the
user's service manager, each a way to start a process outside the box, are hidden.

The main repository's `.git` is read-only, and only the folders git writes its work into are writable inside it.
Here those are three of the reference's four, and the worktree's own entry. The reference lists `worktrees` whole.
Git outside the box obeys the settings, the hooks and a `commondir` file of the main checkout's `.git`. None of these
can be written from inside a box. The worktree's own entry and its `.git` file can be. Git outside the box obeys both
when it runs in that worktree. A key file named with a leading `~` is read against the home folder, here and nowhere else. A hidden name
that is a link refuses the launch (Rick, 2026-12-17, four decisions).

Of those four folders, the folder of branches, `refs/heads`, is read-only again. No boxed persona moves a local
branch, the one checked out in the main checkout among them. None makes one.
The folder is held, not a branch's file. Git renames a new file over a branch's old one, which lets a bind on the file
go. The folder above a held file can also be moved aside.
The folder of replacements, `refs/replace`, is seen empty and read-only. No boxed persona makes git read one commit as
another. Rick ruled both.

The places the kernel rendered into the worktree before the launch are read-only again. They are the persona's mandates,
its role's definition and the file that names the gate's own hook. A running engine reads its hook file again, so a
persona that could write it could end its own gate for the run. The list is the kernel's, in `BoxFacts`. Each place is
a file or a folder directly inside the worktree, so that nothing above it can be moved aside. Rick ruled all three.

Three more were ruled the same evening, by Rick, one decision each.
A writable folder that holds the worktree refuses the launch. A persona could move a folder above the worktree aside and
make the held places again at the old path.
A folder above a name to hide that is a link refuses the launch, whichever way the link points.
The hook file every engine of a family reads on the host, `~/.gemini/config/hooks.json`, is read-only where its folder is
writable. Three other places the engine reads hooks from were measured to end the gate, and this one is held unmeasured.
The file has to exist to be held. The kernel makes it, outside any box, before a launch.
(The box now writes only `projects` inside that folder, so the read-only root holds the file.)

The frame is written once, in `frame_boxed_line`, which `build_boxed_line` calls: this file stands in place of the
stopping frame's reference as well (how a boxed engine is stopped, Section 8).

The host is read only for what exists, through `Host`, which a test replaces. Standard library only.
"""
import os
import shutil
from uhw_trust_gate.contract import BoxFacts, BoxRefused, normalize_path

DEAF_SIGNALS  = "INT,TERM"
FRAME_OPTIONS = ( "--unshare-pid", "--as-pid-1" )
FORBIDDEN     = ( "--die-with-parent", "--new-session" )     # the first kills every engine when the kernel restarts; the second takes the engine out of the group the kernel signals
WAITING_SHELL = 'env --default-signal=' + DEAF_SIGNALS + ' "$@"; exit $?'
BASE_OPTIONS  = ( "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--bind", "/tmp", "/tmp" )

KEYS_FOLDER         = "src/conf/keys"                                                 # of the main checkout and of the worktree
HIDDEN_HOME_FOLDERS = ( ".config/gcloud", ".docker" )                                 # each seen empty
SSH_FOLDER          = ".ssh"                                                          # hidden where git signs in by a file of its own
GIT_SIGN_IN_FILE    = ".git-credentials"                                              # never hidden: git's sign-in for the remote (ruling 3)
ENGINE_SIGN_INS     = ( ".claude/.credentials.json", ".gemini/antigravity-cli/antigravity-oauth-token" )   # hidden unless the persona's own engine's
LUPIN_FOLDER        = ".lupin"
LUPIN_SECRET_NAMES  = ( "config", )                                                   # and every name with one of the endings or beginnings below
LUPIN_SECRET_ENDS   = ( ".env", ".key" )
LUPIN_SECRET_STARTS = ( "cosa-voice-registration", )
WAYS_OUT_FILES      = ( "/run/docker.sock", )                                         # the docker service's socket
WAYS_OUT_FOLDER     = "/run/user/{number}"                                            # the user's service manager and message bus
TMUX_FOLDER         = "/tmp/tmux-{number}"                                            # the host's terminal multiplexer's sockets: seen empty, as the folder above is
GIT_WORK_FOLDERS    = ( "objects", "refs", "logs" )                                   # all a boxed persona writes inside the main repository's `.git`, with its own entry of `worktrees`
ENTRIES_FOLDER      = "worktrees"                                                     # of the main repository's `.git`: read-only, but the persona's own entry
GIT_FILE            = ".git"                                                          # of a worktree: names its entry, `gitdir: <entry>`
GIT_FILE_KEY        = "gitdir:"
ENTRY_BACK_FILE     = "gitdir"                                                        # of an entry: names the worktree's `.git` file back
TEXT_LIMIT          = 8192                                                            # bytes `Host.read_text` reads at most: a path has up to 4096
BRANCHES_FOLDER     = "refs/heads"                                                    # of the main repository's `.git`: read-only again
REPLACEMENTS_FOLDER = "refs/replace"                                                  # of the main repository's `.git`: seen empty and read-only
MACHINE_WIDE_HOOKS  = ( ".gemini/config/hooks.json", )                                # of the home folder: the hook file every engine of the family reads on the host
CONFIG_FOLDER       = ".gemini/config"                                                # of the home folder: every Antigravity session of the host loads it
CONFIG_WRITABLE     = "projects"                                                      # all a boxed persona writes inside it
TMP_FOLDER          = "/tmp"                                                          # writable in every box, by the base options
NEVER_WRITABLE      = ( "/", "/home", "/mnt", "/usr", "/etc", "/var", "/run" )


class Host:
    """What exists on this host. A test replaces it."""
    def is_file( self, path ):       return os.path.isfile( path )
    def is_folder( self, path ):     return os.path.isdir( path )
    def is_link( self, path ):       return os.path.islink( path )
    def exists( self, path ):        return os.path.exists( path )
    def list_names( self, folder ):  return sorted( os.listdir( folder ) ) if os.path.isdir( folder ) else []
    def find_program( self, name ):  return shutil.which( name )
    def get_user_number( self ):     return os.getuid()

    def read_text( self, path ):
        """
        Return the text of a short file on this host.

        Requires:
            - path is an absolute path.

        Ensures:
            - The file's whole text; a link is followed, and the caller judges links before.
            - Never more than `TEXT_LIMIT` bytes and one are read: a persona can write the file, and make it of any size.

        Raises:
            - OSError when the file cannot be read, is longer than `TEXT_LIMIT` bytes, or its text is not text.
        """
        with open( path, "rb" ) as file: content = file.read( TEXT_LIMIT + 1 )
        if len( content ) > TEXT_LIMIT: raise OSError( f"longer than {TEXT_LIMIT} bytes: {path}" )
        try: return content.decode( "utf-8" )
        except UnicodeDecodeError as error: raise OSError( f"not text: {path}" ) from error

    def count_names( self, path ):
        """
        Return how many names a file has on this host.

        Requires:
            - path is an absolute path of a file that exists.

        Ensures:
            - The link count: above 1 for a file with a hard link. A symbolic link is not followed.

        Raises:
            - OSError when the file cannot be read.
        """
        return os.lstat( path ).st_nlink

    def can_enter( self, folder ):
        """
        Return whether the host lets this process enter a folder.

        Requires:
            - folder is an absolute path.

        Ensures:
            - True when a name inside the folder can be reached: asked of the host, not read from the mode bits.

        Raises:
            - Nothing: a refusal by the host is False.
        """
        try:             os.stat( os.path.join( folder, "." ) )
        except OSError:  return False
        return True


def is_under( path, folder ):
    """Return whether path is folder or lies inside it."""
    return path == folder or path.startswith( folder.rstrip( "/" ) + "/" )


def list_writable_folders( facts ):
    """
    Return the folders a boxed persona may write, in the order ruled, each once.

    Ensures:
        - The worktree; the engine's state folders; the persona's own state folder; the host's shared folders. `/tmp`
          is in the base options and is not listed. What is writable inside the main repository's `.git` is
          `list_git_work_folders`'s.
        - The home folder's `.gemini/config` is never listed: its `projects` folder stands in its place, whichever field
          of the facts names it and however it is written.
    """
    folders  = [ facts.worktree, facts.engine_state ] + list( facts.other_engine_state )
    folders += ( [ facts.persona_folder ] if facts.persona_folder else [] ) + list( facts.shared_folders )
    config  = normalize_path( os.path.join( facts.home, CONFIG_FOLDER ) )
    folders = [ normalize_path( folder ) for folder in folders ]
    return list( dict.fromkeys( os.path.join( config, CONFIG_WRITABLE ) if folder == config else folder for folder in folders ) )


def list_git_work_folders( facts, entry, host ):
    """
    Return the `.git` work folders that exist, and the persona's own entry.

    Requires:
        - entry is what `find_own_git_entry` gave for these facts: an entry's folder, or None.

    Ensures:
        - The folders of `GIT_WORK_FOLDERS` that exist, then the entry if there is one. No other entry of `worktrees` is
          returned, nor `worktrees` itself.
        - A link is not judged here: `find_writable_fault` refuses the launch for one.
    """
    git     = os.path.join( normalize_path( facts.main_checkout ), ".git" )
    folders = [ os.path.join( git, name ) for name in GIT_WORK_FOLDERS if host.is_folder( os.path.join( git, name ) ) ]
    return folders + ( [ entry ] if entry else [] )


def find_own_git_entry( facts, host ):
    """
    Return the worktree's own entry in the main checkout's `.git/worktrees`, or None.

    Ensures:
        - The entry is named by the worktree's `.git` file (`gitdir: <entry>`), which a persona can write and is believed
          only when: the entry lies directly inside this checkout's `.git/worktrees`, is a folder and no link, and its own
          `gitdir` file names this worktree's `.git` file back. A persona's own edit of either file cannot name another
          worktree's entry: that one names its own worktree back.
        - None where the worktree is the main checkout, where `.git/worktrees` is no folder, where a file cannot be
          read, is too long or does not say so, or where the entry is not believed. Nothing is refused here:
          `find_writable_fault` refuses the launch for a None.
    """
    main, worktree = normalize_path( facts.main_checkout ), normalize_path( facts.worktree )
    if worktree == main: return None
    folder, pointer = os.path.join( main, ".git", ENTRIES_FOLDER ), os.path.join( worktree, GIT_FILE )
    if host.is_link( folder ) or not host.is_folder( folder ) or host.is_link( pointer ) or not host.is_file( pointer ): return None
    try:
        lines = host.read_text( pointer ).splitlines()
        if len( lines ) != 1 or not lines[ 0 ].startswith( GIT_FILE_KEY + " " ): return None
        entry = lines[ 0 ][ len( GIT_FILE_KEY ) + 1: ]
        entry = normalize_path( entry )
        if os.path.dirname( entry ) != folder or host.is_link( entry ) or not host.is_folder( entry ): return None
        back = os.path.join( entry, ENTRY_BACK_FILE )
        if host.is_link( back ) or not host.is_file( back ): return None
        named = host.read_text( back ).splitlines()
    except OSError: return None
    if len( named ) != 1 or normalize_path( named[ 0 ] ) != pointer: return None
    return entry


def find_git_holds( facts, host ):
    """
    Return the folders of branches and of replacements to hold, or ( None, None ).

    Ensures:
        - Where `.git/refs` is no folder it is not writable in the box, and there is nothing to hold: ( None, None ).
        - The folder of replacements is returned whether or not it exists: bubblewrap makes it, empty.

    Raises:
        - BoxRefused when the folder of branches is not a folder or is a link, or when the folder of replacements is a
          link or a file: neither can then be held, and the text names it.
    """
    git = os.path.join( normalize_path( facts.main_checkout ), ".git" )
    if not host.is_folder( os.path.join( git, "refs" ) ): return None, None
    branches, replacements = os.path.join( git, BRANCHES_FOLDER ), os.path.join( git, REPLACEMENTS_FOLDER )
    if host.is_link( branches ) or not host.is_folder( branches ):
        raise BoxRefused( f"the main checkout's folder of branches is not a folder: {branches}" )
    if host.is_link( replacements ) or ( host.exists( replacements ) and not host.is_folder( replacements ) ):
        raise BoxRefused( f"the main checkout's folder of replacements is not a folder: {replacements}" )
    return branches, replacements


def find_writable_fault( facts, folders, entry, host ):
    """
    Return why the writable list cannot be bound, in words, or None.

    Requires:
        - entry is what `find_own_git_entry` gave for these facts: an entry's folder, or None.

    Ensures:
        - A writable folder that is a link, or lies below one, is such a reason, found before any paths are compared.
        - So is a main checkout or a home folder that is a link or lies below one, found next. The main checkout is read
          first, and the link named is the one nearest the root.
        - So is a work folder of the main checkout's `.git` that is a link, whether or not it leads anywhere.
        - So is a folder of the list inside the home folder's `.gemini/config`, whichever field names it. The text calls
          each a shared folder. `projects` and a folder inside it are not: `list_writable_folders` names it for `config`.
        - So is a worktree whose own git entry cannot be confirmed (`find_own_git_entry` finds none), the main checkout
          given as the worktree included. It is judged last in this list, after the work folders of `.git`. The refusals
          of the git holds, the protected folders, the hook file and the settings folder come after it.
    """
    home = normalize_path( facts.home )
    for folder in folders:
        if not os.path.isabs( folder ):                             return f"a writable folder is not absolute: {folder}"
    for folder in folders:                                          # before any comparison: a link gets past paths compared as text
        links = find_linked_parents( [ folder ], host ) or ( [ folder ] if host.is_link( folder ) else [] )
        if links:                                                   return f"a writable folder is a link or lies below one: {links[ 0 ]}"
    for folder in ( normalize_path( facts.main_checkout ), home ):
        links = find_linked_parents( [ folder ], host ) or ( [ folder ] if host.is_link( folder ) else [] )
        if links:                                                   return f"the main checkout or the home folder is a link or lies below one: {links[ 0 ]}"
    for folder in folders:
        if folder in NEVER_WRITABLE or folder == home:              return f"a writable folder is the home folder or a system folder: {folder}"
        if is_under( home, folder ):                                return f"a writable folder holds the home folder: {folder}"
    for folder in facts.shared_folders:
        folder = normalize_path( folder )
        if is_under( normalize_path( facts.main_checkout ), folder ) or is_under( folder, normalize_path( facts.main_checkout ) ):
            return f"a shared folder holds the main checkout or lies inside it: {folder}"
    config = normalize_path( os.path.join( home, CONFIG_FOLDER ) )
    for folder in folders:                                          # every field's, the worktree too; `config` itself is listed as `projects`
        if is_under( folder, config ) and not is_under( folder, os.path.join( config, CONFIG_WRITABLE ) ):
            return f"a shared folder lies inside the engine's settings folder: {folder}"
    worktree = normalize_path( facts.worktree )
    for folder in folders + [ TMP_FOLDER ]:
        if folder != worktree and is_under( worktree, folder ):     return f"a writable folder holds the worktree: {folder}"
    for folder in folders:
        if not host.is_folder( folder ):                            return f"a writable folder does not exist: {folder}"
    git = os.path.join( normalize_path( facts.main_checkout ), ".git" )
    if not host.is_folder( git ) or host.is_link( git ):            return f"the main checkout's .git is not a folder: {git}"
    for work in [ os.path.join( git, name ) for name in GIT_WORK_FOLDERS + ( ENTRIES_FOLDER, ) ]:
        if host.is_link( work ):                                    return f"a work folder of the main checkout's .git is a link: {work}"
    if entry is None:                                               return f"the worktree's git entry cannot be confirmed: {worktree}"
    return None


def find_rendered_holds( facts, host ):
    """
    Return the rendered places to hold read-only, in the order given, each once.

    Ensures:
        - Each place is absolute and is a file or a folder directly inside the worktree: the worktree is a mount point of
          the box and cannot be moved aside, so a held place cannot be moved aside with what is above it.
        - No folder returned holds a link: what a link names is not held by the folder's own bind.
        - No file returned, or held by a returned folder, has a second name: its other name is not held.
        - Every folder returned, and every folder inside one, can be listed and entered: what is unseen is not checked.

    Raises:
        - BoxRefused when a place is not absolute, is not directly inside the worktree, is a link or does not exist: the
          kernel renders before it launches, so a place that is missing is a fault of the launch. Also when a place
          holds a link, a file with a second name or a folder that cannot be read (`find_content_fault`).
    """
    worktree, places = normalize_path( facts.worktree ), []
    for place in dict.fromkeys( normalize_path( place ) if os.path.isabs( place ) else place for place in facts.rendered_places ):
        if not os.path.isabs( place ):                raise BoxRefused( f"a protected file or folder is not absolute: {place}" )
        if os.path.dirname( place ) != worktree:      raise BoxRefused( f"a protected file or folder is not directly inside the worktree: {place}" )
        if host.is_link( place ):                     raise BoxRefused( f"a protected file or folder is a link and cannot be held: {place}" )
        if not host.exists( place ):                  raise BoxRefused( f"a protected file or folder does not exist: {place}" )
        fault = find_content_fault( place, host )
        if fault:                                     raise BoxRefused( fault )
        places.append( place )
    return places


def find_content_fault( path, host, skip=() ):
    """
    Return why a protected place cannot be held for what is in it, in words, or None.

    Requires:
        - path is an absolute path of a file or a folder that is not itself a link.
        - skip holds absolute paths, normalised, that are not read; by default none.

    Ensures:
        - A fault is a link at any depth, a file with a second name, or a folder that cannot be listed or entered. The
          place itself is judged as what it holds is.
        - Names are read in order, and a folder's content before the name after it. The first fault met is the one
          returned. No link is followed, so a broken link is found as any other is.
        - A path in `skip` is not read, nor is anything inside it.

    Raises:
        - Nothing of its own: a folder the host will not list is a fault in words.
    """
    pending = [ path ]
    while pending:
        found = pending.pop()
        if found in skip: continue
        if found != path and host.is_link( found ): return f"a protected folder contains a link and cannot be held: {found}"
        if host.is_folder( found ):
            unread = f"a protected folder cannot be read and cannot be held: {found}"
            if not host.can_enter( found ): return unread
            try:             names = host.list_names( found )
            except OSError:  return unread
            pending += [ os.path.join( found, name ) for name in reversed( names ) ]
        elif host.is_file( found ) and host.count_names( found ) > 1:
            return f"a protected file has a second name and cannot be held: {found}"
    return None


def find_config_fault( facts, folders, host ):
    """
    Return why the settings folder cannot be held read-only, in words, or None.

    Requires:
        - folders is `list_writable_folders( facts )`.

    Ensures:
        - Where the box writes `~/.gemini/config/projects`, all else inside `~/.gemini/config` is judged as a protected
          folder is (`find_content_fault`): a link at any depth, a broken one too, a file with a second name, or a folder
          that cannot be read. `projects` is not read.
        - A box that does not write `projects` there gets None: its folders are not judged.
    """
    config   = normalize_path( os.path.join( facts.home, CONFIG_FOLDER ) )
    projects = os.path.join( config, CONFIG_WRITABLE )
    if projects not in folders: return None
    return find_content_fault( config, host, skip=( projects, ) )


def find_machine_wide_holds( facts, folders, host ):
    """
    Return the machine-wide hook files to hold read-only, in a writable folder of the box.

    Requires:
        - folders is `list_writable_folders( facts )`.

    Ensures:
        - A file whose folder no box writes is not returned: the read-only root already holds it. Its other names are
          not held, so a link or a second name of it is refused all the same. An absent file there is no fault.
        - A returned file lies directly inside a writable folder, which is a mount point of the box and cannot be
          moved aside. `list_writable_folders` never lists the folder of `~/.gemini/config/hooks.json`, so a launch
          gets no file back for it.

    Raises:
        - BoxRefused when the file lies deeper inside a writable folder (a folder above it could be moved aside), is a
          link, or does not exist: bubblewrap would make an empty file on the host for it, which no engine can read.
          Also when a hook file is a link or has a second name, whether or not this box holds it.
    """
    home, holds = normalize_path( facts.home ), []
    for name in MACHINE_WIDE_HOOKS:
        path = normalize_path( os.path.join( home, name ) )
        if os.path.dirname( path ) not in folders:
            if any( is_under( path, folder ) for folder in folders + [ TMP_FOLDER ] ):
                raise BoxRefused( f"a machine-wide hook file is not directly inside a writable folder and cannot be held: {path}" )
            if host.is_link( path ): raise BoxRefused( f"a machine-wide hook file is a link and cannot be held: {path}" )
            if host.is_file( path ) and host.count_names( path ) > 1: raise BoxRefused( f"a protected file has a second name and cannot be held: {path}" )
            continue
        if host.is_link( path ):      raise BoxRefused( f"a machine-wide hook file is a link and cannot be held: {path}" )
        if not host.is_file( path ):  raise BoxRefused( f"a machine-wide hook file does not exist and cannot be held: {path}" )
        if host.count_names( path ) > 1: raise BoxRefused( f"a protected file has a second name and cannot be held: {path}" )
        holds.append( path )
    return holds


def find_linked_parents( paths, host ):
    """
    Return each folder above a path that is a link, nearest the root first, each once.

    Requires:
        - paths are absolute paths.

    Ensures:
        - The paths themselves are not read, only the folders above them, up to and without the root.

    Raises:
        - Nothing of its own: a folder the host cannot read is no link to it.
    """
    links = []
    for path in paths:
        above, found = os.path.dirname( path ), []
        while above != os.path.dirname( above ):                   # the root, `//` or the empty word: the walk is done
            if host.is_link( above ): found.append( above )
            above = os.path.dirname( above )
        links += reversed( found )
    return list( dict.fromkeys( links ) )


def expand_home( path, home ):
    """Return path with a leading `~` read as the home folder: the one place a `~` is read."""
    if path == "~" or path.startswith( "~/" ): return os.path.join( home, path[ 2: ].lstrip( "/" ) )   # `~//a`: a second slash would drop the home folder
    return path


def list_hidden_paths( facts, host ):
    """
    Return ( files, folders ) to hide: every named secret and way out that exists on this host.

    Ensures:
        - A hidden file cannot be opened, for reading or for writing; a hidden folder is seen empty.
        - The persona's own engine's sign-in, which lies inside its state folders, is never hidden; nor is git's file.
        - `~/.ssh` is hidden only where git's own sign-in file exists: elsewhere git signs in by it (ruling 3).
        - Nothing that does not exist is returned: bubblewrap cannot make a place for it in a read-only folder. An absent
          tmux folder in the bound `/tmp` is left too, because bubblewrap would make it on the host, with mode 755.
        - The key file is named as lupin's setting writes it: a leading `~` is the home folder.

    Raises:
        - BoxRefused when the key file's path is not absolute once its `~` is read, when a name to hide is a link, or
          when a folder above a name that is hidden is a link: bubblewrap cannot bind over or through a link it is
          given, and the text names it.
    """
    home, state = normalize_path( facts.home ), [ normalize_path( facts.engine_state ) ] + [ normalize_path( folder ) for folder in facts.other_engine_state ]
    files  = [ expand_home( facts.key_file, home ) ] if facts.key_file else []
    if files and not os.path.isabs( files[ 0 ] ): raise BoxRefused( f"the key file's path is not absolute: {facts.key_file}" )
    files += [ os.path.join( home, name ) for name in ENGINE_SIGN_INS if not any( is_under( os.path.join( home, name ), folder ) for folder in state ) ]
    lupin  = os.path.join( home, LUPIN_FOLDER )
    files += [ os.path.join( lupin, name ) for name in host.list_names( lupin )
               if name in LUPIN_SECRET_NAMES or name.endswith( LUPIN_SECRET_ENDS ) or name.startswith( LUPIN_SECRET_STARTS ) ]
    files += list( WAYS_OUT_FILES )
    folders  = [ os.path.join( facts.main_checkout, KEYS_FOLDER ), os.path.join( facts.worktree, KEYS_FOLDER ) ]
    folders += [ os.path.join( home, name ) for name in HIDDEN_HOME_FOLDERS ]
    if host.is_file( os.path.join( home, GIT_SIGN_IN_FILE ) ): folders.append( os.path.join( home, SSH_FOLDER ) )
    folders.append( WAYS_OUT_FOLDER.format( number=host.get_user_number() ) )
    folders.append( TMUX_FOLDER.format( number=host.get_user_number() ) )   # after `/tmp` is bound; hidden only where it exists: bubblewrap would make an absent one with mode 755, which tmux refuses
    files, folders = [ normalize_path( path ) for path in files ], [ normalize_path( path ) for path in folders ]
    links = [ path for path in dict.fromkeys( files + folders ) if host.is_link( path ) ]
    if links: raise BoxRefused( "a name to hide is a link, which cannot be hidden: " + ", ".join( links ) )
    files   = [ path for path in dict.fromkeys( normalize_path( path ) for path in files ) if host.is_file( path ) or ( path in WAYS_OUT_FILES and host.exists( path ) ) ]
    folders = [ path for path in dict.fromkeys( normalize_path( path ) for path in folders ) if host.is_folder( path ) ]
    above   = find_linked_parents( files + folders, host )
    if above: raise BoxRefused( "a folder above a name to hide is a link, which cannot be hidden through: " + ", ".join( above ) )
    return files, folders


def build_box_options( facts, host ):
    """
    Return bubblewrap's options for the box's binds.

    Ensures:
        - In this order: the read-only root, the box's own `/dev` and `/proc`, `/tmp`; each writable folder; the main
          repository's `.git`, read-only again whatever holds it; its work folders and the persona's own entry, writable; the folder of
          branches, read-only again; the folder of replacements, empty and read-only; each place the kernel rendered
          into the worktree, read-only again; each hidden file; each hidden folder. The machine-wide hook file has no
          option of its own: no writable folder is its folder, so the read-only root holds it.

    Raises:
        - BoxRefused when a writable folder cannot be bound, or the worktree's git entry cannot be confirmed
          (`find_writable_fault`), when the folder of branches or of replacements cannot be held (`find_git_holds`),
          when a rendered place cannot be held
          (`find_rendered_holds`), when a machine-wide hook file cannot be held (`find_machine_wide_holds`), or when
          a name to hide, or a folder above one, is a link.
        - OSError when `~/.lupin` cannot be listed (`list_hidden_paths`).
    """
    folders = list_writable_folders( facts )
    entry   = find_own_git_entry( facts, host )                            # read once: a persona can write the file it is read from
    fault   = find_writable_fault( facts, folders, entry, host )
    if fault: raise BoxRefused( fault )
    options = list( BASE_OPTIONS )
    for folder in folders: options += [ "--bind", folder, folder ]
    git = os.path.join( normalize_path( facts.main_checkout ), ".git" )
    options += [ "--ro-bind", git, git ]                                   # after the writable folders: a worktree that is the main checkout does not make it writable
    for folder in list_git_work_folders( facts, entry, host ): options += [ "--bind", folder, folder ]
    branches, replacements = find_git_holds( facts, host )
    if branches: options += [ "--ro-bind", branches, branches, "--tmpfs", replacements, "--remount-ro", replacements ]   # the folder, not a file: a mount point is not renamed, and git renames only inside it
    for place in find_rendered_holds( facts, host ): options += [ "--ro-bind", place, place ]   # after the worktree, which holds them: the later option wins
    for path in find_machine_wide_holds( facts, folders, host ): options += [ "--ro-bind", path, path ]   # after its folder, which is writable: the later option wins
    fault = find_config_fault( facts, folders, host )                      # after the hook file, which keeps its own texts
    if fault: raise BoxRefused( fault )
    files, hidden = list_hidden_paths( facts, host )
    for path in files:  options += [ "--ro-bind", "/dev/null", path ]      # a read-only bind has no access to devices: the file cannot be opened
    for path in hidden: options += [ "--tmpfs", path ]
    return options


def find_forbidden_options( box_options ):
    """Return the options among the box's that the frame never carries, in the order found."""
    return [ word for word in box_options if word in FORBIDDEN ]


def frame_boxed_line( box_options, engine_line ):
    """
    Return the box's launch line around an engine's line: the ruled stopping frame.

    Requires:
        - box_options are bubblewrap's options for the box's binds, a list of words.
        - engine_line is the engine's launch line, a list of words, the program first.

    Ensures:
        - The line is: `env` making bubblewrap deaf, bubblewrap with the frame's two options and the box's own, `--`,
          the waiting shell, and the engine's words unchanged, each one argument.

    Raises:
        - BoxRefused when the engine's line is empty, when the box's options hold `--die-with-parent` or
          `--new-session`, or when they hold `--`, which would end bubblewrap's options before the frame does.
    """
    box_options, engine_line = list( box_options ), list( engine_line )
    if not engine_line: raise BoxRefused( "the engine's line is empty" )
    forbidden = find_forbidden_options( box_options )
    if forbidden: raise BoxRefused( "the box's options hold " + " and ".join( forbidden ) + ", which the launch line never carries" )
    if "--" in box_options: raise BoxRefused( "the box's options hold --, which ends bubblewrap's options" )
    return [ "env", f"--ignore-signal={DEAF_SIGNALS}", "bwrap" ] + list( FRAME_OPTIONS ) + box_options + [ "--", "sh", "-c", WAITING_SHELL, "sh" ] + engine_line


def build_boxed_line( engine_line, facts, host=None ):
    """
    Return the boxed launch line around an engine's line, or refuse.

    Requires:
        - engine_line is the engine's launch line, a list of words, the program first.
        - facts is a BoxFacts.

    Ensures:
        - The line is the ruled frame, word for word, around the box's options and the engine's words unchanged.
        - It never holds `--die-with-parent` or `--new-session`.

    Raises:
        - BoxRefused when the engine's line is empty, when bubblewrap is not on the host, when a writable folder
          cannot be bound or holds the worktree, when the worktree's git entry cannot be confirmed, when the folder
          of branches or of replacements cannot be held, when a place the kernel rendered or a machine-wide hook file
          cannot be held, or when a name to hide, or a folder
          above one, is a link.
        - OSError when `~/.lupin` cannot be listed (`list_hidden_paths`).
    """
    host, engine_line = host or Host(), list( engine_line )
    if not engine_line:                     raise BoxRefused( "the engine's line is empty" )
    if not host.find_program( "bwrap" ):    raise BoxRefused( "bubblewrap is not installed on this host" )
    return frame_boxed_line( build_box_options( facts, host ), engine_line )
