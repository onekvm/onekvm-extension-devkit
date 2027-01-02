# Development environment

English | [简体中文](../zh/environment.md)

Extensions are built with the OneKVM OpenEmbedded distribution
([`onekvm-distro`](https://github.com/onekvm/onekvm-distro)). It compiles your
code with the same toolchain, C library and package rules as the device image,
inside a container, and checks the package before it writes the IPK. Do not
build device binaries with another cross compiler.

## Without the build environment

Extensions without compiled code do not need `onekvm-distro`. For a web page
with shell commands or shell services, `tools/onekvm-ext pack <extension
directory>` runs `make install`, checks the manifest and writes one IPK with
`Architecture: all` that installs on every machine, signed with your key
(`<package>.asc`). It refuses native programs, screen Apps and runtime images;
build those as described below.

| Web page | Written as | Host tools |
| --- | --- | --- |
| `onekvm-ext new` | `web/page.js`: Vue 3 render functions using the web UI's Vue and Naive UI; no build step | Python 3.10+, Git, GNU Make, GnuPG, an SSH client |
| `onekvm-ext new --vite` | `web/src/*.vue`: Vue 3 single-file components that Vite builds into `web/dist/page.js` | The same, plus Node.js 20 or 22+ with pnpm |

For a Vite page, `make install` runs `pnpm install --frozen-lockfile` on the
first build and when `package.json` or `pnpm-lock.yaml` changes. It runs
`pnpm run build:web` when the sources or dependencies change. OE uses the
`onekvm-web` class. [Runtime](runtime.md#vue-single-file-components) lists
what a page can use.

## Host

| Need | Notes |
| --- | --- |
| Linux, x86_64 | A VM or WSL2 works if it has enough disk and memory |
| Git, GNU Make, Python 3.10+, GnuPG, OpenSSL, `flock` | `tools/setup_env.sh` checks them |
| Docker or Podman | The build runs in the pinned kas container; Podman is used when the Docker daemon is unavailable, `ONEKVM_CONTAINER_ENGINE=docker\|podman` selects one |
| Disk and time | The first build of a machine downloads sources and builds a toolchain and many packages; plan for well over 100 GB and some hours. Later extension builds reuse that work and take minutes |

## Workspace

Keep everything in one directory. The build mounts the parent directory of
`onekvm-distro` into the container as `/sources`, so your extension must be a
sibling of `onekvm-distro`:

```text
onekvm/                         workspace (any name)
├── onekvm-distro/              build entry point
├── onekvm-extension-devkit/    this repository
└── onekvm-extension-weather/   your extension (a Git repository)
```

```sh
mkdir onekvm && cd onekvm
git clone https://github.com/onekvm/onekvm-distro.git
git clone https://github.com/onekvm/onekvm-extension-devkit.git
cd onekvm-distro
bash tools/setup_env.sh --machine onekvm-nanokvm-pro
make config show
```

`setup_env.sh` checks the host, pulls the kas image and saves the default
machine in `.env`. Pass another machine to a single command with
`make ONEKVM_MACHINE=<machine> ...` (as a Make argument). `make config show`
prints the machine, the build directory and the local component lock in use;
`make help` and `make build help` list the commands.

## Machines

| `ONEKVM_MACHINE` | Devices | `TARGET_ARCH` (manifest `architecture`) | IPK directory |
| --- | --- | --- | --- |
| `onekvm-nanokvm-pro` | NanoKVM Pro | `aarch64` | `aarch64_cortex-a53` |
| `onekvm-nanokvm-go` | NanoKVM Go | `aarch64` | `aarch64_cortex-a53` |
| `onekvm-picokvm` | PicoKVM | `arm` | `arm_cortex-a7t2hf-neon-vfpv4` |
| `onekvm-nanokvm` | NanoKVM Cube, NanoKVM PCIe | `riscv64` | `riscv64_c906` |
| `onekvm-qemux86-64` | QEMU virtual machine | `x86_64` | `x86_64_generic-v3` |

Each machine has its own build directory below `onekvm-distro/.oe/`
(`make config show` prints it as `KAS_BUILD_DIR`; `/work/<name>` there is
`.oe/<name>` on the host). The IPK is written to
`<build directory>/tmp/deploy/ipk/<IPK directory>/`.

Without a device you can build the QEMU image
(`make ONEKVM_MACHINE=onekvm-qemux86-64 build image`; the distro README
explains how to start it) and test pages and methods there. It has no screen.

## Register your extension

The distro builds components listed in its lock files. Your own repositories
go in `onekvm-distro/kas/components-local.lock`, which Git ignores. One line
per repository:

```text
# key|repository|URL|commit|layer|recipes
weather|onekvm-extension-weather|file:///sources/onekvm-extension-weather|<40-hex commit>|oe-recipes|onekvm-extension-weather
```

| Field | Meaning |
| --- | --- |
| key | Name for `make build extension <key>`; use the extension ID |
| repository | Directory name in the workspace |
| URL | `file:///sources/<repository>` for a workspace checkout |
| commit | Commit used by a pinned build; 40 zeros if you only build the working tree |
| layer | Path of the OE layer inside the repository |
| recipes | Recipe names (PN), comma separated |

`onekvm-ext register <extension directory>` writes or replaces this line for
you, using the current `HEAD`. Run it again after committing if you build
pinned commits. A repository must not also be listed in one of the distro's
tracked lock files. Set `ONEKVM_LOCAL_COMPONENT_LOCK=<absolute path>` to keep
the file elsewhere; the build and `onekvm-ext register` both read it.

## Build

Build the working tree, including uncommitted changes:

```sh
cd onekvm-distro
ONEKVM_DEBUG_WORKTREES=onekvm-extension-weather \
  make ONEKVM_MACHINE=onekvm-nanokvm-pro build extension weather
```

The package revision gets a `.debug<UTC time>` suffix whenever the working
tree changed, so installing the new IPK replaces the previous one. Without
`ONEKVM_DEBUG_WORKTREES` the build uses the commit in the lock line.

| Command | Result |
| --- | --- |
| `make build extension <key> [<key>...]` | IPKs of all recipes of those lock lines |
| `make build extension onekvm-extension-<id>` | One recipe by package name |
| `make build package <PN>` | Any other recipe |
| `make dev shell` | A shell in the build container, for `bitbake -e` and similar |

Builds of the same machine share one build directory and wait for each
other's lock; leave the waiting command running. Copy the IPK somewhere else
right after the build if other builds use the same directory.

## Recipe and Makefile

`onekvm-ext new` creates both. The recipe inherits `onekvm-extension` (and
`onekvm-screen-app` for a screen App) and calls the repository's Makefile:

```bitbake
do_compile() {
    oe_runmake -C ${S} BUILD_DIR=${B}/build
}

do_install() {
    oe_runmake -C ${S} install BUILD_DIR=${B}/build \
        DESTDIR=${D} PREFIX=${ONEKVM_EXTENSION_ROOT} \
        VERSION=${PV} ARCH=${TARGET_ARCH}
}
```

Keep `-C ${S}`: a working-tree build compiles in a separate directory. Use
`$(CC)`, `$(CFLAGS)` and `$(LDFLAGS)` from the environment; on NanoKVM they
contain `-mno-fence-tso`, which the C906 core needs (see
[Runtime](runtime.md#nanokvm-native-code)). For CMake, Rust, Go or pnpm builds
see [Runtime](runtime.md#build-and-install).

## Common problems

| Message | Fix |
| --- | --- |
| `unknown extension '<key>'` | The key is not in any lock: run `onekvm-ext register`, or check `make config show` |
| `missing source repository: …` | The repository is not a sibling of `onekvm-distro`, or is not a Git repository |
| `debug worktree does not exist: …` | `ONEKVM_DEBUG_WORKTREES` must name the repository directory, not the key |
| `duplicate component repository …` | The repository is listed in two lock files; remove one line |
| `waiting for … build lock` | Another build uses the same build directory; it continues when that one finishes |
| `fence-tso` QA warning | NanoKVM code was compiled without the recipe's compiler flags |
| Fetch error for commit `0000…` | A pinned build of a line without a commit: commit and run `onekvm-ext register` again, or build with `ONEKVM_DEBUG_WORKTREES` |
