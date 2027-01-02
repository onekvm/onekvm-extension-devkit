---
name: onekvm-extension-environment
description: Set up a OneKVM extension development workspace and build extension IPKs with onekvm-distro. Use when preparing a host, registering an extension repository with the distro, choosing a machine or architecture, building, or fixing build and lock errors.
---

# OneKVM extension build environment

Paths are relative to the devkit root: the `onekvm-extension-devkit`
checkout that contains `tools/onekvm-ext`. The full guide is
`docs/en/environment.md`.

Explain things to the user at the level they chose: run
`tools/onekvm-ext explain` once per session and follow what it prints. If
the user has not chosen yet, ask with the answers it lists and save the
answer with `tools/onekvm-ext explain <level>`.

## Without the build environment

A web page with shell commands or shell services needs no `onekvm-distro`:

```sh
tools/onekvm-ext pack <extension dir> [--release] [-o <dir>]
```

It runs the repository's `make install`, validates the manifest, drops
`architecture`, prints the path of one `Architecture: all` IPK that installs
on every machine and signs it with the user's key (`<ipk>.asc`; GnuPG is
required, the key is created on first use). A Vite page (`new --vite`) also
needs Node.js 20 or 22+ and pnpm. `make install` runs
`pnpm install --frozen-lockfile` and `pnpm run build:web`.
`pack` refuses native programs (ELF files), screen
App/widget/home contributions and runtime images; those need the workspace
below. Without `--release` the package version gets `.local<UTC time in ms>`.

## Workspace

```text
<workspace>/
├── onekvm-distro/            build entry point (https://github.com/onekvm/onekvm-distro)
├── onekvm-extension-devkit/
└── onekvm-extension-<id>/    extension Git repository
```

The build mounts `<workspace>` as `/sources`; extensions must be siblings of
`onekvm-distro`. First setup: `bash tools/setup_env.sh --machine <machine>`
in `onekvm-distro`, then `make config show`.

## Steps

1. Register once (and again after a new commit for pinned builds):
   `tools/onekvm-ext register ../onekvm-extension-<id>`. It writes
   `<key>|<repo>|file:///sources/<repo>|<commit>|oe-recipes|<recipes>` to the
   Git-ignored `onekvm-distro/kas/components-local.lock`.
2. Build the working tree from `onekvm-distro`:

   ```sh
   ONEKVM_DEBUG_WORKTREES=onekvm-extension-<id> \
     make ONEKVM_MACHINE=<machine> build extension <key>
   ```

   Drop `ONEKVM_DEBUG_WORKTREES` to build the commit in the lock.
3. Find the IPK in `<KAS_BUILD_DIR on host>/tmp/deploy/ipk/<arch>/`
   (`make config show`; `/work/<dir>` is `onekvm-distro/.oe/<dir>`). Copy it
   out right away if other builds share the directory.

| Machine | IPK directory | Manifest `architecture` |
| --- | --- | --- |
| `onekvm-nanokvm-pro`, `onekvm-nanokvm-go` | `aarch64_cortex-a53` | `aarch64` |
| `onekvm-picokvm` | `arm_cortex-a7t2hf-neon-vfpv4` | `arm` |
| `onekvm-nanokvm` | `riscv64_c906` | `riscv64` |
| `onekvm-qemux86-64` | `x86_64_generic-v3` | `x86_64` |

## Rules

- Build only through `onekvm-distro` Make targets; pass the machine as a Make
  argument (`make ONEKVM_MACHINE=…`). Do not cross-compile device code
  outside OE or start extra build containers.
- Wait for `waiting for … lock` messages; another build uses the directory.
- Recipes call the repository Makefile with `oe_runmake -C ${S}` and use the
  recipe's `$(CC)`/`$(CFLAGS)` (NanoKVM needs `-mno-fence-tso`).
- A repository may appear in only one lock file.

## Errors

| Message | Fix |
| --- | --- |
| `unknown extension '<key>'` | Register the repository; check `ONEKVM_LOCAL_COMPONENT_LOCK` in `make config show` |
| `missing source repository` | Repository is not a sibling Git checkout |
| `debug worktree does not exist` | `ONEKVM_DEBUG_WORKTREES` takes the repository directory name |
| `duplicate component repository` | Same repository in two lock files |
| fetch error for commit `000…0` | Commit and register again, or build with `ONEKVM_DEBUG_WORKTREES` |
| `fence-tso` QA warning | Native code ignored the recipe compiler flags |
| manifest QA error | Run `tools/onekvm-ext check` and the `onekvm-extension-create` skill |
