# Extension runtime

English | [简体中文](../zh/runtime.md)

## Repository layout

`onekvm-ext new` creates this layout:

```text
onekvm-extension-<id>/
├── LICENSE
├── README.md
├── Makefile            build and install rules (or CMakeLists.txt)
├── manifest.json.in    manifest with @VERSION@ and @ARCH@
├── bin/ or src/        command methods and services
├── web/                page assets
├── screen-app/         optional screen App
└── oe-recipes/         OpenEmbedded layer with the recipe
```

The repository compiles and installs its complete payload. The recipe passes
`VERSION`, `ARCH`, `DESTDIR` and the installation prefix
`/data/onekvm/apps/<id>/<version>` to its install target.

## Select a runtime model

| Model | Use it when | Key manifest fields |
| --- | --- | --- |
| Static/HTML | Core only needs to serve packaged browser assets | `page`, optional `file` route, trivial health executable |
| Command method | UI/API needs a short-lived packaged CLI | `methods[].name`, `command`, `args`; optional `entrypoint` for a daemon |
| Legacy service | One long-running process can own its lifecycle | `entrypoint`, optional `settings_reload`, optional `lifecycle` |
| Controller | Settings or methods manage several named processes/actions | `controller`, `methods`, `services` |
| Protocol | A network protocol consumes OneKVM audio/video | `kind: protocol`, `network`, media capabilities |

Prefer a host-rendered `layout` page for ordinary settings. Use a Vue page only
when the UI needs richer state, validation, or method calls.

## Command methods

A command method runs a packaged program for each call and needs no resident
process. The extension can be enabled with no `entrypoint`, `controller` or
`healthcheck` at all.

```json
"methods": [
  {"name": "status", "command": ["bin/weather", "status"]},
  {
    "name": "set_city",
    "command": ["bin/weather", "set-city"],
    "args": [
      {"name": "city", "type": "string", "required": true},
      {"name": "api_key", "type": "string", "required": false, "secret": true}
    ],
    "timeout_seconds": 15,
    "writes_userdata": true
  }
]
```

For each call the host:

1. Rejects unknown, missing or wrongly typed request fields. Types are
   `string`, `integer`, `number` and `boolean`; required arguments come first.
2. Appends the non-secret argument values to `command` in declaration order.
   Secret values are never put on the command line.
3. Runs the program in the extension's sandbox with the full request JSON on
   stdin, and returns the one JSON value the program prints on stdout.

Read stdin even if you do not need it. Write diagnostics to stderr. Input and
output are limited to 1 MiB each. The default timeout is 10 s; set
`timeout_seconds` between 1 and 30. Set `writes_userdata` when the method
changes files in the data directory, so the host serializes it with package
changes. Methods are rejected while the extension is disabled unless
`available_when_disabled` is true. The protocol is specified in
[extension-command-method-v1](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-command-method-v1.md).

## Page renderers

### HTML

The host loads one packaged `.html` file under `web/`. Use a separate `file`
route only when users also need a standalone URL. Choose `auth: session` for
Core session protection. `passthrough` only forwards the `Authorization`
header; the extension checks it.

### Layout

The host creates a form directly from `settings_schema` and `web/page.json`.
This is the smallest and most consistent option. A layout document contains
version, column count, and localized sections listing setting names.

### Vue

Do not bundle Vue or Naive UI. Register a component using the host runtime:

```js
(() => {
  const runtime = window.OneKVMPluginUI.v1
  const { defineComponent, h } = runtime.vue

  const Page = defineComponent({
    props: { host: { type: Object, required: true } },
    setup(props) {
      return () => h('p', `Extension: ${props.host.extension.value.id}`)
    },
  })

  runtime.register('example-service', {
    apiVersion: 1,
    component: Page,
  })
})()
```

The page host supplies:

- `extension`: reactive extension status and settings
- `getStatus()`: current OneKVM status
- `assetURL(path)`: URL for a versioned packaged asset
- `invoke(method, payload)`: call a declared method
- `registerSettings(adapter)`: integrate custom settings with the host **Save** and **Reload** buttons
- `saveSettings()`: request a settings save

Use `runtime.i18n.createMessages()` or `createTranslator()` and provide at least
English/default, Simplified Chinese, and Traditional Chinese catalogs. Keep all
text inside the extension; do not add extension strings to OneKVM UI.

### Vue single-file components

`onekvm-ext new --vite` writes the page as `.vue` files in `web/src/` and a
`vite.config.js` that builds them into one script, `web/dist/page.js`. The
script imports `vue` and `naive-ui` from the web UI
(`OneKVMPluginUI.v1.vue` and `OneKVMPluginUI.v1.naive`) instead of bundling
them.

- The web UI lends pages a fixed set of Vue functions, listed in
  `vite.config.js`. The build stops when a compiled page needs another one,
  for example `vShow` for `v-show`: use `v-if` instead. `<slot>` in your own
  components needs `renderSlot`: pass the content as props.
- Naive UI is available in full.
- Put styles in `web/src/page.css`. `main.js` passes them to `register`, and
  they apply to the whole web UI while the page is open, so keep the
  `ext-<id>-` class prefix. `<style>` blocks in `.vue` files are not loaded
  and stop the build.
- Commit `pnpm-lock.yaml`. Both `pnpm install --frozen-lockfile` and the OE
  recipe install the locked versions.

[`examples/system-info`](../../examples/system-info) is a complete page with
two components, a method called on a timer and a setting.

## Controller workflow

Controller processes are short-lived. Read exactly one event from stdin,
produce exactly one JSON plan on stdout, and send diagnostics to stderr.

Events always include:

```json
{
  "api_version": 1,
  "event": "config_changed",
  "extension_id": "example-service",
  "revision": 3,
  "enabled": true,
  "settings": {},
  "reason": "configure",
  "changed_keys": ["message"]
}
```

For `invoke`, `method` and `request` are also present. For reconciliation,
`core_generation` may be present.

Return declarative actions rather than invoking systemd:

```json
{
  "actions": [
    {"type": "remove", "name": "worker"},
    {
      "type": "ensure",
      "name": "worker",
      "command": ["bin/onekvm-example-service", "--run"],
      "restart": "on-failure"
    }
  ],
  "response": {"ok": true}
}
```

An `ensure` action leaves an already-running instance intact. When settings
must take effect immediately, emit `remove` followed by `ensure`, as the
controller example does. Handle `enable`, `disable`, `config_changed`, and
`reconcile` idempotently; remove all managed instances when disabled.

## Configuration and state

- Read settings from `$ONEKVM_EXTENSION_CONFIG/config.json`.
- Store durable state below `$ONEKVM_EXTENSION_DATA`.
- Create Unix sockets below `$ONEKVM_EXTENSION_SOCKET`.
- Treat the installed extension root as read-only.
- Never put tokens or passwords in command arguments, stdout, or logs.

Settings writes are atomic. A process that watches configuration should watch
the directory and reopen `config.json` after replacement rather than holding
one file descriptor forever.

## Logging

Stdout and stderr of the main process and of services go to the extension's
systemd journal (`onekvm-ext logs`). Methods and the controller are different:
their stdout is the result, and their stderr is returned as the error message
when they exit with a non-zero status (`onekvm-ext invoke` prints it); after a
successful run or a timeout it is discarded. To add a bounded, attributed
event to the OneKVM log page, call:

```sh
busctl call org.onekvm.Core1 \
  /org/onekvm/Core1/Logging \
  org.onekvm.Core1.Logging Log ss \
  info "worker initialized"
```

Valid levels are `trace`, `debug`, `info`, `warn`, and `error`. Messages contain
1–4096 bytes and no NUL. Core derives the extension ID from the sender cgroup;
do not include it as an argument. Never log secrets.

## Build and install

The recipe calls the repository's build system; payload rules live in the
repository, not in `do_install`. A Makefile install target follows the pattern:

```make
PREFIX ?= /usr/local
DESTDIR ?=
VERSION ?= 0.0.0-dev
ARCH ?= unknown

install:
	install -Dm0755 build/example $(DESTDIR)$(PREFIX)/bin/example
	install -Dm0644 web/page.js $(DESTDIR)$(PREFIX)/web/page.js
	install -d $(DESTDIR)$(PREFIX)
	sed -e 's/@VERSION@/$(VERSION)/g' -e 's/@ARCH@/$(ARCH)/g' \
		manifest.json.in >$(DESTDIR)$(PREFIX)/manifest.json
```

The recipe that `onekvm-ext new` writes:

```bitbake
SUMMARY = "Weather OneKVM extension"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://LICENSE;md5=<md5 of LICENSE>"

ONEKVM_COMPONENT_GIT_URI ??= "git://github.com/<account>/onekvm-extension-weather.git;protocol=https;branch=main"
ONEKVM_COMPONENT_SRCREV ??= ""
SRC_URI = "${ONEKVM_COMPONENT_GIT_URI}"
SRCREV = "${ONEKVM_COMPONENT_SRCREV}"

inherit onekvm-extension onekvm-screen-app

ONEKVM_EXTENSION_ID = "weather"
ONEKVM_EXTENSION_API_VERSION = "2"

do_configure[noexec] = "1"

do_compile() {
    oe_runmake -C ${S} BUILD_DIR=${B}/build
}

do_install() {
    oe_runmake -C ${S} install BUILD_DIR=${B}/build \
        DESTDIR=${D} PREFIX=${ONEKVM_EXTENSION_ROOT} \
        VERSION=${PV} ARCH=${TARGET_ARCH}
}
```

The component lock sets the source URL and commit; working-tree builds use
the checkout directly. Drop `onekvm-screen-app` when there is no screen App.

For CMake, `inherit cmake`, remove `do_configure[noexec]` and the
`do_compile`/`do_install` functions above, and pass the prefix and version:

```bitbake
EXTRA_OECMAKE += " \
    -DCMAKE_INSTALL_PREFIX=${ONEKVM_EXTENSION_ROOT} \
    -DONEKVM_EXTENSION_VERSION=${PV} \
    -DONEKVM_EXTENSION_ARCH=${TARGET_ARCH} \
"
```

and use `configure_file(... @ONLY)` for the manifest. Rust (`inherit cargo`),
Go and other OE classes work the same way: build with the recipe's toolchain
and install below `${ONEKVM_EXTENSION_ROOT}`.

Build pages with pnpm (Vite, Vue single-file components) in the recipe
instead of committing their output: `inherit onekvm-web`, call
`onekvm_web_build` at the start of `do_compile`, and point the install target
at `${ONEKVM_WEB_BUILD_DIR}/<output directory>`. Commit the lockfile and
ignore the output. `ONEKVM_WEB_SCRIPT` names the package script, `build:web`
by default.

The `onekvm-extension` class packages everything below the extension root,
builds a gzip IPK named `onekvm-extension-<id>`, and runs the extension QA:
the manifest is validated and every file it references must exist.

### NanoKVM native code

The NanoKVM C906 core has no `fence.tso` instruction. GCC emits it for every
acquire-release fence, including the one libstdc++ inlines where a
`shared_ptr` drops its last reference. Compile C and C++ code for NanoKVM
with `-mno-fence-tso`, which emits `fence rw,rw` instead. OE recipes get the
flag from the NanoKVM machine tune in `CC` and `CXX`: let the build system use
the compilers the recipe passes rather than its own. A toolchain outside OE
must add the flag itself.

Each remaining `fence.tso` traps into firmware every time it runs. Current
NanoKVM firmware emulates it in about 330 ns, against about 1 ns for
`fence rw,rw`; devices still on the vendor firmware kill the process with
`SIGILL`. Rust (LLVM) emits it for acquire-release fences and has no option
against it. The NanoKVM build prints a `fence-tso` QA warning with the
package, file and number of instructions.

## Read-only runtime image packaging

For an API v2 extension, add `onekvm-extension-runtime-image` after
`onekvm-extension` in the recipe's `inherit` line. Keep the source manifest,
web assets, and executable launchers referenced by the manifest in the normal
`${D}${ONEKVM_EXTENSION_ROOT}` install tree. In the same install target, stage
private programs, libraries, and data below
`${ONEKVM_EXTENSION_RUNTIME_IMAGE_ROOT}${ONEKVM_EXTENSION_RUNTIME_PREFIX}` in
`bin/`, `lib/`, and `share/`. Use ordinary files and readable, traversable
directories. Keep app state in the extension's data directory and declare
shared system dependencies as usual. Declare shared libraries needed by ELF
files in the image explicitly in `RDEPENDS` because OE inspects the outer IPK.

Use absolute paths below `/usr/lib/onekvm/extensions/<id>/` in the launchers.
For private shared libraries, use an application-specific lookup path such as
`$ORIGIN/../lib`. Managed extension processes see the read-only runtime tree
while they run. The build generates `runtime/<id>.raw` and its SHA-256 in the
packaged `manifest.json`. Leave `runtime_image` out of the source manifest.
Build with the same target and system version that will install the package.

Run `make ONEKVM_MACHINE=<machine> build extension <key>` as usual. On a
target image providing `onekvm-extension-runtime-image`, install from a
signed package source; the device refuses runtime images from
`onekvm-ext deploy` and from unsigned uploads. Packages above the 32 MiB local
upload limit also need a package source. The SquashFS image
may be up to 240 MiB. Allow disk space for the download, installed package,
and rollback data during upgrades. See the
[worked example](../../examples/runtime-image/README.md) and [Release](release.md).

## Test and release checklist

1. Run `tools/onekvm-ext check` (manifest, screen App logo and titles, license checksum),
   and the validator with `--payload-root` on a staged install.
2. Build with warnings enabled and run unit/controller/UI syntax tests.
3. Stage the install tree and check that all referenced files exist and
   executables have the executable bit.
4. Verify `default`, `zh`, and `zh-TW` strings in manifest, service, settings,
   layout, and Vue catalogs.
5. Confirm the permission and capability lists are minimal.
6. Test enable, disable, config update, reconcile, health, and every method.
7. Set `resource_limits` from `onekvm-ext usage` ([Set resource limits](debugging.md#set-resource-limits)).
8. Raise `VERSION` in the Makefile for the release (see [Release](release.md#versions)).
9. Update the license checksum and the recipe version, and register the
   release commit in the component lock.
10. Build the pinned release IPK; the `onekvm-extension` QA runs as part of it.
