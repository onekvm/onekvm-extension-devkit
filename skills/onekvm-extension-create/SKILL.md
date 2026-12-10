---
name: onekvm-extension-create
description: Create a OneKVM extension (plugin) or change its manifest, command methods, permissions, settings, web page, packaging or OpenEmbedded recipe. Use for new extensions, manifest edits and manifest or package QA failures; not for ordinary code changes inside an existing extension.
---

# Create or change a OneKVM extension

Paths are relative to the devkit root: the `onekvm-extension-devkit`
checkout that contains `tools/onekvm-ext` (two levels above this file).

## New extension

1. Pick the smallest runtime model that fits: command methods, static page,
   service, controller or protocol. The table is in `docs/en/runtime.md`.
2. Create the repository as a sibling of `onekvm-distro`:

   ```sh
   tools/onekvm-ext new ../onekvm-extension-<id> --name "<Name>" \
     [--name-zh <简体>] [--name-zh-tw <繁體>] [--backend sh|c] [--vite] [--screen-app]
   ```

   `--vite` writes the page as Vue single-file components in `web/src/`,
   built by Vite (Node.js 20 or 22+); use it for larger pages. The build fails on
   Vue functions the web UI does not provide and on `<style>` blocks: put
   styles in `web/src/page.css` (see `docs/en/runtime.md` and
   `examples/system-info`).

   It writes the manifest, Makefile, shell or C backend, Vue settings page,
   optional screen App, OE layer and recipe, README, MIT LICENSE and a 64×64
   logo, and runs `git init`. Replace the counter logic with the real feature.
3. Commit, then `tools/onekvm-ext check <dir>`. A shell backend without a
   screen App builds with `tools/onekvm-ext pack <dir>`, with or without
   `--vite`, and needs no `onekvm-distro`; otherwise run
   `tools/onekvm-ext register <dir>`.
4. Build and install with the `onekvm-extension-environment` and
   `onekvm-extension-debug` skills; for the screen use
   `onekvm-extension-screen`.

## Changing an extension

- Manifest: read [references/manifest.md](references/manifest.md); the full
  reference is `docs/en/manifest.md`. Service template:
  [assets/manifest.json.in](assets/manifest.json.in); layout page:
  [assets/page.json](assets/page.json).
- Pages, methods, controllers, settings, data, logging:
  [references/runtime.md](references/runtime.md) and `docs/en/runtime.md`.
- Makefile, CMake, recipe, staged install:
  [references/packaging.md](references/packaging.md).

## Rules

- Command methods read the request JSON from stdin, print exactly one JSON
  value on stdout, and on failure write the message to stderr and exit
  non-zero; their stderr is not journaled. Secrets arrive only on stdin.
- Write only below `$ONEKVM_EXTENSION_DATA`; the installed version
  directory is read-only. Read settings from
  `$ONEKVM_EXTENSION_CONFIG/config.json`.
- The `resource_limits` that `new` writes are for development. When the
  feature works, measure with `onekvm-ext usage` and set the limits it
  suggests (see the `onekvm-extension-debug` skill).
- Declare the fewest permissions and capabilities that work. Never put
  secrets in arguments, stdout or logs.
- Provide `default`, `zh` and `zh-TW` text in the manifest, settings, page and
  screen App. Vue pages use `window.OneKVMPluginUI.v1` and do not bundle Vue
  or Naive UI.
- Payload installation belongs in the repository's install target, not in
  `do_install`. Keep the version while developing: `deploy` replaces the
  installed package and the browser rechecks page files on every load. Raise
  `VERSION` (and rename the recipe on the full path) for each release.
- Keep the MIT license of the template unless the author chooses another;
  then update `LICENSE` and `LIC_FILES_CHKSUM` together.

## Validate

```sh
tools/onekvm-ext check <extension dir> [--arch aarch64]
python3 skills/onekvm-extension-create/scripts/validate_manifest.py \
  <dir>/manifest.json.in --version 0.1.0 --arch aarch64 [--payload-root <staged root>]
```

`--payload-root` checks a staged install (for example
`make -C <dir> install DESTDIR=/tmp/stage PREFIX=/ext VERSION=0.1.0 ARCH=aarch64`,
then `--payload-root /tmp/stage/ext`). With a screen App, pass
`SCREEN_APP_DIR=<built bundle>` or check the recipe's `image/` directory after
an OE build instead. The extension host and the distro's
`onekvm-extension` QA are authoritative; the validator mirrors them. Run the
validator tests after changing it:
`cd skills/onekvm-extension-create/scripts && python3 -m unittest discover -s . -p 'test_*.py'`.
