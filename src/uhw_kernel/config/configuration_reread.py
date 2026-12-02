"""
configuration_reread.py: the admission's settings, read again when the settings file has changed.

Ruled 2026-11-16 (row 60 of "Outstanding actions", under D62 part 10):
  1   the kernel calls `init()` on the one kept ConfigurationManager; no second instance, no guard
  1b  quietly, with the overrides the manager was first built with: `init( silent=True, cli_args=<launch overrides> )`
  1c  the kernel keeps those overrides itself until lupin's manager remembers its own
  2   only when the file has changed: inode, size and modification time compared at each admission
  3   the loader's frozen records are built again; the check list and the persona it admits use the new ones;
      every other consumer keeps the values it took at the start
  4   the six admission keys are required and bounded, like the nine single-valued keys of row 59

Ruled 2026-11-18 (row 71 of "Outstanding actions"; the details the rulings above left unstated):
  1   a refusal for a bad key is `admission_refused` with `detail.check: configuration`, not retryable
  2   its message is one sentence built from the key and the reason; `detail` carries `key` and `reason`
  3   a wake met by a bad key is deferred: `session.resume_deferred { reason: configuration, key }`
  4   any bad admission key defers a wake, whether or not a wake reads it: one record or one error
  5   the human hears one spoken line for each refused state of the file, from a spawn or a wake, whichever is first
  6   a refused file is remembered and not read again until it changes
  7   the names stand

Ruled 2026-11-20 (row 104 of "Outstanding actions"; what the rulings above left unruled):
  1   the record of a spawn refused for a bad key shows no limits: `size_cap`, `batch_cap`, `skeleton_crew` are null
  4   the reader's fields stand; a field is a noun or an adjective describing state
  5   the tables module's twelve verb-less functions are renamed; the two helpers imported here are public

Ruled 2026-11-23 (sign-in and quota spec, rows 122 and 22, 124 and 125; host capacity spec, row 61): the admission's
reading gains the four quota keys, the overage word and the heap refusal; the loader takes the kernel's role names.

Not here: the call of `build_settings_changed_record` after each read (turn-end policy spec, amendment of 2026-11-30,
row 161), which belongs with `settings_digest.py` in phase 3.

Dependency-free. `manager` is lupin's ConfigurationManager or anything with `init( silent, cli_args )`, `get_keys()`,
`get( key )` and `config_path`.
"""
import os
import re
from dataclasses import dataclass

from uhw_kernel.config.configuration_tables import ConfigurationError, get_required_value, parse_whole_number, load_memory, load_memory_settings
from uhw_kernel.config.engine_account_settings import parse_overage
from uhw_kernel.config.quota_settings import load_quota_settings
from uhw_kernel.launch_environment import check_heap_keys
from uhw_kernel.settings_digest import build_settings_changed_record, has_changed_since_start

SIZE_CAP            = "kernel fleet size cap"
SIZE_CAP_MAXIMUM    = "kernel fleet size cap maximum"
BATCH_CAP           = "kernel fleet batch cap"
SKELETON_CREW       = "kernel fleet skeleton crew"
RESERVE_RATIO       = "kernel host reserve ratio"
RESERVE_FLOOR_BYTES = "kernel host reserve floor bytes"

@dataclass( frozen=True )
class AdmissionSettings:
    size_cap                 : int
    size_cap_maximum         : int
    batch_cap                : int
    skeleton_crew            : bool
    host_reserve_ratio       : float
    host_reserve_floor_bytes : int

@dataclass( frozen=True )
class AdmissionConfiguration:
    """
    What one admission decides on: the six dials, the memory table and the three memory settings checked with it, and
    (sign-in and quota spec, amendments of 2026-11-23) the four quota settings and the overage word.
    """
    settings        : AdmissionSettings
    memory          : dict
    memory_settings : object
    quota           : object
    overage         : str

def load_admission_settings( pairs ):
    """
    Ensures: the six admission keys, each present and in range.
    Raises: ConfigurationError, naming the key, for a missing key, a limit that is not a positive whole number, a fleet
            limit above its maximum, a switch that is not `true` or `false`, a ratio outside [ 0, 1 ), or a floor that
            is not a whole number of bytes.
    """
    maximum  = parse_whole_number( SIZE_CAP_MAXIMUM, get_required_value( pairs, SIZE_CAP_MAXIMUM ) )
    size_cap = parse_whole_number( SIZE_CAP, get_required_value( pairs, SIZE_CAP ) )
    if size_cap > maximum:
        raise ConfigurationError( SIZE_CAP, f"above its maximum of {maximum}: {size_cap}" )
    batch_cap = parse_whole_number( BATCH_CAP, get_required_value( pairs, BATCH_CAP ) )
    switch    = get_required_value( pairs, SKELETON_CREW ).strip().lower()
    if switch not in ( "true", "false" ):
        raise ConfigurationError( SKELETON_CREW, f"not true or false: {pairs[ SKELETON_CREW ]!r}" )
    value = get_required_value( pairs, RESERVE_RATIO )
    try:
        ratio = float( value )
    except ValueError:
        raise ConfigurationError( RESERVE_RATIO, f"not a number: {value!r}" ) from None
    if not 0 <= ratio < 1:
        raise ConfigurationError( RESERVE_RATIO, f"outside the range from 0 to below 1: {value!r}" )
    floor = get_required_value( pairs, RESERVE_FLOOR_BYTES )
    if not re.fullmatch( r"[0-9]+", floor.strip() ):
        raise ConfigurationError( RESERVE_FLOOR_BYTES, f"not a whole number of bytes: {floor!r}" )
    return AdmissionSettings( size_cap, maximum, batch_cap, switch == "true", ratio, int( floor ) )

def load_admission_configuration( pairs, engines, roles ):
    """
    Requires:
        - pairs maps every key in force to its value
        - engines and roles are the kernel's own lists of engine and role names

    Ensures:
        - returns one frozen AdmissionConfiguration; the heap key is refused on every engine but Jetski

    Raises:
        - ConfigurationError, naming the key, for the first setting of the reading that is missing or out of range
    """
    memory = load_memory( pairs, engines )
    check_heap_keys( memory )
    return AdmissionConfiguration( load_admission_settings( pairs ), memory, load_memory_settings( pairs ),
                                   load_quota_settings( pairs, roles ), parse_overage( pairs ) )

def get_file_identity( path ):
    """Ensures: ( inode, size, modification time in nanoseconds ). An atomic replacement changes the inode; an edit in place, the time."""
    status = os.stat( path )
    return ( status.st_ino, status.st_size, status.st_mtime_ns )

def build_refusal_message( error ):
    """Ensures: the one sentence a caller is given (control API contract: `message` is a sentence; nothing parses it)."""
    return f'The settings file cannot be used, so nothing is admitted until the key "{error.key}" is corrected ({error.reason}).'

def build_refusal_detail( error ):
    """Ensures: the `detail` of `admission_refused`, which `fleet.refused` carries as its `refusal`."""
    return { "check": "configuration", "key": error.key, "reason": error.reason }

def build_refused_census( requested, live, managers, actor, error ):
    """Ensures: the fields of `fleet.refused` for a spawn refused for a bad key. The counts are the registry's; the three
    limits are None, because the decision read none: the file that holds them is the thing refused."""
    return { "requested": requested, "live": live, "managers": managers, "size_cap": None, "batch_cap": None,
             "skeleton_crew": None, "actor": actor, "refusal": build_refusal_detail( error ) }

def build_deferred_wake_record( error ):
    """Ensures: the fields of `session.resume_deferred` for a wake met by a bad key."""
    return { "reason": "configuration", "key": error.key }

def build_spoken_line( error ):
    """Ensures: the one line the human hears for a refused state of the file."""
    return f"The kernel's settings file has a bad key, {error.key}. Nothing is admitted until it is corrected."

class AdmissionConfigurationReader:
    """
    Requires: `manager` is built; `engines` and `roles` are the kernel's names; `launch_overrides` is the `cli_args` it was built with, or None.
    Ensures:  `get_current()` returns the configuration for one admission: the one in hand while the file's identity is the
              one last read successfully, otherwise the result of `init()` and a fresh load.
              A load that fails its checks is remembered too, with its error: while the file's identity is the one
              last refused, `get_current()` raises that error again and `init()` is not called. A file is therefore read
              once for each change, good or bad, and the configuration in hand is the last one that passed.
              `announce()` returns the spoken line once for each refused state of the file, then None.
    Raises:   ConfigurationError from the constructor (the kernel does not start) or from `get_current()` (that admission
              is refused, `detail.check: configuration`). Whatever `init()` itself raises is not caught.
    Call `get_current()` inside the registry lock, before the first check.
    """
    def __init__( self, manager, engines, roles, launch_overrides=None ):
        self.manager          = manager
        self.engines          = engines
        self.roles            = roles
        self.launch_overrides = launch_overrides
        self.reads            = 0
        self.refused_identity = None
        self.refused_error    = None
        self.announced        = False
        self.identity         = get_file_identity( manager.config_path )
        self.settings_changes = []
        self.pairs            = self._read_pairs()
        self.start_pairs      = self.pairs
        self.configuration    = self._load( self.pairs )

    def _read_pairs( self ):
        """Ensures: every setting in force with its text, as lupin's reader holds it now."""
        return { key: self.manager.get( key ) for key in self.manager.get_keys() }

    def _load( self, pairs ):
        """Ensures: the configuration built from the pairs. Raises ConfigurationError."""
        return load_admission_configuration( pairs, self.engines, self.roles )

    def get_current( self ):
        """Raises: ConfigurationError for a refused state of the file. Ensures: the configuration for one admission."""
        identity = get_file_identity( self.manager.config_path )
        if identity == self.identity:
            self.refused_identity = self.refused_error = None
            return self.configuration
        if identity == self.refused_identity:
            raise ConfigurationError( self.refused_error.key, self.refused_error.reason )
        self.manager.init( silent=True, cli_args=self.launch_overrides )
        self.reads += 1
        pairs = self._read_pairs()
        try:
            configuration = self._load( pairs )
        except ConfigurationError as error:
            self.refused_identity, self.refused_error, self.announced = identity, error, False
            raise
        record = build_settings_changed_record( self.pairs, pairs )
        if record is not None: self.settings_changes.append( record )
        self.configuration, self.identity, self.pairs = configuration, identity, pairs
        self.refused_identity = self.refused_error = None
        return configuration

    def take_settings_changes( self ):
        """
        Ensures:
            - returns the `kernel.settings_changed` fields of each read that passed and moved the kernel's settings since
              the last call, oldest first, and forgets them; the caller writes each to the kernel log at notice level
        """
        changes, self.settings_changes = self.settings_changes, []
        return changes

    def has_changed_since_start( self ):
        """Ensures: True while the last good read's digest differs from the start's (`settings_changed_since_start`)."""
        return has_changed_since_start( self.start_pairs, self.pairs )

    def announce( self ):
        """Call after `get_current()` has raised, from a spawn or a wake alike. Ensures: the line to speak, or None."""
        if self.refused_error is None or self.announced:
            return None
        self.announced = True
        return build_spoken_line( self.refused_error )
