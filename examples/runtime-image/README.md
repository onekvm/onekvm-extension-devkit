# Read-only runtime image example

The `probe` method runs `bin/runtime-example` from the version directory. That
launcher executes `/usr/lib/onekvm/extensions/example-runtime-image/bin/probe`
and the probe reads the private `share/message` file. The extension has no
resident service.

Build for NanoKVM from `onekvm-distro`, with this example repository checked
out beside it.

```sh
ONEKVM_DEBUG_WORKTREES=onekvm-extension-example \
  make ONEKVM_MACHINE=onekvm-nanokvm build extension onekvm-extension-example-runtime-image
```

When testing changes to the host before its release lock is updated, include
`onekvm-extension-host` in `ONEKVM_DEBUG_WORKTREES`. The target image must
provide the `onekvm-extension-runtime-image` capability.

Publish the IPK through the [signed extension feed](../../docs/development.md#read-only-runtime-image-packaging).
Install and exercise the sample on a compatible target that trusts that feed.

```sh
onekvm-extension install example-runtime-image
printf '{}' | onekvm-extension invoke example-runtime-image probe
```

The method returns `{"message":"example runtime ready"}`.

For a separately configured feed, import the single ASCII-armored public key
that signed the feed index. Use the signed feed when the package exceeds the
32 MiB local upload limit.

For smaller packages, the release publisher can bundle the built IPK with the
existing IPKS v2 packer. From the workspace root, supply the release signing
configuration and the IPK produced by Make.

```sh
python3 onekvm-extension-container/oe-recipes/recipes-onekvm/container/files/pack-ipks.py \
  --signing-home "$SIGNING_HOME" --signing-key "$SIGNING_KEY" \
  --public-key "$FEED_PUBLIC_KEY" --passphrase-file "$SIGNING_PASSPHRASE_FILE" \
  runtime-image.ipks onekvm-extension-example-runtime-image "$BUILT_IPK"
```

On a target whose image trusts that publisher, install and check the bundle.

```sh
onekvm-extension install-local --enable-after-install=true < runtime-image.ipks
onekvm-extension health example-runtime-image
printf '{}' | onekvm-extension invoke example-runtime-image probe
```
