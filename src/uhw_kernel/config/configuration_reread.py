"""
Re-read admission settings when the settings file changes.

Each admission compares the file's inode, size, and modification time against the last read.
When the file changes, the reader reloads the single configuration manager quietly using the launch overrides.
It validates the six admission keys, memory settings, quota settings, and overage policy into frozen records.
A bad key refuses admission, defers wakes, and emits one spoken line per refused file state.
Refused file states are cached until the file changes again.
The manager argument accepts any object with `init(silent, cli_args)`, `get_keys()`, `get(key)`, and `config_path`.
"""
import os
import re
from dataclasses import dataclass

from uhw_kernel.config.configuration_tables import ConfigurationError, check_word, get_required_value, parse_whole_number, load_memory, load_memory_settings
from uhw_kernel.config.engine_account_settings import parse_overage
from uhw_kernel.config.kernel_settings import read_shared_folders
from uhw_kernel.config.quota_settings import load_quota_settings
from uhw_kernel.gate_reader import BOX_SETTING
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
    """
    Immutable admission configuration parameters for capacity and host reserve limits.
    """
    size_cap                 : int
    size_cap_maximum         : int
    batch_cap                : int
    skeleton_crew            : bool
    host_reserve_ratio       : float
    host_reserve_floor_bytes : int

@dataclass( frozen=True )
class AdmissionConfiguration:
    """
    Configuration values used to decide a single admission.

    Combines the six admission dials, the memory table, and the three memory settings checked with it. Also carries the four quota settings, the overage word
    the box's switch and the box's shared folders, which are taken at each launch.
    """
    settings           : AdmissionSettings
    memory             : dict
    memory_settings    : object
    quota              : object
    overage            : str
    box_enabled        : bool
    box_shared_folders : tuple

def load_admission_settings( pairs ):
    """
    Load and validate the six admission settings from configuration pairs.

    Ensures:
        - Returns an AdmissionSettings with all six keys present and in range.

    Raises:
        - ConfigurationError naming the key when a required key is missing.
        - ConfigurationError when a limit is not a positive whole number.
        - ConfigurationError when the fleet size cap exceeds its maximum.
        - ConfigurationError when the skeleton crew switch is not `true` or `false`.
        - ConfigurationError when the reserve ratio is not a number in [0, 1).
        - ConfigurationError when the reserve floor is not a whole number of bytes.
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
    Load and validate an AdmissionConfiguration from configuration pairs.

    Requires:
        - pairs maps every key in force to its value
        - engines and roles are the kernel's own lists of engine and role names

    Ensures:
        - returns one frozen AdmissionConfiguration
        - refuses the heap key on every engine except Jetski

    Raises:
        - ConfigurationError when a reading setting is missing or out of range, naming the first failing key
    """
    memory = load_memory( pairs, engines )
    check_heap_keys( memory )
    box = check_word( BOX_SETTING, get_required_value( pairs, BOX_SETTING ).strip(), ( "true", "false" ) ) == "true"
    return AdmissionConfiguration( load_admission_settings( pairs ), memory, load_memory_settings( pairs ),
                                   load_quota_settings( pairs, roles ), parse_overage( pairs ), box, read_shared_folders( pairs ) )

def get_file_identity( path ):
    """
    Return the inode, size, and modification time of a file.

    An atomic replacement changes the inode. An edit in place changes the modification time.

    Ensures:
        - returns a tuple of (inode, size, modification time in nanoseconds)

    Raises:
        - OSError when path cannot be stated
    """
    status = os.stat( path )
    return ( status.st_ino, status.st_size, status.st_mtime_ns )

def build_refusal_message( error ):
    """
    Build the one-sentence refusal message for a configuration error.

    Under the control API contract, this message is a single sentence and nothing parses it.

    Requires:
        - `error` has `key` and `reason` attributes.

    Ensures:
        - returns one sentence naming `error.key` and `error.reason`.

    Raises:
        - nothing
    """
    return f'The settings file cannot be used, so nothing is admitted until the key "{error.key}" is corrected ({error.reason}).'

def build_refusal_detail( error ):
    """
    Build the refusal detail dictionary for a configuration error.

    Requires:
        - `error` has `key` and `reason` attributes.

    Ensures:
        - Returns the `detail` of `admission_refused`, which `fleet.refused` carries as `refusal`.
        - Result contains `check` set to `"configuration"`, `key`, and `reason`.

    Raises:
        - nothing
    """
    return { "check": "configuration", "key": error.key, "reason": error.reason }

def build_refused_census( requested, live, managers, actor, error ):
    """
    Build the `fleet.refused` census payload for a spawn refused for a bad key.

    The counts come from the registry. The three limits are None because the refused file holds them.

    Ensures:
        - Returns a dict with the registry counts, actor, and refusal detail.
        - Sets `size_cap`, `batch_cap`, and `skeleton_crew` to None.

    Raises:
        - nothing
    """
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
    Caches admission configuration and reloads it when the config file changes.

    The constructor requires an already-built `manager` and the kernel's `engines` and `roles` names. `launch_overrides` must be the `cli_args` `manager` was built with, or `None`. `get_current()` returns the cached configuration while the file identity matches the last good read. When the identity changes, it calls `manager.init()` and reloads, caching any `ConfigurationError` for that identity so `init()` is not repeated. Each file change is read once, and the last good configuration stays in hand. `announce()` returns the spoken line once per refused file state, then `None`. Constructor failures raise `ConfigurationError` and stop startup; `get_current()` raises it to refuse admission (`detail.check: configuration`), and `init()` errors propagate uncaught. Call `get_current()` inside the registry lock before the first check.
    """
    def __init__( self, manager, engines, roles, launch_overrides=None ):
        """
        Initialize the configuration reread state and load the initial configuration.

        Requires:
            - `manager` provides `config_path` for reading the configuration file.

        Ensures:
            - `identity`, `pairs`, `start_pairs`, and `configuration` are populated from the initial read.
            - `reads` is zero, `announced` is False, and refusal tracking fields are None.
            - `settings_changes` is initialized as an empty list.

        Raises:
            - nothing
        """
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
        """
        Return the current configuration for one admission, reloading on file change.

        Ensures:
            - Returns the configuration for one admission.
            - Reloads and caches the configuration when the file identity changes.
            - Records any settings change and clears any prior refused state on success.

        Raises:
            - ConfigurationError when the file is in a refused state or fails to load.
        """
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
        Return and clear pending `kernel.settings_changed` records since the last call.

        The caller writes each returned record to the kernel log at notice level.

        Ensures:
            - returns the `kernel.settings_changed` fields for each read that passed and moved the kernel's settings, oldest first
            - clears `self.settings_changes` so subsequent calls do not repeat returned entries

        Raises:
            - nothing
        """
        changes, self.settings_changes = self.settings_changes, []
        return changes

    def has_changed_since_start( self ):
        """
        Report whether the last good read differs from the starting configuration.

        Ensures:
            - Returns True while the last good read's digest differs from the start's (`settings_changed_since_start`).

        Raises:
            - nothing
        """
        return has_changed_since_start( self.start_pairs, self.pairs )

    def announce( self ):
        """
        Return the spoken error line once after `get_current()` has raised.

        Requires:
            - Called after `get_current()` has raised, from a spawn or a wake alike.

        Ensures:
            - Returns the line to speak on the first call, or `None` if no error is stored or already announced.
            - Marks the error as announced when returning a line.

        Raises:
            - nothing
        """
        if self.refused_error is None or self.announced:
            return None
        self.announced = True
        return build_spoken_line( self.refused_error )
