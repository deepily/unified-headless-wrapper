# Reuse records of the older functions of `persona_name`

Reviewer: Tiffany. Head read: `15ae6d7`. Rulings rest on the source; no capability page was read.

## `persona_name.get_icon_and_color`

```text
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_name.get_icon_and_color :: rs-7a6692518b :: unified-headless-wrapper-builder:uhw_kernel.session.Session.get_setting_in_force :: UNRELATED :: Setting reads that know nothing of voice keys.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_name.get_icon_and_color :: rs-7a6692518b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_settings :: UNRELATED :: Setting reads that know nothing of voice keys.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_name.get_icon_and_color :: rs-7a6692518b :: unified-headless-wrapper-builder:uhw_kernel.config.configuration_reread.AdmissionConfigurationReader._read_pairs :: UNRELATED :: Setting reads that know nothing of voice keys.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_name.get_icon_and_color :: rs-7a6692518b :: unified-headless-wrapper-builder:uhw_kernel.manifest.read_persona_setting :: UNRELATED :: Setting reads that know nothing of voice keys.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_name.get_icon_and_color :: rs-7a6692518b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.read_setting_in_force :: UNRELATED :: Setting reads that know nothing of voice keys.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_name.get_icon_and_color :: rs-7a6692518b :: unified-headless-wrapper-builder:uhw_kernel.config.kernel_settings.get_present_value :: UNRELATED :: Setting reads that know nothing of voice keys.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_name.get_icon_and_color :: rs-7a6692518b :: unified-headless-wrapper-builder:uhw_kernel.persona_name.get_display_name :: RELATED :: The matching lookup of the display name from the same settings.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_name.get_icon_and_color :: rs-7a6692518b :: unified-headless-wrapper-builder:uhw_kernel.__main__.resolve_documents_at_start :: UNRELATED :: Setting reads that know nothing of voice keys.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_name.get_icon_and_color :: rs-7a6692518b :: unified-headless-wrapper-builder:uhw_kernel.registry.Registry.admit_spawn :: UNRELATED :: Setting reads that know nothing of voice keys.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_name.get_icon_and_color :: rs-7a6692518b :: unified-headless-wrapper-builder:uhw_kernel.persona_host.PersonaHost.build_quota :: UNRELATED :: Setting reads that know nothing of voice keys.
SEARCHED unified-headless-wrapper-builder:uhw_kernel.persona_name.get_icon_and_color :: rs-7a6692518b :: unified-headless-wrapper-builder:uhw_kernel.kernel_service.build_entry_points :: UNRELATED :: Setting reads that know nothing of voice keys.
RULING unified-headless-wrapper-builder:uhw_kernel.persona_name.get_icon_and_color :: DISTINCT It reads the icon and colour keys of one voice persona from a settings map, and no other symbol does. :: reuse-receipt: 1452e27dbd084553 :: search: rs-7a6692518b
REUSE-OUTCOME 1452e27dbd084553 :: rs-7a6692518b :: WROTE_NEW the icon and colour lookup for a persona :: 9da055ed-3038-441d-875a-019d134a56eb#diff
```
