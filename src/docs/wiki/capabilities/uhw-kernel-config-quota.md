---
capability: uhw-kernel-config-quota
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.config.quota_settings.QuotaSettings@6d13f1733f
  - unified-headless-wrapper-builder:uhw_kernel.config.quota_settings.parse_open_fraction@bd6752d059
  - unified-headless-wrapper-builder:uhw_kernel.config.quota_settings.parse_reserve_mode@854f93b75a
  - unified-headless-wrapper-builder:uhw_kernel.config.quota_settings.parse_reserved_roles@dccd3eae72
  - unified-headless-wrapper-builder:uhw_kernel.config.quota_settings.load_quota_settings@dbd30ee396
---
# Quota settings

`quota_settings` reads the quota rules from configuration pairs. `ConfigurationError` from `configuration_tables` is raised for a key it cannot read. The engine account code builds its `QuotaPolicy` from the record returned.

## Quota
- `QuotaSettings` is the record from which `QuotaPolicy` in `engine_account.py` is built.
- `parse_open_fraction` accepts a number above 0 and below 1. `parse_reserve_mode` accepts one of three words and raises `ConfigurationError` otherwise.
- `parse_reserved_roles` validates the reserved role names.
- `load_quota_settings` builds a frozen `QuotaSettings` from pairs and the known roles.
