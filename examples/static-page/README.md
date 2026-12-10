# Static Page Example

This is the smallest useful OneKVM API v2 extension. It demonstrates:

- manifest format version 1
- English, Simplified Chinese, and Traditional Chinese metadata
- an HTML page shown in Advanced Settings
- a session-protected static file route
- a deliberately disabled service process for a browser-only extension
- Makefile-owned install rules and manifest generation

The read-only `service_enabled: false` setting tells the host not to start the
placeholder entrypoint. The executable remains required by the manifest and is
used for the health check.

Test it, then package and install it from the devkit checkout. The package
is the same for every machine:

```sh
make -C examples/static-page test
tools/onekvm-ext trust root@<device IP>    # once per device
ipk=$(tools/onekvm-ext pack examples/static-page)
tools/onekvm-ext deploy root@<device IP> "$ipk"
```

The devkit layer's `onekvm-extension-example-static-page` recipe builds the
same package with `onekvm-distro`.

The page appears in Advanced Settings. The declared `session` route is also
available below `/api/plugins/example-static-page/` to authenticated users.
