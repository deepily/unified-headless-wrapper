"""
Persona registry stored as versioned JSON, with admission under the registry lock.

Each row records one persona, including both its asked-for model and its reported model. The file migrates forward only, keeping the original file as found. This module owns admission under the registry lock. Admission creates admitted rows in state `provisioning` under that lock and writes `fleet.admitted` or `fleet.refused`. Standard library only.
"""
import asyncio
import hashlib
import json
import os
import secrets
import shutil
import tempfile
import time
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from uhw_kernel.admission import MANAGER_ROLES, admit
from uhw_kernel.config.configuration_reread import build_refusal_detail, build_refusal_message, build_refused_census
from uhw_kernel.config.configuration_tables import ConfigurationError

SCHEMA_VERSION  = 7
STATES          = ( "provisioning", "idle", "busy", "awaiting_human", "quota_blocked", "login_held", "interrupting", "respawning", "respinning",
                    "dismissing", "hibernated", "closed" )
SPAWN_STATUSES  = ( "provisioning", "spawned", "failed" )
TRIAL_PROJECT   = "vetting"                  # the name a trial row carries in place of a project: its main checkout is its own workspace
SPAWN_REASONS   = ( "engine_refused", "engine_silent", "voice_persona_unavailable", "worktree_refused", "engine_vetting_failed", "box_refused", "hook_check_failed", "configuration", "protected_folder_refused",
                    "dismissed" )      # `dismissed` is not ruled: the spawn's end for a persona dismissed before its launch
# the closed set of a failed spawn's reason (control API contract spec, amendments of 2026-12-04, row 199, ruling 3, and of 2026-12-17, row 406): an exhausted
# voice chain is `voice_persona_unavailable`; a launch refused before any engine ran is `box_refused`, `hook_check_failed`, `protected_folder_refused` or `configuration`
RETRYABLE_CHECKS = ( "engine_quota", "engine_login" )
FLEET_ADMITTED  = "fleet.admitted"
FLEET_REFUSED   = "fleet.refused"
SENDER_LOCAL_PARTS = { "agy": "agy", "jetski": "jetski" }   # stable identifier spec, lines 49 and 62 to 63; the Claude adapter's word joins with it (Naming-1)


class RegistryError( Exception ):
    """
    Raised when the registry file cannot be used.

    This happens when the file uses a schema newer than the kernel's or cannot be migrated. Startup is refused with exit code 78.
    """


class AdmissionRefusal( Exception ):
    """
    A spawn refused by the admission checks.

    `message` is one sentence, and `detail` holds the contract's `detail` with its `check`.
    """

    def __init__( self, message, detail ):
        """
        Initialize the instance with a message and detail.

        Ensures:
            - self.message and self.detail are set to the given values.
            - The superclass is initialized with message.

        Raises:
            - nothing
        """
        super().__init__( message )
        self.message = message
        self.detail  = detail

    @property
    def retryable( self ):
        """
        Report whether this refusal is retryable.

        Ensures:
            - Returns True for an exhausted allowance or a lapsed sign-in.

        Raises:
            - nothing
        """
        return self.detail[ "check" ] in RETRYABLE_CHECKS


def build_sender_id( engine, project, persona_id ):
    """
    Build a persona's stable sender identifier.

    Uses the engine's own word from `SENDER_LOCAL_PARTS`, never `agy.cli`.

    Requires:
        - `engine` is a key in `SENDER_LOCAL_PARTS`.
        - `project` is the persona's project.
        - `persona_id` is the persona's eight hex characters.

    Ensures:
        - Returns `<engine's word>@<project>.deepily.ai#<persona_id>`, the form `reply_post.build_reply_query` takes.

    Raises:
        - `KeyError` when `engine` is not in `SENDER_LOCAL_PARTS`.
    """
    return f"{SENDER_LOCAL_PARTS[ engine ]}@{project}.deepily.ai#{persona_id}"


@dataclass
class PersonaRow:
    """
    Registry record for one persona.

    `model` holds the name the launch requested, as written in the manifest.
    """
    persona_id          : str
    role                : str
    engine              : str
    model               : str
    project             : str
    sender_id           : str
    workspace           : str
    engine_version      : str | None          = None
    reported_model      : str | None          = None            # None from each launch until the engine's first report
    manager_id          : str | None          = None            # None only for the chief of staff
    state               : str                 = "provisioning"
    topic               : str | None          = None
    voice_persona       : str | None          = None
    host                : str | None          = None
    billing             : str | None          = None
    log_dir             : str | None          = None
    cgroup_path         : str | None          = None
    created_at          : float               = 0.0
    updated_at          : float               = 0.0
    last_event_at       : float | None        = None
    last_turn_at        : float | None        = None           # epoch seconds of the newest turn written to the engine (the memento verify reads it)
    idle_since          : float | None        = None
    hibernated_at       : float | None        = None
    closed_at           : float | None        = None
    closed_reason       : str | None          = None
    harvested_at        : float | None        = None
    harvested_by        : str | None          = None
    pressure            : dict | None         = None            # { ratio, status, reason, measured_at }
    memory              : dict | None         = None
    capped              : bool | None         = None
    owed                : int                 = 0
    hold                : dict | None         = None
    stalled             : bool                = False
    pokes_this_episode  : int                 = 0
    crash_looping       : bool                = False
    crash_count         : int                 = 0
    crashed_at          : float | None        = None
    resume_reason       : str | None          = None
    settings            : dict                = field( default_factory=dict )
    client_api          : int | None          = None
    upgrade_pending     : bool                = False
    spawn               : dict                = field( default_factory=lambda: { "status": "provisioning" } )
    dismiss             : dict | None         = None
    open_call           : dict | None         = None
    process_id          : int | None          = None
    conversation_id     : str | None          = None
    turn_count          : int                 = 0
    planning_is_prompting_commit : str | None = None
    mandates_sha256     : str | None          = None
    stopped_at          : float | None        = None
    stopped_in_turn     : bool | None         = None
    interrupted_block   : dict | None         = None
    due_since           : float | None        = None           # epoch seconds of the memento verify's run that first found the persona due
    due_told_at         : float | None        = None           # epoch seconds of the run that told its manager (or Rick) it is still due
    idle_card_due       : bool                = False           # a person's message was written to the engine since the persona last settled (row 221)
    blocked_pool        : str | None          = None            # the allowance a `quota_blocked` persona waits on
    blocked_until       : float | None        = None           # epoch seconds of that allowance's reset
    blocked_since       : float | None        = None           # epoch seconds the quota block or the sign-in hold began
    boxed               : bool                = False           # the newest launch put the engine inside the box
    trial               : bool                = False           # a vetting trial's row: a trial row is not a persona (vetting plan, Z3)


ROW_FIELDS  = tuple( field_.name for field_ in fields( PersonaRow ) )
SCHEMA_PINS = { 1: "470dd4db0cf347a6", 2: "3c9e69c3c8c4fd1d", 3: "6f0981f7c6c1b8f1", 4: "edf62806e051aada", 5: "5b718fa44272da08", 6: "e8b80de1c9535d71", 7: "1697d346aa361a47" }
# the digest of the stored fields at each schema number ever released (kernel lifecycle spec, amendment of 2026-12-04, row 199): number 1 is
# the row with the stored `name` gone; any change to ROW_FIELDS raises SCHEMA_VERSION, pins the new digest and adds a migration


def digest_fields( stored_fields ):
    """
    Return a 16-character hexadecimal digest of the stored field names.

    Ensures:
        - Returns the first 16 hexadecimal characters of the SHA-256 digest of the sorted field names.
        - The digest is independent of the input order of stored_fields.

    Raises:
        - nothing
    """
    return hashlib.sha256( "\n".join( sorted( stored_fields ) ).encode( "utf-8" ) ).hexdigest()[ :16 ]


def find_schema_pin_fault( schema_version, stored_fields, pins, migrations ):
    """
    Return a fault message if the schema version lacks a matching pin or prior migration.

    Requires:
        - pins maps each released schema number to the digest of its stored fields.
        - migrations is the set of schema numbers carried forward by one.

    Ensures:
        - Returns None when schema_version is pinned to stored_fields and every older pinned version has a migration.
        - Otherwise returns one sentence describing the fix.

    Raises:
        - nothing
    """
    found = digest_fields( stored_fields )
    if schema_version not in pins:
        return f"Schema {schema_version} has no pin: add {schema_version}: \"{found}\"."
    if pins[ schema_version ] != found:
        return f"The stored fields changed and the schema number did not: raise it to {schema_version + 1}, pin \"{found}\", and add a migration from {schema_version}."
    missing = sorted( number for number in pins if number < schema_version and number not in migrations )
    if missing:
        return f"No migration carries a registry from schema {missing[ 0 ]}; add one, even if it changes nothing, so the old file is kept."
    return None


def migrate_from_one( document ):
    """
    Carry a registry of schema 1 forward to schema 2.

    Schema 2 adds the memento verify's two fields, `due_since` and `due_told_at` (the plan's detail 12).

    Requires:
        - `document` is a registry document of schema 1, `{ schema_version, rows }`.

    Ensures:
        - every row gains `due_since` and `due_told_at`, both None, unless it already holds them; returns the document.

    Raises:
        - nothing
    """
    for row in document[ "rows" ]:
        row.setdefault( "due_since", None )
        row.setdefault( "due_told_at", None )
    return document


def migrate_from_two( document ):
    """
    Carry a registry of schema 2 forward to schema 3.

    Schema 3 adds the idle card's debt, `idle_card_due` (row 221).

    Requires:
        - `document` is a registry document of schema 2, `{ schema_version, rows }`.

    Ensures:
        - every row's `idle_card_due` is False: no card is owed for a conversation that ended before the upgrade; returns the document.

    Raises:
        - nothing
    """
    for row in document[ "rows" ]:
        row[ "idle_card_due" ] = False
    return document


def migrate_from_three( document ):
    """
    Carry a registry of schema 3 forward to schema 4.

    Schema 4 adds the fields of a held persona: `blocked_pool`, `blocked_until` and `blocked_since`.

    Requires:
        - `document` is a registry document of schema 3, `{ schema_version, rows }`.

    Ensures:
        - every row gains the three fields, None, unless it already holds them; returns the document.

    Raises:
        - nothing
    """
    for row in document[ "rows" ]:
        for name in ( "blocked_pool", "blocked_until", "blocked_since" ): row.setdefault( name, None )
    return document


def migrate_from_four( document ):
    """
    Carry a registry of schema 4 forward to schema 5.

    Schema 5 adds `boxed`, whether the newest launch was inside the box.

    Requires:
        - `document` is a registry document of schema 4, `{ schema_version, rows }`.

    Ensures:
        - every row's `boxed` is False: no engine launched before the upgrade is boxed; returns the document.

    Raises:
        - nothing
    """
    for row in document[ "rows" ]:
        row[ "boxed" ] = False
    return document


def migrate_from_five( document ):
    """
    Carry a registry of schema 5 forward to schema 6.

    Schema 6 adds `trial`, whether a row is a vetting trial's row and not a persona.

    Requires:
        - `document` is a registry document of schema 5, `{ schema_version, rows }`.

    Ensures:
        - every row's `trial` is False: no row written before the upgrade is a trial's; every other field is as it was; returns the document.

    Raises:
        - nothing
    """
    for row in document[ "rows" ]:
        row[ "trial" ] = False
    return document


def migrate_from_six( document ):
    """
    Carry a registry of schema 6 forward to schema 7.

    Schema 7 renames the field `kit_commit` to `planning_is_prompting_commit`.

    Requires:
        - `document` is a registry document of schema 6, `{ schema_version, rows }`.

    Ensures:
        - every row holds `planning_is_prompting_commit` with what `kit_commit` held, None where it held none, and no `kit_commit`;
          returns the document.

    Raises:
        - nothing
    """
    for row in document[ "rows" ]:
        row[ "planning_is_prompting_commit" ] = row.pop( "kit_commit", None )
    return document


MIGRATIONS = { 1: migrate_from_one, 2: migrate_from_two, 3: migrate_from_three, 4: migrate_from_four, 5: migrate_from_five, 6: migrate_from_six }
# a step function for each schema number a released file may hold; `find_schema_pin_fault` reads its keys


def classify_refusal( refusal, census ):
    """
    Classify an admission refusal into a caller message and a structured detail dict.

    Requires:
        - `refusal` is a refusal string or dict returned by `admission.admit`.
        - `census` is a dict with keys `requested`, `live`, `managers`, `size_cap`, `batch_cap`, and `skeleton_crew`.

    Ensures:
        - Returns `(message, detail)` with the caller message and contract detail dict.
        - `detail["check"]` is one of `skeleton_crew`, `batch_cap`, `fleet_cap`, `host_capacity`, `engine_quota`, or `engine_login`.

    Raises:
        - nothing
    """
    if isinstance( refusal, dict ):
        message = ( "The engine's sign-in has lapsed, so nothing is admitted until a person signs in again." if refusal[ "check" ] == "engine_login"
                    else f"The {refusal.get( 'pool', 'engine' )} allowance is {'exhausted' if refusal.get( 'reason' ) == 'exhausted' else 'low'}, so the spawn is refused." )
        return message, dict( refusal )
    if refusal.startswith( "skeleton crew" ):
        return refusal, { "check": "skeleton_crew" }
    if refusal.endswith( f"per-call cap is {census[ 'batch_cap' ]}" ):
        return refusal, { "check": "batch_cap", "requested": census[ "requested" ], "cap": census[ "batch_cap" ] }
    if refusal.startswith( "fleet cap" ):
        return refusal, { "check": "fleet_cap", "running": census[ "live" ], "cap": census[ "size_cap" ], "requested": census[ "requested" ] }
    return refusal, { "check": "host_capacity" }


class Registry:
    """
    Manage the registry file and its lock.

    The kernel is the only writer. Every change is flushed at once, atomically.
    """

    def __init__( self, path, schema_version=SCHEMA_VERSION, migrations=None, clock=time ):
        """
        Initialize the registry with its path, schema version, migrations, and clock.

        Requires:
            - `path` is the full path of `registry.json`.
            - `schema_version` is the kernel's schema version.
            - `migrations` maps a schema number to a step function. Each function takes `{ schema_version, rows }` and returns the next version.
            - `clock` provides a `time()` method.

        Ensures:
            - `self.path` is a `Path`, `self.rows` is empty, and `self.migrated_from` is `None`.
            - `self.migrations` defaults to `MIGRATIONS`, the kernel's own, when `migrations` is `None`.
            - `self.lock` is initialized as an `asyncio.Lock`.

        Raises:
            - nothing
        """
        self.path           = Path( path )
        self.schema_version = schema_version
        self.migrations     = migrations if migrations is not None else MIGRATIONS
        self.clock          = clock
        self.rows           = {}
        self.lock           = asyncio.Lock()
        self.migrated_from  = None

    # ------------------------------------------------------------------ the file

    def load( self ):
        """
        Load the registry from disk, migrating older schemas forward if needed.

        Ensures:
            - An absent file yields an empty registry and returns None.
            - A file matching the kernel's schema is read as it stands.
            - Older schemas migrate forward one version at a time and flush to disk.
            - Before migration, the original file is copied to `<name>.v<old>`.
            - `migrated_from` holds the old schema version and is returned when migrated.

        Raises:
            - RegistryError when the file is not a valid registry.
            - RegistryError when the file schema is newer than the kernel's schema.
            - RegistryError when a required schema migration is missing.
        """
        if not self.path.exists():
            self.rows = {}
            return None
        try:
            document = json.loads( self.path.read_text( encoding="utf-8" ) )
            found    = int( document[ "schema_version" ] )
            original = found
            stored   = document[ "rows" ]
        except ( ValueError, KeyError, TypeError ) as error:
            raise RegistryError( f"{self.path} is not a registry file: {error}" )
        if found > self.schema_version:
            raise RegistryError( f"{self.path} has schema {found}, newer than the kernel's {self.schema_version}: restore the kept file by hand" )
        if found < self.schema_version:
            shutil.copy2( self.path, self.path.with_name( f"{self.path.name}.v{found}" ) )
            while found < self.schema_version:
                if found not in self.migrations: raise RegistryError( f"no migration carries a registry from schema {found}" )
                document = self.migrations[ found ]( document )
                found += 1
            document[ "schema_version" ] = self.schema_version
            stored, self.migrated_from = document[ "rows" ], original
        self.rows = { item[ "persona_id" ]: self.build_row( item ) for item in stored }
        if self.migrated_from is not None: self.flush()
        return self.migrated_from

    def build_row( self, stored ):
        """
        Build a PersonaRow from a stored dictionary.

        Unknown keys are refused so a downgrade is not read quietly.

        Ensures:
            - Returns a PersonaRow constructed from stored.

        Raises:
            - RegistryError when stored contains keys unknown to the kernel or cannot build a PersonaRow.
        """
        unknown = sorted( set( stored ) - set( ROW_FIELDS ) )
        if unknown: raise RegistryError( f"a row holds fields this kernel does not know: {', '.join( unknown )}" )
        try:
            return PersonaRow( **stored )
        except TypeError as error:
            raise RegistryError( f"a row cannot be read: {error}" )

    def flush( self ):
        """
        Write the registry to disk via a temporary file and rename.

        Ensures:
            - Parent directories are created if missing.
            - The whole registry is written to a temporary file in the same folder, synced, and renamed over the target file.

        Raises:
            - OSError when directory creation, writing, syncing, or replacing the file fails.
        """
        self.path.parent.mkdir( parents=True, exist_ok=True )
        document = { "schema_version": self.schema_version, "rows": [ asdict( row ) for row in self.rows.values() ] }
        with tempfile.NamedTemporaryFile( "w", encoding="utf-8", dir=self.path.parent, prefix=".registry-", delete=False ) as temporary:
            json.dump( document, temporary )
            temporary.flush()
            os.fsync( temporary.fileno() )
        os.replace( temporary.name, self.path )

    # ------------------------------------------------------------------ rows

    def mint_persona_id( self ):
        """
        Generate a unique persona ID not held by any row.

        Ensures:
            - returns eight lowercase hex characters not present in `self.rows`

        Raises:
            - nothing
        """
        while True:
            candidate = secrets.token_hex( 4 )
            if candidate not in self.rows: return candidate

    def get_row( self, persona_id ):
        """Raises: KeyError for an id no row holds."""
        return self.rows[ persona_id ]

    def list_rows( self, manager_id=None, subtree=False, include_trials=False ):
        """
        Return registry rows, optionally filtered to a manager or its subtree.

        Ensures:
            - Returns all rows in insertion order (oldest first) when `manager_id` is None.
            - Returns direct reports of `manager_id` when `subtree` is False.
            - Returns all descendants of `manager_id` breadth-first when `subtree` is True.
            - A vetting trial's row is left out unless `include_trials` is True: a trial row is not a persona.

        Raises:
            - nothing
        """
        rows = [ row for row in self.rows.values() if include_trials or not row.trial ]
        if manager_id is None: return rows
        wanted, found = { manager_id }, []
        while True:
            level = [ row for row in rows if row.manager_id in wanted and row.persona_id not in { item.persona_id for item in found } ]
            if not level: return found
            found += level
            if not subtree: return found
            wanted = { row.persona_id for row in level }

    def update_row( self, persona_id, changes ):
        """
        Modify a persona row, flush the registry, and return the modified row.

        Requires:
            - changes maps valid row field names to new values.

        Ensures:
            - Listed fields are set and updated_at moves to the current clock time.
            - A row `dismissing` keeps its state unless the changes carry `dismiss` or `closed_at`: a turn's end, and any other
              late writer of a bare state, cannot hide a dismissal from a message, a re-spin, the kernel's stop or the next start,
              and a close, as a start settling a trial row writes it, goes through.
            - The registry is flushed to storage.
            - A failed flush restores every modified field before the error is raised.

        Raises:
            - KeyError when persona_id is not in the registry.
            - ValueError when a field name, state, spawn status, or spawn reason is invalid.
        """
        row     = self.rows[ persona_id ]
        if row.state == "dismissing" and "dismiss" not in changes and "closed_at" not in changes: changes = { name: value for name, value in changes.items() if name != "state" }
        unknown = sorted( set( changes ) - set( ROW_FIELDS ) )
        if unknown: raise ValueError( f"a row has no field {', '.join( unknown )}" )
        if "state" in changes and changes[ "state" ] not in STATES: raise ValueError( f"state is one of {', '.join( STATES )}, not {changes[ 'state' ]!r}" )
        spawn = changes.get( "spawn" )
        if spawn is not None:
            if spawn.get( "status" ) not in SPAWN_STATUSES: raise ValueError( f"spawn.status is one of {', '.join( SPAWN_STATUSES )}" )
            if "reason" in spawn and spawn[ "reason" ] not in SPAWN_REASONS: raise ValueError( f"spawn.reason on a failed spawn is one of {', '.join( SPAWN_REASONS )}" )
        before = { name: getattr( row, name ) for name in list( changes ) + [ "updated_at" ] }
        for name, value in changes.items(): setattr( row, name, value )
        row.updated_at = self.clock.time()
        try:
            self.flush()
        except BaseException:
            for name, value in before.items(): setattr( row, name, value )              # the file and the memory must agree
            raise
        return row

    def build_row_writer( self, persona_id ):
        """
        Return a `write_row` callback bound to a persona's registry row.

        Ensures:
            - returns a callable that a Session uses to update this persona's row via `update_row`

        Raises:
            - nothing
        """
        return lambda changes: self.update_row( persona_id, changes )

    # ------------------------------------------------------------------ admission under the lock

    def count_census( self, include_trials=False ):
        """
        Count live rows and managers among them.

        Any row whose state is not `closed` counts as live, including hibernated and provisioning rows.

        Ensures:
            - returns a tuple of (live row count, manager count among live rows)
            - a vetting trial's row is not counted unless `include_trials` is True

        Raises:
            - nothing
        """
        live = [ row for row in self.list_rows( include_trials=include_trials ) if row.state != "closed" ]
        return len( live ), sum( row.role in MANAGER_ROLES for row in live )

    def add_trial_row( self, engine, model, workspace, project=TRIAL_PROJECT ):
        """
        Create the `provisioning` row of one vetting trial and flush it.

        A trial row is not a persona, so this does not go through `admit_spawn`.

        Requires:
            - engine, model and workspace are the trial's own; the trial has no project of a repository, only the name in `project`.

        Ensures:
            - Returns a row with the chief of staff's role, no manager, `trial` True and a minted persona and sender id.
            - The census is not counted, no cap is applied and `fleet.admitted` is not written.
            - Rolls the row back when the flush fails, so the next census never sees a phantom.

        Raises:
            - OSError or ValueError when the registry cannot be flushed.
        """
        persona_id = self.mint_persona_id()
        now        = self.clock.time()
        row        = PersonaRow( persona_id=persona_id, role="chief_of_staff", engine=engine, model=model, project=project, workspace=workspace,
                                 sender_id=build_sender_id( engine, project, persona_id ), created_at=now, updated_at=now, trial=True )
        self.rows[ persona_id ] = row
        try:
            self.flush()
        except BaseException:
            del self.rows[ persona_id ]
            raise
        return row

    async def admit_spawn( self, requests, reader, actor, write_record, build_capacity=None, build_quota=None ):
        """
        Admit a spawn batch under the registry lock and create its provisioning rows.

        Requires:
            - `requests` is a non-empty list of dicts with role, engine, model, project, and workspace.
            - Each batch requests a single engine and model and may include optional `PersonaRow` fields passed to `PersonaRow(...)`.
            - Any `sender_id` in a request is overwritten with a newly minted sender ID.
            - `reader.get_current()` returns the admission configuration or raises `ConfigurationError`.
            - `actor` names the requester, and `write_record(name, fields)` logs one kernel record.
            - `build_capacity` and `build_quota` are None or callables of `(config, requests)` returning check contexts.
            - They are callbacks because the memory table and quota policy come from configuration read inside the lock.
            - Their contexts can therefore only be built inside the lock.

        Ensures:
            - Reads settings and runs all admission checks under the registry lock.
            - On admission, creates one `provisioning` row per request with minted persona and sender IDs.
            - Flushes the new rows, writes `fleet.admitted`, and returns the created rows.
            - Rolls back created rows if flushing fails.
            - On refusal, creates no rows and writes `fleet.refused` with census and refusal details.

        Raises:
            - AdmissionRefusal when configuration loading fails or any admission check refuses the batch.
            - The exception carries a message and a `detail` with its `check` (`configuration` for configuration errors).
        """
        async with self.lock:
            live, managers = self.count_census()
            requested      = len( requests )
            try:
                config = reader.get_current()
            except ConfigurationError as error:
                write_record( FLEET_REFUSED, build_refused_census( requested, live, managers, actor, error ) )
                raise AdmissionRefusal( build_refusal_message( error ), build_refusal_detail( error ) )
            census = { "requested": requested, "live": live, "managers": managers, "size_cap": config.settings.size_cap,
                       "batch_cap": config.settings.batch_cap, "skeleton_crew": config.settings.skeleton_crew, "actor": actor }
            capacity = build_capacity( config, requests ) if build_capacity is not None else None
            quota    = build_quota( config, requests ) if build_quota is not None else None
            refusal  = admit( requested, self.list_rows(), config.settings, capacity, quota )      # a trial row is not a persona: it takes no place in the caps
            if refusal is not None:
                message, detail = classify_refusal( refusal, census )
                write_record( FLEET_REFUSED, { **census, "refusal": detail } )
                raise AdmissionRefusal( message, detail )
            now, created = self.clock.time(), []
            for request in requests:
                persona_id = self.mint_persona_id()
                sender_id  = build_sender_id( request[ "engine" ], request[ "project" ], persona_id )
                row = PersonaRow( persona_id=persona_id, created_at=now, updated_at=now, **{ **request, "sender_id": sender_id } )
                self.rows[ row.persona_id ] = row
                created.append( row )
            try:
                self.flush()
            except BaseException:
                for row in created: del self.rows[ row.persona_id ]                   # no phantom rows: the next census must not count them
                raise
            write_record( FLEET_ADMITTED, census )
            return created
