# Reuse records of the older functions of `lupin_connection`

Reviewer: Rachel. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `lupin_connection.read_key_file_path`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: rs-9573f264ab :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_path :: RELATED :: expands and checks an absolute path with the same words, which this writes out again
SEARCHED unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: rs-9573f264ab :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.load_lupin_connection :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: rs-9573f264ab :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_tables.get_required_value :: UNRELATED :: does not read the key file's path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: rs-9573f264ab :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.read_kernel_settings :: UNRELATED :: does not read the key file's path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: rs-9573f264ab :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader._read_pairs :: UNRELATED :: does not read the key file's path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: rs-9573f264ab :: unified-headless-wrapper-builder:uhw_kernel.box_host_check.read_key_file_setting :: RELATED :: its callers
SEARCHED unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: rs-9573f264ab :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.get_present_value :: UNRELATED :: does not read the key file's path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: rs-9573f264ab :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_folders :: UNRELATED :: does not read the key file's path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: rs-9573f264ab :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_manager.MissingConfigKeyError :: UNRELATED :: does not read the key file's path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: rs-9573f264ab :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.LupinConnection :: UNRELATED :: does not read the key file's path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: rs-9573f264ab :: unified-headless-wrapper-builder:uhw_kernel.__main__.run_start_checks :: UNRELATED :: does not read the key file's path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: rs-9573f264ab :: unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_lupin_key :: UNRELATED :: does not read the key file's path
SEARCHED unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: rs-9573f264ab :: unified-headless-wrapper-builder:uhw_kernel.lupin_root.read_lupin_root :: UNRELATED :: does not read the key file's path
RULING unified-headless-wrapper-builder:uhw_kernel.lupin_connection.read_key_file_path :: EXTEND unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_path :: reuse-receipt: 26808b4075ed9a1f
REUSE-OUTCOME 26808b4075ed9a1f :: rs-9573f264ab :: EXTENDED unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.parse_path :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
