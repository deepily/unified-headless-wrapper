"""
Write what the kernel renders into a worktree, name those places, and read its mandates.

The tool gate holds the rendered places. The plan is the persona bootstrap spec's amendment for row 442.
A persona can write its worktree, and a process it left behind can write it while the kernel renders.
So every folder is opened once, without following a link, and is read, made, listed and written through that open folder alone.
This module uses the standard library and `file_reading` only.
"""
import contextlib
import errno
import io
import os
import secrets
import stat

from uhw_kernel import file_reading
from uhw_kernel.file_reading import PLAIN_FLAGS, NotPlainFile, find_kind_words, read_entry

AGENTS_FOLDER  = ".agents"
MANDATES_FILE  = "AGENTS.md"
HOOK_FOLDERS   = ( ".agent", "_agents", "_agent" )          # the engine reads hooks from these too; the kernel keeps them empty
LUPIN_FOLDER   = ".lupin"                                    # the project file and the kernel's mandates record
RENDERED_NAMES = ( AGENTS_FOLDER, MANDATES_FILE, *HOOK_FOLDERS, LUPIN_FOLDER )

# Rick's sentences, word for word (the amendment's Sections 3 and 6).
LINK_SENTENCE       = ( "the launch is refused: {path} is a link, and the kernel writes the tool gate's files only into a real folder of the persona's worktree; "
                        "remove the link, then launch again" )
FILLED_SENTENCE     = ( "the launch is refused: {path} holds files, and the kernel keeps that folder empty because the engine reads its hooks from it; "
                        "remove what it holds, then launch again" )
# Accepted by Rick, 2026-12-30, by card: the refusals of the six cases below, with these sentences.
NOT_FOLDER_SENTENCE = ( "the launch is refused: {path} is not a folder, and the kernel writes the tool gate's files only into a real folder of the persona's worktree; "
                        "remove it, then launch again" )
UNOPENED_SENTENCE   = "the launch is refused: {path} cannot be opened, so the kernel cannot tell what it holds; restore its permissions, then launch again"
FOLDER_SENTENCE     = "the launch is refused: {path} is a folder, and the kernel writes a file there; remove it, then launch again"
MOVED_SENTENCE      = "the launch is refused: {path} was moved or replaced while the kernel wrote into it; launch again"
GONE_SENTENCE       = ( "the launch is refused: the persona's worktree {path} cannot be opened, so the kernel cannot write the tool gate's files into it; "
                        "restore it, then launch again" )
UNWRITTEN_SENTENCE  = "the launch is refused: the kernel cannot write {path} ({error}); repair that, then launch again"
# The refusal is Rick's ruling of 2026-12-30; this sentence is not yet ruled.
UNTAKEN_SENTENCE    = ( "the launch is refused: the kernel cannot take the persona's instructions from {path} ({found}); "
                        "put a plain text file there or remove it, then launch again" )

MANDATE_NAMES = ( "CLAUDE.md", "CLAUDE.local.md" )                  # the persona's own instructions, in the order they are loaded
MANDATE_FLAGS = PLAIN_FLAGS
MANDATE_LIMIT = 1_048_576                                           # bytes; a persona can leave a huge sparse file in its worktree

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
        - Six paths, each directly inside the worktree, the same for the same worktree.
        - No file is read.

    Raises:
        - nothing
    """
    return tuple( os.path.join( worktree, name ) for name in RENDERED_NAMES )


def write_whole_file( path, content, folder=None, keep_existing=False, modified_at=None, mode=0o666, temporary_name=None ):
    """
    Write one file whole: rename a new temporary file over the name, or name an unnamed one.

    Requires:
        - path's folder exists; with `folder`, an open folder's descriptor, path is a name inside it.

    Ensures:
        - A reader never sees half a file, and a new file's mode is `mode` less the umask.
        - `content` is text, written as UTF-8, or bytes, written as they are; `modified_at` becomes the file's time.
        - `temporary_name`, one part of a path, stands in for the temporary file's name made from path's.
        - Without `keep_existing`, the temporary file has a random name, and a name or a link already there makes the
          write fail and is not followed; a link at path is replaced by a real file; a failed write removes it.
        - With `keep_existing`, nothing at path is replaced or followed: the file takes the name only when nothing has it.
          It is written with no name, so it never has a second one and a failed write or a crash leaves nothing.

    Raises:
        - OSError when the file cannot be written, also by a filesystem that cannot make a file with no name;
          with `keep_existing`, FileExistsError when something has the name
    """
    head, name = os.path.split( path )
    temporary  = None if keep_existing else os.path.join( head, temporary_name or f".{name}.{secrets.token_hex( 8 )}.tmp" )
    held       = {} if folder is None else { "src_dir_fd": folder, "dst_dir_fd": folder }
    if temporary is None: descriptor = os.open( head or ".", os.O_WRONLY | os.O_TMPFILE, mode, dir_fd=folder )
    else: descriptor = os.open( temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode, dir_fd=folder )
    try:
        with open( descriptor, "wb" ) as handle:
            handle.write( content.encode( "utf-8" ) if isinstance( content, str ) else content )
            handle.flush()
            if modified_at is not None: os.utime( handle.fileno(), ( modified_at, modified_at ) )
            os.fsync( handle.fileno() )
            if temporary is None:
                # Named while open, so the number is still this file. It never replaces, and follows no link at path.
                # `src_dir_fd` makes Python call linkat, which follows the /proc link; an absolute source ignores the folder.
                os.link( f"/proc/self/fd/{descriptor}", path, src_dir_fd=descriptor, dst_dir_fd=folder, follow_symlinks=True )
        if temporary is not None: os.replace( temporary, path, **held )
    except BaseException:
        if temporary is not None:
            with contextlib.suppress( OSError ): os.unlink( temporary, dir_fd=folder )
        raise


def read_plain_text( folder, name, path ):
    """
    Return the text of a plain file in an open folder, or None when nothing has that name.

    Requires:
        - folder is an open folder's descriptor; path is the name's whole path, for the refusal.

    Ensures:
        - The file is read by `file_reading.read_plain_text` and decoded as UTF-8 with universal newlines.
        - A file over `MANDATE_LIMIT` bytes or with a second name is refused before any of it is read.
        - A refusal says what was found and holds nothing of the file's content.

    Raises:
        - RenderRefused for anything that is not a plain file, a file that cannot be read, one that is not UTF-8 text,
          one over the limit and one with a second name
    """
    try:
        data = file_reading.read_plain_text( folder, name, open, MANDATE_LIMIT, True )      # `open` is this module's, which a test may stand in for
        if data is None: return None
        return io.TextIOWrapper( io.BytesIO( data ), encoding="utf-8" ).read()
    except NotPlainFile as refusal: found = refusal.found
    except UnicodeDecodeError: found = "not UTF-8 text"             # the error holds the file's bytes, and is not passed on
    raise RenderRefused( UNTAKEN_SENTENCE.format( path=path, found=found ) )


def read_mandates( worktree ):
    """
    Return the texts of the persona's mandates files that stand in its worktree.

    Requires:
        - worktree is the persona's worktree, absolute.

    Ensures:
        - The texts of the files of `MANDATE_NAMES` that exist, in that order; an absent file is left out.
        - Each is read through the worktree's open folder, by `read_plain_text`.
        - The worktree itself is not checked for a link, as `render_worktree` does not.

    Raises:
        - RenderRefused for a worktree that cannot be opened, and as `read_plain_text` does
    """
    try: folder = os.open( worktree, os.O_RDONLY | os.O_DIRECTORY )
    except OSError: raise RenderRefused( GONE_SENTENCE.format( path=worktree ) ) from None
    try: texts = [ read_plain_text( folder, name, os.path.join( worktree, name ) ) for name in MANDATE_NAMES ]
    finally: os.close( folder )
    return [ text for text in texts if text is not None ]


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


def raise_error( error ):
    """Raises: the error it is handed, so a walk never passes over a folder it cannot read."""
    raise error


def prune_folder( folder, kept ):
    """
    Remove from an open folder everything the kernel did not just write.

    Requires:
        - folder is an open folder's descriptor; kept holds paths below it, those just written.

    Ensures:
        - Every file and link not in `kept` is removed, a link as a link, and every folder left empty.
        - Nothing outside the folder is touched: the walk goes through open folders and follows no link.

    Raises:
        - OSError when something cannot be listed or removed
    """
    for root, folders, names, descriptor in os.fwalk( ".", topdown=False, onerror=raise_error, follow_symlinks=False, dir_fd=folder ):
        for name in names:
            if os.path.normpath( os.path.join( root, name ) ) not in kept: os.unlink( name, dir_fd=descriptor )
        for name in folders:
            entry = read_entry( descriptor, name )
            if entry is not None and stat.S_ISLNK( entry.st_mode ):
                os.unlink( name, dir_fd=descriptor )
                continue
            try: os.rmdir( name, dir_fd=descriptor )
            except OSError as error:
                if error.errno != errno.ENOTEMPTY: raise


def render_worktree( worktree, files, folders=(), owned=() ):
    """
    Write the kernel's files into a worktree and make the folders kept empty.

    Requires:
        - files maps paths inside the worktree to their text.
        - folders names folders directly inside the worktree to make even with no file in them.
        - owned holds folders below the worktree, each a tuple of names, that are the kernel's whole.

    Ensures:
        - Every folder and file that stands already is looked at before anything is written or made.
        - Each folder is opened without following a link, and is then read, written and listed through that open folder, so a folder swapped for a link later is not written through.
        - The folders of `HOOK_FOLDERS` exist and are empty, and `LUPIN_FOLDER` exists.
        - After every write, a folder of `owned` holds only what was written into it; a link there refuses before anything.
        - Each file is written whole; a link at a file is replaced.
        - A folder that no longer stands at its name after the writes, or a kept folder filled meanwhile, refuses.
        - The worktree itself is not checked for a link.

    Raises:
        - RenderRefused with the sentence for the first fault found, a worktree that cannot be opened and a failed write among them
    """
    targets = { tuple( os.path.relpath( path, worktree ).split( os.sep ) ): text for path, text in files.items() }
    wanted  = { parts[ :length ] for parts in targets for length in range( 1, len( parts ) ) } | { ( name, ) for name in ( *HOOK_FOLDERS, LUPIN_FOLDER, *folders ) }
    ordered = sorted( wanted, key=lambda parts: ( len( parts ), parts ) )           # a parent before what is in it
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
        for parts in ordered:                                        # look first: nothing is made or written
            if parts[ :-1 ] in held: hold_folder( parts )
        for parts in owned:
            if parts[ :-1 ] in held and parts not in held: hold_folder( parts )
        refuse_filled_folders( worktree, held )
        for parts in targets:
            entry = read_entry( held[ parts[ :-1 ] ], parts[ -1 ] ) if parts[ :-1 ] in held else None
            if entry is not None and stat.S_ISDIR( entry.st_mode ): raise RenderRefused( FOLDER_SENTENCE.format( path=os.path.join( worktree, *parts ) ) )
        for parts in ordered:
            if parts in held: continue
            with refuse_failed_write( os.path.join( worktree, *parts ) ), contextlib.suppress( FileExistsError ): os.mkdir( parts[ -1 ], dir_fd=held[ parts[ :-1 ] ] )
            hold_folder( parts )
            if parts not in held: raise RenderRefused( MOVED_SENTENCE.format( path=os.path.join( worktree, *parts ) ) )
        for parts, text in targets.items():
            with refuse_failed_write( os.path.join( worktree, *parts ) ): write_whole_file( parts[ -1 ], text, held[ parts[ :-1 ] ] )
        for parts in ordered:                                        # what stands at each name now is what was written into
            entry, kept = read_entry( held[ parts[ :-1 ] ], parts[ -1 ] ), os.fstat( held[ parts ] )
            if entry is None or ( entry.st_dev, entry.st_ino ) != ( kept.st_dev, kept.st_ino ):
                sentence = LINK_SENTENCE if entry is not None and stat.S_ISLNK( entry.st_mode ) else MOVED_SENTENCE
                raise RenderRefused( sentence.format( path=os.path.join( worktree, *parts ) ) )
        refuse_filled_folders( worktree, held )
        for parts in owned:
            if parts not in held: continue
            kept  = { os.path.join( *target[ len( parts ): ] ) for target in targets if target[ :len( parts ) ] == parts }
            place = os.path.join( worktree, *parts )
            try:
                with refuse_failed_write( place ): prune_folder( held[ parts ], kept )
            except RecursionError: raise RenderRefused( UNWRITTEN_SENTENCE.format( path=place, error="RecursionError" ) ) from None
    finally:
        for descriptor in held.values(): os.close( descriptor )
