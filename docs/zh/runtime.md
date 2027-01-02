# 插件运行时

[English](../en/runtime.md) | 简体中文

## 仓库结构

`onekvm-ext new` 会创建以下目录结构。

```text
onekvm-extension-<id>/
├── LICENSE
├── README.md
├── Makefile            构建和安装规则（或 CMakeLists.txt）
├── manifest.json.in    含 @VERSION@ 和 @ARCH@ 的清单
├── bin/ or src/        命令方法和服务
├── web/                页面资源
├── screen-app/         可选的屏幕 App
└── oe-recipes/         包含配方的 OpenEmbedded 层
```

仓库负责构建和安装插件的全部内容。配方将 `VERSION`、`ARCH`、`DESTDIR` 和安装前缀
`/data/onekvm/apps/<id>/<version>` 传给仓库的安装目标。

## 选择运行模式

| 模式 | 适用场景 | 主要清单字段 |
| --- | --- | --- |
| 静态页面 / HTML | Core 只需提供软件包内的浏览器资源 | `page`、可选的 `file` 路由和简单的健康检查程序 |
| 命令方法 | UI 或 API 需要调用软件包内的短时命令行程序 | `methods[].name`、`command` 和 `args`，常驻进程可另加 `entrypoint` |
| 旧式服务 | 一个常驻进程可以管理自己的生命周期 | `entrypoint`，可选 `settings_reload` 和 `lifecycle` |
| 控制器 | 设置或方法需要管理多个具名的进程或操作 | `controller`、`methods` 和 `services` |
| 协议 | 网络协议需要使用 OneKVM 音视频 | `kind: protocol`、`network` 和媒体能力 |

普通设置优先使用由宿主渲染的 `layout` 页面。
界面需要更复杂的状态、校验或方法调用时，再使用 Vue 页面。

## 命令方法

每次调用命令方法时，宿主会运行软件包中的程序，无需常驻进程。
即使完全没有配置 `entrypoint`、`controller` 或 `healthcheck`，插件也能启用。

```json
"methods": [
  {"name": "status", "command": ["bin/weather", "status"]},
  {
    "name": "set_city",
    "command": ["bin/weather", "set-city"],
    "args": [
      {"name": "city", "type": "string", "required": true},
      {"name": "api_key", "type": "string", "required": false, "secret": true}
    ],
    "timeout_seconds": 15,
    "writes_userdata": true
  }
]
```

宿主按以下步骤处理每次调用。

1. 拒绝含有未知字段、缺少必填字段或字段类型有误的请求。支持 `string`、`integer`、`number` 和 `boolean`，必填参数排在前面。
2. 按声明顺序将非机密参数值追加到 `command`。命令行参数中不会出现机密值。
3. 在插件的沙箱中运行程序，通过标准输入传入完整的请求 JSON，并返回程序在标准输出中写入的单个 JSON 值。

即使不使用标准输入，也要将其读完。将诊断信息写到标准错误。输入和输出各自限制为 1 MiB。
默认超时为 10 秒，`timeout_seconds` 可设为 1 到 30 秒。
方法会修改数据目录中的文件时，请设置 `writes_userdata`，这样宿主会让它与软件包变更串行执行。
插件被禁用时，只有将 `available_when_disabled` 设为 `true` 的方法才会接受调用。
协议详见 [extension-command-method-v1](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-command-method-v1.md)。

## 页面渲染方式

### HTML

宿主加载软件包中 `web/` 下的一个 `.html` 文件。只有用户还需要独立 URL 时，才另行声明 `file` 路由。
使用 `auth: session` 启用 Core 会话保护。`passthrough` 仅转发 `Authorization` 请求头，由插件自行校验。

### Layout

宿主直接根据 `settings_schema` 和 `web/page.json` 生成表单。这种方式所需内容最少，界面也最统一。
布局文档包含版本、列数和已本地化的分组，各组列出对应的设置项名称。

### Vue

使用宿主运行时注册组件。请勿在插件内打包 Vue 或 Naive UI。

```js
(() => {
  const runtime = window.OneKVMPluginUI.v1
  const { defineComponent, h } = runtime.vue

  const Page = defineComponent({
    props: { host: { type: Object, required: true } },
    setup(props) {
      return () => h('p', `Extension: ${props.host.extension.value.id}`)
    },
  })

  runtime.register('example-service', {
    apiVersion: 1,
    component: Page,
  })
})()
```

页面宿主提供以下属性和方法。

- `extension` 提供响应式的插件状态和设置。
- `getStatus()` 获取当前 OneKVM 状态。
- `assetURL(path)` 获取软件包中带版本的资源 URL。
- `invoke(method, payload)` 调用已声明的方法。
- `registerSettings(adapter)` 将自定义设置接入宿主的 **保存** 和 **重新加载** 按钮。
- `saveSettings()` 请求保存设置。

使用 `runtime.i18n.createMessages()` 或 `createTranslator()`，至少提供英文（默认）、简体中文和繁体中文文案表。
将所有插件文案保留在插件内部。请勿将它们添加到 OneKVM UI。

### Vue 单文件组件

`onekvm-ext new --vite` 把页面写成 `web/src/` 下的 `.vue` 文件，并生成 `vite.config.js`，
将它们构建为一个脚本 `web/dist/page.js`。脚本从 Web 界面导入 `vue` 和 `naive-ui`
（`OneKVMPluginUI.v1.vue` 和 `OneKVMPluginUI.v1.naive`），不打包它们。

- Web 界面只向页面提供一组固定的 Vue 函数，清单见 `vite.config.js`。编译后的页面用到其他函数时构建会失败，
  例如 `v-show` 需要的 `vShow`，请改用 `v-if`。自己的组件中使用 `<slot>` 需要 `renderSlot`，请改用 props 传入内容。
- Naive UI 全部可用。
- 样式写在 `web/src/page.css` 中，由 `main.js` 传给 `register`。页面打开期间这些样式作用于整个 Web 界面，
  请保留 `ext-<id>-` 类名前缀。`.vue` 文件中的 `<style>` 块不会加载，并且会使构建失败。
- 提交 `pnpm-lock.yaml`，`pnpm install --frozen-lockfile` 和 OE 配方都会安装其中锁定的版本。

[`examples/system-info`](../../examples/system-info) 是一个完整的页面，包含两个组件、一个定时调用的方法和一项设置。

## 控制器工作流程

控制器以短时进程运行。只从标准输入读取一个事件，只向标准输出写入一个 JSON 执行计划，并将诊断信息写到标准错误。

事件始终包含以下字段。

```json
{
  "api_version": 1,
  "event": "config_changed",
  "extension_id": "example-service",
  "revision": 3,
  "enabled": true,
  "settings": {},
  "reason": "configure",
  "changed_keys": ["message"]
}
```

`invoke` 事件还包含 `method` 和 `request`。协调状态时可能包含 `core_generation`。

返回声明式操作，由宿主调用 systemd。

```json
{
  "actions": [
    {"type": "remove", "name": "worker"},
    {
      "type": "ensure",
      "name": "worker",
      "command": ["bin/onekvm-example-service", "--run"],
      "restart": "on-failure"
    }
  ],
  "response": {"ok": true}
}
```

`ensure` 会保留已在运行的实例原状。需要让设置立即生效时，按控制器示例先返回 `remove`，再返回 `ensure`。
对 `enable`、`disable`、`config_changed` 和 `reconcile` 的处理应是幂等的。
禁用时移除所有受管实例。

## 配置与状态

- 从 `$ONEKVM_EXTENSION_CONFIG/config.json` 读取设置。
- 将持久化状态存放在 `$ONEKVM_EXTENSION_DATA` 下。
- 在 `$ONEKVM_EXTENSION_SOCKET` 下创建 Unix 套接字。
- 将已安装插件的根目录视为只读。
- 请勿将令牌或密码写入命令参数、标准输出或日志。

设置以原子方式写入。需要监听配置的进程应监视目录，并在文件被替换后重新打开 `config.json`，避免长期使用同一个文件描述符。

## 日志

主进程和服务的标准输出和标准错误会进入插件的 systemd journal（`onekvm-ext logs`）。
方法和控制器不同：标准输出是结果；以非零状态退出时，标准错误作为错误消息返回（`onekvm-ext invoke` 会显示），成功或超时时则被丢弃。
运行以下命令可将一条有长度限制、带来源标识的事件写入 OneKVM 日志页面。

```sh
busctl call org.onekvm.Core1 \
  /org/onekvm/Core1/Logging \
  org.onekvm.Core1.Logging Log ss \
  info "worker initialized"
```

有效的日志级别有 `trace`、`debug`、`info`、`warn` 和 `error`。
每条消息须为 1 至 4096 字节，且不能包含 NUL。
Core 会根据发送方的 cgroup 确定插件 ID，无需将 ID 作为参数传入。请勿记录机密信息。

## 构建与安装

配方调用仓库的构建系统。`do_install` 调用仓库的安装目标，插件内容的安装规则应写在仓库中。
Makefile 安装目标可按以下方式编写。

```make
PREFIX ?= /usr/local
DESTDIR ?=
VERSION ?= 0.0.0-dev
ARCH ?= unknown

install:
	install -Dm0755 build/example $(DESTDIR)$(PREFIX)/bin/example
	install -Dm0644 web/page.js $(DESTDIR)$(PREFIX)/web/page.js
	install -d $(DESTDIR)$(PREFIX)
	sed -e 's/@VERSION@/$(VERSION)/g' -e 's/@ARCH@/$(ARCH)/g' \
		manifest.json.in >$(DESTDIR)$(PREFIX)/manifest.json
```

`onekvm-ext new` 会生成如下配方。

```bitbake
SUMMARY = "Weather OneKVM extension"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://LICENSE;md5=<md5 of LICENSE>"

ONEKVM_COMPONENT_GIT_URI ??= "git://github.com/<account>/onekvm-extension-weather.git;protocol=https;branch=main"
ONEKVM_COMPONENT_SRCREV ??= ""
SRC_URI = "${ONEKVM_COMPONENT_GIT_URI}"
SRCREV = "${ONEKVM_COMPONENT_SRCREV}"

inherit onekvm-extension onekvm-screen-app

ONEKVM_EXTENSION_ID = "weather"
ONEKVM_EXTENSION_API_VERSION = "2"

do_configure[noexec] = "1"

do_compile() {
    oe_runmake -C ${S} BUILD_DIR=${B}/build
}

do_install() {
    oe_runmake -C ${S} install BUILD_DIR=${B}/build \
        DESTDIR=${D} PREFIX=${ONEKVM_EXTENSION_ROOT} \
        VERSION=${PV} ARCH=${TARGET_ARCH}
}
```

组件锁文件指定源码 URL 和提交。工作树构建直接使用已检出的源码。
如果插件没有屏幕 App，移除 `onekvm-screen-app`。

使用 CMake 时，通过 `inherit cmake` 继承构建类，删除上面的 `do_configure[noexec]` 以及 `do_compile`/`do_install` 函数，并按以下方式传入前缀、版本和架构。

```bitbake
EXTRA_OECMAKE += " \
    -DCMAKE_INSTALL_PREFIX=${ONEKVM_EXTENSION_ROOT} \
    -DONEKVM_EXTENSION_VERSION=${PV} \
    -DONEKVM_EXTENSION_ARCH=${TARGET_ARCH} \
"
```

用 `configure_file(... @ONLY)` 生成清单。Rust（`inherit cargo`）、Go 和其他 OE 构建类的用法相同，
使用配方的工具链构建，并安装到 `${ONEKVM_EXTENSION_ROOT}` 下。

使用 pnpm 构建页面（Vite、Vue 单文件组件）时，在配方中 `inherit onekvm-web`，在 `do_compile` 开头调用
`onekvm_web_build`，并让安装目标从 `${ONEKVM_WEB_BUILD_DIR}/<output directory>` 读取产物。
提交锁文件，让 Git 忽略构建产物。`ONEKVM_WEB_SCRIPT` 指定要运行的软件包脚本，默认为 `build:web`。

`onekvm-extension` 类打包插件根目录下的所有内容，生成名为 `onekvm-extension-<id>` 的 gzip 压缩 IPK，并执行插件 QA 检查。
它会校验清单，并确认清单引用的每个文件都存在。

### NanoKVM 原生代码

NanoKVM 的 C906 处理器核心没有 `fence.tso` 指令。GCC 会为每个 acquire-release 内存屏障生成该指令，
包括 `shared_ptr` 释放最后一个引用时 libstdc++ 内联的内存屏障。
为 NanoKVM 编译 C 和 C++ 代码时，使用 `-mno-fence-tso` 来生成 `fence rw,rw` 指令。
OE 配方通过 NanoKVM 的机型调优配置将此选项加入 `CC` 和 `CXX`。构建系统应使用配方传入的编译器。
在 OE 之外使用工具链时，需要自行添加此选项。

每条残留的 `fence.tso` 指令每次执行时都会触发陷入，将控制权交给固件。
当前 NanoKVM 固件模拟该指令约需 330 ns，执行 `fence rw,rw` 则约需 1 ns。
仍使用厂商固件的设备会以 `SIGILL` 终止进程。Rust（LLVM）会为 acquire-release 内存屏障生成该指令，且没有选项可以禁止生成。
NanoKVM 构建的 `fence-tso` QA 警告会列出软件包、文件和指令数量。

## 打包只读运行时镜像

对 API v2 插件，在配方的 `inherit` 行中将 `onekvm-extension-runtime-image` 加在 `onekvm-extension` 之后。
源清单、Web 资源和清单引用的可执行启动程序仍放在常规安装目录树 `${D}${ONEKVM_EXTENSION_ROOT}` 中。
在同一个安装目标中，将私有程序、库和数据分别放到
`${ONEKVM_EXTENSION_RUNTIME_IMAGE_ROOT}${ONEKVM_EXTENSION_RUNTIME_PREFIX}` 下的 `bin/`、`lib/` 和 `share/`。
使用普通文件，并确保目录可读且可遍历。应用状态保留在插件的数据目录中，共用的系统依赖仍按常规方式声明。
OE 检查的是外层 IPK，因此要在 `RDEPENDS` 中显式声明镜像内 ELF 文件需要的共享库。

在启动程序中使用 `/usr/lib/onekvm/extensions/<id>/` 下的绝对路径。
私有共享库应使用应用专用的查找路径，例如 `$ORIGIN/../lib`。
受管的插件进程在运行时可访问只读的运行时目录树。构建会生成 `runtime/<id>.raw`，并将其 SHA-256 写入打包后的
`manifest.json`。请勿在源清单中填写 `runtime_image`。构建时使用与安装设备相同的目标和系统版本。

照常运行 `make ONEKVM_MACHINE=<machine> build extension <key>`。
在提供 `onekvm-extension-runtime-image` 的目标镜像上，请从签名的软件源安装；设备不接受通过
`onekvm-ext deploy` 或未签名上传安装运行时镜像。超过本地上传上限 32 MiB 的软件包也需要通过软件源安装。SquashFS 镜像最多为 240 MiB。
升级时请为下载的软件包、安装后的软件包和回滚数据预留磁盘空间。见[完整示例](../../examples/runtime-image/README.md)和[发布](release.md)。

## 测试与发布检查清单

1. 运行 `tools/onekvm-ext check`，检查清单、屏幕 App 图标和标题、许可证校验和；再对暂存安装目录运行带 `--payload-root` 的校验器。
2. 启用警告进行构建，并运行单元测试、控制器测试和 UI 语法测试。
3. 将文件放入待打包的安装目录树，确认所有引用的文件都存在，并确认可执行文件有执行权限。
4. 核对清单、服务、设置、布局和 Vue 文案表中的 `default`、`zh` 和 `zh-TW` 文案。
5. 确认权限和能力列表仅包含必需项。
6. 测试启用、禁用、更新配置、协调状态、健康检查和每个方法。
7. 用 `onekvm-ext usage` 的测量结果设置 `resource_limits`，见[设置资源限制](debugging.md#设置资源限制)。
8. 为本次发布提升 Makefile 中的 `VERSION`，见[发布](release.md#版本)。
9. 更新许可证校验和及配方版本，并在组件锁文件中注册发布提交。
10. 构建固定提交的发布 IPK。构建时会一并运行 `onekvm-extension` QA 检查。
