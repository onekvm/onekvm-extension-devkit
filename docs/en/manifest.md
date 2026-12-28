# OneKVM extension manifest reference

English | [简体中文](../zh/manifest.md)

This reference covers API v2 manifests for extensions packaged with OneKVM. Put the generated `manifest.json` at the root of the installed extension.

## Versions and identity

- `manifest_version` selects the manifest format. Use `1`, or `2` with exactly one of the storage write permissions below. Omitted and `0` are accepted for legacy manifests.
- `api_version` selects the extension host API. Use integer `2` for new extensions.
- `version` selects the extension release and its versioned web assets. Use 1–64 characters matching `[0-9A-Za-z][0-9A-Za-z._+-]*`. Generate it with the package version, typically through `@VERSION@`.
- `architecture` must match the actual target architecture, typically generated through `@ARCH@`.
- `id` is stable, matches `[a-z0-9][a-z0-9-]{1,62}`, and is the suffix in `onekvm-extension-<id>`.
- Every `i18n` entry contains `name` (1–80 characters) and `description` (1–280 characters). Include `default` and add locales such as `zh` and `zh-TW`. The legacy top-level `name` is accepted as a string.
- Optional `author` is trimmed and at most 120 UTF-8 bytes. Optional `homepage` is an HTTP(S) URL without credentials.

## Minimal command extension

```json
{
  "manifest_version": 1,
  "id": "example-counter",
  "i18n": {
    "default": {"name": "Counter", "description": "Reads the current count."},
    "zh": {"name": "计数器", "description": "读取当前计数。"},
    "zh-TW": {"name": "計數器", "description": "讀取目前計數。"}
  },
  "version": "@VERSION@",
  "api_version": 2,
  "architecture": "@ARCH@",
  "kind": "service",
  "permissions": [],
  "capabilities": [],
  "settings_schema": {"type": "object", "additionalProperties": false, "properties": {}},
  "secret_fields": [],
  "methods": [{"name": "status", "command": ["bin/counter", "status"]}],
  "resource_limits": {"memory_max": "8M", "cpu_quota": "25%", "tasks_max": 8, "limit_nofile": 32}
}
```

## Top-level fields

The API v2 packaging checks reject unknown top-level fields.

| Field | Requirement and purpose |
| --- | --- |
| `id`, `version`, `api_version`, `architecture`, `kind`, `i18n` | Required identity and compatibility fields. |
| `manifest_version`, `name`, `author`, `homepage` | Optional format and identity fields. |
| `permissions`, `capabilities` | Required unique arrays. Use empty arrays when no access is needed. |
| `settings_schema`, `secret_fields` | Required settings declaration and secret pointers. |
| `entrypoint` | Package-relative service executable. May be omitted by command extensions, install-only environments and data-only contribution services. |
| `controller`, `stop_timeout_seconds` | Executable controller and optional graceful stop timeout. |
| `methods` | Array of public method declarations. A legacy object keyed by method name is also accepted. |
| `services`, `lifecycle` | Service catalog entries; `lifecycle` is accepted for old packages but not run. |
| `settings_reload`, `settings_output` | Live reload from rewritten settings and opt-in runtime setting output. |
| `socket_activation` | Host-managed TCP listener passed to a service. |
| `resource_limits`, `memory_budget`, `healthcheck` | Process limits, optional admission budget and optional readiness check. |
| `device_compatibility`, `device_variants` | Machine/variant allowlist or legacy variant allowlist. |
| `default_enabled`, `activation_conflicts` | Initial state and mutually exclusive extensions. |
| `kernel_modules` | Up to 16 unique lowercase module names using letters, digits, underscores or hyphens and starting with a letter or digit. |
| `runtime_identity`, `runtime_image` | Dedicated host-managed runtime user and optional generated runtime image. |
| `icon`, `page`, `toolbar`, `shell`, `console`, `toolbox` | Web UI integrations. |
| `routes`, `auth_provider` | Namespaced web routes and optional sign-in integration. |
| `video`, `directories` | Standard encoder configuration and published file libraries. |
| `extension_points`, `contributions` | Provider contracts and contributions to them. |

### Kinds

| Kind | Use |
| --- | --- |
| `service` | General-purpose daemon, controller, command, browser UI or static contribution. |
| `protocol` | Protocol server consuming OneKVM media. Requires `network` and a `video.*` or `audio.*` capability. Kernel modules, GPIO, device permissions other than `device-crypto`, `network-admin`, `opkg-admin`, `container-admin`, `host-root` and `host-unrestricted` are forbidden. |
| `network` | VPN, tunnel, mesh networking or DDNS. |
| `cloud-provider` | OneKVM cloud provider. Only one can be active at a time. |
| `environment` | Install-only tools and modules. May declare command methods. Omit `entrypoint`, `controller`, `socket_activation` and `services`, and leave `default_enabled` false. |

Use `device_compatibility: [{"machine":"machine-id","variants":["variant-id"]}]` to restrict a package to specific hardware. Omit `variants` to cover every variant of a machine. Machine IDs follow extension ID syntax. Variant IDs start with a lowercase letter or digit and can include `.`, `_` and `-`. Use either `device_compatibility` or legacy `device_variants`. A machine, variant or conflict ID can appear only once in its respective list.

`default_enabled` defaults to `false`. `activation_conflicts: [{"extension":"another-extension","machines":["machine-id"]}]` prevents concurrent activation. Omit `machines` to apply the conflict everywhere.

## Executables and public methods

### Command methods

A command-only extension can omit `entrypoint`, `controller` and `healthcheck`. Declare one public method per operation.

```json
{
  "name": "save",
  "command": ["bin/counter", "save"],
  "args": [
    {"name": "count", "type": "integer", "required": true},
    {"name": "token", "type": "string", "required": true, "secret": true},
    {"name": "note", "type": "string", "required": false}
  ],
  "timeout_seconds": 5,
  "available_when_disabled": false,
  "writes_userdata": true
}
```

Method and argument names match `[a-z][a-z0-9_]{0,62}` and are unique within their respective scopes. `command` is a non-empty array of strings with the packaged executable first. `args` defaults to an empty array. Each argument requires `name`, `type` (`string`, `integer`, `number` or `boolean`) and boolean `required`. Boolean `secret` defaults to false and is available for strings. Put required positional arguments before optional positional arguments.

The host validates the invoke request object, sends it as JSON on stdin, and appends the provided non-secret values to the static argument vector in declaration order. Supply optional positional arguments without gaps. Read secrets from stdin. Exit successfully and write one JSON object to stdout. The command host can also return other JSON values. Write diagnostics to stderr. Input and output are each limited to 1 MiB.

The default timeout is 10 seconds. Set `timeout_seconds` to 1–30 seconds for ordinary commands and the authentication cancel method. A command named in `auth_provider.method` may use 1–120 seconds. `available_when_disabled` permits invocation while the extension is disabled. Environment methods can run without an enabled service. Set `writes_userdata` for a method that changes persistent extension data. The host serializes the write against extension lifecycle changes and handles the required storage write window. This field is incompatible with `opkg-admin`.

| Environment variable | Value |
| --- | --- |
| `ONEKVM_EXTENSION_ID` | Extension ID. |
| `ONEKVM_EXTENSION_DATA` | Persistent private data directory. |
| `ONEKVM_EXTENSION_CONFIG` | Runtime configuration directory containing `config.json`. |
| `ONEKVM_EXTENSION_SOCKET` | Private runtime socket directory. |

The working directory is the installed extension root. Keep generated files in the data or runtime directory. [Command method protocol](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-command-method-v1.md)

### Service entrypoint and controller

A legacy service runs its packaged `entrypoint` as a daemon. `settings_reload: "watch"` rewrites `config.json` in place of restarting the process. Watch the file for atomic replacement. Old packages may declare `lifecycle.enable` and `lifecycle.disable` as non-empty command arrays. The package check requires the referenced programs, but the current host does not run them; do not use them in new extensions.

```json
{
  "entrypoint": "bin/counter",
  "controller": {
    "runtime": "executable",
    "entrypoint": "bin/counter",
    "arguments": ["--controller"],
    "timeout_seconds": 5
  },
  "stop_timeout_seconds": 15,
  "methods": [{"name": "status", "available_when_disabled": true}]
}
```

A controller reads one JSON event on stdin and emits one declarative plan on stdout. Events are `config_changed`, `enable`, `disable`, `reconcile` and `invoke`. Plans may include up to 32 `ensure`, `remove`, `remove_all` or `exec` actions and a JSON `response`. Make plans idempotent for retries. The controller timeout is 1–30 seconds. Use the controller timeout for all of its methods. Keep the top-level `entrypoint`, and omit legacy hooks and method `command` arrays. `stop_timeout_seconds` is optional, accepts 1–25 seconds, and requires an API v2 controller. The OE class adds the `onekvm-extension-graceful-stop` dependency. Include it when packaging with other tooling. [Controller protocol](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-controller-v1.md)

`services` accepts up to 16 entries. Each requires a unique method-style `id` and the same `i18n` structure as the extension. A controller service uses its `ensure` instance name as the ID. For a separately packaged systemd service, add `unit` with a name of the form `onekvm-<id>.service` or `onekvm-extension-<id>.service`. Both forms allow a hyphenated suffix before `.service`.

```json
{
  "id": "worker",
  "unit": "onekvm-example-counter-worker.service",
  "i18n": {"default": {"name": "Worker", "description": "Runs background jobs."}}
}
```

### TCP sockets and ports

`socket_activation: {"address_setting":"bind_address","port_setting":"port"}` requires an `entrypoint`, `network` permission and restart-based settings reload. Omit `controller`. The address setting must be a declared string containing an IPv4 or IPv6 address, and the port setting must be a declared integer in 1–65535 at runtime. The host opens the listener and passes it as a systemd socket activation file descriptor.

Declare configurable ports in `settings_schema.properties`. A setting named `port` is checked by the host for conflicts with the device web service, other extension configurations and applicable active TCP listeners. Use a numeric range in the schema to constrain the setting itself. Proxy destination ports are declared individually in `routes`.

## Settings

`settings_schema` contains `"type": "object"`, `"additionalProperties": false`, a `properties` object and optional `required` names. Every required property has a default. Use method-style setting names and a `title` of 1–80 characters. Supported types are `string`, `integer`, `number` and `boolean`. The remaining property fields are optional.

| Field | Meaning |
| --- | --- |
| `format` | Empty or `password`, `address`, `network-address` or `path`. |
| `default`, `enum` | Type-correct default and optional non-empty unique choices. A default must appear in the choices if declared. |
| `minimum`, `maximum` | Numeric bounds. |
| `maxLength` | String length limit from 1 to 4096 UTF-8 bytes. |
| `readOnly` | Boolean. Keeps a setting fixed at its manifest default. |
| `i18n` | Localized titles. `default` must exactly match `title`. |
| `enabled_when`, `required_when` | A `{"field":"mode","equals":"custom"}` condition. Reference another declared setting using a value of its type. |

The conventional `service_enabled` boolean controls whether the enabled package runs its service. `secret_fields` is a unique array of top-level JSON pointers such as `"/password"`. Each points to a `string` property with `"format": "password"`. The host redacts those fields from normal settings responses. Keep credentials out of defaults.

`settings_reload: "watch"` is for a legacy service watching its runtime configuration. `settings_output: "runtime"` requires `storage-transaction-write` and enables the storage protocol's runtime setting output. [Storage write protocol](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-storage-write-v1.md)

## Permissions and capabilities

`permissions` controls the sandbox. Request the smallest set that covers the extension's operations.

| Permission | Access |
| --- | --- |
| `network` | IPv4 and IPv6 connections to other hosts. Without it the extension sees only its own loopback interface. |
| `network-info` | Together with `network`: read interfaces, addresses and routes, as `ip addr` and `ip route` do. Declare `"permissions": ["network", "network-info"]`; alone it grants nothing. |
| `network-admin` | Together with `network`: change network settings. |
| `opkg-admin` | Package and feed administration. |
| `container-admin` | Container engine administration. |
| `host-root`, `host-unrestricted` | Root identity in the sandbox, or full host access without the extension sandbox and its resource limits. |
| `device-crypto`, `device-video`, `device-kvm`, `device-hid`, `device-i2c`, `device-fb`, `gpio` | The corresponding directly exposed device interfaces. |
| `npu`, `npu-models` | NPU inference service, or write access to its model library. |
| `storage-continuous-write` | Keep system storage writable while enabled through the final save on disable. |
| `storage-transaction-write` | Allow an enabled extension to temporarily make storage writable for a save. |

Use exactly one storage write permission with manifest version 2. The OE class adds the matching `onekvm-extension-storage-continuous-write` or `onekvm-extension-storage-transaction-write` dependency. Include that dependency in packages built with other tooling. [Storage write protocol](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-storage-write-v1.md)

`capabilities` grants access to OneKVM APIs. Accepted values are `crypto`, `extensions.contributions`, `system.status`, `video.encoded`, `video.mjpeg`, `video.encode`, `video.configure`, `video.ocr`, `video.webrtc`, `video.edid.read`, `video.edid.write`, `audio.encoded`, `camera.h264`, `hid`, `power` and `auth`. `extensions.contributions` gives providers access to contributions for their declared points. The `crypto` capability uses the OneKVM crypto service.

To use independent encoder settings, declare `"video": {"settings":"all","mode_select":["h264","h265"]}` with a video capability. The unique codec list drawn from `h264`, `h265` and `mjpeg` must exactly match the `enum` of the string `codec` setting.

## Resource limits, health and runtime

`resource_limits` requires `memory_max` (a positive size with suffix `K`, `M` or `G`), `cpu_quota` (1%–999%), `tasks_max` (1–4096), and `limit_nofile` (1–1,048,576). Every unit the host starts for the extension gets these limits: the main process, services, and the helper that runs methods and the controller. New extensions start with development limits (`32M`, `100%`, 32 tasks, 64 files); before a release, measure the extension with `onekvm-ext usage` and set the limits it suggests ([Set resource limits](debugging.md#set-resource-limits)). Below about 20% `cpu_quota`, a method that runs a few programs answers noticeably slower. For `host-unrestricted` use empty strings for memory and CPU and integer zeros for both counts. Optional `memory_budget` is a positive `K`, `M` or `G` admission budget whose byte value fits in an unsigned 64-bit integer.

`healthcheck` is optional. To run a readiness check, use `{"type":"exec","command":["bin/counter","--health"],"timeout_seconds":5}`. Its command is packaged and executable, with a timeout of 1–30 seconds. A zero exit status indicates success.

A static contribution service may omit `entrypoint`, `resource_limits` and `healthcheck` when it declares at least one contribution, all without `method`, and has no process, sandbox access, runtime identity or image, backend hooks or web integrations. A browser-only `service` may omit `resource_limits` and `healthcheck` when it locks `service_enabled` to read-only `false`, contributes `page`, `toolbar`, `toolbox`, `shell` or `console`, and has no permissions, capabilities, modules, methods, controller, services, hooks, routes, socket activation, settings reload/output, video, authentication provider or directories. Use a packaged no-op `entrypoint` for a browser-only `service`.

`runtime_identity: "dedicated"` gives a host-managed, unprivileged API v2 extension its own user and group. Include `onekvm-extension-dedicated-account`. A command-only extension can list a separately packaged systemd unit that manages its own account. Include `onekvm-extension-dedicated-ipc` if the extension lists such a unit or declares Unix routes. `runtime_image` is generated by the OE runtime image class as `{"path":"runtime/<id>.raw","sha256":"<lowercase SHA-256>"}`. It requires a host-managed sandboxed executable and excludes services with their own `unit`. Both declarations exclude `host-root`, `host-unrestricted` and `container-admin`. [Runtime identity](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-runtime-identity.md) · [Runtime images](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-runtime-image-v1.md)

## Web UI and routes

`icon` and `page.icon` use either `{"source":"lucide","name":"calculator"}` or `{"source":"custom","path":"web/icon.svg"}`. Custom SVG, PNG or WebP files go below `web/`, with a 16 KiB size limit and a 128 × 128 pixel limit for PNG/WebP.

Declare a settings page with `"page": {"title":"Counter","renderer":"vue","entrypoint":"web/page.js"}` and an optional `icon`. A page title is 1–80 characters.

| Renderer | Package entrypoint |
| --- | --- |
| `html` (default) | `web/*.html` for an isolated document. |
| `layout` | `web/*.json` for a host-rendered form. Use version 1, 1–2 columns, 1–32 sections and at most 64 unique settings per section. Sections declare `title`, `i18n`, `columns` and `settings`. Localize every displayed setting and section title. The layout file is limited to 64 KiB. |
| `vue` | `web/*.js`. Use host-provided Vue, Naive UI and i18n. Call `window.OneKVMPluginUI.v1.register(id, {apiVersion: 1, component})` with the manifest ID. |
| `web-component` | `web/*.js`. Use the same registration with `element` set to an `HTMLElement` or `LitElement` constructor. |

`toolbar`, `shell` and `console` each take `{"entrypoint":"web/<name>.js"}`. Use `OneKVMPluginUI.v1.toolbar.register` for a console toolbar item, `OneKVMPluginUI.v1.shell.register` for scoped browser-side methods, and `OneKVMPluginUI.v1.console.register` for a signed-in console load hook. Return cleanup from `onLoad` and use the supplied abort signal. `toolbox.items` provides up to 16 drawer or window tools. Each item has an ID, title, presentation and a Vue or Web Component `view`. Optional fields include subtitle, localized labels, icon, order, `layout` and size. [Toolbox contract](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-toolbox-v1.md)

`routes` accepts up to 16 entries. Each requires `path`, `backend` and `auth`. For example, use `{"path":"api","backend":"unix","socket":"rpc.sock","auth":"session"}`. Paths are lowercase relative segments (letters, digits, `.`, `_` or `-` after the first letter or digit), up to 128 characters total and 63 per segment. An empty path matches the namespace root. Paths cannot contain `..` or overlap another route.

| Backend | Required fields and effect |
| --- | --- |
| `file` | Serves `GET`/`HEAD` from the active version's `web/` directory. Omit `socket` and `port`. |
| `unix` | Requires a single `socket` filename under `ONEKVM_EXTENSION_SOCKET`. Omit `port`. |
| `http` | Requires `network` and a loopback destination `port` from 1024 to 65535. Omit `socket`. |

| Auth | URL and behavior |
| --- | --- |
| `session` | `/api/plugins/<id>/…`. Requires the OneKVM session. |
| `passthrough` | `/plugins/<id>/…`. Unix/HTTP proxies pass `Authorization` to the extension, which authenticates the caller. For a file route, OneKVM still requires a device session. |
| `public` | `/plugins/<id>/…`. Available without a OneKVM session. Expose only endpoints intended for unauthenticated access. |

`auth_provider` names a declared `method` and optionally a declared `cancel_method`. Optional `login` and `enroll` specify packaged `web/*.js` modules for those flows. [Authentication provider protocol](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-auth-v1.md)

## File libraries

`directories` publishes up to eight entries for OneKVM content consumers. Each has a unique `id`, a `kind` such as `edid`, a relative `path` and a `location` of `package` or `data`. `package` is relative to the installed extension root. `data` is relative to `ONEKVM_EXTENSION_DATA`. Only a data directory may set `writable: true`. Optional `name` is a display label. Optional `role` narrows the type (for example `preset`).

## Extension points and contributions

An `extension_points` entry declares `id` and `version`, with optional `aliases`. For example, `{"id":"extend.mcp","version":1,"aliases":["mcp.tool"]}`. A point name contains two lowercase ID segments separated by a dot. Active providers must have unique primary and alias names.

A `contributions` entry declares `point`, local `id`, `version`, optional `data` and optional declared public `method`. ID segments and local IDs accept 1–63 lowercase letters, digits or hyphens and start with a letter or digit. Versions are positive 32-bit unsigned integers and must match the provider's active point. Local IDs must be unique per point. `data` is provider-defined JSON limited to 16 KiB encoded in UTF-8. The host namespaces items as `<contributor-id>/<id>` and resolves contributions from enabled extensions. Providers define data contracts for their own points, including `extend.mcp`, `extend.mqtt` and screen display points. [Extension registry](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-points.md)

### Access checks for a service

A plugin with a layout page can declare one `{"point":"web.service-access","id":"network","version":1}` entry in `contributions`. With this ID, install the following file as `web/network.json`. The ID names the file. The UI reads the same rules when saving settings, enabling a plugin and starting or restarting its service.

```json
{
  "address": "bind",
  "authentication": "verify",
  "password": "phrase",
  "minimumBytes": 8,
  "remote": ["broker", "cloud"],
  "requireAuthentication": {"default": "Enable authentication for remote access."},
  "requirePassword": {"default": "Enter a password of 8–64 bytes."}
}
```

Include the writable boolean `service_enabled` and all referenced settings in the layout. In this example, `bind` is a `network-address` string and `verify` is a separate boolean. Declare `phrase` as a `password` string with `maxLength: 64` and add `/phrase` to `secret_fields`. Lengths count UTF-8 bytes. The optional `remote` list names extra routes. A true boolean or nonblank string counts as remote even on a loopback address. Only a direct loopback listener with no remote routes can run without authentication.

Use a nonempty `default` and translations of up to 512 UTF-16 code units each. An optional `addressNotice` uses the same format and appears under a non-loopback address. Run `onekvm-ext check` with `--payload-root` to check the installed file and references. Always enforce the same rules in the service before listening, including when started outside the browser.

### Screen display App

The screen display provider accepts `screen-display.app` version 1. This example grants the App access to its own extension's declared `status` method and configuration.

```json
{
  "methods": [{"name": "status", "command": ["bin/counter", "status"]}],
  "contributions": [{
    "point": "screen-display.app",
    "id": "main",
    "version": 1,
    "data": {
      "title": "Counter",
      "i18n": {"zh": "计数器", "zh-TW": "計數器"},
      "icon": "icon.bin",
      "bundle": "screen-app",
      "controls": ["touch", "rotary"],
      "runtime": "pocketjs-vue-vapor",
      "bridge_version": 2,
      "required_features": ["rpc", "configure", "state-events"],
      "permissions": {"rpc": [{"methods": ["status"], "configure": true}]},
      "order": 40
    }
  }]
}
```

- `bundle` is relative to the installed extension root and contains `main.vue-vapor.js` and `main.vue-vapor.pak`. Include localized title glyphs in the PAK.
- `title` is the fallback label. `i18n` can map a locale to a string or `{"title":"…"}`. `zh-TW` and `zh_tw` refer to the same locale.
- `icon` is a bundle-relative ICO1 `.bin` image or one of `settings.png`, `stream.png`, `stick.png`, `power.png` and `hdmi.png`. ICO1 images use power-of-two dimensions up to 256 × 256. Apps require an image.
- `controls` can list `touch` and `rotary`. `order` is a signed 32-bit launcher order and defaults to 50.
- `runtime` defaults to `pocketjs-vue-vapor`. `bridge_version` defaults to 1 and supports 1 or 2. Supported `required_features` values include `rpc`, `configure`, `icons`, `launcher-fonts`, `state-events`, `qr-code` and `screen-surfaces-v1`.
- `permissions.rpc` is an array of grants. Omit `extension` to grant access to the same extension. Use `methods` for callable methods and `configure: true` for settings writes. A grant for a different extension also requires `opkg-admin` on the contributor.
- `screen-display.home` and bundled `screen-display.widget` use the same executable format with bridge 2 and `screen-surfaces-v1`. A widget without a bundle uses declarative preview metadata and may reference a method. `screen-display.face` declares clock appearance and layout metadata. Use distinct local IDs across executable screen roles. [Screen provider contracts](https://github.com/onekvm/onekvm-screen-display/blob/main/docs/extension-points.md)

## Before packaging

Match the package ID, version, architecture and API version to the generated manifest. Use safe package-relative paths. Install commands as regular files with the owner execute bit, keep symlinks within the installed extension root, and omit package maintenance scripts. Validate the generated manifest and staged payload with `validate_manifest.py <manifest> --payload-root <dir>`. Use gzip-compressed extension IPKs. Multi-package uploads use the IPKS format with a closed dependency graph rooted at the extension package. The recipe still checks package metadata and dependencies. [Extension packages](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/ipks-v1.md)
