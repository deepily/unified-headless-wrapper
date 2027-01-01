"""
The one walk over memento records, and which record starts a fresh conversation (AM1).

A record is read in two places only: the persona's own worktree and its repository's folder of the kernel's mirror.
A persona can write its own worktree, and the kernel is in no box. So a record is opened with no link followed.
It is read only when it is a plain file with one name. This strict read is not ruled yet (question 63).
A record has no size limit (detail 394).
The text, and so its digest, and the time come from the one open file.
The kernel's one write here is its copy of a re-spin's record into the mirror.
This module uses the standard library, `file_reading` and `rendered_places`.
"""
import contextlib
import os
import re
import secrets
import stat
from dataclasses import dataclass, replace

from uhw_kernel.file_reading import NotPlainFile, read_plain_text
from uhw_kernel.rendered_places import FOLDER_FLAGS

ROOT, MIRROR  = "root", "mirror"                                     # the slots a record can be found in
SEED, ID, SLUG = "seed", "id", "slug"                                # how a record was chosen

NAME_FORMS  = { ROOT  : re.compile( r"\.claude-memento-(?P<slug>[a-z0-9-]+)-(?P<id>[0-9a-f]{8})\.md" ),
                MIRROR: re.compile( r"(?P<slug>[a-z0-9-]+)-(?P<id>[0-9a-f]{8})\.md" ) }
RECORD_LINE = re.compile( r"<!-- memento-record: persona=(?P<persona>.*) (?P<key>persona_id|session_id)=(?P<id>[0-9a-f]{8})"
                          r" written_at=(?P<written_at>.*?) slot=(?P<slot>\S*) -->" )


@dataclass( frozen=True )
class MementoRecord:
    """A memento record as the first turn carries it, its stamp's claims included."""
    persona     : str
    persona_id  : str
    written_at  : str
    slot        : str                # the slot the record was found in
    content     : str
    modified_at : float              # the file's modification time, seconds since the epoch
    path        : str = ""
    match       : str = ""


def read_memento_file( folder, name ):
    """
    Return ( bytes, modification time ) of a memento file in an open folder, or None.

    Requires:
        - folder is an open folder's descriptor; name is a name inside it.

    Ensures:
        - None for an absent name, a link, anything that is no plain file, a file with a second hard link
          and a file that cannot be read.
        - The bytes and the time are those of the one file opened.

    Raises:
        - nothing
    """
    modified = []

    def open_checked( descriptor, mode, closefd ):
        """
        Open the descriptor as `open` does, once its name count is accepted.

        Raises:
            - OSError for a second hard link
        """
        entry = os.fstat( descriptor )
        if entry.st_nlink != 1: raise OSError( "not a memento file" )
        modified.append( entry.st_mtime )
        return open( descriptor, mode, closefd=closefd )

    try: data = read_plain_text( folder, name, open_stream=open_checked )
    except NotPlainFile: return None
    if data is None: return None
    return data, modified[ 0 ]


def list_memento_files( folder, name_form=None ):
    """
    Return ( path, bytes, time ) of each memento file directly in a folder, by name.

    Requires:
        - folder is a path; name_form is a compiled pattern a whole name must match, or None for every name.

    Ensures:
        - A file `read_memento_file` does not give is left out; a name that does not match is not opened.
        - A folder that is a link, is absent or cannot be listed gives nothing.

    Raises:
        - nothing
    """
    try: descriptor = os.open( folder, FOLDER_FLAGS )
    except OSError: return []
    try:
        names = sorted( name for name in os.listdir( descriptor ) if name_form is None or name_form.fullmatch( name ) )
        found = [ ( os.path.join( folder, name ), read_memento_file( descriptor, name ) ) for name in names ]
    except OSError:
        return []
    finally: os.close( descriptor )
    return [ ( path, *read ) for path, read in found if read is not None ]


def parse_memento_record( path, data, modified_at, slot ):
    """
    Return the file as a `MementoRecord`, or None when its first line is not a record's.

    Requires:
        - path ends in a name of `NAME_FORMS[ slot ]`; data is the file's bytes.

    Ensures:
        - A pointer and any other file whose first line is not a record's give None.
        - A byte that is no UTF-8 is replaced, and the record is still read.
        - `persona` and `written_at` are the stamp's claims. `persona_id` is the file name's in the mirror
          and the stamp's in the worktree.

    Raises:
        - nothing
    """
    content = data.decode( "utf-8", errors="replace" )
    stamp   = RECORD_LINE.fullmatch( re.split( r"[\r\n]", content, maxsplit=1 )[ 0 ] )
    if stamp is None: return None
    persona_id = NAME_FORMS[ slot ].fullmatch( os.path.basename( path ) )[ "id" ] if slot == MIRROR else stamp[ "id" ]
    return MementoRecord( stamp[ "persona" ], persona_id, stamp[ "written_at" ], slot, content, modified_at, path )


def build_memento_slug( voice_persona, role ):
    """
    Return the slug a persona's records are named by, from its registry row.

    Requires:
        - voice_persona is the row's key (`mr radio`) or None; role is the row's role.

    Ensures:
        - The voice persona, or the role when there is none, with spaces and underscores written as hyphens.

    Raises:
        - nothing
    """
    return ( voice_persona or role ).replace( " ", "-" ).replace( "_", "-" )


def find_seed_record( seed, workspace, mirror, home ):
    """
    Return the record a spawn's `seed_memento` names, or None when it may not be read.

    Requires:
        - seed is the manifest's text; workspace is the persona's worktree; mirror is its repository's
          folder of the mirror; home is the kernel account's home.

    Ensures:
        - A leading `~/` is the home; a path that is then not absolute gives None.
        - The path is resolved with links followed. Unless the result is a record's name directly in the
          worktree or in the mirror folder, nothing is opened.
        - The file is then read as any record is, and must open with a record's first line.

    Raises:
        - nothing
    """
    path = os.path.join( home, seed[ 2: ] ) if seed.startswith( "~/" ) else seed
    if not os.path.isabs( path ): return None
    try: resolved = os.path.realpath( path )
    except ( OSError, ValueError ): return None
    folder, name = os.path.split( resolved )
    for slot, place in ( ( ROOT, workspace ), ( MIRROR, os.path.normpath( mirror ) ) ):
        if folder != os.path.realpath( place ) or not NAME_FORMS[ slot ].fullmatch( name ): continue
        try: descriptor = os.open( place, FOLDER_FLAGS )
        except OSError: return None
        try: read = read_memento_file( descriptor, name )
        finally: os.close( descriptor )
        record = None if read is None else parse_memento_record( os.path.join( place, name ), *read, slot )
        return None if record is None else replace( record, match=SEED )
    return None


def find_memento_record( workspace, mirror, persona_id, slug, seed, home ):
    """
    Return the record a fresh conversation starts from, or None.

    Requires:
        - workspace, mirror and home are as `find_seed_record` has them; persona_id is eight hex digits; slug is None where nothing is taken by name.
        - seed is the manifest's `seed_memento` at a spawn's first turn, and None at every other.

    Ensures:
        - The seed's record first. Else the newest record of this persona's id, else the newest of its slug.
        - In the mirror the id and the slug are the file name's. In the worktree the id is the stamp's and
          the slug the name's, and a record stamped with another `persona_id` is never taken.
        - The newest is the latest modification time; of equal times the worktree's, then the first name.
        - `match` says how it was chosen.

    Raises:
        - nothing
    """
    if seed:
        seeded = find_seed_record( seed, workspace, mirror, home )
        if seeded is not None: return seeded
    by_id, by_slug = [], []
    for slot, folder in ( ( ROOT, workspace ), ( MIRROR, os.path.normpath( mirror ) ) ):
        for path, data, modified_at in list_memento_files( folder, NAME_FORMS[ slot ] ):
            record = parse_memento_record( path, data, modified_at, slot )
            if record is None: continue
            if slot == ROOT:
                stamp = RECORD_LINE.fullmatch( re.split( r"[\r\n]", record.content, maxsplit=1 )[ 0 ] )
                if stamp[ "key" ] == "persona_id" and record.persona_id != persona_id: continue
            if record.persona_id == persona_id: by_id.append( record )
            if NAME_FORMS[ slot ].fullmatch( os.path.basename( path ) )[ "slug" ] == slug: by_slug.append( record )
    for match, records in ( ( ID, by_id ), ( SLUG, by_slug ) ):
        if records: return replace( max( records, key=lambda record: record.modified_at ), match=match )     # `max` keeps the first of equals
    return None


def write_mirror_record( folder, name, data, modified_at ):
    """
    Write a record's bytes into a folder of the mirror, whole, keeping its time.

    Requires:
        - folder is the repository's folder of the mirror; name is one part of a path; data and modified_at are the record's.

    Ensures:
        - The folder is made when absent, and is never a link.
        - The file is written under a new random name and renamed over `name`, so a link at `name` is replaced, not followed.
        - It holds `data` byte for byte, with `modified_at` as its modification time.
        - Returns "pipe" or "hard link" when what it replaced at `name` was one, which no copy of the kernel's is; else None.

    Raises:
        - OSError when it cannot be written; no temporary file is left
    """
    os.makedirs( folder, exist_ok=True )
    descriptor = os.open( folder, FOLDER_FLAGS )
    try:
        try: old = os.stat( name, dir_fd=descriptor, follow_symlinks=False )
        except FileNotFoundError: old = None
        planted = None
        if old is not None and stat.S_ISFIFO( old.st_mode ): planted = "pipe"
        elif old is not None and stat.S_ISREG( old.st_mode ) and old.st_nlink > 1: planted = "hard link"
        temporary = f".{secrets.token_hex( 8 )}.tmp"
        written   = os.open( temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=descriptor )
        try:
            with open( written, "wb" ) as stream:
                stream.write( data )
                stream.flush()
                os.utime( stream.fileno(), ( modified_at, modified_at ) )
            os.rename( temporary, name, src_dir_fd=descriptor, dst_dir_fd=descriptor )
        except BaseException:
            with contextlib.suppress( OSError ): os.unlink( temporary, dir_fd=descriptor )
            raise
        return planted
    finally: os.close( descriptor )
