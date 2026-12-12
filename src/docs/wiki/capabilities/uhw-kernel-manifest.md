---
capability: uhw-kernel-manifest
pin_algorithm: py3.10.xb57c13
pins:
  - unified-headless-wrapper-builder:uhw_kernel.manifest.ManifestError@d88db14f28
  - unified-headless-wrapper-builder:uhw_kernel.manifest.Manifest@744dc9ecf9
  - unified-headless-wrapper-builder:uhw_kernel.manifest.build_role_tools@f7947352af
  - unified-headless-wrapper-builder:uhw_kernel.manifest.get_native_tools@3d2985ff3f
  - unified-headless-wrapper-builder:uhw_kernel.manifest.get_mcp_role@fdd1289df7
  - unified-headless-wrapper-builder:uhw_kernel.manifest.parse_manifest@26194d34ac
  - unified-headless-wrapper-builder:uhw_kernel.manifest.load_manifest@f98151e67d
  - unified-headless-wrapper-builder:uhw_kernel.manifest.check_text_field@927eb92e3d
  - unified-headless-wrapper-builder:uhw_kernel.manifest.check_billing@7c7089fad5
  - unified-headless-wrapper-builder:uhw_kernel.manifest.check_inbox@49f6e79525
  - unified-headless-wrapper-builder:uhw_kernel.manifest.validate_manifest@0d3c25a136
  - unified-headless-wrapper-builder:uhw_kernel.manifest.find_role_mismatch@dc4aabd49a
  - unified-headless-wrapper-builder:uhw_kernel.manifest.find_fallback_pool_fault@75de5817fa
  - unified-headless-wrapper-builder:uhw_kernel.manifest.apply_overrides@f6c94183e5
  - unified-headless-wrapper-builder:uhw_kernel.manifest.fill_text@f44e9884e8
  - unified-headless-wrapper-builder:uhw_kernel.manifest.fill_template@196557779e
  - unified-headless-wrapper-builder:uhw_kernel.manifest.render_manifest_text@075c1f2c2a
  - unified-headless-wrapper-builder:uhw_kernel.manifest.get_persona_directory@67a318e9c2
  - unified-headless-wrapper-builder:uhw_kernel.manifest.write_rendered_manifest@e38cbbee8b
---
# Persona manifests

`uhw_kernel.manifest` reads, checks, fills and writes a persona's manifest. A `Manifest` is a template or a rendered copy. `persona_id` and `sender_id` are None in a template.

- `ManifestError` is a manifest the kernel rejects before admission or launch.
- `parse_manifest` parses YAML text into a `Manifest` and checks its keys. `load_manifest` does so for a file.
- `validate_manifest` raises one `ManifestError` naming every faulty field at once. Its checks include `check_text_field`, `check_billing` and `check_inbox`.
- `find_role_mismatch` returns the 422 refusal detail when the body's role and the manifest's role differ.
- `find_fallback_pool_fault` checks whether a model and its fallback share a pool.
- `apply_overrides` returns a new `Manifest` with each override applied. It refuses any key outside `OVERRIDE_KEYS` before applying any.
- `fill_text` replaces `{persona_id}` placeholders. `fill_template` fills a template with the persona's identifiers and resolved tool settings.
- `render_manifest_text` renders a manifest as YAML. `write_rendered_manifest` writes `manifest.yaml` to a temporary file, syncs it and renames it over any earlier copy.
- `get_persona_directory` returns `<kernel home>/personas/<persona_id>`.
- `build_role_tools` returns the built-in tool names for a role and engine. `get_native_tools` returns the manifest's own list, or its role's when it names none.
- `get_mcp_role` returns the role whose tool-server exposure the persona receives: `mcp_role` when set, else `role`.
