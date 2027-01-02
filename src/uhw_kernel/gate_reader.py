"""
The kernel's call site of the contract `trust-gate.contract-1`, revision 5.

It holds the kernel's own copy of the contract's records and the check of them against the contract file. The kernel imports nothing from the trust gate for a record.
Its source is the reader contract's spec, Section 10, and the rules' seam's spec, Section 12.
"""
import asyncio
import dataclasses
import errno
import inspect
import os
import stat
import threading
from dataclasses import dataclass
from typing import Callable, Optional

from uhw_kernel.command_parts import list_judged_parts, list_program_words, split_words
from uhw_kernel.file_reading import NotPlainFile, read_plain_text
from uhw_kernel.gate import ASK, ENFORCE, MODE_ORDER
from uhw_kernel.rendered_places import FOLDER_FLAGS, MANDATE_LIMIT, list_rendered_places

CONTRACT, REVISION = "trust-gate.contract-1", 5

READER_SETTING                = "kernel gate reader"
BOX_SETTING                   = "kernel gate box enabled"
SHARED_FOLDERS_SETTING        = "kernel gate box shared writable folders"
CAP_SETTING                   = "kernel gate command line maximum bytes"     # the kernel's own, not the contract's
STRINGS, OBSERVING, ACTS      = "strings", "observe", "acts"
READER_VALUES                 = ( STRINGS, OBSERVING, ACTS )
READER_MODES                  = { STRINGS: ( STRINGS, None ), OBSERVING: ( STRINGS, ACTS ), ACTS: ( ACTS, STRINGS ) }

HEADS_PREFIX                  = "refs/heads/"
READ_ACTS, MATCH_ACTS         = "read_acts", "match_acts"
MATCH_FILE_CALL               = "match_file_call"
FILE_SHAPES                   = ( "write", "edit" )         # the common shapes `match_file_call` is asked about
BUDGET_SECONDS                = 3           # one budget for a call: the reader and the rules together, over every line (D19)
DECIDING_WORKERS              = 4
WITNESS_WORKERS               = 2
LATE_READER                   = f"the reader took longer than {BUDGET_SECONDS} seconds"
NO_ACTS                       = "the reader returned no list of acts"
NO_COMMAND                    = "the reader found no command in this line"
FAILED_RULE                   = "gate_rules_failed"
FAILED_TEXT                   = ( "the gate could not judge this command, because its own rules failed ({reason}); this is a fault of the gate "
                                  "and not of your command, so do not rephrase it: tell your manager" )
LATE_RULES                    = "they did not answer in time"
NO_MATCHES                    = "they returned something that is not a list of matches"
NOT_ASKED                     = "they were not asked in time"
KEYLESS_ASK                   = "they returned an ask with no key"

FUNCTION_NAMES                = ( "build_boxed_line", "build_general_key", MATCH_ACTS, MATCH_FILE_CALL, READ_ACTS )
CALLED_INPUTS                 = { MATCH_ACTS : ( "acts", "bounds" ), MATCH_FILE_CALL : ( "name", "path", "bounds" ), "build_boxed_line" : ( "engine_line", "facts" ) }     # as the kernel calls them


@dataclass( frozen=True )
class Act:
    """One thing a command line does, as either reader gives it; every field is required."""
    text      : str              # the command as a rule reads it today: one judged part
    words     : tuple            # its words, quotes removed; None for a word unknown until run time
    programs  : tuple            # the programs it may run, by last path part
    targets   : tuple            # the paths it names; the string reader gives none
    redirects : tuple            # the files it reads or writes by redirection; the string reader gives none
    opaque    : str              # why the reader cannot see what runs; empty when it can
    folder    : Optional[ str ]  # the folder it runs in; None when the reader cannot name it


@dataclass( frozen=True )
class RuleMatch:
    """One rule of the trust gate that matched."""
    rule : str
    mode : str
    text : str
    key  : Optional[ tuple ]


@dataclass( frozen=True )
class PersonaBounds:
    """What a persona may touch, as the kernel hands it over for one call."""
    persona_id         : str
    role               : str
    worktree           : str
    main_checkout      : str
    home               : str
    list_own_processes : Callable     # () returns process numbers, or None where the host makes no memory scope
    find_branch        : Callable     # () returns the branch, or None while the worktree is detached
    key_file           : str          # `kernel lupin key file`, as written
    rendered_places    : tuple[ str, ... ] = ()     # what the kernel renders into the worktree


@dataclass( frozen=True )
class BoxFacts:
    """What the kernel knows at launch that the box is built from."""
    worktree           : str
    main_checkout      : str
    engine_state       : str
    home               : str
    key_file           : str
    other_engine_state : tuple[ str, ... ] = ()
    persona_folder     : str               = ""
    shared_folders     : tuple[ str, ... ] = ()
    rendered_places    : tuple[ str, ... ] = ()


RECORDS = { "Act": Act, "RuleMatch": RuleMatch, "PersonaBounds": PersonaBounds, "BoxFacts": BoxFacts }

# The one mapping from a record's annotation to the words the contract file types a field with.
TYPE_WORDS = ( ( str, "str" ), ( Optional[ str ], "str or None" ), ( tuple, "tuple" ), ( Optional[ tuple ], "tuple or None" ),
               ( tuple[ str, ... ], "tuple of str" ), ( Callable, "function" ) )


def read_type_word( annotation ):
    """
    Return the contract file's word for a field's annotation, or None outside the mapping.

    Raises:
        - nothing
    """
    return next( ( word for known, word in TYPE_WORDS if annotation == known ), None )


def list_record_differences( document, records ):
    """
    Return the differences between the kernel's records and the contract file's.

    Requires:
        - document is the parsed contract file; records maps a record's name to its dataclass.

    Ensures:
        - Names `fields of <record>` for other names or another order, and `type of <record>.<field>` for another type, or an annotation outside the mapping.

    Raises:
        - nothing
    """
    found = []
    for name, record in records.items():
        written = document.get( "records", {} ).get( name, {} ).get( "fields", [] )
        kept    = dataclasses.fields( record )
        if [ item[ "name" ] for item in written ] != [ item.name for item in kept ]:
            found.append( f"fields of {name}" )
            continue
        for item, field in zip( written, kept ):
            if read_type_word( field.type ) != item[ "type" ]: found.append( f"type of {name}.{field.name}" )
    return found


def list_contract_differences( document, records=RECORDS, settings=(), defaults=None, read_acts=None ):
    """
    Return every way the kernel differs from the contract file; empty when it agrees.

    Requires:
        - document is the parsed contract file.
        - settings holds the kernel's `Setting` entries; defaults maps a setting's name to its baseline text; both are empty or None where the settings are not checked.
        - read_acts is the kernel's `read_acts`, or None where its signature is not checked.

    Ensures:
        - Each difference is named in words: the revision, a record's fields or types, a setting, the functions, the inputs.

    Raises:
        - nothing
    """
    found = []
    if ( document.get( "contract" ), document.get( "revision" ) ) != ( CONTRACT, REVISION ): found.append( "contract or revision" )
    found.extend( list_record_differences( document, records ) )
    functions = document.get( "functions", {} )
    if sorted( functions ) != sorted( FUNCTION_NAMES ): found.append( "functions" )
    if read_acts is not None and functions.get( READ_ACTS, {} ).get( "inputs" ) != list( inspect.signature( read_acts ).parameters ): found.append( f"inputs of {READ_ACTS}" )
    for name, inputs in CALLED_INPUTS.items():
        if functions.get( name, {} ).get( "inputs" ) != list( inputs ): found.append( f"inputs of {name}" )
    if settings: found.extend( list_setting_differences( document, settings, defaults or {} ) )
    return found


def list_setting_differences( document, settings, defaults ):
    """
    Return the differences between the kernel's settings and the contract file's.

    Requires:
        - settings holds the kernel's `Setting` entries; defaults maps a setting's name to its baseline text.

    Ensures:
        - `values of <setting>` where a closed list of values differs from the entry's words (a switch is `false`, `true`), or a
          free value's entry is not a list of folders; `default of <setting>` where the baseline differs from the file.
        - The reader's modes are checked against `READER_MODES`.

    Raises:
        - nothing
    """
    entries, written, found = { entry.name : entry for entry in settings }, document.get( "settings", {} ), []
    for name in ( READER_SETTING, BOX_SETTING, SHARED_FOLDERS_SETTING ):
        item, entry = written.get( name, {} ), entries.get( name )
        values      = item.get( "values" )
        if entry is None: agrees = False
        elif entry.kind == "switch": agrees = values == [ "false", "true" ]
        elif entry.kind == "word": agrees = values == list( entry.words )
        else: agrees = entry.kind == "folders" and values == "absolute folders, separated by commas"
        if not agrees: found.append( f"values of {name}" )
        if name not in defaults or defaults[ name ] != item.get( "default" ): found.append( f"default of {name}" )
    modes = { value : ( mode.get( "decides" ), mode.get( "witness" ) ) for value, mode in written.get( READER_SETTING, {} ).get( "modes", {} ).items() }
    if modes != READER_MODES: found.append( "reader modes" )
    return found


def build_opaque_act( line, reason, folder ):
    """
    Return the one act that stands for a whole line the reader could not read.

    Ensures:
        - The act's text is the line; it has no words, programs, targets or redirects; its reason is never empty.
        - Its folder is the folder the reader was given.

    Raises:
        - nothing
    """
    return Act( line, (), (), (), (), reason or "the reader failed", folder )


def list_text_programs( text ):
    """
    Return the programs one judged text may run, by their last path parts.

    Ensures:
        - They come from `command_parts.list_program_words`, the one source of program names.
        - A text with no prefix word runs its first word only, so `echo kill` runs `echo`.
        - A text that begins with a prefix word (`sudo`, `timeout`, `nice` and the rest) may run any later word, so `sudo echo kill` is judged as `kill`.

    Raises:
        - nothing
    """
    return [ program for program, arguments in list_program_words( text ) ]


def read_strings( line, folder, home ):
    """
    Read a command line with the kernel's own reader of text.

    Requires:
        - line is one command line; folder is the folder it runs in; home is not read.

    Ensures:
        - One act for each part of `list_judged_parts`, with that part's words and programs and the folder given.
        - `targets`, `redirects` and `opaque` are empty.

    Raises:
        - nothing
    """
    return [ Act( part, tuple( split_words( part ) ), tuple( list_text_programs( part ) ), (), (), "", folder ) for part in list_judged_parts( line ) ]


def read_acts( line, folder, home ):
    """
    Read a command line into acts: the contract's function, as the kernel offers it.

    Ensures:
        - It is the string reader, which decides under `strings` and `observe`; under `acts` `read_guarded` calls the trust gate's.

    Raises:
        - nothing
    """
    return read_strings( line, folder, home )


def choose_readers( setting ):
    """
    Return ( the deciding reader, the witness or None ) for a value of the setting.

    Raises:
        - ValueError for a value that is none of the three.
    """
    if setting not in READER_MODES: raise ValueError( f"{READER_SETTING} = {setting}: not one of {', '.join( READER_VALUES )}" )
    return READER_MODES[ setting ]


class LateCall( Exception ):
    """A guarded call did not answer within its time, or no worker was free for it."""


class GuardPool:
    """
    Run calls off the event loop on a pool of their own, with a deadline.

    A call that is late keeps its worker, since Python cannot stop it. The threads are daemons, so a hung call does not hold the kernel's exit.
    """

    def __init__( self, workers, name, report_stuck=None ):
        """
        Make a pool of its own.

        Requires:
            - workers is how many calls may run at once.
            - report_stuck() is called when every worker is held by a late call.

        Ensures:
            - No call is running.
        """
        self.workers      = workers
        self.name         = name
        self.report_stuck = report_stuck
        self.abandoned    = 0
        self.free         = asyncio.Semaphore( workers )

    async def run_call( self, function, seconds ):
        """
        Run `function()` on a thread of this pool and give what it returns, within `seconds`.

        Ensures:
            - With every worker held by a late call, `report_stuck` is called and the call is late at once.
            - A late call's worker is freed only when the call ends.

        Raises:
            - LateCall when no answer came in time, or `seconds` is not above zero
            - whatever `function` raises
        """
        if self.abandoned >= self.workers:
            if self.report_stuck is not None: self.report_stuck()
            raise LateCall()
        if seconds <= 0: raise LateCall()
        loop = asyncio.get_running_loop()
        ends = loop.time() + seconds
        try: await asyncio.wait_for( self.free.acquire(), seconds )
        except asyncio.TimeoutError: raise LateCall() from None
        answer, left = loop.create_future(), []          # `left` is non-empty once the caller has gone on without the answer

        def settle_outcome( outcome ):
            """Free the worker and hand the outcome to the caller, if it still waits; runs on the loop."""
            self.free.release()
            if left: self.abandoned -= 1
            elif not answer.done(): answer.set_result( outcome )

        def call_function():
            """Run the function on the pool's thread and post its outcome to the loop."""
            try: outcome = ( True, function() )
            except BaseException as error: outcome = ( False, error )
            try: loop.call_soon_threadsafe( settle_outcome, outcome )
            except RuntimeError: pass                     # the loop is closed: the kernel has stopped

        threading.Thread( target=call_function, name=self.name, daemon=True ).start()
        try:
            await asyncio.wait( { answer }, timeout=max( 0.0, ends - loop.time() ) )
        finally:
            if not answer.done():
                left.append( True )
                self.abandoned += 1
        if left: raise LateCall()
        succeeded, value = answer.result()
        if not succeeded: raise value
        return value


def copy_record( item, record ):
    """
    Return the kernel's copy of another package's record, or None when it is not one.

    Requires:
        - record is one of the kernel's dataclasses.

    Ensures:
        - item is a dataclass with the record's field names in order, each holding a value of the kernel's type.

    Raises:
        - nothing
    """
    names = [ field.name for field in dataclasses.fields( record ) ]
    if not dataclasses.is_dataclass( item ) or isinstance( item, type ) or [ field.name for field in dataclasses.fields( item ) ] != names: return None
    values = [ getattr( item, name ) for name in names ]
    for value, field in zip( values, dataclasses.fields( record ) ):
        kinds = field.type.__args__ if field.type in ( Optional[ str ], Optional[ tuple ] ) else ( field.type, )
        if not isinstance( value, kinds ): return None
    return record( *values )


def copy_records( items, record ):
    """
    Return the kernel's copies of a list of records, or None when it is not such a list.

    Raises:
        - nothing
    """
    if not isinstance( items, list ): return None
    copies = [ copy_record( item, record ) for item in items ]
    return None if any( copy is None for copy in copies ) else copies


async def read_guarded( read, line, folder, home, pool, seconds ):
    """
    Call a deciding reader off the loop; give its acts, or one opaque act when it fails.

    Requires:
        - read( line, folder, home ) is the reader the setting chose; pool is the deciding `GuardPool`; seconds is what is left of the call's budget.

    Ensures:
        - A reader that raises, is late or returns anything but a list of acts gives one opaque act with the reason and the folder given.
        - An empty list for a line that is not blank is a failed reader: one opaque act for the whole line, with `NO_COMMAND`. A blank line keeps its empty list.
        - The other reader is never called here.

    Raises:
        - nothing
    """
    try: acts = await pool.run_call( lambda: copy_records( read( line, folder, home ), Act ), seconds )
    except LateCall: return [ build_opaque_act( line, LATE_READER, folder ) ]
    except Exception as error: return [ build_opaque_act( line, f"the reader raised {type( error ).__name__}", folder ) ]
    if acts is None: return [ build_opaque_act( line, NO_ACTS, folder ) ]
    return [ build_opaque_act( line, NO_COMMAND, folder ) ] if acts == [] and line.strip() else acts


def read_text_file( path, folder=None ):
    """
    Return the text of a plain file, no link followed at its name.

    Requires:
        - path is a file's whole path, or its name in the open folder `folder`.

    Ensures:
        - The file is read by `file_reading.read_plain_text`, so a pipe is not waited for.
        - A file with a second name or over `MANDATE_LIMIT` bytes is refused, as a mandates file is.

    Raises:
        - OSError when nothing has the name, it is no plain file or it cannot be read; ValueError for bytes that are not UTF-8
    """
    try: data = read_plain_text( folder, path, size_limit=MANDATE_LIMIT, single_name=True )
    except NotPlainFile as refusal: raise OSError( errno.EINVAL, f"no plain file that can be read: {refusal.found}" ) from None
    if data is None: raise FileNotFoundError( errno.ENOENT, os.strerror( errno.ENOENT ) )
    return data.decode( "utf-8" )


def is_real_folder( path ):
    """
    Say whether a path's last name is a folder itself, not a link to one.

    Requires:
        - path is a string.

    Ensures:
        - False for a link, for anything else and for a name that is absent or cannot be examined.

    Raises:
        - nothing
    """
    try: return stat.S_ISDIR( os.lstat( path ).st_mode )
    except OSError: return False


def resolve_linked_git_folder( workspace, pointer, main_checkout ):
    """
    Return the git folder that a linked tree's `.git` file names.

    Requires:
        - workspace and main_checkout are absolute; pointer is the `.git` file's text, stripped.

    Ensures:
        - A relative `gitdir:` is read against the workspace.
        - The folder returned has its links resolved and lies under the main checkout's `.git/worktrees/`.

    Raises:
        - RuntimeError for a text that is no `gitdir:` line and for a folder elsewhere; neither quotes the text
        - ValueError for a text that names no possible path
    """
    if not pointer.startswith( "gitdir:" ): raise RuntimeError( f"the .git of {workspace} names no git folder" )
    named   = os.path.realpath( os.path.join( workspace, pointer[ len( "gitdir:" ): ].strip() ) )
    allowed = os.path.join( os.path.realpath( main_checkout ), ".git", "worktrees" )
    if not named.startswith( allowed + os.sep ):
        raise RuntimeError( f"the .git of {workspace} names a git folder that is not under {allowed}" )
    return named


def build_persona_bounds( row, home, key_file, main_checkout, read_text=read_text_file ):
    """
    Build what the trust gate is told of a persona for one call.

    Requires:
        - row has `persona_id`, `role`, `workspace` and `cgroup_path`; key_file is `kernel lupin key file` as written.

    Ensures:
        - Building it reads no file and starts no process: the two functions read only when a rule calls them.
        - `rendered_places` is `list_rendered_places` of the worktree, the same tuple the box's facts hold.
        - `list_own_processes()` gives the process numbers in the row's control group, or None where the row has none.
        - `find_branch()` gives the branch checked out in the worktree, or None while it is detached; it reads the worktree's `.git` and the git folder's `HEAD` through `read_text` and starts no program, git included.
        - `HEAD` is read as `read_text( "HEAD", descriptor )`, the checked git folder open as `descriptor`, so a swap of its path is not followed.
          A `HEAD` that names a ref outside `refs/heads/` gives the text after `ref: `.
        - `.git` and `HEAD` are read only as plain files, no link followed, and a `.git` folder only when it is no link.
        - `read_text_file` also refuses a file with a second name or over 1 MiB.
        - A `gitdir:` is accepted only under the main checkout's `.git/worktrees/`, and no error quotes what was read.

    Raises:
        - nothing; the functions raise OSError for a group that cannot be read and RuntimeError for a `.git` or a `HEAD` that is missing, malformed, no plain file or names a git folder elsewhere
    """
    def list_own_processes():
        """Return the process numbers in the persona's control group now, or None."""
        if row.cgroup_path is None: return None
        return [ int( word ) for word in read_text( f"{row.cgroup_path}/cgroup.procs" ).split() ]

    def find_branch():
        """Return the worktree's branch, or None while detached; no program is started."""
        marker = f"{row.workspace}/.git"
        try:
            if is_real_folder( marker ): git_folder = marker
            else: git_folder = resolve_linked_git_folder( row.workspace, read_text( marker ).strip(), main_checkout )
            descriptor = os.open( git_folder, FOLDER_FLAGS )
            try:
                if git_folder != marker and os.readlink( f"/proc/self/fd/{descriptor}" ) != git_folder:       # a link put above it since the check
                    raise OSError( errno.ESTALE, "its git folder was moved" )
                head = read_text( "HEAD", descriptor ).strip()
            finally: os.close( descriptor )
        except OSError as problem:
            raise RuntimeError( f"the branch of {row.workspace} could not be read: {problem.strerror or type( problem ).__name__}" ) from None
        except ValueError:                                  # bytes that are not text, or a path no system takes; either holds what was read
            raise RuntimeError( f"the branch of {row.workspace} could not be read: its .git or its HEAD is not usable text" ) from None
        if head.startswith( "ref:" ):
            reference = head[ len( "ref:" ): ].strip()
            return reference[ len( HEADS_PREFIX ): ] if reference.startswith( HEADS_PREFIX ) else reference
        if head and all( character in "0123456789abcdef" for character in head ): return None
        raise RuntimeError( f"the HEAD of {row.workspace} is neither a ref nor a commit" )

    return PersonaBounds( row.persona_id, row.role, row.workspace, main_checkout, home, list_own_processes, find_branch, key_file, list_rendered_places( row.workspace ) )


def build_failed_match( reason ):
    """
    Return the one match that stands for rules that failed: the kernel's own rule, in enforce.

    Raises:
        - nothing
    """
    return RuleMatch( FAILED_RULE, ENFORCE, FAILED_TEXT.format( reason=reason ), None )


def is_ask_without_key( item ):
    """
    Say whether a match of the trust gate is an ask with no key.

    A key is a tuple of at least one item.

    Raises:
        - nothing
    """
    mode, key = ( item.mode, item.key ) if hasattr( item, "mode" ) and hasattr( item, "key" ) else ( None, None )      # another package's record: its fields are not ours to assume
    return mode == ASK and not ( isinstance( key, tuple ) and len( key ) > 0 )


def copy_matches( found ):
    """
    Return an answer's matches as the kernel's records, or None for a wrong answer.

    Ensures:
        - An answer with an ask that has no key (a key is a tuple of at least one item) is one match of `gate_rules_failed`, with `KEYLESS_ASK`.

    Raises:
        - nothing
    """
    if isinstance( found, list ) and any( is_ask_without_key( item ) for item in found ): return [ build_failed_match( KEYLESS_ASK ) ]
    matches = copy_records( found, RuleMatch )
    return None if matches is None or any( match.mode not in MODE_ORDER for match in matches ) else matches


async def call_rules( match_acts, acts, bounds, pool, seconds ):
    """
    Call the trust gate's `match_acts` off the event loop under the kernel's guard.

    Requires:
        - pool is the deciding `GuardPool`; seconds is what is left of the call's budget.

    Ensures:
        - Gives what the function returns, when that is a list of matches with known modes, within the time.
        - A function that raises, is late or returns anything else gives one match of `gate_rules_failed`; no rule of the kernel is read in its place.

    Raises:
        - nothing
    """
    return await call_guarded_rules( lambda: match_acts( acts, bounds ), pool, seconds )


async def call_guarded_rules( find, pool, seconds ):
    """
    Call one of the trust gate's rule functions off the event loop under the kernel's guard.

    Requires:
        - find() calls the function; pool is the deciding `GuardPool`; seconds is what is left of the call's budget.

    Ensures:
        - As `call_rules` says, for `match_acts` and `match_file_call` alike.

    Raises:
        - nothing
    """
    try: found = await pool.run_call( lambda: copy_matches( find() ), seconds )
    except LateCall: return [ build_failed_match( LATE_RULES ) ]
    except Exception as error: return [ build_failed_match( f"{type( error ).__name__}: {error}" ) ]
    return found if found is not None else [ build_failed_match( NO_MATCHES ) ]


def join_matches( matches_by_line ):
    """
    Join the matches of a call's lines in the order of the lines, then in the order returned.

    Ensures:
        - A rule named for two lines is kept once, its first.

    Raises:
        - nothing
    """
    first = {}
    for matches in matches_by_line:
        for match in matches: first.setdefault( match.rule, match )
    return list( first.values() )


def find_witness_difference( deciding, witness ):
    """
    Return ( deciding, witness ) when the two ( rule, mode ) verdicts differ, or None.

    Raises:
        - nothing
    """
    return None if tuple( deciding ) == tuple( witness ) else ( tuple( deciding ), tuple( witness ) )
