# Read-only runtime image example

The `probe` method runs `bin/runtime-example` from the version directory. That
launcher executes `/usr/lib/onekvm/extensions/example-runtime-image/bin/probe`
and the probe reads the private `share/message` file. The extension has no
resident service.

Build for NanoKVM from `onekvm-distro`, with the devkit checked out beside it
and registered (`tools/onekvm-ext register . --key devkit` in the devkit):

```sh
ONEKVM_DEBUG_WORKTREES=onekvm-extension-devkit \
  make ONEKVM_MACHINE=onekvm-nanokvm build extension onekvm-extension-example-runtime-image
```

The target image must provide the `onekvm-extension-runtime-image`
capability. The device installs runtime images only from a signed package
source, not with `onekvm-ext deploy`: publish the build's IPK directory as in
[Your own package source](../../docs/en/release.md#your-own-package-source),
add it in the **Plugin Marketplace**, install the extension there, then call
the method:

```sh
tools/onekvm-ext invoke root@<device IP> example-runtime-image probe
```

The method returns `{"message":"example runtime ready"}`.

Packages above the 32 MiB local upload limit must come from a package
source; see [Release](../../docs/en/release.md) and the
[runtime image section](../../docs/en/runtime.md#read-only-runtime-image-packaging).
