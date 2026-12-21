# OneKVM extension devkit

English | [简体中文](README.zh-CN.md)

Build extensions (plugins) for OneKVM devices. An extension is an IPK package
that can add a page to the web UI, commands, background services, Apps on the
device screen, or a network service that uses OneKVM video and audio.

## Start with a coding agent

On desktop, switch to **Code** in the [Claude](https://code.claude.com/docs/en/desktop-quickstart) sidebar or select **Codex** in the [ChatGPT](https://learn.chatgpt.com/docs/quickstart) product selector. Open an empty local folder and send the prompt below. If you already sent it in a regular chat, send it again after switching.

You can also start Codex CLI or Claude Code in an empty directory. Regular web chats cannot perform this task.

```text
In a regular web chat, reply only with “This environment cannot handle this task. Use a coding agent such as Codex CLI or Claude Code.” and stop. In a regular desktop chat, only tell me how to switch modes in the current app (Code in the Claude sidebar, Codex in the ChatGPT product selector), open a local project folder and resend this prompt. Then stop. If you are in coding mode but cannot read and write files and run commands in the project folder, state only which permissions are missing and stop. Otherwise, clone https://github.com/onekvm/onekvm-extension-devkit.git and follow docs/en/agent-setup.md to set up my OneKVM development environment and create my first plugin.
```

The agent confirms the feature and plan with you, then creates and checks
the plugin. You can ask for local checks only. To change how it explains
things, ask the agent or run `onekvm-ext explain simple|medium|technical`.

> [!WARNING]
> Adding your SSH public key gives your computer root access to the device.
> After device testing, run `onekvm-ext untrust root@<device IP>` to remove your signing key,
> then remove your SSH key under **Advanced settings → Services → SSH settings →
> Allowed SSH public keys**. If you no longer need SSH, stop it and turn off
> **Start at boot** under **Advanced settings → Services**.

## Start by hand

| Your extension has | Build with | You need |
| --- | --- | --- |
| A web page and shell scripts | `onekvm-ext pack`: one IPK for all devices | Python 3.10+, Git, GNU Make, GnuPG. Vite pages also need Node.js 20 or 22+ and npm |
| Native code, a screen App or a runtime image | `onekvm-distro`: one IPK per architecture | x86_64 Linux, Docker or Podman, 100+ GB of disk; the first build takes hours |

A new extension is a counter; replace it with your feature. Plan it first:
the *Plan* section of the
[`onekvm-extension-create`](skills/onekvm-extension-create/SKILL.md#plan)
skill lists what to decide.

When you want to test on a device, prepare your SSH client and public key
as in [Debugging](docs/en/debugging.md#prepare-the-device). `trust` registers
your public signing key on the device. `deploy` verifies the signature there
before installing.

### Web page and shell

Open a terminal in an empty directory to create, check and package the counter.

```sh
git clone https://github.com/onekvm/onekvm-extension-devkit.git
onekvm-extension-devkit/tools/onekvm-ext new onekvm-extension-counter \
  --name Counter --name-zh 计数器 --name-zh-tw 計數器
cd onekvm-extension-counter
T=../onekvm-extension-devkit/tools/onekvm-ext
"$T" check .
ipk=$("$T" pack .)
printf '%s\n' "$ipk"
```

Look for `ready to build` and a path ending in `_all.ipk`. The first build
creates a local signing key. Keep the IPK and its `.asc` signature together.

To install, use the same terminal and replace the example IP with your
test device's address. This installs or replaces and enables `counter`.

```sh
device=root@192.168.1.25
"$T" trust "$device"    # once per device
"$T" deploy "$device" "$ipk"
"$T" invoke "$device" counter increment
```

Open **Plugins → Counter** in the web UI. After a change, run `pack` and
`deploy` again. Add `--vite` to `new` to write the page as Vue single-file
components (`.vue`) built with Vite.

### Native code or a screen App

The commands are for NanoKVM Pro. For another device, use its machine and IPK
path from [Machines](#machines).

1. Set up the workspace:

   ```sh
   mkdir onekvm && cd onekvm
   git clone https://github.com/onekvm/onekvm-distro.git
   git clone https://github.com/onekvm/onekvm-extension-devkit.git
   (cd onekvm-distro && bash tools/setup_env.sh --machine onekvm-nanokvm-pro)
   ```

2. Create the extension and register it. `--screen-app` adds a screen App;
   add `--backend c` to write the commands in C.

   ```sh
   onekvm-extension-devkit/tools/onekvm-ext new onekvm-extension-counter \
     --name Counter --name-zh 计数器 --name-zh-tw 計數器 --screen-app
   cd onekvm-extension-counter
   git add -A && git commit -m "Create the Counter extension"
   ../onekvm-extension-devkit/tools/onekvm-ext check .
   ../onekvm-extension-devkit/tools/onekvm-ext register .
   ```

3. Build:

   ```sh
   cd ../onekvm-distro
   ONEKVM_DEBUG_WORKTREES=onekvm-extension-counter make build extension counter
   ```

4. Install and try it:

   ```sh
   T=../onekvm-extension-devkit/tools/onekvm-ext
   $T trust root@<device IP>    # once per device
   $T deploy root@<device IP> .oe/build-nanokvm-pro/tmp/deploy/ipk/aarch64_cortex-a53/onekvm-extension-counter_*.ipk
   $T invoke root@<device IP> counter increment
   ```

   Open **Plugins → Counter** in the web UI and the **Counter** App on the
   device screen. After a change, run steps 3 and 4 again.

To uninstall, run `ssh root@<device IP> onekvm-extension remove counter`.
[Debugging](docs/en/debugging.md) covers logs, method calls and screen errors;
`tools/onekvm-ext --help` lists all commands.

## Guides

| Guide | Topics |
| --- | --- |
| [Environment](docs/en/environment.md) | Host, workspace, machines, building IPKs |
| [Manifest](docs/en/manifest.md) | All manifest fields |
| [Runtime](docs/en/runtime.md) | Pages, methods, services, settings, data, logs, packaging |
| [Screen](docs/en/screen.md) | Screen Apps: layout, input, fonts, limits |
| [Debugging](docs/en/debugging.md) | Install, logs, method calls, screen diagnostics |
| [Release](docs/en/release.md) | Versions, release builds, publishing |

Chinese versions are in [`docs/zh/`](docs/zh).

## Examples

| Example | Shows | Build with |
| --- | --- | --- |
| [`hello`](examples/hello) | Shell methods, a settings page and a screen App | `onekvm-distro` |
| [`system-info`](examples/system-info) | A page of Vue single-file components built with Vite, shell methods | `onekvm-ext pack` |
| [`static-page`](examples/static-page) | A plain HTML page | `onekvm-ext pack` |
| [`toolbox`](examples/toolbox) | A settings drawer and a floating window in the console Toolbox | `onekvm-ext pack` |
| [`controller-service`](examples/controller-service) | A C++ background service with a page | `onekvm-distro` |
| [`runtime-image`](examples/runtime-image) | Programs in a read-only runtime image | `onekvm-distro` |

## Machines

| Machine (`ONEKVM_MACHINE`) | Devices | Screen | IPK path in `onekvm-distro` |
| --- | --- | --- | --- |
| `onekvm-nanokvm-pro` | NanoKVM Pro Desk | 320×172 | `.oe/build-nanokvm-pro/tmp/deploy/ipk/aarch64_cortex-a53` |
| `onekvm-nanokvm-go` | NanoKVM Go | 284×240 | `.oe/build-nanokvm-go/tmp/deploy/ipk/aarch64_cortex-a53` |
| `onekvm-picokvm` | PicoKVM | 240×240 | `.oe/build-picokvm/tmp/deploy/ipk/arm_cortex-a7t2hf-neon-vfpv4` |
| `onekvm-nanokvm` | NanoKVM Cube, NanoKVM PCIe | None | `.oe/build/tmp/deploy/ipk/riscv64_c906` |
| `onekvm-qemux86-64` | QEMU virtual machine | None | `.oe/build-qemux86-64/tmp/deploy/ipk/x86_64_generic-v3` |

- Packages from `onekvm-ext pack` install on every machine.
- NanoKVM Pro and NanoKVM Go use the same IPK.
- Devices without a screen ignore screen Apps.

## Agent skills

| Skill | Use it to |
| --- | --- |
| [`onekvm-extension-create`](skills/onekvm-extension-create/SKILL.md) | Create an extension or change its manifest, permissions or packaging |
| [`onekvm-extension-environment`](skills/onekvm-extension-environment/SKILL.md) | Set up the workspace and build IPKs |
| [`onekvm-extension-debug`](skills/onekvm-extension-debug/SKILL.md) | Install, test and fix an extension on a device |
| [`onekvm-extension-screen`](skills/onekvm-extension-screen/SKILL.md) | Build or fix a screen App |

To use them, link them into your agent's skill directory. From your extension
repository:

```sh
for dir in .claude/skills .agents/skills; do
  mkdir -p "$dir"
  ln -s "$(realpath ../onekvm-extension-devkit)"/skills/onekvm-extension-* "$dir"/
  echo "/$dir/onekvm-extension-*" >> .git/info/exclude
done
```

Claude Code reads `.claude/skills/`; Codex and most other agents read
`.agents/skills/`. The exclude lines keep the links out of Git. Keep the devkit checkout in place; the links point to
it.

## Repository layout

| Path | Content |
| --- | --- |
| [`tools/onekvm-ext`](tools/onekvm-ext) | Create, check, package, sign, install and debug extensions |
| [`templates/`](templates) | Files used by `onekvm-ext new` |
| [`examples/`](examples) | Working extensions, see [Examples](#examples) |
| [`docs/`](docs) | Guides |
| [`skills/`](skills) | Agent skills |
| [`oe-recipes/`](oe-recipes) | Recipes that build the examples |

## License

MIT. Extensions created with `onekvm-ext new` are MIT too; you can change
that.
