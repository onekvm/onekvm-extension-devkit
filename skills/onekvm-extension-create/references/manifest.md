# Manifest contract

Read [the manifest reference](../../../docs/en/manifest.md) for full field tables and examples.

## Identity and required fields

- Use `manifest_version: 1` or `2` with exactly one storage write permission. Legacy manifests can omit it or use `0`.
- Use `api_version: 2`. Render `version` from `@VERSION@` and `architecture` from `@ARCH@`.
- Use a stable `id` matching `[a-z0-9][a-z0-9-]{1,62}` and package name `onekvm-extension-<id>`.
- Provide `i18n.default` with `name` (1–80 characters) and `description` (1–280 characters). Localize with `zh` and `zh-TW` where applicable.
- Set `kind` to `service`, `protocol`, `network`, `cloud-provider` or `environment`.
- Declare `permissions`, `capabilities`, `settings_schema` and `secret_fields`, including empty arrays where applicable.
- Use safe relative paths from the installed extension root and owner-executable files for commands.

## Processes and methods

- Set `entrypoint` for a resident service. A legacy service may use `settings_reload: "watch"`. `lifecycle.enable`/`lifecycle.disable` are accepted for old packages but the host does not run them; do not add them.
- A `controller` requires `runtime: "executable"`, `entrypoint` and `timeout_seconds` (1–30). It accepts `arguments`. Keep the top-level `entrypoint` and omit legacy hooks and method commands. An optional `stop_timeout_seconds` (1–25) requires a controller. OE adds the `onekvm-extension-graceful-stop` dependency.
- Prefer a `methods` array. The legacy object keyed by method name is accepted. A command method runs a non-empty `command` vector. Names use `[a-z][a-z0-9_]{0,62}`.
- `args` items declare `name`, `type` (`string`, `integer`, `number`, `boolean`), boolean `required` and optional boolean `secret`. Only strings may be secret. Required positional arguments go first.
- The command receives a JSON request object on stdin and supplied non-secret values in argv. Write one JSON object to stdout and diagnostics to stderr.
- Default `timeout_seconds` is 10. Use 1–30 for ordinary commands and auth cancellation, or 1–120 for `auth_provider.method`.
- `available_when_disabled` permits calls while disabled. `writes_userdata` applies to command and controller methods and is incompatible with `opkg-admin`.
- Command-only extensions can omit `entrypoint`, `controller` and `healthcheck`. `environment` also omits `services` and `socket_activation` and leaves `default_enabled` false.
- `ONEKVM_EXTENSION_DATA`, `ONEKVM_EXTENSION_CONFIG` and `ONEKVM_EXTENSION_SOCKET` identify private persistent data, runtime configuration (with `config.json`) and runtime sockets.
- `services` accepts up to 16 unique `id` and `i18n` entries. Optional `unit` names a `onekvm-<id>[-suffix].service` or `onekvm-extension-<id>[-suffix].service`.
- `socket_activation` requires a `network` service entrypoint without a controller or `settings_reload: "watch"`. Set `address_setting` to a string setting and `port_setting` to an integer setting.

## Settings, permissions and resources

- Use `{"type":"object","additionalProperties":false,"properties":{}}`. Properties have `type` and `title`, and can declare `format`, `default`, `enum`, `minimum`, `maximum`, `maxLength`, `readOnly`, `i18n`, `enabled_when` and `required_when`.
- `settings_schema.required` names declared properties with defaults. Each `secret_fields` pointer names a top-level string property with `format: "password"`. `i18n.default` for a property equals its `title`.
- A configurable integer `port` setting participates in runtime TCP conflict checks. Use a numeric range to constrain the setting value.
- Permissions are `network`, `network-info`, `network-admin`, `opkg-admin`, `container-admin`, `host-root`, `host-unrestricted`, `device-crypto`, `device-video`, `device-kvm`, `device-hid`, `device-i2c`, `device-fb`, `gpio`, `npu`, `npu-models`, `storage-continuous-write` and `storage-transaction-write`.
- Capabilities are `crypto`, `extensions.contributions`, `system.status`, `video.encoded`, `video.mjpeg`, `video.encode`, `video.configure`, `video.ocr`, `video.webrtc`, `video.edid.read`, `video.edid.write`, `audio.encoded`, `camera.h264`, `hid`, `power` and `auth`.
- `protocol` requires `network` and a `video.*` or `audio.*` capability. Omit kernel modules, host and network administration, GPIO and device permissions other than `device-crypto`.
- `settings_output: "runtime"` requires `storage-transaction-write`. `runtime_identity: "dedicated"` and `runtime_image` require a host-managed sandboxed runtime. Add `onekvm-extension-dedicated-account` for a dedicated identity and `onekvm-extension-dedicated-ipc` when using Unix routes or a separately packaged unit with command-only methods.
- Declare `resource_limits` with `memory_max` (positive K/M/G), `cpu_quota` (1–999%), `tasks_max` (1–4096) and `limit_nofile` (1–1,048,576). For `host-unrestricted` declare empty strings and integer zeros. The limits apply to each unit, including the helper that runs methods. `new` writes development limits (32M, 100%, 32, 64); before a release set the limits `onekvm-ext usage` suggests. Below about 20% `cpu_quota`, shell methods slow down sharply.
- `network` allows IPv4/IPv6; without it the sandbox has only loopback. `network-info` (interfaces, addresses, routes via netlink) and `network-admin` take effect only together with `network`: `"permissions": ["network", "network-info"]`.
- An optional `healthcheck` uses `type: "exec"`, `command` and `timeout_seconds` (1–30).
- A data-only service declares static `contributions` and no device process or web integration. It may omit `entrypoint`, `resource_limits` and `healthcheck`. A browser-only service locks `service_enabled` to read-only false, retains a no-op `entrypoint`, has a Web UI declaration and omits process-side features. It may omit limits and health together.

## Browser and proxy

- `page` requires `title` and packaged `entrypoint` under `web/`. Renderers are `html` (`.html`, default), `layout` (`.json`), `vue` and `web-component` (`.js`). Register JS pages with the matching ID.
- `toolbar`, `shell` and `console` each use a packaged `entrypoint` under `web/` ending in `.js`. `toolbox.items` declares up to 16 drawer or window tools.
- `icon` and `page.icon` accept Lucide or custom SVG/PNG/WebP under `web/`. Custom icons are limited to 16 KiB and PNG/WebP to 128×128.
- Declare up to 16 non-overlapping `routes`. `file` serves `web/`, `unix` uses a socket filename, `http` requires `network` and a loopback port (1024–65535).
- `auth: "session"` requires the device session. `passthrough` forwards Authorization to the proxy backend, with a device session still required for files. `public` exposes the route without a device session.
- `auth_provider` requires a declared `method` and accepts `cancel_method` plus `login` and `enroll` modules under `web/`.

## Contributions

- `extension_points` entries are `{id, version, aliases?}`. A point name has two lowercase ID segments separated by one dot. Primary and alias names must be unique among active providers.
- `contributions` entries are `{point, id, version, data?, method?}`. Local IDs match `[a-z0-9][a-z0-9-]{0,62}` and are unique by point. Version is a positive 32-bit unsigned integer matching the point. `data` is provider-defined JSON up to 16 KiB. `method` references a declared public method.
- `screen-display.app` v1 needs a safe `bundle` with `main.vue-vapor.js` and `main.vue-vapor.pak`, and a shared launcher image or ICO1 `.bin` `icon` inside the bundle. Set a `title` and `i18n` (both `zh-TW` and `zh_tw` work), `controls` (`touch`, `rotary`) and optional `order`.
- Use `runtime: "pocketjs-vue-vapor"`, `bridge_version: 2` for current Apps, and supported `required_features`. `permissions.rpc` is an array of grants with `methods`, optional `configure` and optional `extension`. An explicit other extension target requires `opkg-admin`.
- `screen-display.home` and bundled `screen-display.widget` use bridge 2 and `screen-surfaces-v1` and need unique local IDs across executable screen roles. Static `screen-display.widget`, `screen-display.face`, `extend.mcp` and `extend.mqtt` use provider-defined data.

Validate each rendered manifest and staged payload with `scripts/validate_manifest.py <manifest> --payload-root <dir>`. [Extension points](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-points.md)
