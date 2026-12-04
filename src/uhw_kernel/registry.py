"""The registry: one row for each persona, kept as JSON with a schema version, and admission under its lock.

Phase 1 spec, Section 7 and its amendments (row 155: the row holds the asked-for model and the reported one); control API
contract spec, Section 10.3 (the row of record); kernel lifecycle spec, Section 5 step 3 (the file is migrated forward only
and the file as found is kept); fleet spec, Section 5 (admission runs under the registry lock together with the creation of
the admitted rows in state `provisioning`, and writes `fleet.admitted` or `fleet.refused`). The owner of admission under the
lock is this module (the plan's open decision 7, ruled 2026-12-01). Standard library only.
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

SCHEMA_VERSION  = 1
STATES          = ( "provisioning", "idle", "busy", "awaiting_human", "interrupting", "respawning", "respinning", "dismissing", "hibernated", "closed" )
SPAWN_STATUSES  = ( "provisioning", "spawned", "failed" )
SPAWN_REASONS   = ( "engine_refused", "engine_silent", "voice_persona_unavailable", "worktree_refused", "engine_vetting_failed" )
# the closed set of a failed spawn's reason (control API contract spec, amendment of 2026-12-04, row 199, ruling 3): an exhausted voice chain
# is `voice_persona_unavailable`
RETRYABLE_CHECKS = ( "engine_quota", "engine_login" )
FLEET_ADMITTED  = "fleet.admitted"
FLEET_REFUSED   = "fleet.refused"
SENDER_LOCAL_PARTS = { "agy": "agy", "jetski": "jetski" }   # stable identifier spec, lines 49 and 62 to 63; the Claude adapter's word joins with it (Naming-1)


class RegistryError( Exception ):
    """The registry file cannot be used (a schema newer than the kernel's, or no way to migrate): the start is refused, exit 78."""


class AdmissionRefusal( Exception ):
    """A spawn the admission checks refused. `message` is one sentence, `detail` the contract's `detail` with its `check`."""

    def __init__( self, message, detail ):
        super().__init__( message )
        self.message = message
        self.detail  = detail

    @property
    def retryable( self ):
        """Ensures: True for an exhausted allowance or a lapsed sign-in (the contract's two retryable refusals)."""
        return self.detail[ "check" ] in RETRYABLE_CHECKS


def build_sender_id( engine, project, persona_id ):
    """
    The persona's sender, as the stable identifier spec's function gives it (row 216, ruling 4): the engine's own word, never `agy.cli`.

    Requires:
        - engine is one of SENDER_LOCAL_PARTS; project is the row's project; persona_id its eight hex characters

    Ensures:
        - returns `<engine's word>@<project>.deepily.ai#<persona_id>`, the form `reply_post.build_reply_query` takes

    Raises:
        - KeyError for an engine with no word
    """
    return f"{SENDER_LOCAL_PARTS[ engine ]}@{project}.deepily.ai#{persona_id}"


@dataclass
class PersonaRow:
    """One persona (control API contract spec, Section 10.3). `model` is the name the launch asked for, as the manifest wrote it."""
    persona_id          : str
    role                : str
    engine              : str
    model               : str
    project             : str
    sender_id           : str
    workspace           : str
    engine_version      : str | None  = None
    reported_model      : str | None  = None            # None from each launch until the engine's first report
    manager_id          : str | None  = None            # None only for the chief of staff
    state               : str         = "provisioning"
    topic               : str | None  = None
    voice_persona       : str | None  = None
    host                : str | None  = None
    billing             : str | None  = None
    log_dir             : str | None  = None
    cgroup_path         : str | None  = None
    created_at          : float       = 0.0
    updated_at          : float       = 0.0
    last_event_at       : float | None = None
    last_turn_at        : float | None = None           # epoch seconds of the newest turn written to the engine (the memento verify reads it)
    idle_since          : float | None = None
    hibernated_at       : float | None = None
    closed_at           : float | None = None
    closed_reason       : str | None  = None
    harvested_at        : float | None = None
    harvested_by        : str | None  = None
    pressure            : dict | None = None            # { ratio, status, measured_at }
    memory              : dict | None = None
    capped              : bool | None = None
    owed                : int         = 0
    hold                : dict | None = None
    stalled             : bool        = False
    pokes_this_episode  : int         = 0
    crash_looping       : bool        = False
    crash_count         : int         = 0
    crashed_at          : float | None = None
    resume_reason       : str | None  = None
    settings            : dict        = field( default_factory=dict )
    client_api          : int | None  = None
    upgrade_pending     : bool        = False
    spawn               : dict        = field( default_factory=lambda: { "status": "provisioning" } )
    dismiss             : dict | None = None
    open_call           : dict | None = None
    process_id          : int | None  = None
    conversation_id     : str | None  = None
    turn_count          : int         = 0
    kit_commit          : str | None  = None
    mandates_sha256     : str | None  = None
    stopped_at          : float | None = None
    stopped_in_turn     : bool | None = None
    interrupted_block   : dict | None = None


ROW_FIELDS = tuple( field_.name for field_ in fields( PersonaRow ) )
SCHEMA_PINS = { 1: "470dd4db0cf347a6" }
# the digest of the stored fields at each schema number ever released (kernel lifecycle spec, amendment of 2026-12-04, row 199): number 1 is
# the row with the stored `name` gone; any change to ROW_FIELDS raises SCHEMA_VERSION, pins the new digest and adds a migration


def digest_fields( stored_fields ):
    """Ensures: one short digest of the set of stored field names, whatever their order (sixteen hexadecimal characters)."""
    return hashlib.sha256( "\n".join( sorted( stored_fields ) ).encode( "utf-8" ) ).hexdigest()[ :16 ]


def find_schema_pin_fault( schema_version, stored_fields, pins, migrations ):
    """
    Requires:
        - pins maps each schema number ever released to the digest of its stored fields
        - migrations is the set of schema numbers a migration carries forward by one

    Ensures:
        - None when the kernel's number is pinned to the fields it stores and every older number has its migration
        - else one sentence saying what to do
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


def classify_refusal( refusal, census ):
    """
    Requires: refusal is what `admission.admit` returned for a refusing check (a sentence, or the dict of check 5);
              census is { requested, live, managers, size_cap, batch_cap, skeleton_crew }
    Ensures: ( message, detail ): the sentence a caller is given verbatim and the contract's `detail`, whose `check` is one of
             skeleton_crew, batch_cap, fleet_cap, host_capacity, engine_quota or engine_login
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
    """The registry file and its lock. The kernel is the only writer; every change is flushed at once, atomically."""

    def __init__( self, path, schema_version=SCHEMA_VERSION, migrations=None, clock=time ):
        """
        Requires:
            - path is the full path of `registry.json`
            - schema_version is the kernel's; migrations maps a schema number to the function that carries a document of that number
              forward by one (`{ schema_version, rows }` in, the same out)
            - clock has `time()`
        """
        self.path           = Path( path )
        self.schema_version = schema_version
        self.migrations     = migrations if migrations is not None else {}
        self.clock          = clock
        self.rows           = {}
        self.lock           = asyncio.Lock()
        self.migrated_from  = None

    # ------------------------------------------------------------------ the file

    def load( self ):
        """
        Ensures:
            - an absent file is an empty registry
            - a file of the kernel's schema is read as it stands
            - an older schema is migrated forward one number at a time, the file as found is kept as `registry.json.v<old>`, the new
              file is written, and `migrated_from` holds the old number
        Raises: RegistryError for a schema newer than the kernel's, a migration that is missing, or a file that is not a registry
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
        """Ensures: a PersonaRow from a stored dictionary; a key the kernel does not know is refused (a downgrade is not read quietly)."""
        unknown = sorted( set( stored ) - set( ROW_FIELDS ) )
        if unknown: raise RegistryError( f"a row holds fields this kernel does not know: {', '.join( unknown )}" )
        try:
            return PersonaRow( **stored )
        except TypeError as error:
            raise RegistryError( f"a row cannot be read: {error}" )

    def flush( self ):
        """Ensures: the whole registry is written to a temporary file in the same folder and renamed over the file."""
        self.path.parent.mkdir( parents=True, exist_ok=True )
        document = { "schema_version": self.schema_version, "rows": [ asdict( row ) for row in self.rows.values() ] }
        with tempfile.NamedTemporaryFile( "w", encoding="utf-8", dir=self.path.parent, prefix=".registry-", delete=False ) as temporary:
            json.dump( document, temporary )
            temporary.flush()
            os.fsync( temporary.fileno() )
        os.replace( temporary.name, self.path )

    # ------------------------------------------------------------------ rows

    def mint_persona_id( self ):
        """Ensures: eight lowercase hex characters (D46) that no row holds."""
        while True:
            candidate = secrets.token_hex( 4 )
            if candidate not in self.rows: return candidate

    def get_row( self, persona_id ):
        """Raises: KeyError for an id no row holds."""
        return self.rows[ persona_id ]

    def list_rows( self, manager_id=None, subtree=False ):
        """
        Ensures: every row, oldest first; with `manager_id`, the rows it manages, and with `subtree` too, theirs and so on down
        """
        rows = list( self.rows.values() )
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
        Requires: changes maps field names of a row to values
        Ensures: the fields are set, `updated_at` moves, `state` stays in STATES, and the registry is flushed; a flush that fails puts every
                 field back as it was before the error is raised
        Raises: KeyError for an unknown persona; ValueError for a field no row has, a state outside STATES, a spawn status outside SPAWN_STATUSES
                or a spawn reason outside SPAWN_REASONS
        """
        row     = self.rows[ persona_id ]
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
        """Ensures: the `write_row( fields )` a Session is handed for this persona: it updates this row."""
        return lambda changes: self.update_row( persona_id, changes )

    # ------------------------------------------------------------------ admission under the lock

    def count_census( self ):
        """Ensures: ( live rows, managers among them ): a row not `closed` is live, hibernated and provisioning ones included."""
        live = [ row for row in self.rows.values() if row.state != "closed" ]
        return len( live ), sum( row.role in MANAGER_ROLES for row in live )

    async def admit_spawn( self, requests, reader, actor, write_record, build_capacity=None, build_quota=None ):
        """
        Requires:
            - requests is a non-empty list of dictionaries holding the fields a row needs that the kernel does not mint: role, engine,
              model, project, workspace, and optionally any other field of a row; a `sender_id` a request carries is replaced
            - reader has `get_current()` returning the admission configuration (raising ConfigurationError for a refused settings file)
            - actor names who asked; write_record( name, fields ) writes one record to the kernel's log
            - build_capacity and build_quota are None, or functions of ( the configuration just read, requests ) that return the contexts of checks 4 and 5
              (the engine and model asked for are in the requests; one batch asks for one of each)
              (the memory table and the quota policy are in that configuration, so they can only be built inside the lock)
        Ensures:
            - under the registry lock: the settings are read, the five checks run, and, when the batch is admitted, one row for each
              request is created in state `provisioning` with a minted id and its sender (`build_sender_id`) and flushed, and
              `fleet.admitted` is written
            - a refused batch creates no row and writes `fleet.refused`, whose fields are { requested, live, managers, size_cap,
              batch_cap, skeleton_crew, actor, refusal }
            - returns the new rows
        Raises: AdmissionRefusal, carrying the sentence and the `detail` with its `check`, for a refused batch (a bad settings key
                is the check `configuration`)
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
            refusal  = admit( requested, list( self.rows.values() ), config.settings, capacity, quota )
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
