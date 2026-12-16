"""
Contract-7's second half: the `/status` document read after Lifecycle-2's restart.

`check_status_after_restart` is the clause, kept apart from the test VM test that restarts the kernel under its unit. It is proved
on a planted document in the unit tier and called, unchanged, on the live one. Every key of the control API spec's Section 10.2,
as amended for `settings_sha256`, is asserted present. `fleet` is asserted present as built, not null, by María's ruling on the
plan's word. The five `host.memory` fields beyond `total_bytes` are null until the capacity check is built.
"""
from datetime import datetime

SECTION_10_2_KEYS = {
    "kernel"  : { "state", "version", "api_version", "api_minimum", "process_id", "started_at", "settings_sha256",
                  "settings_changed_since_start", "invariants", "previous_run" },
    "start"   : { "reattached", "resume_pending", "crash_looping", "upgrade_pending", "schema_migrated_from" },
    "host"    : { "class", "persona_account_privileged", "can_scope", "slice_bound", "oomd", "memory" },
    "fleet"   : { "by_state", "running", "size_cap", "skeleton_crew" },
    "sockets" : { "connected", "total", "frame_kinds" },
}
LATER_MEMORY_KEYS = ( "budget_bytes", "committed_bytes", "slice_current_bytes", "psi_some_avg60", "under_pressure" )
JOB_KEYS          = { "name", "last_run", "next_run", "last_status", "detail" }
JOB_NAMES         = { "memento.verify", "archive.sweep", "log.sweep", "tree.sweep", "usage.rollup" }
LAST_STATUS_WORDS = ( None, "ok", "failed", "running" )


def check_status_after_restart( document, oomd_answer, moment, reattached=2, sockets_total=2, disabled_names=frozenset() ):
    """
    Assert Contract-7's clause on `lupin kernel status --json` after Lifecycle-2's restart.

    Requires:
        - document is the parsed `/status` document; oomd_answer is what `systemctl is-active systemd-oomd` printed, stripped
        - moment is the aware time at which the document was read
        - disabled_names holds the jobs `lupin kernel jobs --json` reports with `enabled: false`; `/status` does not say

    Ensures:
        - every key of Section 10.2 as amended is present; `fleet` present as built; the later `host.memory` fields null
        - `kernel.state` is `ready`, `kernel.previous_run.reason` is `restart`, `start.reattached` is `reattached`,
          `start.resume_pending` is 0, `sockets.total` is `sockets_total`
        - `host.oomd.active` says what `systemctl is-active systemd-oomd` says (True for `active`, else False)
        - `jobs` holds the five names, each with a `last_run`, and a `last_status` that is null or a word of a
          run since the start (detail 18); `next_run` is null for every job in disabled_names, which never runs, and later than `moment` for every other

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
        assert job[ "last_run" ] is not None, ( name, job )
        assert job[ "last_status" ] in LAST_STATUS_WORDS, ( name, job[ "last_status" ] )
        if name in disabled_names:
            assert job[ "next_run" ] is None, f"{name} is switched off and its next_run is {job[ 'next_run' ]}"
            continue
        assert job[ "next_run" ] is not None, ( name, job )
        assert datetime.fromisoformat( job[ "next_run" ] ) > moment, f"{name}'s next_run {job[ 'next_run' ]} is not later than {moment.isoformat()}"
