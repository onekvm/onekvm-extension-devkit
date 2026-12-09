# Controller Service Example

This example demonstrates the recommended model for an extension that owns a
background process and a custom UI:

- a C++20 executable used as controller, worker, and health command
- a short-lived controller that emits declarative action plans
- a named `worker` service managed by the OneKVM Extension Host
- config-change restart through `remove` followed by `ensure`
- a public `ping` method invoked from a Vue page
- host-provided Vue, Naive UI, and i18n runtimes
- CMake-owned install rules and generated `manifest.json`

Build dependencies are CMake 3.16 or newer, a C++20 compiler, pkg-config, and
the json-c development package.

Build and test it:

```sh
cmake -S . -B build -DBUILD_TESTING=ON
cmake --build build
ctest --test-dir build --output-on-failure
```

The worker reads `$ONEKVM_EXTENSION_CONFIG/config.json`, writes its configured
message to stdout at the selected interval, and exits cleanly on SIGTERM.
