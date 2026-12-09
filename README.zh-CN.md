# OneKVM 插件开发工具包

[English](README.md) | 简体中文

## 用编码代理开始

在空目录中打开 Claude Code、Codex 或其他编码代理，发送：

```text
克隆 https://github.com/onekvm/onekvm-extension-devkit.git，阅读并按其中的 docs/agent-setup.md 帮我搭建 OneKVM 插件开发环境，并创建第一个插件。
```

代理只问你要做什么、要设备的访问权限，其余由它自己查看和完成。

> [!WARNING]
> 开发期间，你的电脑可以用 root 身份通过 SSH 登录设备。完成后，请在
> **高级设置 → 服务 → SSH 设置 → 允许的 SSH 公钥** 中删除你的公钥。
> 如果不再需要 SSH，请在 **高级设置 → 服务** 中停止 SSH 并关闭 **开机启动**。

## 包含什么

开发 OneKVM 插件所需的工具、模板、示例、指南和代理技能。

插件是一个 IPK 软件包，由 `manifest.json` 声明它提供的功能：

| 组成 | 说明 |
| --- | --- |
| Web 页面 | OneKVM Web 界面中的页面 |
| 命令方法 | 供页面、屏幕或 API 调用的短命令 |
| 服务或控制器 | 常驻进程 |
| 屏幕 App、小组件或主屏 | 设备屏幕上的内容 |
| 协议 | 使用 OneKVM 音视频的网络服务 |

| 路径 | 内容 |
| --- | --- |
| [`tools/onekvm-ext`](tools/onekvm-ext) | 创建、检查、打包、安装和调试插件 |
| [`templates/`](templates) | `onekvm-ext new` 使用的模板 |
| [`examples/hello/`](examples/hello) | 命令方法、设置页面和屏幕 App |
| [`examples/`](examples) | 更多示例：静态页面、工具箱窗口、控制器、运行时镜像 |
| [`docs/`](docs) | 指南 |
| [`skills/`](skills) | 代理技能 |
| [`oe-recipes/`](oe-recipes) | 构建示例的配方 |

## 手动开始

按插件内容选择构建方式：

| 插件内容 | 构建方式 | 需要 |
| --- | --- | --- |
| Web 页面和 Shell 脚本 | `onekvm-ext pack`：一个 IPK 适用所有设备 | Python 3.10+、Git、Make、SSH |
| 原生代码、屏幕 App 或运行时镜像 | `onekvm-distro`：每种架构一个 IPK | x86_64 Linux、Docker 或 Podman、100 GB 以上磁盘。首次构建需要数小时 |

两种方式都要先把 SSH 公钥添加到设备，见[实机调试](docs/debugging.zh-CN.md#准备设备)。完成后按上方警告删除公钥。

### Web 页面和 Shell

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

在 Web 界面中打开 **插件 → 天气**。修改后重新运行 `pack` 和 `deploy`。

### 原生代码或屏幕 App

1. 搭建工作区：

   ```sh
   mkdir onekvm && cd onekvm
   git clone https://github.com/onekvm/onekvm-distro.git
   git clone https://github.com/onekvm/onekvm-extension-devkit.git
   (cd onekvm-distro && bash tools/setup_env.sh --machine onekvm-nanokvm-pro)
   ```

2. 创建并注册插件：

   ```sh
   onekvm-extension-devkit/tools/onekvm-ext new onekvm-extension-weather \
     --name Weather --name-zh 天气 --name-zh-tw 天氣 --screen-app
   cd onekvm-extension-weather
   git add -A && git commit -m "Create the Weather extension"
   ../onekvm-extension-devkit/tools/onekvm-ext check .
   ../onekvm-extension-devkit/tools/onekvm-ext register .
   ```

3. 构建：

   ```sh
   cd ../onekvm-distro
   ONEKVM_DEBUG_WORKTREES=onekvm-extension-weather \
     make ONEKVM_MACHINE=onekvm-nanokvm-pro build extension weather
   ```

4. 安装并试用：

   ```sh
   T=../onekvm-extension-devkit/tools/onekvm-ext
   $T deploy root@<device IP> .oe/build-nanokvm-pro/tmp/deploy/ipk/aarch64_cortex-a53/onekvm-extension-weather_*.ipk
   $T invoke root@<device IP> weather increment
   $T logs root@<device IP> weather
   ```

   在 Web 界面中打开 **插件 → 天气**，在设备屏幕上打开 **天气** App。

运行 `tools/onekvm-ext --help` 查看所有命令。

## 指南

| 指南 | 内容 |
| --- | --- |
| [开发环境](docs/environment.zh-CN.md) | 主机、工作区、机型、构建 IPK |
| [清单](docs/manifest.zh-CN.md) | 清单的全部字段 |
| [运行时](docs/runtime.zh-CN.md) | 页面、方法、服务、设置、数据、日志、打包 |
| [屏幕 App](docs/screen.zh-CN.md) | 布局、输入、字体、限制 |
| [实机调试](docs/debugging.zh-CN.md) | 安装、日志、方法调用、屏幕诊断 |
| [发布](docs/release.zh-CN.md) | 版本、发布构建、分发 |

## 机型

| 机型（`ONEKVM_MACHINE`） | 设备 | IPK 目录 | 屏幕 |
| --- | --- | --- | --- |
| `onekvm-nanokvm-pro` | NanoKVM Pro Desk | `aarch64_cortex-a53` | 320×172 |
| `onekvm-nanokvm-go` | NanoKVM Go | `aarch64_cortex-a53` | 284×240 |
| `onekvm-picokvm` | PicoKVM | `arm_cortex-a7t2hf-neon-vfpv4` | 240×240 |
| `onekvm-nanokvm` | NanoKVM Cube、NanoKVM PCIe | `riscv64_c906` | 无 |
| `onekvm-qemux86-64` | QEMU 虚拟机 | `x86_64_generic-v3` | 无 |

- `onekvm-ext pack` 生成的软件包可安装在所有机型上。
- NanoKVM Pro 和 NanoKVM Go 使用同一个 IPK。
- 没有屏幕的设备不显示屏幕 App。

## 代理技能

| 技能 | 用途 |
| --- | --- |
| [`onekvm-extension-create`](skills/onekvm-extension-create/SKILL.md) | 创建插件，或修改清单、权限和打包方式 |
| [`onekvm-extension-environment`](skills/onekvm-extension-environment/SKILL.md) | 搭建工作区并构建 IPK |
| [`onekvm-extension-debug`](skills/onekvm-extension-debug/SKILL.md) | 在设备上安装、测试和修复插件 |
| [`onekvm-extension-screen`](skills/onekvm-extension-screen/SKILL.md) | 构建或修复屏幕 App |

在插件仓库中把技能链接到代理的技能目录：

```sh
mkdir -p .claude/skills
ln -s "$(realpath ../onekvm-extension-devkit)"/skills/onekvm-extension-* .claude/skills/
echo '/.claude/skills/onekvm-extension-*' >> .git/info/exclude
```

Codex 和多数其他代理使用 `.agents/skills/`。最后一行让这些链接不进入 Git。链接指向开发工具包仓库，请保留它。

## 许可证

MIT。`onekvm-ext new` 创建的插件也默认使用 MIT，可自行更改。
