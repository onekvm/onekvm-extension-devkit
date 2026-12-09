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

Test and stage it locally:

```sh
make test
make install DESTDIR="$PWD/stage" PREFIX=/data/onekvm/apps/example-static-page/1.0.0 \
  VERSION=1.0.0 ARCH=x86_64
```

After installation and enablement on OneKVM, the page appears in Advanced
Settings. The declared `session` route is also available below
`/api/plugins/example-static-page/` to authenticated users.
