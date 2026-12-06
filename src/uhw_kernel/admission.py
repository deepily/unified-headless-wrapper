"""
Ordered pure admission checks and deferred wake handling for refused admissions.

Each check returns a refusal or None without reading files or a clock. `config/configuration_reread.py` reloads settings when the file changes and hands `admit` one frozen record.
"""

from dataclasses import dataclass

from uhw_kernel.capacity import check_capacity
from uhw_kernel.deferred_wake import build_deferral_advice, check_reason
from uhw_kernel.engine_account import check_admission
from uhw_kernel.manager_advice import ALERT, advise_manager
from uhw_kernel.persona_name import get_name_of

MANAGER_ROLES = ( "chief_of_staff", "manager" )


@dataclass( frozen=True )
class CapacityContext:
    """
    Inputs for the capacity check: requested engine, host figures, and memory table.
    """
    engine : str
    host   : object
    table  : dict


@dataclass( frozen=True )
class QuotaContext:
    """The inputs of check 5 (`engine_account.check_admission`): a wake is told by `is_wake`."""
    account  : object
    policy   : object
    model_id : str
    now      : float
    is_wake  : bool = False


def admit( requested, rows, config, capacity=None, quota=None ):
    """
    Run the five admission checks in order.

    Call under the registry lock together with the creation of the admitted rows.

    Requires:
        - requested is a positive whole number; each row has `state`, `role` and `engine`
        - config is the frozen `AdmissionSettings` of the reader's current configuration
        - capacity is None or a CapacityContext; quota is None or a QuotaContext

    Ensures:
        - returns None when the batch is admitted
        - returns the sentence of the first refusing check among skeleton crew, per-call cap, fleet cap and host capacity
        - returns the refusal dict of `engine_account.check_admission` when the quota check refuses
        - counts every row not closed: hibernated, provisioning, dismissing and respinning included

    Raises:
        - nothing
    """
    live     = [ row for row in rows if row.state != "closed" ]
    managers = sum( row.role in MANAGER_ROLES for row in live )
    room     = max( 0, config.size_cap - len( live ) )
    checks   = (
        lambda: "skeleton crew is on: no spawns; a re-spin is still allowed" if config.skeleton_crew else None,
        lambda: f"{requested} requested, per-call cap is {config.batch_cap}" if requested > config.batch_cap else None,
        lambda: ( f"fleet cap {config.size_cap}: {len( live )} live "
                  f"({managers} managers, {len( live ) - managers} workers), {room} fit, {requested} requested" )
                if requested > room else None,
        lambda: None if capacity is None else check_capacity( requested, capacity.engine, rows, capacity.host, capacity.table ),
        lambda: None if quota is None else check_admission( quota.account, quota.policy, quota.model_id, quota.now, quota.is_wake ),
    )
    return next( ( refusal for check in checks if ( refusal := check() ) is not None ), None )


def build_resume_deferred_record( reason, **fields ):
    """
    Build a `session.resume_deferred` log record for a deferred wake.

    Valid shapes are { reason: host_capacity, fit }, { reason: configuration, key }, and { reason: engine_login }. Engine quota records use { reason: engine_quota, pool, blocked_until }. The wake path calls this helper.

    Requires:
        - reason is one of deferred_wake's causes
        - fields contains only the fields for that cause

    Ensures:
        - returns { reason, **fields }

    Raises:
        - ValueError when reason is unknown to the module
    """
    check_reason( reason )
    return { "reason": reason, **fields }


def defer_wake( persona, reason, record_fields, personas, find_cause, *, hhmmss, write_block, post_card, write_persona_record, write_kernel_record, settings=None, **advice_details ):
    """
    Defer a persona's wake, notify the manager, and cascade alerts up hibernated managers.

    Writes one `session.resume_deferred` record, then delivers the manager's block and Rick's card. When the advice is an alert and the manager is hibernated, it checks `find_cause` and defers that manager in turn. The walk stops at an awake persona, a missing manager, or a cycle.

    Requires:
        - `record_fields` holds the cause-specific record fields.
        - `advice_details` holds the cause-specific keyword arguments for `build_deferral_advice`.
        - `persona` and values in `personas` (`persona_id` -> row) expose `persona_id`, `voice_persona`, `role`, `manager_id`, and `state`.
        - `settings` is Lupin's active settings or `None`, used by `persona_name.get_name_of`.
        - `find_cause(persona)` returns `(reason, record_fields, advice_details)` for a deferred manager, or `None`.
        - `write_persona_record(persona_id, kind, data)` writes durable records to that persona's log.
        - `write_kernel_record(kind, data)` writes `advice.undelivered` records to the kernel's log.
        - `write_block` and `post_card` match the callbacks expected by `manager_advice.advise_manager`.

    Ensures:
        - Writes one record and sends one advice for each deferred persona.
        - Leaves a hibernated manager asleep when the advice level is not an alert.
        - Does not raise into the wake path if a block or card cannot be delivered.
        - Returns the deferred persona IDs in order, starting with the initial persona.

    Raises:
        - ValueError when `reason` is unknown, before anything is written.
    """
    deferred = []
    reason_now, fields, details = reason, record_fields, advice_details
    while persona is not None and persona.persona_id not in deferred:
        advice = build_deferral_advice( get_name_of( persona, settings ), reason_now, **details )
        write_persona_record( persona.persona_id, "session.resume_deferred", build_resume_deferred_record( reason_now, **fields ) )
        deferred.append( persona.persona_id )
        advise_manager( persona, advice.level, advice.word, advice.body, hhmmss=hhmmss,
                        write_block=write_block, post_card=post_card, write_record=write_kernel_record )
        manager = personas.get( persona.manager_id ) if persona.manager_id is not None else None
        if advice.level != ALERT or manager is None or manager.state != "hibernated": break
        cause = find_cause( manager )
        if cause is None: break
        persona, ( reason_now, fields, details ) = manager, cause
    return deferred
