# OneKVM extension devkit

English | [简体中文](README.zh-CN.md)

## Start with a coding agent

Start Claude Code, Codex or another coding agent in an empty directory and
send it this line:

```text
Clone https://github.com/onekvm/onekvm-extension-devkit.git, then read and follow its docs/agent-setup.md to set up a OneKVM extension workspace and create my first extension.
```

The agent asks for the device model and what the extension should do, skips
the build environment when the extension needs no compiled code, and asks
again before it installs software or touches the device.

## Overview

Build extensions (plugins) for OneKVM devices: a scaffold and device tool,
templates, a manifest validator, working examples, guides for the device
screen and for debugging on a device, and skills for coding agents.

An extension is an IPK package installed below `/data/onekvm/apps/<id>/<version>/`.
Its `manifest.json` tells the extension host what it provides:

| Part | Use it for |
| --- | --- |
| Web page | A settings or tool page in the OneKVM web UI (Vue, HTML or a generated form) |
| Command methods | Short-lived commands that the page, the screen or the API call |
| Service or controller | Long-running processes managed by the host |
| Screen App, widget or home | Content for the device screen on models that have one |
| Protocol | Network services that use OneKVM audio and video |

## Contents

| Path | Content |
| --- | --- |
| [`tools/onekvm-ext`](tools/onekvm-ext) | Create, check, package and register an extension; install, call and inspect it on a device |
| [`templates/`](templates) | Files that `onekvm-ext new` copies (shell or C backend, Vue page, screen App) |
| [`examples/hello/`](examples/hello) | Output of `onekvm-ext new --screen-app`: command methods, a settings page and a screen App |
| [`examples/`](examples) | Other runtime models: static page, toolbox window, controller service, read-only runtime image |
| [`docs/`](docs) | Guides (below) |
| [`skills/`](skills) | Skills for coding agents |
| [`oe-recipes/`](oe-recipes) | OpenEmbedded layer that builds the examples |

## Start by hand

What you need on your computer depends on what the extension contains:

| Extension | Build with | Host |
| --- | --- | --- |
| Web page, shell commands and shell services | `onekvm-ext pack`: one IPK for every machine | Python 3.10+, Git, GNU Make, SSH |
| Native programs (C, C++, Rust, Go), screen App, runtime image | `onekvm-distro`: one IPK per machine architecture | Linux x86_64 with Docker or Podman and well over 100 GB of disk; the first build takes hours. See [Environment](docs/environment.md) |

### Web page and shell, without the build environment

```sh
git clone https://github.com/onekvm/onekvm-extension-devkit.git
onekvm-extension-devkit/tools/onekvm-ext new onekvm-extension-weather \
  --name Weather --name-zh 天气 --name-zh-tw 天氣
cd onekvm-extension-weather
T=../onekvm-extension-devkit/tools/onekvm-ext
ipk=$($T pack .)
$T deploy root@<device IP> "$ipk"
$T invoke root@<device IP> weather increment
```

Open **Plugins → Weather** in the web UI. After each change, run `pack` and
`deploy` again; every package gets a newer development version.
[Debugging](docs/debugging.md) explains SSH access and the rest of the loop.

### Native code or a screen App

1. Create a workspace with the distro and this devkit side by side:

   ```sh
   mkdir onekvm && cd onekvm
   git clone https://github.com/onekvm/onekvm-distro.git
   git clone https://github.com/onekvm/onekvm-extension-devkit.git
   (cd onekvm-distro && bash tools/setup_env.sh --machine onekvm-nanokvm-pro)
   ```

2. Create an extension next to them and register it with the distro:

   ```sh
   onekvm-extension-devkit/tools/onekvm-ext new onekvm-extension-weather \
     --name Weather --name-zh 天气 --name-zh-tw 天氣 --screen-app
   cd onekvm-extension-weather
   git add -A && git commit -m "Create the Weather extension"
   ../onekvm-extension-devkit/tools/onekvm-ext check .
   ../onekvm-extension-devkit/tools/onekvm-ext register .
   ```

3. Build the IPK from your working tree:

   ```sh
   cd ../onekvm-distro
   ONEKVM_DEBUG_WORKTREES=onekvm-extension-weather \
     make ONEKVM_MACHINE=onekvm-nanokvm-pro build extension weather
   ```

4. Install it on a development device and try it:

   ```sh
   T=../onekvm-extension-devkit/tools/onekvm-ext
   $T deploy root@<device IP> .oe/build-nanokvm-pro/tmp/deploy/ipk/aarch64_cortex-a53/onekvm-extension-weather_*.ipk
   $T invoke root@<device IP> weather increment
   $T logs root@<device IP> weather
   ```

   Open **Plugins → Weather** in the web UI, and the **Weather** App on the
   device screen. [Debugging](docs/debugging.md) explains SSH access and the
   rest of the loop.

`tools/onekvm-ext --help` lists every command; each command has its own
`--help`.

## Guides

| Guide | Covers |
| --- | --- |
| [Environment](docs/environment.md) | Host setup, workspace layout, machines, the local component lock, building IPKs |
| [Manifest](docs/manifest.md) | Every manifest field, permissions, capabilities, methods, contributions |
| [Runtime](docs/runtime.md) | Choosing a runtime model, pages, command methods, controllers, settings, data, logging, packaging |
| [Screen](docs/screen.md) | Screen Apps: layout, input, calling the backend, fonts, limits, building and inspecting |
| [Debugging](docs/debugging.md) | Installing on a device, the edit–build–install loop, logs, method calls, screen diagnostics |
| [Release](docs/release.md) | Versions, pinned builds, sharing packages, your own signed package source |

Every guide is also available in Simplified Chinese (`*.zh-CN.md`).

## Machines

| Machine (`ONEKVM_MACHINE`) | Devices | IPK directory | Screen |
| --- | --- | --- | --- |
| `onekvm-nanokvm-pro` | NanoKVM Pro Desk | `aarch64_cortex-a53` | Yes (320×172) |
| `onekvm-nanokvm-go` | NanoKVM Go | `aarch64_cortex-a53` | Yes (284×240) |
| `onekvm-picokvm` | PicoKVM | `arm_cortex-a7t2hf-neon-vfpv4` | Yes (240×240) |
| `onekvm-nanokvm` | NanoKVM Cube, NanoKVM PCIe | `riscv64_c906` | No |
| `onekvm-qemux86-64` | QEMU virtual machine | `x86_64_generic-v3` | No |

NanoKVM Pro and NanoKVM Go share a package architecture, so one IPK installs
on both. Packages from `onekvm-ext pack` have the architecture `all` and
install on every machine. A screen App is architecture independent; models without a screen
simply do not show it.

## Skills for coding agents

[`skills/`](skills) holds four skills in the common `SKILL.md` format:

| Skill | Use it to |
| --- | --- |
| [`onekvm-extension-create`](skills/onekvm-extension-create/SKILL.md) | Create an extension or change its manifest, permissions, packaging or recipe |
| [`onekvm-extension-environment`](skills/onekvm-extension-environment/SKILL.md) | Set up the workspace and build IPKs |
| [`onekvm-extension-debug`](skills/onekvm-extension-debug/SKILL.md) | Install, call, inspect and fix an extension on a device |
| [`onekvm-extension-screen`](skills/onekvm-extension-screen/SKILL.md) | Build or fix a screen App |

Make them available to your agent by linking the folders into its skill
directory, for example from your extension repository:

```sh
mkdir -p .claude/skills
ln -s "$(realpath ../onekvm-extension-devkit)"/skills/onekvm-extension-* .claude/skills/
echo '/.claude/skills/onekvm-extension-*' >> .git/info/exclude
```

The last line keeps the links, which point to paths on your host, out of
commits. Use `.agents/skills/` or the directory your agent reads instead of
`.claude/skills/` where appropriate. The skills refer to files of this
repository by paths relative to its root, so keep the devkit checkout in your
workspace.

## Requirements

- Python 3.10 or newer for `tools/onekvm-ext` and the validator; no other
  Python packages.
- For native code and screen Apps: an `onekvm-distro` checkout that reads
  `kas/components-local.lock` (`make config show` prints
  `ONEKVM_LOCAL_COMPONENT_LOCK`).
- A OneKVM device running a development image or one where you can log in as
  administrator to add an SSH key.

## License

MIT. See [LICENSE](LICENSE). Extensions created with `onekvm-ext new` start
with the same license; change it if you need another one.
