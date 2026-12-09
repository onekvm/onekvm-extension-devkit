# Manifest contract

Use this reference for new or changed `manifest.json` files. The complete
human-facing reference lives at `docs/manifest.md` in the example repository;
the installed host and `onekvm-extension.bbclass` remain authoritative.

## Versions and identity

- `manifest_version` selects the document format. New manifests use integer
  `1`.
- `api_version` selects the host contract. New extensions use integer `2`.
- `version` is the extension release version. Generate it from `@VERSION@`;
  do not confuse it with either contract version.
- `id` is stable, matches `^[a-z0-9][a-z0-9-]{1,62}$`, and matches the package
  suffix in `onekvm-extension-<id>`.
- Generate `architecture` from `@ARCH@` rather than hard-coding the build host.
- Put localized `name` and `description` under `i18n`; always provide
  `default`, `zh`, and `zh-TW`.

Unknown top-level fields are rejected. New API v2 manifests should not use the
legacy top-level `name`; top-level `description` is not valid.

## Required fields

Declare these fields for every API v2 extension:

```text
id, i18n, version, api_version, architecture, kind, entrypoint,
permissions, capabilities, settings_schema, secret_fields
```

Also declare `manifest_version: 1`. Use `kind: network` for VPNs, mesh networking,
tunnels, and DDNS; `kind: protocol` for protocols consuming OneKVM media;
`kind: cloud-provider` for a OneKVM cloud provider; otherwise use `kind: service`.
The network category changes discovery and labels, not permissions or lifecycle.

All executable commands and asset paths are safe POSIX paths relative to the
installed extension root. Never use absolute paths or `..`.

## Settings

Use an object schema with `additionalProperties: false`. Properties may use
`string`, `integer`, `number`, or `boolean`, with supported defaults, enum and
range constraints. Setting names use lowercase identifiers. Localize each
`title` through an `i18n` object whose `default` exactly matches `title`.

Required settings must have defaults. List a secret in `secret_fields` only
when it is a top-level string setting with `format: password`, using a JSON
pointer such as `/password`. Never put secret defaults in a manifest.

`service_enabled` is the conventional switch for a service. A browser-only
extension may define it as read-only with a `false` default to prevent the
placeholder entrypoint from becoming resident.

## Optional declarations

- `extension_points`: provider-owned names such as `extend.mcp` or `extend.mqtt`; optional `aliases` preserve previous names. Ownership comes from the declaring manifest, independently of the name.
- `contributions`: protocol-specific metadata and an optional declared public `method`; reuse the same public method across MCP and MQTT.
- `device_compatibility`: preferred machine/variant allowlist. Do not combine
  it with legacy `device_variants`.
- `default_enabled`: initial activation state; defaults to false.
- `memory_budget`: admission budget such as `8M`.
- `runtime_identity: "dedicated"`: run a host-managed API v2 plugin under its own unprivileged Linux user and private primary group. Add the package dependency `onekvm-extension-dedicated-account`. See [runtime account and migration](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-runtime-identity.md).
- `activation_conflicts`: incompatible extension IDs, optionally by machine.
- `services`: named processes managed by a controller.
- `page`: Advanced Settings UI using `html`, `layout`, `vue`, or `web-component`.
- `toolbar`: console toolbar contribution. The entrypoint is a JavaScript file under `web/` that calls `OneKVMPluginUI.v1.toolbar.register`.
- `toolbox`: console tools. Items may use the default padded layout or validated `layout: edge-to-edge` when the tool owns its complete content rectangle.
- `shell`: cross-feature Shell methods. The JavaScript entrypoint under `web/` calls `OneKVMPluginUI.v1.shell.register` and receives a host scoped to the same extension.
- `console`: console-entry hook, `{ "entrypoint": "web/console.js" }`. Registers `OneKVMPluginUI.v1.console.register(id, {apiVersion: 1, onLoad})`; shown as a risky browser-code capability in plugin details.
- `routes`: up to 16 extension-relative HTTP routes.
- `lifecycle`: legacy enable/disable hooks.
- `controller` and `methods`: declarative process management and callable API.
- `settings_reload: watch`: opt into config-file watching for a legacy service.
- `icon`: a Lucide name or an image below `web/`.
- `video`: standard independent encoder settings.

## Access rules

Request only permissions actually used: `network`, `network-info`,
`storage-continuous-write`, `storage-transaction-write`, `network-admin`, `opkg-admin`, `host-root`, `device-crypto`, `device-video`, `npu`, `npu-models`, `device-kvm`, `device-hid`,
`device-i2c`, `device-fb`, `gpio`, or `host-unrestricted`. `host-root` changes
the helper identity but keeps the standard extension sandbox.
`host-unrestricted` is a high-risk exception that runs as root without the
extension sandbox or resource limits; reserve it for an explicit full-host
administration surface. Request only consumed
capabilities: `crypto`, `extensions.contributions`, `video.encoded`, `video.mjpeg`, `video.encode`, `video.ocr`, `audio.encoded`, `hid`, or `power`.
`extensions.contributions` lets a provider discover and invoke contributions to
its own points through the local control socket; see
`onekvm-core/docs/extension-contributions-v1.md`.

A `protocol` extension must request `network` and at least one media
capability. It cannot request kernel modules, media device permissions, GPIO,
or network administration. `device-crypto` only exposes the native crypto
backend's restricted offload node and group. Consume OneKVM media/input and
crypto APIs; algorithms and DMA belong to the backend. New crypto consumers
request the `crypto` capability and use `/run/onekvm/extension-crypto.sock` with
memfd/eventfd. They need neither `device-crypto` nor a machine backend DSO.

## Resources and health

Device-side extensions declare bounded `memory_max`, `cpu_quota`, `tasks_max`,
and `limit_nofile` values.
For `host-unrestricted`, declare empty strings and zeroes because the host adds
none of those extension limits.
Browser-only extensions may omit `resource_limits` and `healthcheck` together
when `service_enabled` is read-only with default `false`, there is a frontend
contribution, and no device-side permissions, capabilities, methods, controllers,
services, hooks, routes, sockets, kernel modules, directories or media/auth providers
are declared. Keep a no-op entrypoint for compatibility with the current host.
These systemd limits cannot constrain browser workers.

A data-only service uses an empty `entrypoint` and supplies static
`contributions` without methods. It can omit `resource_limits` and
`healthcheck`. It declares no code, permissions, capabilities or device
runtime. See the host's [extension points](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-points.md)
for consumers and data contracts.

For device-side services, define an executable health check with a short timeout. The command must
perform a real local readiness check when the extension depends on resources;
do not contact arbitrary external services.

Generate the final manifest during install, then validate both the template
and staged payload with `scripts/validate_manifest.py`.
