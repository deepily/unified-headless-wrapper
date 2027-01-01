"""
Build a gate record and the witness's line beside it, for a test of what a trial copies.

The deciding reader's record is `gate.build_record` and the witness's line is the `gate.reader_disagreement` of `gate_reading`, whose fields are those `GateReading.run_witness` writes. Nothing here writes a log.
"""
from uhw_kernel.gate import build_record
from uhw_kernel.gate_reading import DISAGREEMENT_KIND
from uhw_kernel.settings_digest import compute_canonical_digest


def build_witnessed_records( decision, call_id, engine_call_id, arguments, witness_rule, witness_mode, setting="observe" ):
    """
    Build the pair a trial finds when the deciding reader and the witness disagree.

    Requires:
        - decision is a `gate.decide` result; call_id is the kernel's id for the call and engine_call_id the engine's own
        - witness_rule and witness_mode are what the other reader decided

    Ensures:
        - returns [ ( kind, fields ), ( DISAGREEMENT_KIND, fields ) ]: the deciding record as `build_record` builds it, then the witness's line
        - the witness's line carries the setting, the same `call_id` and `args_sha256`, the rule and mode decided, and the witness's own, and no text of the call

    Raises:
        - ValueError as `build_record` raises
    """
    kind, fields, _ = build_record( decision, call_id, "chief_of_staff", "run_command", "run_command", arguments, "witnessed", engine_call_id=engine_call_id )
    line = { "setting": setting, "call_id": call_id, "args_sha256": compute_canonical_digest( arguments ), "decided_rule": decision.rule,
             "decided_mode": decision.mode, "witness_rule": witness_rule, "witness_mode": witness_mode }
    return [ ( kind, fields ), ( DISAGREEMENT_KIND, line ) ]
