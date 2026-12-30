"""
Write what the kernel renders into a persona's worktree, and name those places.

The tool gate holds them. The plan is the persona bootstrap spec's amendment for row 442.
A persona can write its worktree, and a process it left behind can write it while the kernel renders.
So every folder is opened once, without following a link, and is read, made, listed and written through that open folder alone.
This module uses the standard library only.
"""
import contextlib
import os
import secrets
import stat

AGENTS_FOLDER  = ".agents"
MANDATES_FILE  = "AGENTS.md"
HOOK_FOLDERS   = ( ".agent", "_agents", "_agent" )          # the engine reads hooks from these too; the kernel keeps them empty
RENDERED_NAMES = ( AGENTS_FOLDER, MANDATES_FILE, *HOOK_FOLDERS )

# Rick's sentences, word for word (the amendment's Sections 3 and 6).
LINK_SENTENCE       = ( "the launch is refused: {path} is a link, and the kernel writes the tool gate's files only into a real folder of the persona's worktree; "
                        "remove the link, then launch again" )
FILLED_SENTENCE     = ( "the launch is refused: {path} holds files, and the kernel keeps that folder empty because the engine reads its hooks from it; "
                        "remove what it holds, then launch again" )
# Not yet ruled: the plan names no refusal for these six. Each refuses; the wording waits for planning's answer.
NOT_FOLDER_SENTENCE = ( "the launch is refused: {path} is not a folder, and the kernel writes the tool gate's files only into a real folder of the persona's worktree; "
                        "remove it, then launch again" )
UNOPENED_SENTENCE   = "the launch is refused: {path} cannot be opened, so the kernel cannot tell what it holds; restore its permissions, then launch again"
FOLDER_SENTENCE     = "the launch is refused: {path} is a folder, and the kernel writes a file there; remove it, then launch again"
MOVED_SENTENCE      = "the launch is refused: {path} was moved or replaced while the kernel wrote into it; launch again"
GONE_SENTENCE       = ( "the launch is refused: the persona's worktree {path} cannot be opened, so the kernel cannot write the tool gate's files into it; "
                        "restore it, then launch again" )
UNWRITTEN_SENTENCE  = "the launch is refused: the kernel cannot write {path} ({error}); repair that, then launch again"

FOLDER_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


class RenderRefused( Exception ):
    """
    The worktree is not one the kernel renders into.

    The message is the refusal's sentence, with the path.
    """


def list_rendered_places( worktree ):
    """
    Return the places the kernel renders into a worktree.

    The box's facts and the persona's bounds hold them.

    Requires:
        - worktree is the persona's worktree, absolute.

    Ensures:
        - Five paths, each directly inside the worktree, the same for the same worktree.
        - No file is read.

    Raises:
        - nothing
    """
    return tuple( os.path.join( worktree, name ) for name in RENDERED_NAMES )


def write_whole_file( path, text, folder=None ):
    """
    Write one file whole, through a new temporary file renamed over it.

    Requires:
        - path's folder exists; with `folder`, an open folder's descriptor, path is a name inside it.

    Ensures:
        - The temporary file has a random name, and a name or a link already there makes the write fail and is not followed.
        - A link at path is replaced by a real file; a reader never sees half a file.
        - A write that fails removes its temporary file.

    Raises:
        - OSError when the file cannot be written
    """
    head, name = os.path.split( path )
    temporary  = os.path.join( head, f".{name}.{secrets.token_hex( 8 )}.tmp" )
    held       = {} if folder is None else { "src_dir_fd": folder, "dst_dir_fd": folder }
    descriptor = os.open( temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o666, dir_fd=folder )
    try:
        with open( descriptor, "w", encoding="utf-8" ) as handle:
            handle.write( text )
            handle.flush()
            os.fsync( handle.fileno() )
        os.replace( temporary, path, **held )
    except BaseException:
        with contextlib.suppress( OSError ): os.unlink( temporary, dir_fd=folder )
        raise


def read_entry( parent, name ):
    """
    Return the status of a name in an open folder, no link followed, or None.

    Requires:
        - parent is an open folder's descriptor.

    Ensures:
        - None for a name that is absent or cannot be examined.

    Raises:
        - nothing
    """
    try: return os.stat( name, dir_fd=parent, follow_symlinks=False )
    except OSError: return None


def open_folder( parent, name, path ):
    """
    Open a folder inside an open folder, or return None when nothing has that name.

    Raises:
        - RenderRefused for a link, for anything that is not a folder, and for a folder that cannot be opened
    """
    try: return os.open( name, FOLDER_FLAGS, dir_fd=parent )
    except FileNotFoundError: return None
    except OSError:
        entry = read_entry( parent, name )
        if entry is not None and stat.S_ISLNK( entry.st_mode ):     sentence = LINK_SENTENCE
        elif entry is not None and not stat.S_ISDIR( entry.st_mode ): sentence = NOT_FOLDER_SENTENCE
        else: sentence = UNOPENED_SENTENCE
        raise RenderRefused( sentence.format( path=path ) ) from None


def refuse_filled_folders( worktree, held ):
    """
    Refuse when a folder kept empty holds anything; nothing is removed.

    Raises:
        - RenderRefused naming the first such folder, or one that cannot be listed
    """
    for name in HOOK_FOLDERS:
        if ( name, ) not in held: continue
        path = os.path.join( worktree, name )
        try: entries = os.listdir( held[ ( name, ) ] )
        except OSError: raise RenderRefused( UNOPENED_SENTENCE.format( path=path ) ) from None
        if entries: raise RenderRefused( FILLED_SENTENCE.format( path=path ) )


@contextlib.contextmanager
def refuse_failed_write( path ):
    """
    Turn a failure to make or write a place in the worktree into a refusal.

    Requires:
        - path is the place being made or written.

    Ensures:
        - an OSError inside the block becomes the refusal, with the system's words for it.

    Raises:
        - RenderRefused for any OSError of the block
    """
    try: yield
    except OSError as error: raise RenderRefused( UNWRITTEN_SENTENCE.format( path=path, error=error.strerror or type( error ).__name__ ) ) from None


def render_worktree( worktree, files ):
    """
    Write the kernel's files into a worktree and make the folders kept empty.

    Requires:
        - files maps paths inside the worktree to their text.

    Ensures:
        - Every folder and file that stands already is looked at before anything is written or made.
        - Each folder is opened without following a link, and is then read, written and listed through that open folder, so a folder swapped for a link later is not written through.
        - The folders of `HOOK_FOLDERS` exist and are empty.
        - Each file is written whole; a link at a file is replaced.
        - A folder that no longer stands at its name after the writes, or a kept folder filled meanwhile, refuses.
        - The worktree itself is not checked for a link.

    Raises:
        - RenderRefused with the sentence for the first fault found, a worktree that cannot be opened and a failed write among them
    """
    targets = { tuple( os.path.relpath( path, worktree ).split( os.sep ) ): text for path, text in files.items() }
    wanted  = { parts[ :length ] for parts in targets for length in range( 1, len( parts ) ) } | { ( name, ) for name in HOOK_FOLDERS }
    folders = sorted( wanted, key=lambda parts: ( len( parts ), parts ) )           # a parent before what is in it
    try: held = { (): os.open( worktree, os.O_RDONLY | os.O_DIRECTORY ) }
    except OSError: raise RenderRefused( GONE_SENTENCE.format( path=worktree ) ) from None

    def hold_folder( parts ):
        """
        Open the folder of `parts` inside its open parent and keep it.

        Requires:
            - the parent of `parts` is held.

        Ensures:
            - an existing folder is held under `parts`; an absent name is left out.

        Raises:
            - RenderRefused as `open_folder` does
        """
        descriptor = open_folder( held[ parts[ :-1 ] ], parts[ -1 ], os.path.join( worktree, *parts ) )
        if descriptor is not None: held[ parts ] = descriptor

    try:
        for parts in folders:                                        # look first: nothing is made or written
            if parts[ :-1 ] in held: hold_folder( parts )
        refuse_filled_folders( worktree, held )
        for parts in targets:
            entry = read_entry( held[ parts[ :-1 ] ], parts[ -1 ] ) if parts[ :-1 ] in held else None
            if entry is not None and stat.S_ISDIR( entry.st_mode ): raise RenderRefused( FOLDER_SENTENCE.format( path=os.path.join( worktree, *parts ) ) )
        for parts in folders:
            if parts in held: continue
            with refuse_failed_write( os.path.join( worktree, *parts ) ), contextlib.suppress( FileExistsError ): os.mkdir( parts[ -1 ], dir_fd=held[ parts[ :-1 ] ] )
            hold_folder( parts )
            if parts not in held: raise RenderRefused( MOVED_SENTENCE.format( path=os.path.join( worktree, *parts ) ) )
        for parts, text in targets.items():
            with refuse_failed_write( os.path.join( worktree, *parts ) ): write_whole_file( parts[ -1 ], text, held[ parts[ :-1 ] ] )
        for parts in folders:                                        # what stands at each name now is what was written into
            entry, kept = read_entry( held[ parts[ :-1 ] ], parts[ -1 ] ), os.fstat( held[ parts ] )
            if entry is None or ( entry.st_dev, entry.st_ino ) != ( kept.st_dev, kept.st_ino ):
                sentence = LINK_SENTENCE if entry is not None and stat.S_ISLNK( entry.st_mode ) else MOVED_SENTENCE
                raise RenderRefused( sentence.format( path=os.path.join( worktree, *parts ) ) )
        refuse_filled_folders( worktree, held )
    finally:
        for descriptor in held.values(): os.close( descriptor )
