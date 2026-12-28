# OneKVM 扩展清单参考

[English](../en/manifest.md) | 简体中文

本文介绍 OneKVM 扩展打包使用的 API v2 清单。将生成的 `manifest.json` 放在扩展安装根目录。

## 版本与标识

- `manifest_version` 选择清单格式。使用 `1`，或使用 `2` 并声明下文两种存储写入权限之一。旧清单可省略该字段或填 `0`。
- `api_version` 选择扩展宿主 API。新扩展使用整数 `2`。
- `version` 标识扩展发布版本及其带版本的 Web 资源。使用 1–64 个符合 `[0-9A-Za-z][0-9A-Za-z._+-]*` 的字符。通常用 `@VERSION@` 填入软件包版本。
- `architecture` 必须与实际目标架构一致，通常由 `@ARCH@` 生成。
- `id` 是稳定标识，符合 `[a-z0-9][a-z0-9-]{1,62}`，并作为软件包名 `onekvm-extension-<id>` 的后缀。
- 每个 `i18n` 条目包含 `name`（1–80 个字符）和 `description`（1–280 个字符）。必填 `default`，并可添加 `zh`、`zh-TW` 等语言。旧清单的顶层 `name` 接受字符串。
- 可选的 `author` 首尾无空白，最长 120 个 UTF-8 字节。可选的 `homepage` 是不含凭据的 HTTP(S) URL。

## 最小命令扩展

```json
{
  "manifest_version": 1,
  "id": "example-counter",
  "i18n": {
    "default": {"name": "Counter", "description": "Reads the current count."},
    "zh": {"name": "计数器", "description": "读取当前计数。"},
    "zh-TW": {"name": "計數器", "description": "讀取目前計數。"}
  },
  "version": "@VERSION@",
  "api_version": 2,
  "architecture": "@ARCH@",
  "kind": "service",
  "permissions": [],
  "capabilities": [],
  "settings_schema": {"type": "object", "additionalProperties": false, "properties": {}},
  "secret_fields": [],
  "methods": [{"name": "status", "command": ["bin/counter", "status"]}],
  "resource_limits": {"memory_max": "8M", "cpu_quota": "25%", "tasks_max": 8, "limit_nofile": 32}
}
```

## 顶层字段

API v2 打包检查会拒绝未知顶层字段。

| 字段 | 要求和用途 |
| --- | --- |
| `id`、`version`、`api_version`、`architecture`、`kind`、`i18n` | 必填的标识与兼容性字段。 |
| `manifest_version`、`name`、`author`、`homepage` | 可选的格式与标识字段。 |
| `permissions`、`capabilities` | 必填数组，值须唯一。无需访问权限时使用空数组。 |
| `settings_schema`、`secret_fields` | 必填的设置定义和敏感字段指针。 |
| `entrypoint` | 相对于软件包的服务可执行文件。命令扩展、仅安装的环境扩展和纯数据贡献服务可省略。 |
| `controller`、`stop_timeout_seconds` | 可执行控制器和可选的正常停止超时。 |
| `methods` | 公开方法声明数组。也接受以方法名为键的旧对象格式。 |
| `services`、`lifecycle` | 服务目录条目；`lifecycle` 仅为兼容旧包而接受，不会执行。 |
| `settings_reload`、`settings_output` | 重新读取更新后的设置，以及按需启用运行时设置输出。 |
| `socket_activation` | 由宿主管理并传给服务的 TCP 监听器。 |
| `resource_limits`、`memory_budget`、`healthcheck` | 进程限制、可选的准入内存预算和可选的就绪检查。 |
| `device_compatibility`、`device_variants` | 机型及变体白名单，或旧式变体白名单。 |
| `default_enabled`、`activation_conflicts` | 初始启用状态和互斥扩展。 |
| `kernel_modules` | 最多 16 个唯一的小写模块名，使用字母、数字、下划线或连字符，以字母或数字开头。 |
| `runtime_identity`、`runtime_image` | 宿主管理的专用运行用户，以及可选的生成式运行时镜像。 |
| `icon`、`page`、`toolbar`、`shell`、`console`、`toolbox` | Web 界面集成。 |
| `routes`、`auth_provider` | 带扩展命名空间的 Web 路由和可选的登录集成。 |
| `video`、`directories` | 标准编码器配置和发布的文件库。 |
| `extension_points`、`contributions` | 提供方契约及其贡献。 |

### 扩展类型

| 类型 | 用途 |
| --- | --- |
| `service` | 通用守护进程、控制器、命令、浏览器界面或静态贡献。 |
| `protocol` | 使用 OneKVM 媒体的协议服务。需要 `network` 和一项 `video.*` 或 `audio.*` 能力。禁止声明内核模块、GPIO、除 `device-crypto` 外的设备权限，以及 `network-admin`、`opkg-admin`、`container-admin`、`host-root` 和 `host-unrestricted`。 |
| `network` | VPN、隧道、组网或 DDNS。 |
| `cloud-provider` | OneKVM 云服务提供方。同时只可启用一个。 |
| `environment` | 仅安装的工具和模块。可声明命令方法。省略 `entrypoint`、`controller`、`socket_activation` 和 `services`，并保持 `default_enabled` 为 false。 |

用 `device_compatibility: [{"machine":"machine-id","variants":["variant-id"]}]` 限制支持的硬件。省略 `variants` 可覆盖该机型的所有变体。机型 ID 遵循扩展 ID 语法。变体 ID 以小写字母或数字开头，可含 `.`、`_` 和 `-`。从 `device_compatibility` 与旧式 `device_variants` 中选一项。机型、变体和互斥扩展 ID 在各自对应列表中只可出现一次。

`default_enabled` 默认为 `false`。`activation_conflicts: [{"extension":"another-extension","machines":["machine-id"]}]` 禁止同时启用指定扩展。省略 `machines` 时所有机型均适用。

## 可执行文件与公开方法

### 命令方法

纯命令扩展可省略 `entrypoint`、`controller` 和 `healthcheck`。为每项操作声明一个公开方法。

```json
{
  "name": "save",
  "command": ["bin/counter", "save"],
  "args": [
    {"name": "count", "type": "integer", "required": true},
    {"name": "token", "type": "string", "required": true, "secret": true},
    {"name": "note", "type": "string", "required": false}
  ],
  "timeout_seconds": 5,
  "available_when_disabled": false,
  "writes_userdata": true
}
```

方法名和参数名符合 `[a-z][a-z0-9_]{0,62}`，并在各自作用域内唯一。`command` 是非空字符串数组，首项为打包的可执行文件。`args` 默认为空数组。每个参数包含 `name`、`type`（`string`、`integer`、`number` 或 `boolean`）和布尔值 `required`。布尔值 `secret` 默认为 false，仅字符串参数可设为 true。必填位置参数排在可选位置参数之前。

宿主校验调用请求对象，将其作为 JSON 传入标准输入，并按声明顺序把已提供的非敏感值追加到静态参数列表。可选位置参数须连续提供。从标准输入读取敏感值。命令成功退出，并向标准输出写入一个 JSON 对象。命令宿主也可返回其他 JSON 值。诊断信息写入标准错误。输入和输出各限 1 MiB。

默认超时为 10 秒。普通命令和取消认证的方法可将 `timeout_seconds` 设为 1–30 秒。`auth_provider.method` 指定的命令可使用 1–120 秒。`available_when_disabled` 允许在扩展禁用时调用。环境扩展的方法无需启用服务即可运行。会修改扩展持久数据的方法设置 `writes_userdata`。宿主将写入与扩展生命周期变更串行处理，并管理所需的存储写入窗口。该字段与 `opkg-admin` 互斥。

| 环境变量 | 值 |
| --- | --- |
| `ONEKVM_EXTENSION_ID` | 扩展 ID。 |
| `ONEKVM_EXTENSION_DATA` | 私有持久数据目录。 |
| `ONEKVM_EXTENSION_CONFIG` | 含 `config.json` 的运行时配置目录。 |
| `ONEKVM_EXTENSION_SOCKET` | 私有运行时套接字目录。 |

工作目录是扩展安装根目录。将生成的文件写入数据目录或运行时目录。 [命令方法协议](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-command-method-v1.md)

### 服务入口与控制器

旧式服务将打包的 `entrypoint` 作为守护进程运行。`settings_reload: "watch"` 会更新 `config.json`，服务进程继续运行。监听该文件的原子替换。旧包可以声明 `lifecycle.enable` 和 `lifecycle.disable` 非空命令数组。打包检查要求其中的程序存在，但当前宿主不会执行它们；新插件不要使用。

```json
{
  "entrypoint": "bin/counter",
  "controller": {
    "runtime": "executable",
    "entrypoint": "bin/counter",
    "arguments": ["--controller"],
    "timeout_seconds": 5
  },
  "stop_timeout_seconds": 15,
  "methods": [{"name": "status", "available_when_disabled": true}]
}
```

控制器从标准输入读取一个 JSON 事件，向标准输出写入一份声明式计划。事件包括 `config_changed`、`enable`、`disable`、`reconcile` 和 `invoke`。计划可包含最多 32 项 `ensure`、`remove`、`remove_all` 或 `exec` 操作和一个 JSON `response`。计划须支持幂等重试。控制器超时为 1–30 秒，适用于其所有方法。保留顶层 `entrypoint`，省略旧式钩子和方法的 `command` 数组。`stop_timeout_seconds` 可选，范围 1–25 秒，且需要 API v2 控制器。OE 类会添加 `onekvm-extension-graceful-stop` 依赖。使用其他工具打包时也应加入。 [控制器协议](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-controller-v1.md)

`services` 最多包含 16 个条目。每项须有唯一的、符合方法名语法的 `id`，以及与扩展相同结构的 `i18n`。控制器服务用 `ensure` 的实例名作为 ID。对单独打包的 systemd 服务，使用 `unit` 指定 `onekvm-<id>.service` 或 `onekvm-extension-<id>.service` 格式的名称。两种格式都允许在 `.service` 前加以连字符开头的后缀。

```json
{
  "id": "worker",
  "unit": "onekvm-example-counter-worker.service",
  "i18n": {"default": {"name": "Worker", "description": "Runs background jobs."}}
}
```

### TCP 套接字与端口

`socket_activation: {"address_setting":"bind_address","port_setting":"port"}` 需要 `entrypoint`、`network` 权限以及通过重启应用设置。省略 `controller`。地址字段须声明为包含 IPv4 或 IPv6 地址的字符串，端口字段须声明为整数，运行时取值 1–65535。宿主打开监听器并以 systemd 套接字激活文件描述符传给服务。

在 `settings_schema.properties` 中声明可配置端口。对于名为 `port` 的设置，宿主会检查它与设备 Web 服务、其他扩展配置及适用的现有 TCP 监听器是否冲突。在设置定义中使用数值范围约束取值。反向代理的目标端口在各 `routes` 条目中声明。

## 设置

`settings_schema` 包含 `"type": "object"`、`"additionalProperties": false`、`properties` 对象和可选的 `required` 名称列表。每个必填属性都需要默认值。设置名遵循方法名语法，`title` 长度为 1–80 个字符。支持 `string`、`integer`、`number` 和 `boolean`。其他属性字段如下。

| 字段 | 含义 |
| --- | --- |
| `format` | 空字符串，或 `password`、`address`、`network-address`、`path`。 |
| `default`、`enum` | 类型正确的默认值和可选的非空唯一选项列表。声明选项时，默认值必须在其中。 |
| `minimum`、`maximum` | 数值上下界。 |
| `maxLength` | 字符串长度上限，范围为 1–4096 个 UTF-8 字节。 |
| `readOnly` | 布尔值。将设置固定为清单中的默认值。 |
| `i18n` | 本地化标题。`default` 必须与 `title` 完全一致。 |
| `enabled_when`、`required_when` | 形如 `{"field":"mode","equals":"custom"}` 的条件。引用另一个已声明的设置，并使用其类型对应的值。 |

约定的布尔字段 `service_enabled` 控制已启用的软件包是否运行其服务。`secret_fields` 是顶层 JSON 指针的唯一值数组，例如 `"/password"`。每项指向一个 `"format": "password"` 的 `string` 属性。宿主在常规设置响应中隐藏这些值。默认值不得包含凭据。

`settings_reload: "watch"` 适用于监听运行时配置的旧式服务。`settings_output: "runtime"` 需要 `storage-transaction-write`，并启用存储协议的运行时设置输出。 [存储写入协议](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-storage-write-v1.md)

## 权限与能力

`permissions` 控制沙箱访问。仅申请操作所需的权限。

| 权限 | 访问范围 |
| --- | --- |
| `network` | 与其他主机建立 IPv4 和 IPv6 连接。未声明时插件只能看到自己的回环接口。 |
| `network-info` | 与 `network` 一起声明时，可读取网卡、地址和路由，相当于 `ip addr` 和 `ip route`。写作 `"permissions": ["network", "network-info"]`；单独声明不开放任何访问。 |
| `network-admin` | 与 `network` 一起声明时，可修改网络设置。 |
| `opkg-admin` | 软件包及软件源管理。 |
| `container-admin` | 容器引擎管理。 |
| `host-root`、`host-unrestricted` | 分别是在沙箱内以 root 身份运行，以及获得无扩展沙箱和资源限制的主机访问权限。 |
| `device-crypto`、`device-video`、`device-kvm`、`device-hid`、`device-i2c`、`device-fb`、`gpio` | 直接访问相应的设备接口。 |
| `npu`、`npu-models` | 分别访问 NPU 推理服务和写入其模型库。 |
| `storage-continuous-write` | 从启用起持续保持系统存储可写，直到禁用时完成最后保存。 |
| `storage-transaction-write` | 允许已启用的扩展短暂使存储可写以保存数据。 |

清单版本 2 须选择一种存储写入权限。OE 类会添加对应的 `onekvm-extension-storage-continuous-write` 或 `onekvm-extension-storage-transaction-write` 依赖。使用其他工具打包时也应加入对应依赖。 [存储写入协议](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-storage-write-v1.md)

`capabilities` 授予对 OneKVM API 的访问。支持 `crypto`、`extensions.contributions`、`system.status`、`video.encoded`、`video.mjpeg`、`video.encode`、`video.configure`、`video.ocr`、`video.webrtc`、`video.edid.read`、`video.edid.write`、`audio.encoded`、`camera.h264`、`hid`、`power` 和 `auth`。`extensions.contributions` 让提供方访问其已声明扩展点的贡献。`crypto` 使用 OneKVM 加密服务。

要使用独立编码器设置，请声明 `"video": {"settings":"all","mode_select":["h264","h265"]}` 和一项视频能力。从 `h264`、`h265`、`mjpeg` 中选择唯一值组成列表，且该列表必须与字符串设置 `codec` 的 `enum` 完全一致。

## 资源限制、健康检查与运行时

`resource_limits` 需要 `memory_max`（以 `K`、`M` 或 `G` 结尾的正数）、`cpu_quota`（1%–999%）、`tasks_max`（1–4096）和 `limit_nofile`（1–1,048,576）。宿主为插件启动的每个单元都受这些限制：主进程、服务，以及运行方法和控制器的辅助单元。新插件使用开发限制（`32M`、`100%`、32 个任务、64 个文件）；发布前用 `onekvm-ext usage` 测量插件，并设置它建议的限制，见[设置资源限制](debugging.md#设置资源限制)。`cpu_quota` 低于约 20% 时，运行几个程序的方法会明显变慢。使用 `host-unrestricted` 时，内存和 CPU 用空字符串，两项数量用整数零。可选的 `memory_budget` 是准入内存预算，使用 `K`、`M` 或 `G` 后缀，其字节数须在无符号 64 位整数范围内。

`healthcheck` 可选。使用 `{"type":"exec","command":["bin/counter","--health"],"timeout_seconds":5}` 执行就绪检查。命令须打包并可执行，超时为 1–30 秒。退出码为零表示成功。

静态贡献服务须声明至少一项且均不含 `method` 的贡献，并且没有进程、沙箱访问、运行时身份或镜像、后端钩子和 Web 集成，此时可省略 `entrypoint`、`resource_limits` 和 `healthcheck`。纯浏览器 `service` 要将 `service_enabled` 锁定为只读 `false`，声明 `page`、`toolbar`、`toolbox`、`shell` 或 `console`，且没有权限、能力、模块、方法、控制器、服务、钩子、路由、套接字激活、设置重载或输出、视频、认证提供方和目录，此时可省略 `resource_limits` 和 `healthcheck`。纯浏览器 `service` 仍须打包一个空操作 `entrypoint`。

`runtime_identity: "dedicated"` 为宿主管理的非特权 API v2 扩展提供专用用户和组。加入 `onekvm-extension-dedicated-account` 依赖。仅提供命令方法的扩展可以列出单独打包的 systemd 单元，该单元自行指定账户。列出此类单元或声明 Unix 路由时，加入 `onekvm-extension-dedicated-ipc` 依赖。`runtime_image` 由 OE 运行时镜像类生成，形式为 `{"path":"runtime/<id>.raw","sha256":"<lowercase SHA-256>"}`，需要由宿主管理并在沙箱内运行的可执行文件，与自带 `unit` 的服务互斥。这两项声明均与 `host-root`、`host-unrestricted` 和 `container-admin` 互斥。 [运行时身份](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-runtime-identity.md) · [运行时镜像](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-runtime-image-v1.md)

## Web 界面与路由

`icon` 和 `page.icon` 可使用 `{"source":"lucide","name":"calculator"}` 或 `{"source":"custom","path":"web/icon.svg"}`。自定义 SVG、PNG 或 WebP 文件放在 `web/` 下，大小限 16 KiB，PNG/WebP 的尺寸限 128 × 128 像素。

使用 `"page": {"title":"Counter","renderer":"vue","entrypoint":"web/page.js"}` 声明设置页，并可添加 `icon`。页面标题长度为 1–80 个字符。

| 渲染器 | 软件包入口 |
| --- | --- |
| `html`（默认） | `web/*.html`，用于隔离文档。 |
| `layout` | `web/*.json`，用于宿主渲染的表单。使用版本 1、1–2 列、1–32 个区块，每区块最多 64 项唯一设置。每个区块包含 `title`、`i18n`、`columns` 和 `settings`。对每个显示的设置及区块标题提供本地化。布局文件限 64 KiB。 |
| `vue` | `web/*.js`。使用宿主提供的 Vue、Naive UI 和 i18n。调用 `window.OneKVMPluginUI.v1.register(id, {apiVersion: 1, component})` 并传入清单 ID。 |
| `web-component` | `web/*.js`。使用同一注册函数，将 `element` 设为 `HTMLElement` 或 `LitElement` 构造函数。 |

`toolbar`、`shell` 和 `console` 均接受 `{"entrypoint":"web/<name>.js"}`。用 `OneKVMPluginUI.v1.toolbar.register` 注册控制台工具栏项，用 `OneKVMPluginUI.v1.shell.register` 注册限定作用域的浏览器方法，用 `OneKVMPluginUI.v1.console.register` 注册登录后控制台的加载钩子。从 `onLoad` 返回清理函数，并使用提供的中止信号。`toolbox.items` 最多提供 16 个抽屉或窗口工具。每个工具包含 ID、标题、展示方式，以及 Vue 或 Web Component `view`。可选字段包括副标题、本地化标签、图标、排序、`layout` 和尺寸。 [工具箱契约](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-toolbox-v1.md)

`routes` 最多接受 16 项，每项需要 `path`、`backend` 和 `auth`。例如 `{"path":"api","backend":"unix","socket":"rpc.sock","auth":"session"}`。路径由小写相对段组成，每段以字母或数字开头，可含字母、数字、`.`、`_` 或 `-`，总长度最多 128 个字符，每段最多 63 个字符。空路径匹配命名空间根。路径不得含 `..`，也不得与其他路由重叠。

| 后端 | 必要字段与行为 |
| --- | --- |
| `file` | 从活动版本的 `web/` 目录响应 `GET` 和 `HEAD`。省略 `socket` 与 `port`。 |
| `unix` | 指定 `ONEKVM_EXTENSION_SOCKET` 下的单个 `socket` 文件名。省略 `port`。 |
| `http` | 需要 `network` 和 1024–65535 之间的回环目标 `port`。省略 `socket`。 |

| 认证模式 | URL 与行为 |
| --- | --- |
| `session` | `/api/plugins/<id>/…`。需要 OneKVM 会话。 |
| `passthrough` | `/plugins/<id>/…`。Unix/HTTP 代理把 `Authorization` 交给扩展，由扩展认证调用方。文件路由仍由 OneKVM 检查设备会话。 |
| `public` | `/plugins/<id>/…`。无需 OneKVM 会话即可访问。仅用于允许未认证访问的端点。 |

`auth_provider` 指定已声明的 `method`，也可指定已声明的 `cancel_method`。可用 `login` 和 `enroll` 指定打包在 `web/` 下、对应流程所用的 JavaScript 模块。 [认证提供方协议](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-auth-v1.md)

## 文件库

`directories` 向 OneKVM 内容使用方发布最多八个条目。每项包含唯一的 `id`、`edid` 等 `kind`、相对路径 `path`，以及取值为 `package` 或 `data` 的 `location`。`package` 路径相对于扩展安装根目录，`data` 路径相对于 `ONEKVM_EXTENSION_DATA`。仅数据目录可设 `writable: true`。可选的 `name` 是显示标签。可选的 `role` 指定更具体的类型，例如 `preset`。

## 扩展点与贡献

`extension_points` 条目声明 `id`、`version` 以及可选的 `aliases`，例如 `{"id":"extend.mcp","version":1,"aliases":["mcp.tool"]}`。扩展点名称由两个小写 ID 段组成，以点分隔。活动提供方的主名称和别名必须唯一。

`contributions` 条目声明 `point`、本地 `id`、`version`、可选的 `data`，以及可选的已声明公开 `method`。ID 段和本地 ID 接受 1–63 个小写字母、数字或连字符，以字母或数字开头。版本是正的 32 位无符号整数，须与提供方的活动扩展点匹配。本地 ID 须在扩展点内唯一。`data` 是由提供方定义的 JSON，UTF-8 编码后限 16 KiB。宿主为条目添加命名空间，形成 `<contributor-id>/<id>`，并从已启用扩展解析贡献。各提供方定义其扩展点的数据契约，包括 `extend.mcp`、`extend.mqtt` 及屏幕显示扩展点。 [扩展点注册表](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-points.md)

### 服务访问检查

使用布局页的扩展可以在 `contributions` 中声明一项 `{"point":"web.service-access","id":"network","version":1}`。文件名由这项声明的 ID 决定。此例需要将以下内容安装到 `web/network.json`。网页在保存设置、启用扩展、启动或重启服务时都读取这份规则。

```json
{
  "address": "bind",
  "authentication": "verify",
  "password": "phrase",
  "minimumBytes": 8,
  "remote": ["broker", "cloud"],
  "requireAuthentication": {"default": "Enable authentication for remote access.", "zh": "远程访问需要启用鉴权。"},
  "requirePassword": {"default": "Enter a password of 8–64 bytes.", "zh": "请输入 8–64 字节的密码。"}
}
```

将可写的布尔设置 `service_enabled` 和规则引用的全部设置放入布局。本例中 `bind` 是格式为 `network-address` 的字符串，`verify` 是独立的布尔开关。将 `phrase` 声明为格式为 `password` 的字符串，设置 `maxLength: 64`，并将 `/phrase` 加入 `secret_fields`。密码长度按 UTF-8 字节计算。可选的 `remote` 列出额外的远程访问途径。即使监听回环地址，只要其中有值为真的布尔项或非空白字符串，仍算远程访问。仅监听回环地址且没有其他远程途径时才可关闭鉴权。

提示文本需要非空的 `default` 和翻译，每条最多 512 个 UTF-16 码元。可选的 `addressNotice` 格式相同，显示在非回环地址下方。用 `onekvm-ext check` 的 `--payload-root` 参数核对安装文件和引用。服务在监听前也必须执行相同的校验，覆盖从网页以外启动的情况。

### 屏幕显示应用

屏幕显示提供方接受版本 1 的 `screen-display.app`。此例允许应用调用所属扩展已声明的 `status` 方法并修改其设置。

```json
{
  "methods": [{"name": "status", "command": ["bin/counter", "status"]}],
  "contributions": [{
    "point": "screen-display.app",
    "id": "main",
    "version": 1,
    "data": {
      "title": "Counter",
      "i18n": {"zh": "计数器", "zh-TW": "計數器"},
      "icon": "icon.bin",
      "bundle": "screen-app",
      "controls": ["touch", "rotary"],
      "runtime": "pocketjs-vue-vapor",
      "bridge_version": 2,
      "required_features": ["rpc", "configure", "state-events"],
      "permissions": {"rpc": [{"methods": ["status"], "configure": true}]},
      "order": 40
    }
  }]
}
```

- `bundle` 相对于扩展安装根目录，包含 `main.vue-vapor.js` 和 `main.vue-vapor.pak`。将本地化标题所需字形打包到 PAK。
- `title` 是回退标签。`i18n` 可以将语言映射到字符串或 `{"title":"…"}`。`zh-TW` 和 `zh_tw` 指同一语言。
- `icon` 为相对于 bundle 目录的 ICO1 `.bin` 图像，或 `settings.png`、`stream.png`、`stick.png`、`power.png`、`hdmi.png` 中的一项。ICO1 图像宽高须为 2 的幂且最多 256 × 256。应用需要图像图标。
- `controls` 可列出 `touch` 和 `rotary`。`order` 为启动器中的有符号 32 位整数排序值，默认为 50。
- `runtime` 默认为 `pocketjs-vue-vapor`。`bridge_version` 默认为 1，支持 1 或 2。`required_features` 支持 `rpc`、`configure`、`icons`、`launcher-fonts`、`state-events`、`qr-code` 和 `screen-surfaces-v1`。
- `permissions.rpc` 是授权数组。省略 `extension` 授权访问所属扩展。以 `methods` 列出可调用方法，以 `configure: true` 允许写入设置。要授权访问其他扩展，贡献方还需要 `opkg-admin`。
- `screen-display.home` 和含 bundle 的 `screen-display.widget` 使用相同的可执行格式，并要求桥接版本 2 与 `screen-surfaces-v1`。无 bundle 的小组件使用声明式预览元数据，并可引用一个方法。`screen-display.face` 声明时钟外观和布局元数据。可执行屏幕角色的本地 ID 应互不相同。 [屏幕提供方契约](https://github.com/onekvm/onekvm-screen-display/blob/main/docs/extension-points.md)

## 打包前检查

确保软件包的 ID、版本、架构和 API 版本与生成的清单一致。使用安全的软件包相对路径。把命令安装为具有所有者执行位的普通文件，将符号链接限制在扩展安装根目录内，并省略软件包维护脚本。使用 `validate_manifest.py <manifest> --payload-root <dir>` 验证生成的清单和暂存的软件包内容。扩展 IPK 使用 gzip 压缩。上传多个软件包时使用 IPKS 格式，并以扩展软件包为根提供完整的依赖图。配方还会检查软件包元数据及依赖。 [扩展软件包](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/ipks-v1.md)
