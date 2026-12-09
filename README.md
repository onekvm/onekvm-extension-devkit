# OneKVM extension devkit

English | [简体中文](README.zh-CN.md)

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
| [`tools/onekvm-ext`](tools/onekvm-ext) | Create, check and register an extension; install, call and inspect it on a device |
| [`templates/`](templates) | Files that `onekvm-ext new` copies (shell or C backend, Vue page, screen App) |
| [`examples/hello/`](examples/hello) | Output of `onekvm-ext new --screen-app`: command methods, a settings page and a screen App |
| [`examples/`](examples) | Other runtime models: static page, toolbox window, controller service, read-only runtime image |
| [`docs/`](docs) | Guides (below) |
| [`skills/`](skills) | Skills for coding agents |
| [`oe-recipes/`](oe-recipes) | OpenEmbedded layer that builds the examples |

## Quick start

You need a Linux host with Git, GNU Make, Python 3, GnuPG, OpenSSL, `flock`
and Docker or Podman. The first build downloads and compiles a lot; see
[Environment](docs/environment.md).

### With a coding agent

Paste this into Claude Code, Codex or another coding agent, started in an
empty directory:

```text
Set up a OneKVM extension development workspace for me and create my first extension.
1. Clone https://github.com/onekvm/onekvm-distro.git and https://github.com/onekvm/onekvm-extension-devkit.git side by side into the current directory.
2. Read onekvm-extension-devkit/README.md and follow the skills in onekvm-extension-devkit/skills/ for every step, starting with onekvm-extension-environment.
3. Ask me which device model I use and what the extension should do. Check the host requirements and tell me what is missing before installing anything, then prepare onekvm-distro for that model.
4. Create the extension with onekvm-ext new, link the devkit skills into its skill directory for this agent, commit, check and register it, then build the IPK with the onekvm-distro make targets. The first build takes a long time; wait for it to finish.
5. Ask me for the device IP address before installing, make sure SSH login works, then install the extension and show me where to open it.
```

### By hand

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
on both. A screen App is architecture independent; models without a screen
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
```

Use `.agents/skills/` or the directory your agent reads instead of
`.claude/skills/` where appropriate. The skills refer to files of this
repository by paths relative to its root, so keep the devkit checkout in your
workspace.

## Requirements

- An `onekvm-distro` checkout that reads `kas/components-local.lock`
  (`make config show` prints `ONEKVM_LOCAL_COMPONENT_LOCK`).
- Python 3.10 or newer for `tools/onekvm-ext` and the validator; no other
  Python packages.
- A OneKVM device running a development image or one where you can log in as
  administrator to add an SSH key.

## License

MIT. See [LICENSE](LICENSE). Extensions created with `onekvm-ext new` start
with the same license; change it if you need another one.
