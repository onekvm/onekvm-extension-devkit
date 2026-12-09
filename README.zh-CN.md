# OneKVM 插件开发工具包

[English](README.md) | 简体中文

## 使用编码代理快速开始

在空目录中启动 Claude Code、Codex 或其他编码代理，发送这一句：

```text
克隆 https://github.com/onekvm/onekvm-extension-devkit.git，阅读并按其中的 docs/agent-setup.md 帮我搭建 OneKVM 插件开发环境，并创建第一个插件。
```

代理会问你设备机型和插件要做什么；插件不含编译代码时不搭建构建环境；安装软件或操作设备前也会先征求你的同意。

## 概览

为 OneKVM 设备开发插件。工具包包含脚手架和设备调试工具、模板、清单校验器、
可运行的示例、设备屏幕和实机调试指南，以及供编码代理使用的技能。

插件以 IPK 软件包的形式安装在 `/data/onekvm/apps/<id>/<version>/` 下。
扩展宿主通过插件的 `manifest.json` 识别它提供的功能。

| 组成 | 用途 |
| --- | --- |
| Web 页面 | OneKVM Web 界面中的设置页或工具页，支持 Vue、HTML 或自动生成的表单 |
| 命令方法 | 供页面、屏幕或 API 调用的短时命令 |
| 服务或控制器 | 由宿主管理的常驻进程 |
| 屏幕 App、小组件或主屏 | 在带屏幕的机型上显示内容 |
| 协议 | 使用 OneKVM 音视频的网络服务 |

## 目录

| 路径 | 内容 |
| --- | --- |
| [`tools/onekvm-ext`](tools/onekvm-ext) | 创建、检查、打包和注册插件，在设备上安装、调用和检查插件 |
| [`templates/`](templates) | `onekvm-ext new` 复制的文件，包括 Shell 或 C 后端、Vue 页面和屏幕 App |
| [`examples/hello/`](examples/hello) | `onekvm-ext new --screen-app` 生成的示例，包含命令方法、设置页面和屏幕 App |
| [`examples/`](examples) | 其他运行模式，包括静态页面、工具箱窗口、控制器服务和只读运行时镜像 |
| [`docs/`](docs) | 下文列出的指南 |
| [`skills/`](skills) | 供编码代理使用的技能 |
| [`oe-recipes/`](oe-recipes) | 用于构建示例的 OpenEmbedded 层 |

## 手动开始

电脑上需要准备什么，取决于插件包含的内容：

| 插件内容 | 构建方式 | 主机要求 |
| --- | --- | --- |
| Web 页面、Shell 命令和 Shell 服务 | `onekvm-ext pack`：一个 IPK 适用于所有机型 | Python 3.10+、Git、GNU Make、SSH |
| 原生程序（C、C++、Rust、Go）、屏幕 App、运行时镜像 | `onekvm-distro`：每种机型架构各一个 IPK | 装有 Docker 或 Podman、磁盘远超 100 GB 的 x86_64 Linux；首次构建需要数小时。见[开发环境](docs/environment.zh-CN.md) |

### Web 页面和 Shell：无需构建环境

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

在 Web 界面中打开 **插件 → 天气**。每次修改后重新运行 `pack` 和 `deploy`，每个软件包都会得到更新的开发版本号。
[实机调试](docs/debugging.zh-CN.md)介绍了如何通过 SSH 登录，以及后续的调试步骤。

### 原生代码或屏幕 App

1. 创建工作区，将发行版和开发工具包放在同一目录下。

   ```sh
   mkdir onekvm && cd onekvm
   git clone https://github.com/onekvm/onekvm-distro.git
   git clone https://github.com/onekvm/onekvm-extension-devkit.git
   (cd onekvm-distro && bash tools/setup_env.sh --machine onekvm-nanokvm-pro)
   ```

2. 在工作区创建插件，并将它注册到发行版。

   ```sh
   onekvm-extension-devkit/tools/onekvm-ext new onekvm-extension-weather \
     --name Weather --name-zh 天气 --name-zh-tw 天氣 --screen-app
   cd onekvm-extension-weather
   git add -A && git commit -m "Create the Weather extension"
   ../onekvm-extension-devkit/tools/onekvm-ext check .
   ../onekvm-extension-devkit/tools/onekvm-ext register .
   ```

3. 从工作树构建 IPK。

   ```sh
   cd ../onekvm-distro
   ONEKVM_DEBUG_WORKTREES=onekvm-extension-weather \
     make ONEKVM_MACHINE=onekvm-nanokvm-pro build extension weather
   ```

4. 将 IPK 安装到开发设备上试用。

   ```sh
   T=../onekvm-extension-devkit/tools/onekvm-ext
   $T deploy root@<device IP> .oe/build-nanokvm-pro/tmp/deploy/ipk/aarch64_cortex-a53/onekvm-extension-weather_*.ipk
   $T invoke root@<device IP> weather increment
   $T logs root@<device IP> weather
   ```

   在 Web 界面中打开 **插件 → 天气**，并在设备屏幕上打开 **天气** App。
   [实机调试](docs/debugging.zh-CN.md)介绍了如何通过 SSH 登录，以及后续的调试步骤。

运行 `tools/onekvm-ext --help` 可查看所有命令。每条命令也有自己的 `--help`。

## 指南

| 指南 | 内容 |
| --- | --- |
| [开发环境](docs/environment.zh-CN.md) | 主机准备、工作区结构、机型、本地组件锁文件、构建 IPK |
| [清单](docs/manifest.zh-CN.md) | 清单中的所有字段，以及权限、能力、方法和扩展项 |
| [运行时](docs/runtime.zh-CN.md) | 运行模式的选择、页面、命令方法、控制器、设置、数据、日志和打包 |
| [屏幕 App](docs/screen.zh-CN.md) | 布局、输入、后端调用、字体、限制、构建和检查 |
| [实机调试](docs/debugging.zh-CN.md) | 在设备上安装、编辑到构建再到安装的流程、日志、方法调用和屏幕诊断 |
| [发布](docs/release.zh-CN.md) | 版本、固定提交构建、分发软件包和自建签名软件源 |

每份指南均有简体中文版（`*.zh-CN.md`）。

## 机型

| 机型（`ONEKVM_MACHINE`） | 设备 | IPK 目录 | 屏幕 |
| --- | --- | --- | --- |
| `onekvm-nanokvm-pro` | NanoKVM Pro Desk | `aarch64_cortex-a53` | 有（320×172） |
| `onekvm-nanokvm-go` | NanoKVM Go | `aarch64_cortex-a53` | 有（284×240） |
| `onekvm-picokvm` | PicoKVM | `arm_cortex-a7t2hf-neon-vfpv4` | 有（240×240） |
| `onekvm-nanokvm` | NanoKVM Cube、NanoKVM PCIe | `riscv64_c906` | 无 |
| `onekvm-qemux86-64` | QEMU 虚拟机 | `x86_64_generic-v3` | 无 |

NanoKVM Pro 和 NanoKVM Go 的软件包架构相同，同一份 IPK 可在两者上安装。
`onekvm-ext pack` 生成的软件包架构为 `all`，可在所有机型上安装。
屏幕 App 与架构无关，只有带屏幕的机型会显示它。

## 编码代理技能

[`skills/`](skills) 中有四项技能，均采用通用的 `SKILL.md` 格式。

| 技能 | 用途 |
| --- | --- |
| [`onekvm-extension-create`](skills/onekvm-extension-create/SKILL.md) | 创建插件，或修改其清单、权限、打包方式或配方 |
| [`onekvm-extension-environment`](skills/onekvm-extension-environment/SKILL.md) | 搭建工作区并构建 IPK |
| [`onekvm-extension-debug`](skills/onekvm-extension-debug/SKILL.md) | 在设备上安装、调用、检查和修复插件 |
| [`onekvm-extension-screen`](skills/onekvm-extension-screen/SKILL.md) | 构建或修复屏幕 App |

将这些目录以符号链接的方式加入代理的技能目录，即可启用这些技能。以下在插件仓库中以 `.claude/skills/` 为例。

```sh
mkdir -p .claude/skills
ln -s "$(realpath ../onekvm-extension-devkit)"/skills/onekvm-extension-* .claude/skills/
echo '/.claude/skills/onekvm-extension-*' >> .git/info/exclude
```

最后一行让这些指向本机路径的链接不会被提交。根据需要，将 `.claude/skills/` 换成 `.agents/skills/` 或代理读取的目录。
技能以仓库根目录为基准引用本仓库中的文件，因此请将开发工具包仓库保留在工作区中。

## 要求

- `tools/onekvm-ext` 和校验器需要 Python 3.10 或更新版本，无需安装其他 Python 软件包。
- 原生代码和屏幕 App：能读取 `kas/components-local.lock` 的 `onekvm-distro` 工作副本。
  `make config show` 会显示 `ONEKVM_LOCAL_COMPONENT_LOCK`。
- 一台运行开发镜像的 OneKVM 设备，或一台可用管理员身份登录并添加 SSH 公钥的 OneKVM 设备。

## 许可证

MIT，见 [LICENSE](LICENSE)。`onekvm-ext new` 创建的插件默认使用同一许可证，可按需要更改。
