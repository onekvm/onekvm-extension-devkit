# OneKVM extension devkit

English | [简体中文](README.zh-CN.md)

## Start with a coding agent

Open Claude Code, Codex or another coding agent in an empty directory and
send:

```text
Clone https://github.com/onekvm/onekvm-extension-devkit.git, then read and follow its docs/en/agent-setup.md to set up a OneKVM extension workspace and create my first extension.
```

The agent asks what you want to build and for access to your device, then
works out the rest.

> [!WARNING]
> Development gives your computer root SSH access to the device. When you are
> done, remove your key under **Advanced settings → Services → SSH settings →
> Allowed SSH public keys**. If you no longer need SSH, stop it and turn off
> **Start at boot** under **Advanced settings → Services**.

## What's here

Tools, templates, examples, guides and agent skills for building OneKVM
extensions (plugins).

An extension is an IPK package. Its `manifest.json` declares what it adds:

| Part | What it is |
| --- | --- |
| Web page | A page in the OneKVM web UI |
| Command methods | Short commands called by the page, the screen or the API |
| Service or controller | A long-running process |
| Screen App, widget or home | Content on the device screen |
| Protocol | A network service that uses OneKVM audio and video |

| Path | Content |
| --- | --- |
| [`tools/onekvm-ext`](tools/onekvm-ext) | Create, check, package, install and debug extensions |
| [`templates/`](templates) | Files used by `onekvm-ext new` |
| [`examples/hello/`](examples/hello) | Command methods, a settings page and a screen App |
| [`examples/`](examples) | More examples: static page, toolbox window, controller, runtime image |
| [`docs/`](docs) | Guides |
| [`skills/`](skills) | Agent skills |
| [`oe-recipes/`](oe-recipes) | Recipes that build the examples |

## Start by hand

Choose by what your extension contains:

| Contains | Build with | You need |
| --- | --- | --- |
| Web page and shell scripts | `onekvm-ext pack`: one IPK for all devices | Python 3.10+, Git, Make, SSH |
| Native code, a screen App or a runtime image | `onekvm-distro`: one IPK per architecture | x86_64 Linux, Docker or Podman, 100+ GB of disk. The first build takes hours |

Either way, add your SSH key to the device first: see
[Debugging](docs/en/debugging.md#prepare-the-device). Remove it when you are
done, as in the warning above.

### Web page and shell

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

Open **Plugins → Weather** in the web UI. After a change, run `pack` and
`deploy` again.

### Native code or a screen App

1. Set up the workspace:

   ```sh
   mkdir onekvm && cd onekvm
   git clone https://github.com/onekvm/onekvm-distro.git
   git clone https://github.com/onekvm/onekvm-extension-devkit.git
   (cd onekvm-distro && bash tools/setup_env.sh --machine onekvm-nanokvm-pro)
   ```

2. Create the extension and register it:

   ```sh
   onekvm-extension-devkit/tools/onekvm-ext new onekvm-extension-weather \
     --name Weather --name-zh 天气 --name-zh-tw 天氣 --screen-app
   cd onekvm-extension-weather
   git add -A && git commit -m "Create the Weather extension"
   ../onekvm-extension-devkit/tools/onekvm-ext check .
   ../onekvm-extension-devkit/tools/onekvm-ext register .
   ```

3. Build:

   ```sh
   cd ../onekvm-distro
   ONEKVM_DEBUG_WORKTREES=onekvm-extension-weather \
     make ONEKVM_MACHINE=onekvm-nanokvm-pro build extension weather
   ```

4. Install and try it:

   ```sh
   T=../onekvm-extension-devkit/tools/onekvm-ext
   $T deploy root@<device IP> .oe/build-nanokvm-pro/tmp/deploy/ipk/aarch64_cortex-a53/onekvm-extension-weather_*.ipk
   $T invoke root@<device IP> weather increment
   $T logs root@<device IP> weather
   ```

   Open **Plugins → Weather** in the web UI and the **Weather** App on the
   device screen.

Run `tools/onekvm-ext --help` for all commands.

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

## Machines

| Machine (`ONEKVM_MACHINE`) | Devices | IPK directory | Screen |
| --- | --- | --- | --- |
| `onekvm-nanokvm-pro` | NanoKVM Pro Desk | `aarch64_cortex-a53` | 320×172 |
| `onekvm-nanokvm-go` | NanoKVM Go | `aarch64_cortex-a53` | 284×240 |
| `onekvm-picokvm` | PicoKVM | `arm_cortex-a7t2hf-neon-vfpv4` | 240×240 |
| `onekvm-nanokvm` | NanoKVM Cube, NanoKVM PCIe | `riscv64_c906` | None |
| `onekvm-qemux86-64` | QEMU virtual machine | `x86_64_generic-v3` | None |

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
mkdir -p .claude/skills
ln -s "$(realpath ../onekvm-extension-devkit)"/skills/onekvm-extension-* .claude/skills/
echo '/.claude/skills/onekvm-extension-*' >> .git/info/exclude
```

Use `.agents/skills/` for Codex and most other agents. The last line keeps
the links out of Git. Keep the devkit checkout in place; the links point to
it.

## License

MIT. Extensions created with `onekvm-ext new` are MIT too; you can change
that.
