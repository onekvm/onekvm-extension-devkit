# Build, packaging, and validation

## Repository ownership

The extension repository owns compilation, generated `manifest.json`, and the
complete installed payload. Put install rules in its Makefile or CMake project.
The OpenEmbedded recipe supplies version, architecture, destination root, and
dependencies, then invokes that install target.

Put the component layer at `oe-recipes/` with `conf/layer.conf` and
`recipes-onekvm/<id>/`. Keep `BBFILE_COLLECTIONS` unique per extension
(`onekvm-extension-<id>`). `onekvm-distro/kas/components.lock` records the
relative layer path `oe-recipes`.

Install the payload with this shape:

```text
<extension-root>/
├── manifest.json
├── bin/
└── web/
```

Use executable mode for commands and read-only data mode for manifests/assets.
Every manifest-referenced path must exist in the staged tree.

## Build systems

A Makefile should accept `DESTDIR`, `PREFIX`, `VERSION`, and `ARCH`; generate
the manifest from `manifest.json.in` during `install`. A CMake project should
expose cached extension version and architecture variables, use
`configure_file(... @ONLY)`, and install all runtime files.

Do not duplicate payload installation in recipe `do_install`. For Make use:

```bitbake
do_install() {
    oe_runmake install \
        DESTDIR=${D} \
        PREFIX=${ONEKVM_EXTENSION_ROOT} \
        VERSION=${PV} \
        ARCH=${TARGET_ARCH}
}
```

For CMake set `CMAKE_INSTALL_PREFIX=${ONEKVM_EXTENSION_ROOT}` and pass the
cached version/architecture variables. Build with the recipe's `CC` and `CXX`:
on NanoKVM they carry `-mno-fence-tso`, because the C906 traps on each
`fence.tso` (see the development guide). Start a new recipe from the bundled
`.bb.tmpl`, then pin `SRCREV`.

Build npm or pnpm pages (Vite, Vue single-file components) in the recipe
instead of committing their output: `inherit onekvm-web`, call
`onekvm_web_build` at the start of `do_compile`, and point the install target
at `${ONEKVM_WEB_BUILD_DIR}/<output directory>`, for example with a `WEB_DIST`
make variable or a `ONEKVM_WEB_DIST_DIR` CMake cache entry. Commit the
lockfile and ignore the output. `ONEKVM_WEB_SCRIPT` names the package script,
`build:web` by default.

Use `GPL-3.0-only` and the checksum
`1ebbd3e34237af26da5dc08a4e440464` for the standard project `LICENSE`.

## Verification

Run checks proportional to the extension:

1. Validate `manifest.json.in` with concrete `--version` and `--arch` values.
2. Build with compiler warnings enabled and run unit/controller tests.
3. Run JavaScript syntax checks for Vue pages.
4. Install into a temporary staging root.
5. Validate the generated manifest with `--payload-root` pointing at that
   extension root.
6. Confirm referenced commands are executable and assets are present.
7. Exercise enable, disable, config update, reconcile, health, and every
   declared method.
8. Confirm all user-facing text has `default`, `zh`, and `zh-TW` translations.
9. Run OpenEmbedded `onekvm-extension` QA and build the final IPK/IPKS.

Bump the extension release version whenever `web/` changes because versioned
asset URLs provide cache invalidation. Update recipe `SRCREV` for every pinned
source change. Commit or push only when the maintainer asks.
