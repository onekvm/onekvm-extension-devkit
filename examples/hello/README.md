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

This copy lives inside the devkit, so the devkit repository is the component
that the distro builds (its `oe-recipes/` layer has a recipe for this example).
A repository created with `onekvm-ext new` registers and builds itself instead;
see its own README.

```sh
# from the devkit checkout, next to onekvm-distro
tools/onekvm-ext register . --key devkit
cd ../onekvm-distro
ONEKVM_DEBUG_WORKTREES=onekvm-extension-devkit \
  make ONEKVM_MACHINE=<machine> build extension onekvm-extension-example-hello
```

`make config show` prints the build directory; the IPK is in
`<build directory>/tmp/deploy/ipk/<package architecture>/`.

## Try it on your device

```sh
tools/onekvm-ext trust root@<device IP>    # once per device
tools/onekvm-ext deploy root@<device IP> <path to the IPK>
tools/onekvm-ext invoke root@<device IP> example-hello increment
tools/onekvm-ext logs root@<device IP> example-hello
```

Open **Plugins → Hello** in the web UI to see the counter.
On a device with a screen, open the App list and choose **Hello**. Turn the knob or tap to select an action.

## License

MIT. See [LICENSE](LICENSE).
