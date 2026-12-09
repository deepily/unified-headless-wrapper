"""
The control API's error words and the refusal that carries one.

Standard library only, so the mapper, the clock and the watch need no FastAPI or uvicorn.
`control_api` re-exports both names; this module is the one source.
"""

CATALOGUE = {   # code: ( http status, retryable )
    "malformed_request"       : ( 400, False ), "claim_refused"       : ( 403, False ),
    "operator_only"           : ( 403, False ), "not_your_persona"    : ( 403, False ),
    "caller_unidentified"     : ( 403, False ),
    "persona_not_found"       : ( 404, False ), "admission_refused"   : ( 409, False ),
    "persona_closed"          : ( 409, False ), "persona_has_reports" : ( 409, False ),
    "respawn_blocked"         : ( 409, False ), "state_conflict"      : ( 409, False ),
    "message_too_large"       : ( 413, False ), "unknown_field"       : ( 422, False ),
    "invalid_value"           : ( 422, False ), "api_version_unsupported": ( 426, False ),
    "internal_error"          : ( 500, False ), "kernel_starting"     : ( 503, True ),
    "kernel_stopping"         : ( 503, True ),
}

class KernelError( Exception ):
    """A refusal made before anything changed. `message` is one sentence a model can act on."""
    def __init__( self, code, message, **detail ):
        """
        Initialise the error with a catalogued code, message, and optional detail fields.

        Requires:
            - `code` is present in the error catalogue.

        Ensures:
            - `self.code`, `self.message`, and `self.detail` store the given values.

        Raises:
            - `AssertionError` when `code` is not in the error catalogue.
        """
        assert code in CATALOGUE, f"uncatalogued error code: {code}"
        self.code, self.message, self.detail = code, message, detail
