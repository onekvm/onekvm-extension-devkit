# OneKVM 扩展开发指南

[English](development.md)

## 推荐仓库结构

```text
onekvm-extension-example/
├── CMakeLists.txt 或 Makefile
├── LICENSE
├── README.md
├── manifest.json.in
├── src/ 或 bin/
├── tests/
└── web/
```

扩展仓库负责构建并安装完整载荷；发行版配方传入 `VERSION`、`ARCH`、
`DESTDIR` 和最终扩展前缀。

## 选择运行模型

| 模型 | 适用场景 | 主要 manifest 字段 |
| --- | --- | --- |
| 静态/HTML | Core 只需要提供随包浏览器资源 | `page`、可选 `file` 路由、简单健康检查程序 |
| 命令方法 | UI/API 需要短生命周期的随包 CLI | `methods[].name`、`command`、`args`；常驻进程可另加 `entrypoint` |
| 旧式服务 | 一个常驻进程可以管理完整生命周期 | `entrypoint`、可选 `settings_reload` 和 `lifecycle` |
| Controller | 设置或方法需要管理多个命名进程/动作 | `controller`、`methods`、`services` |
| Protocol | 网络协议消费 OneKVM 音视频 | `kind: protocol`、`network`、媒体能力 |

普通设置优先使用宿主渲染的 `layout` 页面；只有 UI 需要复杂状态、校验或
公开方法调用时才使用 Vue 页面。命令方法按照声明的类型校验 `invoke()` 请求，
依次把参数追加到命令，并直接返回 CLI 的 JSON stdout。

## 页面 Renderer

### HTML

宿主加载 `web/` 下随包安装的 `.html` 文件。只有还需要独立访问 URL 时才
额外声明 `file` 路由。`auth: session` 使用 Core 会话保护。`passthrough`
只透传 `Authorization` 头，由扩展自己检查。

### Layout

宿主直接根据 `settings_schema` 和 `web/page.json` 生成表单，这是体积最小、
一致性最好的方案。Layout 文档包含版本、列数，以及列出设置名的本地化
Section。

### Vue

不要重复打包 Vue 或 Naive UI。使用宿主运行时注册组件：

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

页面 Host 提供：

- `extension`：响应式扩展状态和设置
- `getStatus()`：当前 OneKVM 状态
- `assetURL(path)`：带扩展版本的随包资源 URL
- `invoke(method, payload)`：调用已声明 Controller 方法
- `registerSettings(adapter)`：把自定义设置接入宿主保存/重置流程
- `saveSettings()`：请求保存设置

使用 `runtime.i18n.createMessages()` 或 `createTranslator()`，至少提供
英文/default、简体中文和繁体中文词典。扩展文字保留在扩展内部，不要写入
OneKVM UI。

## Controller 工作流

Controller 是短生命周期进程：从 stdin 读取一个事件，在 stdout 输出一个
JSON 计划，诊断信息写到 stderr。

事件总是包含：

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

`invoke` 事件还包含 `method` 和 `request`；Reconcile 事件可能包含
`core_generation`。

返回声明式动作，不要直接调用 systemd：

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

`ensure` 遇到已经运行的实例时会保持原进程不变。如果设置必须立即生效，
应像示例一样先返回 `remove`，再返回 `ensure`。以幂等方式处理 `enable`、
`disable`、`config_changed` 和 `reconcile`；扩展停用时移除所有受管实例。

## 配置与状态

- 从 `$ONEKVM_EXTENSION_CONFIG/config.json` 读取设置。
- 将持久状态写到 `$ONEKVM_EXTENSION_DATA`。
- 在 `$ONEKVM_EXTENSION_SOCKET` 下创建 Unix Socket。
- 将安装后的扩展根目录视为只读。
- 不要把 Token 或密码写入命令参数、stdout 或日志。

设置文件会原子替换。监控配置的进程应监控目录，并在替换后重新打开
`config.json`，不能永久持有旧文件描述符。

## 日志

stdout 和 stderr 进入扩展的 systemd journal。需要在 OneKVM 日志页面显示
受限且带归属的事件时，调用：

```sh
busctl call org.onekvm.Core1 \
  /org/onekvm/Core1/Logging \
  org.onekvm.Core1.Logging Log ss \
  info "worker initialized"
```

有效级别为 `trace`、`debug`、`info`、`warn`、`error`。消息长度为 1–4096
字节，不能包含 NUL。Core 根据发送方 cgroup 判断扩展 ID，不需要传入 ID。
禁止记录敏感数据。

## 构建与安装

Makefile 安装目标可使用以下结构：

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

CMake 项目应提供缓存形式的版本和架构变量，使用 `configure_file()`，并安装
全部运行时资源。不要把载荷安装布局直接写在 `do_install`；配方只负责调用
项目安装目标。

典型 CMake 配方：

```bitbake
SUMMARY = "OneKVM example extension"
LICENSE = "GPL-3.0-only"
LIC_FILES_CHKSUM = "file://LICENSE;md5=1ebbd3e34237af26da5dc08a4e440464"

SRC_URI = "git://github.com/onekvm/onekvm-extension-example.git;protocol=https;branch=main"
SRCREV = "<固定提交>"

inherit cmake pkgconfig onekvm-extension

ONEKVM_EXTENSION_ID = "example"
ONEKVM_EXTENSION_API_VERSION = "2"
ONEKVM_EXTENSION_MANIFEST_TEMPLATE = "${S}/manifest.json.in"

EXTRA_OECMAKE += " \
    -DCMAKE_INSTALL_PREFIX=${ONEKVM_EXTENSION_ROOT} \
    -DONEKVM_EXTENSION_VERSION=${PV} \
    -DONEKVM_EXTENSION_ARCH=${TARGET_ARCH} \
"
```

基于 Makefile 的项目使用
`oe_runmake install DESTDIR=${D} PREFIX=${ONEKVM_EXTENSION_ROOT}`。

### NanoKVM 原生代码

NanoKVM 的 C906 核心没有 `fence.tso` 指令。GCC 对每个 acquire-release
屏障都生成这条指令，包括 libstdc++ 在 `shared_ptr` 释放最后一个引用处内联的
那一条。为 NanoKVM 编译 C 和 C++ 代码时加 `-mno-fence-tso`，改为生成
`fence rw,rw`。OE 配方经 NanoKVM 机型调优在 `CC` 和 `CXX` 里自带这个开关，
构建系统应使用配方传入的编译器，不要换成自己的。OE 之外的工具链需自行加上。

残留的 `fence.tso` 每执行一次就陷入固件一次：当前 NanoKVM 固件模拟一次约需
330 ns，而 `fence rw,rw` 约 1 ns；仍是原厂固件的设备会以 `SIGILL` 终止进程。
Rust（LLVM）对 acquire-release 屏障也生成这条指令，且无法关闭。NanoKVM
构建会给出 `fence-tso` QA 警告，列出包名、文件和条数。

## 只读运行时镜像打包

API v2 扩展可在配方 `inherit` 的 `onekvm-extension` 之后加入
`onekvm-extension-runtime-image`。源清单、网页文件和清单引用的可执行启动程序
仍安装到 `${D}${ONEKVM_EXTENSION_ROOT}`。同一安装目标将私有程序、库和资源分别放入
`${ONEKVM_EXTENSION_RUNTIME_IMAGE_ROOT}${ONEKVM_EXTENSION_RUNTIME_PREFIX}` 下的
`bin/`、`lib/`、`share/`。使用普通文件及可读、可遍历的目录。用户状态继续写入扩展数据
目录，系统共享依赖仍按原流程声明。镜像内 ELF 所需的系统共享库必须显式加入 `RDEPENDS`，
因为 OE 只检查外层 IPK。

启动程序使用 `/usr/lib/onekvm/extensions/<id>/` 下的绝对路径。私有共享库可使用
`$ORIGIN/../lib` 等程序专用查找路径。宿主管理的扩展进程运行期间可以访问只读运行时树。
构建会生成 `runtime/<id>.raw`，并在打包清单 `manifest.json` 中写入路径及 SHA-256。
源清单省略 `runtime_image`。构建时选择将安装此包的目标机型和系统版本。

照常运行 `make ONEKVM_MACHINE=<机型> build extension <ID>`，再用 `make feed stage`
和现有发布流程生成签名软件包源。系统提供 `onekvm-extension-runtime-image` 时，可从
插件市场安装，也可运行 `onekvm-extension install <ID>`。旧系统需先安装签名系统更新。
小型混合 IPK 也可随发布者签名的 IPKS v2 分发。超过 32 MiB 本地上传上限的包使用签名源。
SquashFS 镜像最多 240 MiB。升级时需为下载、安装和回退数据保留空间。
见[完整样例](../examples/runtime-image/README.md)。

## 测试与发布检查表

1. 使用具体架构和版本运行 manifest 校验器。
2. 开启警告构建，并运行单元测试、Controller 测试和 UI 语法检查。
3. 暂存安装树，确认所有引用文件存在且可执行文件具有执行位。
4. 检查 manifest、service、setting、layout 和 Vue 词典中的 `default`、`zh`、
   `zh-TW`。
5. 确认权限与能力列表保持最小。
6. 测试启用、停用、更新设置、Reconcile、健康检查和每个公开方法。
7. `web/` 发生变化时提升扩展版本。
8. 按需更新 OE 配方的 `SRCREV`、许可证 checksum 和软件包 revision/version。
9. 运行 `onekvm-extension` OE QA 并构建最终 IPK/IPKS。
10. 只有维护者明确要求时才 commit 或 push。
