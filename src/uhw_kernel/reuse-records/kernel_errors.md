# Reuse records of the older functions of `kernel_errors`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `kernel_errors.KernelError.__init__`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError.__init__ :: rs-7b98e86eea :: unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError :: RELATED :: the class it belongs to
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError.__init__ :: rs-7b98e86eea :: unified-headless-wrapper-builder:uhw_kernel.api.fail_invalid :: RELATED :: raises one of these for invalid values
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError.__init__ :: rs-7b98e86eea :: unified-headless-wrapper-builder:uhw_kernel.persona_name.NameRefused :: UNRELATED :: does not initialise a kernel error
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError.__init__ :: rs-7b98e86eea :: unified-headless-wrapper-builder:uhw_kernel.control_api.find_version_refusal :: UNRELATED :: does not initialise a kernel error
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError.__init__ :: rs-7b98e86eea :: unified-headless-wrapper-builder:uhw_kernel.persona_name.NameRefused.__init__ :: RELATED :: like initialisers of other refusal classes with other fields
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError.__init__ :: rs-7b98e86eea :: unified-headless-wrapper-builder:uhw_kernel.registry.AdmissionRefusal.__init__ :: RELATED :: like initialisers of other refusal classes with other fields
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError.__init__ :: rs-7b98e86eea :: unified-headless-wrapper-builder:uhw_kernel.vetting_trial.build_run_directory :: UNRELATED :: does not initialise a kernel error
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError.__init__ :: rs-7b98e86eea :: unified-headless-wrapper-builder:uhw_kernel.persona_socket.SocketCollaborators :: UNRELATED :: does not initialise a kernel error
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError.__init__ :: rs-7b98e86eea :: unified-headless-wrapper-builder:uhw_kernel.api.build_application :: UNRELATED :: does not initialise a kernel error
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError.__init__ :: rs-7b98e86eea :: unified-headless-wrapper-builder:uhw_kernel.control_api.build_error_response :: UNRELATED :: does not initialise a kernel error
SEARCHED unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError.__init__ :: rs-7b98e86eea :: unified-headless-wrapper-builder:uhw_kernel.frame_delivery.record_undelivered :: UNRELATED :: does not initialise a kernel error
RULING unified-headless-wrapper-builder:uhw_kernel.kernel_errors.KernelError.__init__ :: DISTINCT it builds the catalogued kernel error and asserts the code is in the catalogue :: reuse-receipt: b2b728baabf71e38 :: search: rs-7b98e86eea
REUSE-OUTCOME b2b728baabf71e38 :: rs-7b98e86eea :: WROTE_NEW stores code, message and detail :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
