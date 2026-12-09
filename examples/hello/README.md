# Hello

A OneKVM extension created with the
[OneKVM extension devkit](https://github.com/onekvm/onekvm-extension-devkit).
It keeps a counter: the web page and the device screen can add to it or
reset it, and the **Step** setting chooses how much each press adds.

## Layout

| Path | Content |
| --- | --- |
| `manifest.json.in` | Extension manifest; the build fills in `@VERSION@` and `@ARCH@` |
| `Makefile` | Build and install rules used by the OE recipe |
| `bin/example-hello` | Command methods `status`, `increment` and `reset` |
| `web/page.js` | Settings page (Vue, host runtime) |
| `screen-app/` | App for the device screen (PocketJS + `@onekvm/screen-ui`) |
| `oe-recipes/` | OpenEmbedded layer with the package recipe |

## Build

Keep this repository next to `onekvm-distro` and `onekvm-extension-devkit` in
one workspace directory, then register it once and build its IPK:

```sh
../onekvm-extension-devkit/tools/onekvm-ext register .
cd ../onekvm-distro
ONEKVM_DEBUG_WORKTREES=hello make ONEKVM_MACHINE=<machine> build extension example-hello
```

`make config show` prints the build directory; the IPK is in
`<build directory>/tmp/deploy/ipk/<package architecture>/`.

## Try it on a development device

```sh
../onekvm-extension-devkit/tools/onekvm-ext deploy root@<device IP> <path to the IPK>
../onekvm-extension-devkit/tools/onekvm-ext invoke root@<device IP> example-hello increment
../onekvm-extension-devkit/tools/onekvm-ext logs root@<device IP> example-hello
```

Open **Extensions → Hello** in the web UI to see the counter.
On a device with a screen, open the App list and choose **Hello**. Turn the knob or tap to select an action.

## License

MIT. See [LICENSE](LICENSE).
