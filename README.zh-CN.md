# OneKVM 插件开发工具包

[English](README.md) | 简体中文

为 OneKVM 设备开发插件（扩展）。插件是一个 IPK 软件包，可以为 Web 界面添加页面，提供命令、后台服务、设备屏幕上的 App，或使用 OneKVM 音视频的网络服务。

## 使用 Coding Agent 开发插件

在编程助手中打开一个本地空文件夹，选择能读写文件并执行命令的模式，然后发送下面的指令。普通网页聊天无法完成此任务。

| 软件 | 使用方式 |
| --- | --- |
| [Claude 桌面版](https://code.claude.com/docs/en/desktop-quickstart) / [ChatGPT 桌面版](https://learn.chatgpt.com/docs/quickstart) | Claude 在侧栏选 **Code**，ChatGPT 在产品选择器选 **Codex** |
| [Cursor](https://cursor.com/docs/agent/modes)、[VS Code Copilot](https://code.visualstudio.com/docs/agents/run/agent-harnesses)、[Gemini Code Assist](https://docs.cloud.google.com/gemini/docs/codeassist/use-agentic-chat-pair-programmer) | 选 **Agent** |
| [Cline](https://docs.cline.bot/core-workflows/plan-and-act) / [OpenCode](https://opencode.ai/docs/agents/) / [Zed](https://zed.dev/docs/ai/agent-profiles) | 分别选 **Act**、**Build**、**Write** |
| Codex CLI、Claude Code、Qwen Code 等命令行工具 | 在项目目录启动工具 |

```text
按当前软件和模式判断，不凭模型名猜。用我的语言回复，切勿照抄清单。普通网页聊天只回复一句，说明当前环境无法处理，需要 Coding Agent，并推荐一款对应工具（ChatGPT → Codex CLI, Claude → Claude Code, Gemini → Antigravity CLI, Grok → Grok Build, Qwen → Qwen Code, Kimi → Kimi Code CLI），然后停止。桌面版、编辑器或终端若只能聊天、只读或仅能规划，请只提示我切换到本软件的编程模式（Claude 侧栏选 Code，ChatGPT 产品选择器选 Codex，Cursor / Grok Build / VS Code Copilot / Gemini Code Assist → Agent, JetBrains AI Chat → Agents, TRAE → Agent window, Devin Local / Windsurf Cascade → Code, Cline → Act, OpenCode → Build, Zed → Write），打开本地项目文件夹后重新发送指令，然后停止。其他软件按实际入口提示，无法确认时建议使用 Coding Agent，不要编造菜单。已在编程模式但无法在项目目录中读写文件并执行命令时，只说明缺少的权限并停止。只有具备这些能力时，才克隆 https://github.com/onekvm/onekvm-extension-devkit.git，按 docs/en/agent-setup.md 搭建 OneKVM 插件开发环境并创建我的第一个插件。
```

助手会先和你确认插件功能和开发方案，再创建并检查插件。你可以要求只在本地验证。想换一种讲解方式，可以直接告诉助手，或运行 `onekvm-ext explain simple|medium|technical`。

> [!WARNING]
> 添加 SSH 公钥后，你的电脑可以用 root 身份登录设备。实机测试完成后，请先运行
> `onekvm-ext untrust root@<device IP>` 删除签名公钥，再在
> **高级设置 → 服务 → SSH 设置 → 允许的 SSH 公钥** 中删除你的 SSH 公钥。
> 如果不再需要 SSH，请在 **高级设置 → 服务** 中停止 SSH 并关闭 **开机启动**。

## 手动开始

| 插件内容 | 构建方式 | 需要 |
| --- | --- | --- |
| Web 页面和 Shell 脚本 | `onekvm-ext pack`：一个 IPK 适用所有设备 | Python 3.10+、Git、GNU Make、GnuPG，Vite 页面另需 Node.js 20 或 22+ 和 npm |
| 原生代码、屏幕 App 或运行时镜像 | `onekvm-distro`：每种架构一个 IPK | x86_64 Linux、Docker 或 Podman、100 GB 以上磁盘；首次构建需要数小时 |

新建的插件是一个计数器，把它改成你要的功能即可。动手前先做计划：
[`onekvm-extension-create`](skills/onekvm-extension-create/SKILL.md#plan) 技能的 *Plan* 一节列出了要决定的事项。

要在设备上试用时，再按[实机调试](docs/zh/debugging.md#准备设备)准备 SSH 客户端和公钥。`trust` 在设备上登记签名公钥，`deploy` 在设备上验签后安装。

### Web 页面和 Shell

在空目录打开终端，创建、检查并打包计数器。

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

检查通过会显示 `ready to build`，打包完成会输出以 `_all.ipk` 结尾的路径。首次打包会在本机创建签名密钥。请保留 IPK 和旁边的 `.asc` 签名文件。

要安装时，在同一终端把示例 IP 换成测试设备的地址。以下操作会安装或替换 `counter` 并启用它。

```sh
device=root@192.168.1.25
"$T" trust "$device"    # 每台设备一次
"$T" deploy "$device" "$ipk"
"$T" invoke "$device" counter increment
```

在 Web 界面中打开 **插件 → 计数器**。修改后重新运行 `pack` 和 `deploy`。
给 `new` 加上 `--vite`，页面就改用 Vite 构建的 Vue 单文件组件（`.vue`）编写。

### 原生代码或屏幕 App

以下命令以 NanoKVM Pro 为例。其他设备请换成[机型](#机型)表中对应的机型和 IPK 路径。

1. 搭建工作区：

   ```sh
   mkdir onekvm && cd onekvm
   git clone https://github.com/onekvm/onekvm-distro.git
   git clone https://github.com/onekvm/onekvm-extension-devkit.git
   (cd onekvm-distro && bash tools/setup_env.sh --machine onekvm-nanokvm-pro)
   ```

2. 创建并注册插件。`--screen-app` 添加屏幕 App；加上 `--backend c` 可用 C 编写命令。

   ```sh
   onekvm-extension-devkit/tools/onekvm-ext new onekvm-extension-counter \
     --name Counter --name-zh 计数器 --name-zh-tw 計數器 --screen-app
   cd onekvm-extension-counter
   git add -A && git commit -m "Create the Counter extension"
   ../onekvm-extension-devkit/tools/onekvm-ext check .
   ../onekvm-extension-devkit/tools/onekvm-ext register .
   ```

3. 构建：

   ```sh
   cd ../onekvm-distro
   ONEKVM_DEBUG_WORKTREES=onekvm-extension-counter make build extension counter
   ```

4. 安装并试用：

   ```sh
   T=../onekvm-extension-devkit/tools/onekvm-ext
   $T trust root@<device IP>    # 每台设备一次
   $T deploy root@<device IP> .oe/build-nanokvm-pro/tmp/deploy/ipk/aarch64_cortex-a53/onekvm-extension-counter_*.ipk
   $T invoke root@<device IP> counter increment
   ```

   在 Web 界面中打开 **插件 → 计数器**，在设备屏幕上打开 **计数器** App。修改后重新执行第 3、4 步。

卸载：`ssh root@<device IP> onekvm-extension remove counter`。日志、方法调用和屏幕错误见[实机调试](docs/zh/debugging.md)；`tools/onekvm-ext --help` 列出所有命令。

## 指南

| 指南 | 内容 |
| --- | --- |
| [开发环境](docs/zh/environment.md) | 主机、工作区、机型、构建 IPK |
| [清单](docs/zh/manifest.md) | 清单的全部字段 |
| [运行时](docs/zh/runtime.md) | 页面、方法、服务、设置、数据、日志、打包 |
| [屏幕 App](docs/zh/screen.md) | 布局、输入、字体、限制 |
| [实机调试](docs/zh/debugging.md) | 安装、日志、方法调用、屏幕诊断 |
| [发布](docs/zh/release.md) | 版本、发布构建、分发 |

## 案例

| 案例 | 内容 | 构建方式 |
| --- | --- | --- |
| [`hello`](examples/hello) | Shell 命令方法、设置页面和屏幕 App | `onekvm-distro` |
| [`system-info`](examples/system-info) | 用 Vite 构建的 Vue 单文件组件页面、Shell 命令方法 | `onekvm-ext pack` |
| [`static-page`](examples/static-page) | 普通 HTML 页面 | `onekvm-ext pack` |
| [`toolbox`](examples/toolbox) | 控制台工具箱中的设置抽屉和浮动窗口 | `onekvm-ext pack` |
| [`controller-service`](examples/controller-service) | 带页面的 C++ 后台服务 | `onekvm-distro` |
| [`runtime-image`](examples/runtime-image) | 只读运行时镜像中的程序 | `onekvm-distro` |

## 机型

| 机型（`ONEKVM_MACHINE`） | 设备 | 屏幕 | IPK 路径（在 `onekvm-distro` 中） |
| --- | --- | --- | --- |
| `onekvm-nanokvm-pro` | NanoKVM Pro Desk | 320×172 | `.oe/build-nanokvm-pro/tmp/deploy/ipk/aarch64_cortex-a53` |
| `onekvm-nanokvm-go` | NanoKVM Go | 284×240 | `.oe/build-nanokvm-go/tmp/deploy/ipk/aarch64_cortex-a53` |
| `onekvm-picokvm` | PicoKVM | 240×240 | `.oe/build-picokvm/tmp/deploy/ipk/arm_cortex-a7t2hf-neon-vfpv4` |
| `onekvm-nanokvm` | NanoKVM Cube、NanoKVM PCIe | 无 | `.oe/build/tmp/deploy/ipk/riscv64_c906` |
| `onekvm-qemux86-64` | QEMU 虚拟机 | 无 | `.oe/build-qemux86-64/tmp/deploy/ipk/x86_64_generic-v3` |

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
for dir in .claude/skills .agents/skills; do
  mkdir -p "$dir"
  ln -s "$(realpath ../onekvm-extension-devkit)"/skills/onekvm-extension-* "$dir"/
  echo "/$dir/onekvm-extension-*" >> .git/info/exclude
done
```

Claude Code 读取 `.claude/skills/`，Codex 和多数其他代理读取 `.agents/skills/`。写入 exclude 的几行让这些链接不进入 Git。链接指向开发工具包仓库，请保留它。

## 仓库结构

| 路径 | 内容 |
| --- | --- |
| [`tools/onekvm-ext`](tools/onekvm-ext) | 创建、检查、打包、签名、安装和调试插件 |
| [`templates/`](templates) | `onekvm-ext new` 使用的模板 |
| [`examples/`](examples) | 可运行的插件，见[案例](#案例) |
| [`docs/`](docs) | 指南 |
| [`skills/`](skills) | 代理技能 |
| [`oe-recipes/`](oe-recipes) | 构建示例的配方 |

## 许可证

MIT。`onekvm-ext new` 创建的插件也默认使用 MIT，可自行更改。
