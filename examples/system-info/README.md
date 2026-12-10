# System Info

Shows the uptime, load and memory of the device and refreshes them while the
page is open. The page is written as Vue single-file components and built with
Vite; the commands are a shell script. It needs no `onekvm-distro`:
`onekvm-ext pack` builds one IPK for every machine.

## Layout

| Path | Content |
| --- | --- |
| `manifest.json.in` | Manifest: the `overview` method and the `refresh_seconds` setting |
| `bin/onekvm-example-system-info` | `overview`: reads `/proc` and prints one JSON object |
| `web/src/Page.vue` | Page: calls `overview` on a timer, joins the host's Save / Reset buttons for the interval |
| `web/src/StatTile.vue` | A second component: one figure with an optional usage bar |
| `web/src/page.css` | Page styles, prefixed with `ext-example-system-info-` |
| `web/src/main.js` | Registers the page with the web UI |
| `package.json`, `package-lock.json`, `vite.config.js` | Vite build of `web/src` into `web/dist/page.js` |
| `Makefile` | `test` and `install`; `install` builds the page first |

Vue and Naive UI come from the web UI and are not bundled. The build stops on
Vue functions the web UI does not provide, such as `renderSlot` from a
`<slot>`, and on `<style>` blocks; see
[Vue single-file components](../../docs/en/runtime.md#vue-single-file-components).

## Try it on your device

Needs Node.js 20 or 22+, npm and GnuPG. From the devkit checkout:

```sh
make -C examples/system-info test
tools/onekvm-ext trust root@<device IP>    # once per device
ipk=$(tools/onekvm-ext pack examples/system-info)
tools/onekvm-ext deploy root@<device IP> "$ipk"
tools/onekvm-ext invoke root@<device IP> example-system-info overview
```

Open **Plugins → System Info** in the web UI. Change **Refresh every
(seconds)** and press Save to change how often the figures update.

The `resource_limits` in the manifest were measured with
`tools/onekvm-ext usage root@<device IP> example-system-info` while the page
was open; see [Set resource limits](../../docs/en/debugging.md#set-resource-limits).
