# 开发环境

[English](../en/environment.md) | 简体中文

使用 OneKVM 的 OpenEmbedded 发行版（[`onekvm-distro`](https://github.com/onekvm/onekvm-distro)）构建插件。
构建在容器内使用与设备镜像相同的工具链、C 库和打包规则，在生成 IPK 之前会检查软件包。
设备上的二进制文件必须用这套工具链编译。

## 不使用构建环境

不含编译代码的插件不需要 `onekvm-distro`。对于 Web 页面加 Shell 命令或 Shell 服务的插件，
`tools/onekvm-ext pack <extension directory>` 会运行 `make install`、检查清单，并生成一个
`Architecture: all`、适用于所有机型的 IPK，同时用你的密钥签名（`<package>.asc`）。
它不接受原生程序、屏幕 App 和运行时镜像，这些请按下文构建。

| Web 页面 | 写法 | 主机工具 |
| --- | --- | --- |
| `onekvm-ext new` | `web/page.js`：用 Web 界面提供的 Vue 和 Naive UI 编写 Vue 3 渲染函数，无需构建 | Python 3.10+、Git、GNU Make、GnuPG、SSH 客户端 |
| `onekvm-ext new --vite` | `web/src/*.vue`：Vue 3 单文件组件，由 Vite 构建为 `web/dist/page.js` | 同上，另需 Node.js 20 或 22+ 及 pnpm |

使用 Vite 时，首次构建或 `package.json`、`pnpm-lock.yaml` 变化后，`make install` 会运行
`pnpm install --frozen-lockfile`。源码或依赖变化后会运行 `pnpm run build:web`。
OE 配方则用 `onekvm-web` 类构建页面。页面可以使用的内容见[运行时](runtime.md#vue-单文件组件)。

## 主机

| 要求 | 说明 |
| --- | --- |
| Linux、x86_64 | 磁盘空间和内存充足时，也可以使用虚拟机或 WSL2 |
| Git、GNU Make、Python 3.10+、GnuPG、OpenSSL、`flock` | `tools/setup_env.sh` 会检查这些工具 |
| Docker 或 Podman | 构建在固定版本的 kas 容器中运行。Docker 守护进程不可用时会使用 Podman，也可用 `ONEKVM_CONTAINER_ENGINE=docker\|podman` 指定 |
| 空间和时间 | 首次为某个机型构建时会下载源码，并构建工具链和许多软件包。预留远超 100 GB 的磁盘空间和数小时。后续插件构建会复用这些产物，通常只需几分钟 |

## 工作区

将所有仓库放在同一目录下。构建会把 `onekvm-distro` 的父目录挂载到容器的 `/sources`，
所以插件仓库必须和 `onekvm-distro` 同级。

```text
onekvm/                         工作区（名称不限）
├── onekvm-distro/              构建入口
├── onekvm-extension-devkit/    本仓库
└── onekvm-extension-weather/   你的插件（Git 仓库）
```

```sh
mkdir onekvm && cd onekvm
git clone https://github.com/onekvm/onekvm-distro.git
git clone https://github.com/onekvm/onekvm-extension-devkit.git
cd onekvm-distro
bash tools/setup_env.sh --machine onekvm-nanokvm-pro
make config show
```

`setup_env.sh` 会检查主机、拉取 kas 镜像，并把默认机型写入 `.env`。
如需为单次命令指定其他机型，使用 `make ONEKVM_MACHINE=<machine> ...`，将机型作为 Make 参数传入。
`make config show` 会显示当前机型、构建目录和使用的本地组件锁文件。
`make help` 和 `make build help` 会列出可用命令。

## 机型

| `ONEKVM_MACHINE` | 设备 | `TARGET_ARCH`（清单中的 `architecture`） | IPK 目录 |
| --- | --- | --- | --- |
| `onekvm-nanokvm-pro` | NanoKVM Pro | `aarch64` | `aarch64_cortex-a53` |
| `onekvm-nanokvm-go` | NanoKVM Go | `aarch64` | `aarch64_cortex-a53` |
| `onekvm-picokvm` | PicoKVM | `arm` | `arm_cortex-a7t2hf-neon-vfpv4` |
| `onekvm-nanokvm` | NanoKVM Cube、NanoKVM PCIe | `riscv64` | `riscv64_c906` |
| `onekvm-qemux86-64` | QEMU 虚拟机 | `x86_64` | `x86_64_generic-v3` |

每个机型在 `onekvm-distro/.oe/` 下都有自己的构建目录。`make config show` 将其显示为
`KAS_BUILD_DIR`，其中的 `/work/<name>` 对应主机上的 `.oe/<name>`。
IPK 输出到 `<build directory>/tmp/deploy/ipk/<IPK directory>/`。

没有实机时，可以构建 QEMU 镜像（`make ONEKVM_MACHINE=onekvm-qemux86-64 build image`），
按发行版 README 中的说明启动，再在其中测试页面和方法。QEMU 虚拟机没有设备屏幕。

## 注册插件

发行版构建锁文件中列出的组件。将自己的仓库添加到 Git 忽略的
`onekvm-distro/kas/components-local.lock` 中，每个仓库一行。

```text
# key|repository|URL|commit|layer|recipes
weather|onekvm-extension-weather|file:///sources/onekvm-extension-weather|<40-hex commit>|oe-recipes|onekvm-extension-weather
```

| 字段 | 含义 |
| --- | --- |
| key | `make build extension <key>` 使用的名称，填插件 ID |
| repository | 工作区中的目录名 |
| URL | 使用工作区中的仓库时，填 `file:///sources/<repository>` |
| commit | 固定提交构建使用的提交。只构建工作树时，填 40 个零 |
| layer | 仓库内 OE 层的路径 |
| recipes | 配方名（PN），以逗号分隔 |

`onekvm-ext register <extension directory>` 会根据当前 `HEAD` 写入或替换这一行。
如果从固定提交构建，请在提交后再次运行该命令。请确保仓库未同时列入发行版跟踪的锁文件。
如需将锁文件放在其他位置，设置 `ONEKVM_LOCAL_COMPONENT_LOCK=<绝对路径>`；构建和 `onekvm-ext register` 都会读取它。

## 构建

用以下命令构建工作树，未提交的改动也会纳入构建。

```sh
cd onekvm-distro
ONEKVM_DEBUG_WORKTREES=onekvm-extension-weather \
  make ONEKVM_MACHINE=onekvm-nanokvm-pro build extension weather
```

工作树有改动时，软件包修订号会加上 `.debug<UTC time>` 后缀，安装新的 IPK 时会替换上一版。
未设置 `ONEKVM_DEBUG_WORKTREES` 时，构建会使用锁文件对应行中的提交。

| 命令 | 结果 |
| --- | --- |
| `make build extension <key> [<key>...]` | 构建锁文件对应各行中所有配方的 IPK |
| `make build extension onekvm-extension-<id>` | 按包名构建一条配方 |
| `make build package <PN>` | 构建任意其他配方 |
| `make dev shell` | 在构建容器中打开 Shell，可运行 `bitbake -e` 等命令 |

同一机型的构建共用一个构建目录，并等待其他构建释放锁。请让等待中的命令继续运行。
如果还有其他构建使用同一目录，请在构建完成后立即将 IPK 复制到别处。

## 配方与 Makefile

`onekvm-ext new` 会生成这两个文件。配方继承 `onekvm-extension`，有屏幕 App 时也继承
`onekvm-screen-app`，并调用仓库的 Makefile。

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

保留 `-C ${S}`，因为工作树构建在单独的目录中编译。
使用环境中的 `$(CC)`、`$(CFLAGS)` 和 `$(LDFLAGS)`，NanoKVM 构建会通过这些变量传入
C906 处理器核心所需的 `-mno-fence-tso`（见[运行时](runtime.md#nanokvm-原生代码)）。
使用 CMake、Rust、Go 或 pnpm 构建时，见[运行时](runtime.md#构建与安装)。

## 常见问题

| 消息 | 解决办法 |
| --- | --- |
| `unknown extension '<key>'` | 锁文件中没有这个键。运行 `onekvm-ext register`，或检查 `make config show` |
| `missing source repository: …` | 确保仓库与 `onekvm-distro` 同级，并且是 Git 仓库 |
| `debug worktree does not exist: …` | `ONEKVM_DEBUG_WORKTREES` 应填写锁文件 `repository` 字段中的仓库目录名 |
| `duplicate component repository …` | 同一个仓库列在两个锁文件中，删除其中一行 |
| `waiting for … build lock` | 有其他构建正在使用同一构建目录，等其完成后就会继续 |
| `fence-tso` QA 警告 | NanoKVM 代码在编译时没有使用配方提供的编译器选项 |
| 获取提交 `0000…` 失败 | 固定提交构建的锁文件条目缺少提交。提交后再次运行 `onekvm-ext register`，或通过 `ONEKVM_DEBUG_WORKTREES` 构建 |
