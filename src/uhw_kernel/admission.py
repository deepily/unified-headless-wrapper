"""
admission.py: the ordered admission checks, pure, and the deferred wake that a refused admission leads to (D59,
fleet spec Section 5; host capacity spec Sections 2 and 10; sign-in and quota spec, Section 6 and its amendments).

Each check returns a refusal or None; nothing here reads a file or a clock. The settings the checks decide on come from
`config/configuration_reread.py`, read again when the file has changed, so that `admit` is handed one frozen record.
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
    """The inputs of check 4: the engine asked for, the host's figures and the engines' memory table."""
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
    The five admission checks, in order. Run under the registry lock together with the creation of the admitted rows.

    Requires:
        - requested is a positive whole number; each row has `state`, `role` and `engine`
        - config is the frozen `AdmissionSettings` of the reader's current configuration
        - capacity is None or a CapacityContext (check 4); quota is None or a QuotaContext (check 5)

    Ensures:
        - returns None when the batch is admitted
        - returns the sentence of the first refusing check among skeleton crew, per-call cap, fleet cap and host capacity
        - returns the refusal dict of `engine_account.check_admission` when check 5 refuses
        - counts every row not closed: hibernated, provisioning, dismissing and respinning included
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
    The fields of `session.resume_deferred` (log spec catalogue): { reason: host_capacity, fit }, { reason: configuration,
    key }, { reason: engine_login } or { reason: engine_quota, pool, blocked_until }. Phase 3's wake path calls this.

    Requires:
        - reason is one of deferred_wake's causes; fields are the cause's own fields, no others

    Ensures:
        - returns { reason, **fields }

    Raises:
        - ValueError for a cause the module does not know
    """
    check_reason( reason )
    return { "reason": reason, **fields }


def defer_wake( persona, reason, record_fields, personas, find_cause, *, hhmmss, write_block, post_card, write_persona_record, write_kernel_record, settings=None, **advice_details ):
    """
    A wake that admission refused: one `session.resume_deferred` record, then the manager's block and Rick's card. Where
    the line is an alert it asks for the hibernated manager's wake, and that wake is deferred in turn when `find_cause`
    says so, level by level, up to a persona that is awake (context exhaustion spec, amendment of 2026-11-21, row 108,
    ruling 11). Phase 3's wake path calls this.

    Requires:
        - record_fields are the cause's own fields of the record (`fit`, `key`, ...); advice_details are the cause's own
          arguments of `build_deferral_advice` (`key`, `pool_name`, ...)
        - persona and each of `personas` (persona_id -> row) have `persona_id`, `voice_persona`, `role`, `manager_id` and `state`; each
          one's name is computed under `settings`, lupin's settings in force or None (`persona_name.get_name_of`)
        - find_cause( persona ) answers ( reason, record_fields, advice_details ) for a persona whose wake is deferred
          for the same reason, or None
        - write_persona_record( persona_id, kind, data ) writes to that persona's own log (the deferral's record is the
          persona's, durable, and the walk up the chain writes the manager's record to the manager's log); write_kernel_record(
          kind, data ) writes to the kernel's log, where `advice.undelivered` belongs (integration review, seam A4)
        - write_block and post_card are those `manager_advice.advise_manager` takes

    Ensures:
        - one record and one advice for each persona whose wake is deferred; none for a manager an info line leaves asleep
        - never raises into the wake path for a block or card that could not be delivered
        - returns the persona ids whose wake was deferred, the first persona's first

    Raises:
        - ValueError for a cause the module does not know, before anything is written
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
