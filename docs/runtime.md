# OneKVM Extension Development Guide

[简体中文](development.zh-CN.md)

## Recommended repository layout

```text
onekvm-extension-example/
├── CMakeLists.txt or Makefile
├── LICENSE
├── README.md
├── manifest.json.in
├── src/ or bin/
├── tests/
└── web/
```

Keep the repository responsible for compiling and installing its complete
payload. The distro recipe supplies `VERSION`, `ARCH`, `DESTDIR`, and the final
extension prefix.

## Select a runtime model

| Model | Use it when | Key manifest fields |
| --- | --- | --- |
| Static/HTML | Core only needs to serve packaged browser assets | `page`, optional `file` route, trivial health executable |
| Command method | UI/API needs a short-lived packaged CLI | `methods[].name`, `command`, `args`; optional `entrypoint` for a daemon |
| Legacy service | One long-running process can own its lifecycle | `entrypoint`, optional `settings_reload`, optional `lifecycle` |
| Controller | Settings or methods manage several named processes/actions | `controller`, `methods`, `services` |
| Protocol | A network protocol consumes OneKVM audio/video | `kind: protocol`, `network`, media capabilities |

Prefer a host-rendered `layout` page for ordinary settings. Use a Vue page only
when the UI needs richer state, validation, or public method calls. A command
method validates the `invoke()` request against its typed arguments, appends
them to the command in order, and returns the CLI's JSON stdout.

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
- `invoke(method, payload)`: call a declared controller method
- `registerSettings(adapter)`: integrate custom settings with host Save/Reset
- `saveSettings()`: request a settings save

Use `runtime.i18n.createMessages()` or `createTranslator()` and provide at least
English/default, Simplified Chinese, and Traditional Chinese catalogs. Keep all
text inside the extension; do not add extension strings to OneKVM UI.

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

Stdout and stderr go to the extension's systemd journal. To add a bounded,
attributed event to the OneKVM log page, call:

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

A Makefile install target follows the pattern:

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

CMake projects should expose cached version/architecture variables, use
`configure_file()`, and install every runtime asset. Avoid implementing the
payload layout directly in `do_install`; the recipe should call the project's
install target.

A typical recipe contains:

```bitbake
SUMMARY = "OneKVM example extension"
LICENSE = "GPL-3.0-only"
LIC_FILES_CHKSUM = "file://LICENSE;md5=1ebbd3e34237af26da5dc08a4e440464"

SRC_URI = "git://github.com/onekvm/onekvm-extension-example.git;protocol=https;branch=main"
SRCREV = "<pinned commit>"

inherit cmake pkgconfig onekvm-extension

ONEKVM_EXTENSION_ID = "example"
ONEKVM_EXTENSION_API_VERSION = "2"
ONEKVM_EXTENSION_MANIFEST_TEMPLATE = "${S}/manifest.json.in"

EXTRA_OECMAKE += " \
    -DCMAKE_INSTALL_PREFIX=${ONEKVM_EXTENSION_ROOT} \
    -DONEKVM_EXTENSION_VERSION=${PV} \
    -DONEKVM_EXTENSION_ARCH=${TARGET_ARCH} \
"
```

Use `oe_runmake install DESTDIR=${D} PREFIX=${ONEKVM_EXTENSION_ROOT}` for
Makefile-based projects.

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

Run `make ONEKVM_MACHINE=<machine> build extension <id>` as usual. Publish via
the project's signed feed with `make feed stage` and the existing feed release
operation. On a target image providing `onekvm-extension-runtime-image`,
install from Marketplace or run `onekvm-extension install <id>`. Older images
require a signed system update before the package can be installed. Small
hybrid IPKs can also be delivered in publisher-signed IPKS v2. Use the signed
feed for packages above the 32 MiB local upload limit. The SquashFS image may
be up to 240 MiB. Allow disk space for the download, installed package, and
rollback data during upgrades. See the [worked example](../examples/runtime-image/README.md).

## Test and release checklist

1. Run the manifest validator with a concrete architecture and version.
2. Build with warnings enabled and run unit/controller/UI syntax tests.
3. Stage the install tree and check that all referenced files exist and
   executables have the executable bit.
4. Verify `default`, `zh`, and `zh-TW` strings in manifest, service, settings,
   layout, and Vue catalogs.
5. Confirm the permission and capability lists are minimal.
6. Test enable, disable, config update, reconcile, health, and every method.
7. Bump the extension version when `web/` changes.
8. Update the OE recipe `SRCREV`, license checksum, and package revision/version
   as required.
9. Run the `onekvm-extension` OE QA and build the final IPK/IPKS artifact.
10. Commit or push only when the maintainer requests it.
