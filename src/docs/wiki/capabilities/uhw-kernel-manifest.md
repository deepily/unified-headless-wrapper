---
capability: uhw-kernel-manifest
pin_algorithm: py3.13.xd4331a
pins:
  - unified-headless-wrapper-builder:uhw_kernel.manifest.ManifestError@d3903eb4d5
  - unified-headless-wrapper-builder:uhw_kernel.manifest.Manifest@45f7763b5c
  - unified-headless-wrapper-builder:uhw_kernel.manifest.build_role_tools@2ba7fae9d4
  - unified-headless-wrapper-builder:uhw_kernel.manifest.get_native_tools@5cf403afa2
  - unified-headless-wrapper-builder:uhw_kernel.manifest.get_mcp_role@77b98ec43d
  - unified-headless-wrapper-builder:uhw_kernel.manifest.parse_manifest@b7312a6cef
  - unified-headless-wrapper-builder:uhw_kernel.manifest.load_manifest@bad4fe1a9d
  - unified-headless-wrapper-builder:uhw_kernel.manifest.check_text_field@4827b7b1a5
  - unified-headless-wrapper-builder:uhw_kernel.manifest.check_billing@236a178574
  - unified-headless-wrapper-builder:uhw_kernel.manifest.check_inbox@db27de66ef
  - unified-headless-wrapper-builder:uhw_kernel.manifest.validate_manifest@35ae353eb3
  - unified-headless-wrapper-builder:uhw_kernel.manifest.find_role_mismatch@ade31f99fe
  - unified-headless-wrapper-builder:uhw_kernel.manifest.find_fallback_pool_fault@b04d5a72e2
  - unified-headless-wrapper-builder:uhw_kernel.manifest.apply_overrides@79dbbdcead
  - unified-headless-wrapper-builder:uhw_kernel.manifest.fill_text@564fd6be3a
  - unified-headless-wrapper-builder:uhw_kernel.manifest.fill_template@078103c6f7
  - unified-headless-wrapper-builder:uhw_kernel.manifest.render_manifest_text@babb9fe6d8
  - unified-headless-wrapper-builder:uhw_kernel.manifest.get_persona_directory@f440d5a90a
  - unified-headless-wrapper-builder:uhw_kernel.manifest.write_rendered_manifest@c2f947fd5a
---
# Persona manifests

`uhw_kernel.manifest` reads, checks, fills and writes a persona's manifest. A `Manifest` is a template or a rendered copy. `persona_id` and `sender_id` are None in a template.

- `ManifestError` is a manifest the kernel rejects before admission or launch.
- `parse_manifest` parses YAML text into a `Manifest` and checks its keys. `load_manifest` does so for a file.
- `validate_manifest` raises one `ManifestError` naming every faulty field at once. Its checks include `check_text_field`, `check_billing`, `check_inbox` and `check_setting_blocks`.
- The `pressure`, `watch` and `memory` blocks are on [[uhw-kernel-manifest-settings]].
- `find_role_mismatch` returns the 422 refusal detail when the body's role and the manifest's role differ.
- `find_fallback_pool_fault` checks whether a model and its fallback share a pool.
- `apply_overrides` returns a new `Manifest` with each override applied. It refuses any key outside `OVERRIDE_KEYS` before applying any.
- `fill_text` replaces `{persona_id}` placeholders. `fill_template` fills a template with the persona's identifiers and resolved tool settings.
- `render_manifest_text` renders a manifest as YAML. `write_rendered_manifest` writes `manifest.yaml` whole over any earlier copy, through `write_whole_file` of [[uhw-kernel-rendered-places]].
- `get_persona_directory` returns `<kernel home>/personas/<persona_id>`.
- `build_role_tools` returns the built-in tool names for a role and engine. `get_native_tools` returns the manifest's own list, or its role's when it names none.
- `get_mcp_role` returns the role whose tool-server exposure the persona receives: `mcp_role` when set, else `role`.
