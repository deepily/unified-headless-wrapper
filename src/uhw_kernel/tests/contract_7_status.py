"""
Contract-7's second half: the `/status` document read after Lifecycle-2's restart (plan row K1; the plan's stop row for Contract-7).

`check_status_after_restart` is the clause, kept apart from the test VM test that restarts the kernel under its unit, so that the
clause is proved on a planted document in the unit tier and called, unchanged, on the live one. Every key of the control API spec's
Section 10.2 as amended is asserted present (`settings_sha256` and `settings_changed_since_start` by the amendment of 2026-11-30);
`fleet` is asserted present, as built, not null (María's ruling of 2026-12-07 on the plan's "null"); the five `host.memory` fields
beyond `total_bytes` are null until Phase 2 (S2-K1).
"""
from datetime import datetime

SECTION_10_2_KEYS = {
    "kernel"  : { "state", "version", "api_version", "api_minimum", "process_id", "started_at", "settings_sha256",
                  "settings_changed_since_start", "invariants", "previous_run" },
    "start"   : { "reattached", "resume_pending", "crash_looping", "upgrade_pending", "schema_migrated_from" },
    "host"    : { "class", "persona_account_privileged", "can_scope", "slice_bound", "oomd", "memory" },
    "fleet"   : { "by_state", "running", "size_cap", "skeleton_crew" },
    "sockets" : { "connected", "total" },
}
LATER_MEMORY_KEYS = ( "budget_bytes", "committed_bytes", "slice_current_bytes", "psi_some_avg60", "under_pressure" )
JOB_KEYS          = { "name", "last_run", "next_run", "last_status", "detail" }
JOB_NAMES         = { "memento.verify", "archive.sweep", "log.sweep", "tree.sweep", "usage.rollup" }
LAST_STATUS_WORDS = ( None, "ok", "failed", "running" )


def check_status_after_restart( document, oomd_answer, moment, reattached=2, sockets_total=2 ):
    """
    Assert Contract-7's clause on `lupin kernel status --json` after Lifecycle-2's restart.

    Requires:
        - document is the parsed `/status` document; oomd_answer is what `systemctl is-active systemd-oomd` printed, stripped
        - moment is the aware time at which the document was read

    Ensures:
        - every key of Section 10.2 as amended is present; `fleet` present as built; the later `host.memory` fields null
        - `kernel.state` is `ready`, `kernel.previous_run.reason` is `restart`, `start.reattached` is `reattached`,
          `start.resume_pending` is 0, `sockets.total` is `sockets_total`
        - `host.oomd.active` says what `systemctl is-active systemd-oomd` says (True for `active`, else False)
        - `jobs` holds the five names, each with a `last_run` and a `next_run` later than `moment`, and a `last_status` that is
          null or a word of a run since the start (detail 18)

    Raises:
        - AssertionError naming the first part that does not hold
    """
    for section, keys in SECTION_10_2_KEYS.items():
        assert section in document, f"/status has no `{section}`"
        missing = keys - set( document[ section ] )
        assert not missing, f"/status's `{section}` lacks {sorted( missing )}"
    memory = document[ "host" ][ "memory" ]
    assert "total_bytes" in memory and all( key in memory and memory[ key ] is None for key in LATER_MEMORY_KEYS ), memory
    kernel, start = document[ "kernel" ], document[ "start" ]
    assert kernel[ "state" ] == "ready", kernel[ "state" ]
    assert kernel[ "previous_run" ] is not None and kernel[ "previous_run" ][ "reason" ] == "restart", kernel[ "previous_run" ]
    assert ( start[ "reattached" ], start[ "resume_pending" ] ) == ( reattached, 0 ), start
    oomd = document[ "host" ][ "oomd" ]
    assert oomd is not None and set( oomd ) == { "active", "user_service_pressure" }, oomd
    assert oomd[ "active" ] is ( oomd_answer == "active" ), f"host.oomd.active is {oomd[ 'active' ]}; systemctl says {oomd_answer!r}"
    assert document[ "sockets" ][ "total" ] == sockets_total, document[ "sockets" ]
    jobs = { job[ "name" ]: job for job in document[ "jobs" ] }
    assert set( jobs ) == JOB_NAMES, sorted( jobs )
    for name, job in jobs.items():
        assert set( job ) == JOB_KEYS, ( name, sorted( job ) )
        assert job[ "last_run" ] is not None and job[ "next_run" ] is not None, ( name, job )
        assert datetime.fromisoformat( job[ "next_run" ] ) > moment, f"{name}'s next_run {job[ 'next_run' ]} is not later than {moment.isoformat()}"
        assert job[ "last_status" ] in LAST_STATUS_WORDS, ( name, job[ "last_status" ] )
