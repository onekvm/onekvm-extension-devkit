# OneKVM 扩展 Manifest 参考

[English](manifest.md)

本文说明当前 OneKVM `api_version: 2` 运行时和 OpenEmbedded 打包检查所接受
的 manifest 格式版本 1。未定义字段会被拒绝。

## 目录

- [三个不同的版本](#三个不同的版本)
- [必需结构](#必需结构)
- [顶层字段](#顶层字段)
- [身份与设备兼容性](#身份与设备兼容性)
- [运行时与沙箱权限](#运行时与沙箱权限)
- [页面、图标和路由](#页面图标和路由)
- [生命周期与 Controller](#生命周期与-controller)
- [设置](#设置)
- [资源与健康检查](#资源与健康检查)
- [打包规则](#打包规则)

## 三个不同的版本

不要混淆以下字段：

| 字段 | 用途 | 当前建议 |
| --- | --- | --- |
| `manifest_version` | `manifest.json` 文档格式版本 | 使用 `1`，声明存储写入权限时使用 `2`。 |
| `api_version` | 扩展与 OneKVM 宿主之间的接口约定 | 新扩展使用整数 `2`。 |
| `version` | 当前扩展的发布版本 | 注入软件包版本，通常在模板中写成 `@VERSION@`。 |

`manifest_version` 本身不会迁移设置，`api_version` 也不会刷新浏览器缓存。
扩展 `version` 决定安装目录，并会写入带版本的 Web 资源 URL；因此发布的
`web/` 文件发生变化时必须提升扩展版本。

## 必需结构

```json
{
  "manifest_version": 1,
  "id": "example-service",
  "i18n": {
    "default": {
      "name": "Example Service",
      "description": "Demonstrates a OneKVM service extension."
    },
    "zh": {
      "name": "示例服务",
      "description": "演示 OneKVM 服务扩展。"
    },
    "zh-TW": {
      "name": "範例服務",
      "description": "示範 OneKVM 服務擴充。"
    }
  },
  "version": "@VERSION@",
  "api_version": 2,
  "architecture": "@ARCH@",
  "kind": "service",
  "entrypoint": "bin/onekvm-example-service",
  "permissions": [],
  "capabilities": [],
  "settings_schema": {
    "type": "object",
    "additionalProperties": false,
    "properties": {}
  },
  "secret_fields": [],
  "resource_limits": {
    "memory_max": "8M",
    "cpu_quota": "10%",
    "tasks_max": 8,
    "limit_nofile": 32
  },
  "healthcheck": {
    "type": "exec",
    "command": ["bin/onekvm-example-service", "--health"],
    "timeout_seconds": 5
  }
}
```

## 顶层字段

| 字段 | 必需 | 含义 |
| --- | --- | --- |
| `manifest_version` | 建议显式填写 | Manifest 格式选择器。新 manifest 使用 `1`，声明存储写入权限时使用 `2`。宿主兼容旧格式 `0`。 |
| `id` | 是 | 稳定扩展 ID，匹配 `^[a-z0-9][a-z0-9-]{1,62}$`；软件包必须命名为 `onekvm-extension-<id>`。 |
| `i18n` | 是 | 本地化的扩展 `name` 和 `description`，必须包含 `default`。 |
| `version` | 是 | 1–64 个安全版本字符，匹配 `[0-9A-Za-z][0-9A-Za-z._+-]*`。 |
| `api_version` | 是 | 宿主接口版本，新扩展使用 `2`。 |
| `architecture` | 是 | 构建生成的目标架构，例如 `riscv64`、`aarch64`、`x86_64`。 |
| `kind` | 是 | `service`、`protocol`、`network`、`cloud-provider` 或 `environment`。仅提供工具和模块的环境包使用 `environment`，安装后即可使用，不声明常驻服务或启用开关。VPN、虚拟组网、内网穿透和 DDNS 使用 `network`；消费 OneKVM 媒体的协议使用 `protocol`。 |
| `author` | 否 | 去除首尾空白的作者名称，最多 120 个字符。 |
| `homepage` | 否 | 不含嵌入式凭据的 HTTP(S) URL。 |
| `entrypoint` | 条件必需 | 常驻服务的安全相对可执行路径；所有方法都声明命令时可省略。 |
| `kernel_modules` | 否 | 最多 16 个不重复模块名；`protocol` 扩展禁止使用。 |
| `permissions` | 是 | 从允许列表中选择的不重复沙箱权限。 |
| `capabilities` | 是 | 从允许列表中选择的不重复 OneKVM 能力。 |
| `video` | 否 | 请求标准的独立编码器设置。 |
| `device_variants` | 否 | 旧版硬件变体兼容列表。 |
| `device_compatibility` | 否 | 推荐使用的机器和变体兼容列表。 |
| `default_enabled` | 否 | 初始启用状态，默认 `false`。 |
| `memory_budget` | 否 | 例如 `16M` 的准入预算，与机器扩展总预算一起使用。 |
| `activation_conflicts` | 否 | 不能同时启用的扩展，可限制到特定机器。 |
| `services` | 否 | 显示在 OneKVM 服务目录中的常驻服务。 |
| `icon` | 否 | 顶层 Lucide 图标或随包自定义图标。 |
| `page` | 否 | 高级设置页面声明。 |
| `toolbar` | 否 | 控制台工具栏扩展；入口是 `web/` 下调用 `OneKVMPluginUI.v1.toolbar.register` 的 JavaScript。 |
| `shell` | 否 | Shell 方法扩展；入口是 `web/` 下调用 `OneKVMPluginUI.v1.shell.register` 的 JavaScript。 |
| `routes` | 否 | 最多 16 条位于扩展命名空间内的 HTTP 路由。 |
| `directories` | 否 | 供 Core 按 `kind` 读取的文件库；任意已安装插件都可以提供同一种 kind。 |
| `lifecycle` | 否 | 旧式启用和停用可执行钩子。 |
| `controller` | 否 | 短生命周期、声明式 Controller。 |
| `methods` | 否 | 公开方法，可使用命令数组或旧式 Controller 方法对象。 |
| `settings_reload` | 否 | `watch` 表示只重写运行时设置而不重启旧式服务；省略时会重启。 |
| `settings_schema` | 是 | 受限的类 JSON Schema 设置定义。 |
| `secret_fields` | 是 | 指向 password 格式设置的不重复 JSON Pointer。 |
| `resource_limits` | 是 | 对扩展进程实施的 systemd 聚合限制。 |
| `healthcheck` | 否 | 常驻进程使用的沙箱可执行健康检查。 |

旧顶层 `name` 只用于迁移兼容；新 API v2 manifest 应使用 `i18n`。顶层
`description` 不属于 v2 打包格式。

## 身份与设备兼容性

每个 `i18n` 项必须且只能包含 `name` 和 `description`。名称长度为 1–80，
描述长度为 1–280。Locale 可使用 `zh`、`zh-TW`、`en-US` 等语言标签，并且
必须包含 `default`。OneKVM 会做语言回退，官方扩展建议至少提供 `default`、
`zh` 和 `zh-TW`。

新硬件专用扩展使用 `device_compatibility`：

```json
"device_compatibility": [
  {"machine": "nanokvm", "variants": ["pcie", "cube"]},
  {"machine": "another-machine"}
]
```

机器 ID 使用扩展 ID 格式；变体可使用小写字母、数字、`.`、`_` 和 `-`。
同一机器只能出现一次。省略 `variants` 表示支持该机器的所有变体。
`device_variants` 和 `device_compatibility` 不能同时使用。

启用冲突可以声明另一个扩展，也可以只在指定机器上生效：

```json
"activation_conflicts": [
  {"extension": "another-video-server", "machines": ["nanokvm"]}
]
```

## 运行时与沙箱权限

### Permissions

| 权限 | 沙箱访问能力 |
| --- | --- |
| `network` | 除 Unix Socket 外，允许 IPv4/IPv6 网络 |
| `network-info` | 允许通过 netlink 只读检查宿主网络；还需声明 `network` |
| `storage-continuous-write` | 插件启用期间及停用时的最后一次保存过程中，系统存储保持可写。需要 `manifest_version: 2` 和 `api_version: 2`。文件访问仍由插件沙箱控制。 |
| `storage-transaction-write` | 插件启用后，可以短暂开启存储写入以保存自身数据。需要 `manifest_version: 2` 和 `api_version: 2`。 |
| `network-admin` | `CAP_NET_ADMIN`、`CAP_NET_RAW`、netlink 和 `/dev/net/tun`；实践中还应声明 `network` |
| `opkg-admin` | 可写 `/etc/opkg` 下的市场自定义源 `onekvm-ext-{name}.conf`（启用时宿主准备 sticky 组可写目录；系统 `opkg.conf` / `onekvm-feed.conf` 保持 root 拥有） |
| `host-root` | 以 `root` 运行扩展 helper；标准文件系统、设备、命名空间与资源沙箱仍保持启用 |
| `host-unrestricted` | 以 `root` 运行，且不施加扩展文件系统、设备、网络、命名空间、能力、系统调用或资源限制；仅用于高风险的完整宿主管理功能 |
| `device-crypto` | 仅 `/dev/onekvm-crypto-offload` 与 crypto 组，通过 native ABI 使用后端算法 |
| `device-video` | 匹配的 `/dev/video*` 节点与 `video` 组（硬件解码器） |
| `npu` | 安装“NPU 运行时”（`npu-runtime`，插件市场）后可连接 NPU 推理服务（`/run/onekvm-npu.sock`，`onekvm-npu` 组）。运行时不带模型：扩展自带模型，用 `ONEKVM_NPU_OP_LOAD` 交出已打开的模型文件（`onekvm/npu_client.hpp` 的 `load()`） |
| `npu-models` | 可写 `/data/onekvm/npu-models`；NPU 服务（root）优先加载此处的同名模型，只应授予按管理员要求安装模型的扩展 |
| `device-kvm` | 宿主机 `/dev/kvm` 设备节点 |
| `device-hid` | 匹配的 `/dev/hidg*` 节点 |
| `device-i2c` | 匹配的 `/dev/i2c-*` 节点 |
| `device-fb` | 匹配的 framebuffer 节点及 video 用户组 |
| `gpio` | 匹配的 `/dev/gpiochip*` 节点 |

只申请确实需要的权限。没有 `network` 时，服务使用私有网络命名空间，只能
使用 Unix 地址族；没有设备权限时，服务使用私有设备视图。

已启用的服务需要短暂保存时，声明 `storage-transaction-write`。
OE 打包类会添加 `onekvm-extension-storage-transaction-write` 依赖。
瞬态设置可通过可选的 `"settings_output": "runtime"` 发布。
[事务协议](https://github.com/onekvm/onekvm-extension-host/blob/main/docs/extension-storage-write-v1.md)

插件需要持续写入持久数据时，声明 `storage-continuous-write`。
OE 打包类会添加 `onekvm-extension-storage-continuous-write` 依赖。用其他工具
制作 IPK 时，也要添加此无版本限制的依赖。旧宿主会拒绝安装此类包。

### Capabilities

允许值包括 `crypto`、`video.encoded`、`video.mjpeg`、`video.encode`、`audio.encoded`、`hid` 和 `power`。
这些值授权访问 OneKVM 服务，与直接设备权限不同。
`crypto` 通过 `/run/onekvm/extension-crypto.sock` 使用共享内存加密服务，
无需 `device-crypto` 或机型动态库；会话、算法及 DMA 由服务与后端管理。

`protocol` 扩展必须申请 `network` 和至少一项视频或音频能力；不能申请内核
模块、`network-admin`、`opkg-admin`、GPIO 或直接媒体设备访问权限。
`device-crypto` 仅开放 native 加密后端所需的受限 offload 节点与用户组；
扩展调用 OneKVM 加密 ABI，算法与 DMA 实现由后端负责。

### 独立视频设置

```json
"capabilities": ["video.encoded"],
"video": {
  "settings": "all",
  "mode_select": ["h264", "h265"]
}
```

`mode_select` 可包含不重复的 `h264`、`h265`、`mjpeg`，并且必须与名为
`codec` 的字符串设置的 `enum` 完全一致，同时还要声明相应视频能力。标准
编码设置通常还包含 `fps`、`quality_factor`、`bitrate_kbps`、QP 字段和
`gop`。

### 运行环境

宿主会为扩展命令设置以下路径：

| 变量 | 用途 |
| --- | --- |
| `ONEKVM_EXTENSION_ID` | 分发类型提供时的稳定扩展 ID |
| `ONEKVM_EXTENSION_DATA` | 可写、持久化的私有数据目录 |
| `ONEKVM_EXTENSION_CONFIG` | 运行时配置目录，设置位于 `config.json` |
| `ONEKVM_EXTENSION_SOCKET` | 可写、私有的运行时 Socket 目录 |
| `ONEKVM_EXTENSION_LIFECYCLE` | 旧式生命周期钩子中的 `enable` 或 `disable` |

扩展根目录是只读的。不要把生成状态写到二进制或 Web 资源旁边。

## 文件库

扩展可以发布文件目录。Core 按 `kind` 聚合内容库，不绑定某个扩展 ID。
第三方包可以取代或与官方提供者并存：

```json
"directories": [
  {
    "id": "presets",
    "kind": "edid",
    "role": "preset",
    "path": "share/edid",
    "location": "package"
  },
  {
    "id": "custom",
    "kind": "edid",
    "role": "custom",
    "path": "edid",
    "location": "data",
    "writable": true
  }
]
```

| 字段 | 含义 |
| --- | --- |
| `kind` | 内容类型，例如 `edid` 或 `oled-canvas`。 |
| `location` | `package` 为安装根目录；`data` 为 `ONEKVM_EXTENSION_DATA`。 |
| `writable` | 仅允许 `location: data`。由插件自己往该目录写文件。 |

Core 用内部方法 `ListDirectories(kind)` 列举这些目录，不提供通用文件库 HTTP。
HDMI EDID 等硬件路径在进程内读取所选文件，不写死扩展 ID。

## 页面、图标和路由

### 图标

Lucide 图标格式为 `{"source":"lucide","name":"bot"}`，名称使用
kebab-case。自定义图标格式为
`{"source":"custom","path":"web/icon.svg"}`，必须是随包安装在
`web/` 下的 `.svg`、`.png` 或 `.webp` 文件。扩展图标（`icon` 和
`page.icon`）不超过 16 KiB，PNG 或 WebP 图标不超过 128×128 px，
64–96 px 即可。图标超限时构建会失败，设备上改为显示默认图标。

### 页面

```json
"page": {
  "title": "Example",
  "renderer": "vue",
  "entrypoint": "web/page.js",
  "icon": {"source": "lucide", "name": "flask-conical"}
}
```

| Renderer | 入口 | 用途 |
| --- | --- | --- |
| `html` | `web/` 下的 `.html` | 隔离文档或现有 Web 应用 |
| `layout` | `web/` 下的 `.json` | 由宿主渲染、不需要自定义 JavaScript 的设置表单 |
| `vue` | `web/` 下的 `.js` | 通过 `window.OneKVMPluginUI.v1` 注册的自定义组件 |

页面标题长度为 1–80；省略 `renderer` 时默认为 `html`。Vue 页面必须复用
宿主提供的 Vue、Naive UI 和 i18n 运行时，不能重复打包前端框架。

### Shell 方法

Shell 方法让已安装插件在无需打开插件页面时，向 OneKVM UI 的其他功能提供
少量浏览器侧服务：

```json
"shell": {"entrypoint": "web/shell.js"}
```

脚本必须使用相同的扩展 ID 调用 `OneKVMPluginUI.v1.shell.register`，方法名采用
小驼峰格式。每个处理函数收到仅限当前扩展的 host，可通过 `host.invoke()` 调用
自身 manifest 声明的公开方法。Shell 会拒绝跨扩展注册和调用。

### 路由

路由始终位于当前扩展的命名空间内，不能覆盖 Core 或其他扩展：

```json
"routes": [
  {"path": "", "backend": "file", "auth": "session"},
  {"path": "rpc", "backend": "unix", "socket": "rpc.sock", "auth": "session"}
]
```

`auth: "session"` 暴露在 `/api/plugins/<id>/` 下，并要求 OneKVM 会话；
`auth: "passthrough"` 暴露在 `/plugins/<id>/` 下，只透传 `Authorization`
头，由扩展自己检查。它不是设备登录。

Backend 规则：

- `file` 只提供当前激活版本的 `web/` 目录，只接受 `GET` 和 `HEAD`，不能
  填写 `socket` 或 `port`。
- `unix` 代理到 `ONEKVM_EXTENSION_SOCKET` 下的一个 Socket 文件名。
- `http` 只代理 1024–65535 范围内的回环端口，并要求 `network` 权限。

路由路径由小写相对片段组成，最长 128 个字符；空字符串表示命名空间根。
不同路由不能重复或相互覆盖。

## 生命周期与 Controller

### 旧式服务

未声明 `controller` 时，宿主会把 `entrypoint` 作为扩展服务运行。配置变化
默认会重启服务；`settings_reload` 为 `watch` 时，宿主只会原子更新
`ONEKVM_EXTENSION_CONFIG/config.json`，服务必须自行监控该文件。

可选的旧式钩子使用命令数组：

```json
"lifecycle": {
  "enable": ["bin/example", "--lifecycle", "enable"],
  "disable": ["bin/example", "--lifecycle", "disable"]
}
```

### 命令方法

没有常驻进程的扩展可以把每个公开方法声明为短生命周期 CLI 命令。
`command` 是固定命令数组；宿主校验调用请求对象后，按照 `args` 的声明顺序
追加参数。参数类型支持 `string`、`integer`、`number`、`boolean`，命令向
stdout 写出一个 JSON 响应。

```json
"methods": [
  {
    "name": "read",
    "command": ["bin/example", "read"],
    "args": [
      {"name": "id", "type": "string", "required": true}
    ]
  }
]
```

保存或删除插件持久数据的随包命令方法应设置 `writes_userdata: true`。系统使用按需
写入时，宿主在命令执行和同步期间保持可写。命令沿用现有沙箱和文件权限。读取方法
省略此字段。旧宿主可以加载同一清单并忽略此字段。后台进程可以使用存储事务协议进行短暂保存。

命令默认超时 10 秒，也可以用 `timeout_seconds` 设置为 1–30 秒。纯命令扩展
省略 `entrypoint`、`controller` 和 `healthcheck`。命令方法也可以保留 legacy
`entrypoint` 守护进程：宿主在 enable 时拉起它，`Invoke` 仍走 CLI。不要把
命令方法和 `controller` 写在一起。

### Controller 扩展

Controller 从 stdin 读取一个 JSON 事件，并向 stdout 写出一个声明式计划。
Reconcile 可能重试，因此 Controller 必须保证幂等。

```json
"controller": {
  "runtime": "executable",
  "entrypoint": "bin/example",
  "arguments": ["--controller"],
  "timeout_seconds": 5
},
"methods": {
  "ping": {},
  "prepare": {"available_when_disabled": true}
}
```

Controller 超时范围为 1–30 秒，且不能同时声明旧式生命周期钩子。方法名以
小写字母开头，只包含小写字母、数字和 `_`。

事件包括 `config_changed`、`enable`、`disable`、`reconcile`、`invoke`。
计划最多包含 32 个 `ensure`、`remove`、`remove_all` 或 `exec` 动作，以及
可选 JSON `response`。命令必须位于扩展根目录中；`ensure` 重启策略可选
`no`、`on-failure`、`always`，`exec` 超时范围为 1–30 秒。

完整事件和动作示例见
[controller-service](../examples/controller-service)。

### Services

`services` 将常驻进程加入 OneKVM 服务目录。每项包含唯一的小写/下划线
`id`，以及与扩展相同结构的本地化名称和描述：

```json
"services": [{
  "id": "worker",
  "i18n": {
    "default": {"name": "Worker", "description": "Example background worker."}
  }
}]
```

Controller 扩展的服务 ID 应与 `ensure` 使用的受管实例名称一致。

## 设置

`settings_schema` 是通用 JSON Schema 的受限子集：

```json
"settings_schema": {
  "type": "object",
  "additionalProperties": false,
  "required": ["service_enabled", "message"],
  "properties": {
    "service_enabled": {
      "type": "boolean",
      "title": "Service",
      "default": true,
      "i18n": {"default": "Service", "zh": "服务", "zh-TW": "服務"}
    },
    "message": {
      "type": "string",
      "title": "Message",
      "default": "Hello",
      "maxLength": 120,
      "i18n": {"default": "Message", "zh": "消息", "zh-TW": "訊息"}
    }
  }
}
```

属性名匹配 `^[a-z][a-z0-9_]{0,62}$`。支持 `string`、`integer`、`number`、
`boolean`；支持 `password`、`address`、`network-address`、`path` 格式。
其他可用关键字是 `default`、`enum`、`minimum`、`maximum`、`maxLength`
（1–4096）、`readOnly`、`i18n`、`enabled_when`、`required_when`。

`required` 中的每个设置必须有合法默认值。`i18n.default` 必须与 `title`
完全一致。条件对象必须且只能包含 `field` 和 `equals`，引用另一个已声明
设置，并且比较值必须符合源设置类型。

允许空字符串的可选设置不要放入无条件 `required`：旧版 Web UI 会把其中的
空字符串判为缺少必填值。只在特定模式下必填的字段使用 `required_when`；
例如自动分配 IP 时允许 `ipv4` 为空，手动模式才要求填写：

```json
"ipv4": {
  "type": "string",
  "title": "Virtual IPv4",
  "default": "",
  "enabled_when": {"field": "dhcp", "equals": false},
  "required_when": {"field": "dhcp", "equals": false}
}
```

配置文件模式、浏览器登录和默认服务器等场景也应保留其允许的空值。
页面和后台的就绪检查应与声明一致，避免可保存的草稿被误判为可启动配置。

不能以明文配置返回的密码设置应列入 JSON Pointer 数组：

```json
"secret_fields": ["/access_token"]
```

每个 Pointer 必须指向顶层、`format: "password"` 的字符串属性。运行时代码
仍然不能把敏感值写入日志或进程参数。

扩展可以把 `settings-output.json` 写入 `ONEKVM_EXTENSION_DATA`，用于发布
只读设置值。该文档只能包含已声明的 `readOnly` 属性，大小不超过 64 KiB。

### Layout 页面

Layout 文档版本为 `1`，整体和 Section 均可使用一列或两列。文档包含 1–32
个 Section，每个 Section 包含本地化标题和 1–64 个不重复设置名。Layout
中显示的每个设置都必须定义设置级 `i18n`。

## 资源与健康检查

`memory_budget` 是可选的正整数 `K`、`M`、`G` 大小，用于与机器扩展总预算
进行准入检查。`resource_limits` 是实际实施的限制：

- `memory_max`：正整数 `K`、`M`、`G` 大小
- `cpu_quota`：`1%` 到 `999%`
- `tasks_max`：1–4096
- `limit_nofile`：1–1,048,576

`host-unrestricted` 是唯一例外：四个字段必须分别使用空字符串或 `0`，宿主不会
施加任何扩展资源限制。

健康检查必需，在相同沙箱中运行，并且必须在 1–60 秒内结束。其可执行文件
必须随包安装并具有执行权限：

```json
"healthcheck": {
  "type": "exec",
  "command": ["bin/example", "--health"],
  "timeout_seconds": 5
}
```

## 打包规则

- 所有载荷都安装到 `/data/onekvm/apps/<id>/<version>/`，不能逃逸该目录。
- 软件包名称必须是 `onekvm-extension-<id>`。
- 最终 `manifest.json` 必须写入软件包版本和目标架构，不能残留
  `@VERSION@` 或 `@ARCH@`。
- Entrypoint、健康检查、Controller、生命周期和 Action 的可执行文件必须是
  扩展根目录中的普通可执行文件。
- 符号链接必须留在扩展根目录内。
- 禁止使用软件包维护脚本。
- 将 `do_install` 行为放进扩展 Makefile 或 CMake 安装规则，OE 配方只调用
  对应安装目标。
- 扩展 IPK 使用 gzip 压缩。多软件包上传采用 OneKVM IPKS bundle，并保证
  所有软件包都位于以扩展包为根的封闭依赖图中。

开发阶段使用仓库内的校验器，发布前再运行 OE 配方 QA。运行时与打包检查
都会拒绝未知字段和不安全路径。

## Toolbox v1

工具箱 `toolbox.items` 的字段、限制、资源校验和运行时见[工具箱 API v1](https://github.com/onekvm/onekvm-ui/blob/master/docs/extension-toolbox-v1.md)。`examples/toolbox` 展示一个 drawer 和一个 window；新包需声明该文档所列宿主、UI 和 Core 最低版本。

### Web Components

扩展页面与工具视图可设置 `renderer: "web-component"`，入口为 `web/` 下的 JS 文件。
入口执行时调用 `runtime.register(id, {apiVersion: 1, element: MyElement})`，
工具使用 `runtime.toolbox.register(id, toolId, definition)`。构造器可继承
`HTMLElement` 或 `LitElement`；宿主在连接前设置普通 JS `host` 属性。
`host` 提供扩展、语言、主题和窗口状态及自身 API，状态变化发出
`onekvm-host-change` 事件。Lit 依赖打包为 IIFE，关闭时在
`disconnectedCallback` 清理资源。设置适配器使用布尔状态，并通过返回注册的
`update({dirty, valid})` 与 `dispose()` 管理，无需依赖 Vue。

## 控制台加载脚本

声明 `"console": {"entrypoint": "web/console.js"}`，在进入控制台时执行函数。
入口调用 `runtime.console.register(id, {apiVersion: 1, onLoad(host) { ... }})`。
返回清理函数，并使用 `host.signal` 取消离开、禁用或升级后的工作；目录刷新不重复执行。
脚本可访问当前登录用户的页面和接口，插件详情会自动将此能力标为“风险”。
完整契约见[控制台加载钩子](https://github.com/onekvm/onekvm-ui/blob/master/docs/extension-console-v1.md)。
