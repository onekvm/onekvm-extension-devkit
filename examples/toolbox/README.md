# Toolbox example

`settings` is a drawer with the shared settings adapter. `scripts` (Counter) is a floating
window with local state. Both use the host's Vue and Naive UI runtime, and each
entry registers synchronously from its own script.

This browser-only example has no resident process and declares no device memory
admission budget. Resource limits still apply to its short-lived health check.

Enable this extension, open Toolbox in the console, and pin either entry. Closing
the tool keeps its pin; unpinning keeps the tool open. Reopening Counter starts a
new instance, while opening it twice focuses the existing instance. Unsaved
settings use the host's save/discard/cancel dialog.

See [Toolbox API v1](https://github.com/onekvm/onekvm-ui/blob/master/docs/extension-toolbox-v1.md) for the
registration contract.

Package and install it from the devkit checkout. The package is the same for
every machine:

```sh
tools/onekvm-ext trust root@<device IP>    # once per device
ipk=$(tools/onekvm-ext pack examples/toolbox)
tools/onekvm-ext deploy root@<device IP> "$ipk"
```

The devkit layer's `onekvm-extension-example-toolbox` recipe builds the same
package with `onekvm-distro`.
