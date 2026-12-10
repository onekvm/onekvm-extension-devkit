# Runtime and UI contract

## Select a runtime model

- Use command methods when the page, the screen App or the API only needs
  short calls; no resident process, entrypoint or healthcheck is required.
- Use static HTML when Core only serves packaged browser assets.
- Use a host-rendered layout for ordinary settings forms.
- Use a legacy service for one process with simple lifecycle needs.
- Use a controller when settings or public methods coordinate named processes.
- Use `kind: protocol` only for a network protocol consuming OneKVM media.

Prefer the simpler model. Do not add a controller solely to render settings.

## Command methods

Each `methods[]` entry with `command` runs a packaged program per call. The
host validates the request against `args` (`string`, `integer`, `number`,
`boolean`; required before optional; `secret` only for strings), appends
non-secret values to `command` in declaration order, writes the full request
JSON to stdin and returns the single JSON value printed on stdout. Read stdin,
write errors to stderr and exit non-zero (the host returns that stderr as the
error; it is discarded on success and never reaches the journal), stay within
1 MiB in and out. Timeout defaults to 10 s, 1–30 s
when set. Set `writes_userdata: true` for methods that change the data
directory. Settings are in `$ONEKVM_EXTENSION_CONFIG/config.json`, writable
state below `$ONEKVM_EXTENSION_DATA`.

## UI renderers

HTML entrypoints live below `web/`. A layout page points to `web/page.json`,
whose sections reference names already declared in `settings_schema`.

Vue pages are plain scripts loaded by the host. Reuse
`window.OneKVMPluginUI.v1`, obtain Vue and Naive UI from `runtime.vue` and
`runtime.naive`, and register the manifest ID with UI `apiVersion: 1`. Do not
bundle a second Vue or Naive UI runtime in a Vue view. The page host supplies:

- reactive `extension` state and `getStatus()`;
- versioned `assetURL(path)`;
- `invoke(method, payload)` for declared methods;
- `registerSettings(adapter)` and `saveSettings()`.

Use `runtime.i18n.createMessages()` or `createTranslator()` with `default`,
`zh`, and `zh-TW` catalogs. Keep extension strings out of OneKVM UI core.

Web Components pages and tools use `renderer: "web-component"`. Register an
`HTMLElement`/`LitElement` constructor as `{apiVersion: 1, element: MyElement}`.
The host sets a framework-neutral `host` property before connection, dispatches
`onekvm-host-change` on state updates, and supports a native settings adapter
with booleans plus `update()`/`dispose()`. Bundle Lit into the entrypoint IIFE
when used; release subscriptions in `disconnectedCallback`.

## Console entry hook

Console-entry initialization uses `console: {entrypoint: "web/console.js"}` and
`runtime.console.register(id, {apiVersion: 1, onLoad(host) { ... }})`. It runs once
per console entry, independently of video readiness; refreshes do not rerun it.
Return a cleanup function and use `host.signal` for cancellation on navigation,
access loss, disable or upgrade. Async initialization can return cleanup later.
The script has the signed-in user's page access and is marked Risk in plugin
details. See `onekvm-ui/docs/extension-console-v1.md` for the complete contract.

For hook i18n, use `runtime.i18n.createTranslator` with `default` (English),
`zh`, and `zh-TW`; it understands host code `zh_tw`. Native/Lit views can observe
the document root's `lang` attribute and rerender when it changes. Disconnect
that observer in cleanup. Do not cache translated strings at module load.

## HTTP routes

Routes are mounted below the extension namespace:

- `auth: session` routes are protected by Core and exposed below
  `/api/plugins/<id>/`.
- `auth: passthrough` routes are exposed below `/plugins/<id>/`. Passthrough
  only forwards the `Authorization` header; the extension checks it. Core does
  not add a device session for `unix` or `http`.

Use `backend: file` only for packaged assets. Use proxy routes for a local
extension service. Avoid passthrough unless unauthenticated or self-authenticated
access is intentional.

## Controller protocol

A controller is short-lived. Read one JSON event from stdin, write exactly one
JSON plan to stdout, and write diagnostics to stderr. Handle `enable`,
`disable`, `config_changed`, and `reconcile` idempotently. An `invoke` event
also includes `method` and `request` and may return a `response`.

Return declarative actions such as `ensure`, `remove`, and `remove_all`; never
call systemd directly. `ensure` preserves an already-running named process. To
apply changed settings immediately, emit `remove` followed by `ensure`. Remove
all managed processes when the extension is disabled.

## Runtime files

- Read current settings from `$ONEKVM_EXTENSION_CONFIG/config.json`.
- Store durable writable state below `$ONEKVM_EXTENSION_DATA`.
- Create Unix sockets below `$ONEKVM_EXTENSION_SOCKET`.
- Treat the installed extension tree as read-only.

Settings updates replace `config.json` atomically. Watch the directory and
reopen the file after replacement rather than retaining its file descriptor.

Stdout and stderr of the main process and services enter the extension
journal; methods and the controller do not log there. The Core logging D-Bus
API may publish bounded attributed events. Never include credentials in arguments,
stdout, stderr, or Core log messages.
