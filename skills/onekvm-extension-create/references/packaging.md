# Build, packaging, and validation

## Repository ownership

The extension repository owns compilation, generated `manifest.json`, and the
complete installed payload. Put install rules in its Makefile or CMake project.
The OpenEmbedded recipe supplies version, architecture, destination root, and
dependencies, then invokes that install target.

Put the component layer at `oe-recipes/` with `conf/layer.conf` and
`recipes-onekvm/<id>/`. Keep `BBFILE_COLLECTIONS` unique per extension
(`onekvm-extension-<id>`). A developer's own repository is listed in the
Git-ignored `onekvm-distro/kas/components-local.lock` (`tools/onekvm-ext
register`); published OneKVM extensions are in `kas/components-extensions.lock`.
Both record the layer path `oe-recipes`.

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
do_compile() {
    oe_runmake -C ${S} BUILD_DIR=${B}/build
}

do_install() {
    oe_runmake -C ${S} install BUILD_DIR=${B}/build \
        DESTDIR=${D} PREFIX=${ONEKVM_EXTENSION_ROOT} \
        VERSION=${PV} ARCH=${TARGET_ARCH}
}
```

Keep `-C ${S}`: working-tree (externalsrc) builds run in a separate `${B}`.

For CMake set `CMAKE_INSTALL_PREFIX=${ONEKVM_EXTENSION_ROOT}` and pass the
cached version/architecture variables. Build with the recipe's `CC` and `CXX`:
on NanoKVM they carry `-mno-fence-tso`, because the C906 traps on each
`fence.tso` (see `docs/en/runtime.md`). `tools/onekvm-ext new` writes a complete
recipe; the component lock supplies the source URL and commit.

Build npm or pnpm pages (Vite, Vue single-file components) in the recipe
instead of committing their output: `inherit onekvm-web`, call
`onekvm_web_build` at the start of `do_compile`, and point the install target
at `${ONEKVM_WEB_BUILD_DIR}/<output directory>`, for example with a `WEB_DIST`
make variable or a `ONEKVM_WEB_DIST_DIR` CMake cache entry. Commit the
lockfile and ignore the output. `ONEKVM_WEB_SCRIPT` names the package script,
`build:web` by default.

Extensions created by `tools/onekvm-ext new` are MIT licensed. Set
`LIC_FILES_CHKSUM` to the md5 of the repository's `LICENSE`;
`tools/onekvm-ext check` verifies it. Use another license only when the
author chooses one, and update both files.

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
9. Build the IPK through `onekvm-distro`; the `onekvm-extension` QA runs as part
   of `package_write_ipk`.

Run `tools/onekvm-ext check <dir> --package <extension.ipk>` to check the
standalone IPK's dependency names and maintainer scripts. The build checks the
resolved runtime dependencies, including dependencies inferred from shared
libraries. Extensions can depend on image packages such as `ca-certificates`,
`libmosquitto1` and `onekvm-samba-runtime`. Use an image that supplies them.

Raise the version for each release: `VERSION ?=` in the Makefile and the
recipe file name (`git mv`). Development builds keep it; page files are
rechecked on every load. Register the new commit in the
component lock for every pinned release build.
