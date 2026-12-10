# 屏幕 App

[English](../en/screen.md) | 简体中文

NanoKVM Pro Desk、NanoKVM Go 和 PicoKVM 配有小屏幕，按型号通过触摸或旋钮操作。插件可以提供以下内容。

| 扩展点 | 用途 |
| --- | --- |
| `screen-display.app` | 显示在屏幕 App 列表中的 App（本指南的主题） |
| `screen-display.widget` | 用户可放在主屏上的小组件 |
| `screen-display.home` | 完整的主屏 |

屏幕 App、可执行的小组件和主屏都采用 [PocketJS](https://github.com/onekvm/onekvm-screen-display)
程序包的形式，使用 Vue Vapor 和 TSX 编写。它们只在屏幕服务内部的沙箱 JavaScript 运行时中执行，
只能通过所属插件自己的方法访问设备。小组件和主屏使用
[屏幕 SDK](https://github.com/onekvm/onekvm-screen-display/blob/main/packages/screen-sdk/README.md)。
完整约定见[屏幕扩展点](https://github.com/onekvm/onekvm-screen-display/blob/main/docs/extension-points.md)。

可用 `onekvm-ext new <directory> --screen-app` 创建项目，或参考
[`examples/hello/screen-app`](../../examples/hello/screen-app)。

## 文件

```text
screen-app/
├── Makefile          设置 SCREEN_UI 并包含 $(SCREEN_UI)/screen-app.mk
└── src/
    ├── main.tsx      挂载 App
    ├── App.tsx       屏幕界面
    ├── messages.ts   英文、简体中文和繁体中文文案
    ├── glyphs.txt    仅在运行时确定的文本所需的额外字符
    └── logo.png      64×64 RGBA 图标
```

构建生成 `main.vue-vapor.js`、`main.vue-vapor.pak`（资源和字体）以及 `icon.bin`（屏幕使用的 ICO1 格式图标）。
这些文件由配方生成，请勿提交。插件的 `install` 目标会将它们从 `$(SCREEN_APP_DIR)` 复制到 `<prefix>/screen-app/`。

## 清单

```json
"contributions": [{
  "point": "screen-display.app",
  "id": "main",
  "version": 1,
  "data": {
    "title": "Weather",
    "i18n": { "zh": "天气", "zh-TW": "天氣" },
    "icon": "icon.bin",
    "bundle": "screen-app",
    "controls": ["touch", "rotary"],
    "runtime": "pocketjs-vue-vapor",
    "bridge_version": 2,
    "required_features": ["rpc", "state-events"],
    "permissions": { "rpc": [{ "methods": ["status", "increment", "reset"] }] },
    "order": 60
  }
}]
```

| 字段 | 含义 |
| --- | --- |
| `id` | 局部 ID，启动器使用 `<extension id>/<id>` |
| `title`、`i18n` | App 列表中显示的名称。名称中的每个字符都必须出现在 App 的源码文本中，见下文 |
| `icon` | 程序包内的 `icon.bin`，由 `src/logo.png` 生成 |
| `bundle` | 插件根目录下存放构建产物的目录 |
| `controls` | App 处理的输入，可选 `touch`、`rotary` |
| `bridge_version` | 当前的 App 使用 `2`，每次调用都带请求 ID |
| `required_features` | App 所需的宿主功能，可选 `rpc`、`configure`、`icons`、`launcher-fonts`、`state-events`、`qr-code`。设备缺少任一所需功能时不会注册该 App |
| `permissions.rpc` | App 可以调用的方法。需要保存设置时还要声明 `"configure": true` |
| `order` | 在 App 列表中的位置 |

App 只能调用所属插件中列在 `permissions.rpc` 里的方法。

## 编写 App

`@onekvm/screen-ui` 提供统一的样式和输入处理，模板直接使用它导出的组件和函数。

| 导出项 | 用途 |
| --- | --- |
| `AppHeader` | 包含 **返回** 按钮、图标和标题的页头 |
| `StatusCard` | 显示主要状态、摘要、忙碌状态和错误 |
| `ActionBar` + `useActions` | 支持触摸以及通过旋转、按下旋钮操作的按钮 |
| `useExtension(config)` | 进入 App 和每次操作后调用状态方法，执行操作，并提供 `state`、`busy` 和 `message` |
| `ExtensionApp` | 通过配置对象生成完整的通用服务布局，适用于无需自定义布局的场景 |
| `useRotary` | 为其他交互提供原始旋钮事件 |
| `screenSize()` | 获取逻辑屏幕尺寸 |
| `readLang()`、`useI18n()` | 获取当前语言和共用文案 |
| `COLOR`、`FONT`、`sizedFont` | 调色板和字体 |

完整列表见 [screen-ui README](https://github.com/onekvm/onekvm-screen-display/blob/main/packages/screen-ui/README.md)。

遵循以下规则，让各个 App 的操作方式保持一致。

- 布局要适配所有屏幕：320×172（NanoKVM Pro Desk）、284×240（NanoKVM Go）和 240×240（PicoKVM）；屏幕旋转后宽高互换。用 `screenSize()` 读取尺寸，避免写死数值。
- 始终保留 **返回** 操作，执行其他操作时也能返回。向右滑动回到 App 列表，长按旋钮回到主屏。
- 仅使用旋钮也应能完成所有操作。
- 提供英文、简体中文和繁体中文文案，并在 App 运行时响应语言切换（`messages.ts` 提供此功能）。

## 调用后端

通过 `useExtension` 调用方法。它发送带请求 ID 的桥接 v2 请求，将应答与请求对应起来，
并遵守桥接层的要求，每次只执行一个调用。屏幕端每次调用的时限为 20 秒，宿主端使用该方法自己的
`timeout_seconds`。如果要在 App 中保存设置，在 `permissions.rpc` 条目中加入 `"configure": true`，
并将 `configure` 加入 `required_features`。

屏幕不会轮询。后端修改了 App 所显示的状态后，通过以下命令通知屏幕重新读取状态。

```sh
busctl --system call org.onekvm.ScreenDisplay /org/onekvm/ScreenDisplay \
  org.onekvm.ScreenDisplay Refresh
```

在新状态保存后调用此命令，忽略调用失败（无屏设备没有这个服务）。如果 App 依赖这些更新，
请在 `required_features` 中声明 `state-events`。更改设置、启用或禁用插件以及重启服务都会自动刷新 App。

## 文字与字体

程序包只包含构建时能识别到的字形。

- App 源码中的字符串字面量所用的字符会打入程序包。在源码中保留 App 的三种语言标题（模板中在 `messages.ts`），
  确保它们与清单中的 `title` 和 `i18n` 完全一致。App 列表使用这些字形绘制标题。
- 仅在运行时取得的文本，例如后端返回的数字、名称和错误文本，需要在 `src/glyphs.txt` 中列出所用字符。
  模板已列出 `0123456789-`。
- 缺少的字符会显示为 `?` 或空方框。

## 限制

| 资源 | 限制 |
| --- | --- |
| JavaScript 堆 | 32 MiB |
| 栈 | 1 MiB |
| 启动 | 最长 3 秒 |
| 帧 | 每帧最长 250 毫秒 |
| 故障 | 30 秒内发生 3 次故障时，禁止运行该版本 App 30 秒 |

App 出现故障时会返回 App 列表，屏幕服务继续运行。

## 构建

配方继承 `onekvm-screen-app`。它在 `do_compile` 之前编译 `screen-app/`，并把输出目录作为
`SCREEN_APP_DIR` 传给 Makefile。App 与 CPU 架构无关，各机型的构建方式相同。
如果 App 不在 `${S}/screen-app`，请在配方中设置 `ONEKVM_EXTENSION_SOURCE` 或 `ONEKVM_SCREEN_APP_SOURCE`。

请通过配方构建 App。如需自行运行编译器，可查看
[`onekvm-screen-display`](https://github.com/onekvm/onekvm-screen-display/blob/main/packages/screen-ui/screen-app.mk)
中的 `screen-app.mk` 所列变量（`SCREEN_UI`、`POCKETJS`、`BUN`、`FONT_REG`、`FONT_BOLD`、`OUT_DIR`）。

## 调试

| 工具 | 用途 |
| --- | --- |
| `tools/onekvm-ext screen <dest>` | 注册错误（`app_registration_errors`）、App 故障（`app_errors`）和发现错误（`catalog_errors`） |
| Web 界面的 **屏幕显示 → 远程操作** | 在浏览器中查看设备的实际屏幕画面，并进行触摸和旋钮操作 |
| Web 界面的 **屏幕显示 → 开发者** | 对运行中的 App、小组件或主屏查看组件树、高亮元素、查看控制台和错误、执行 JavaScript 表达式、暂停或运行单帧 |
| `tools/onekvm-ext logs <dest> <id>` | 后端输出，包括 App 调用的方法 |

安装新版本后，回到 App 列表再重新打开 App 即可运行新版本。离开页面后会自动关闭 **开发者模式**。
只有将模块内部的值赋给 `globalThis` 后，才能在求值时访问这些值。

常见注册错误可按下表排查。

| 错误涉及的内容 | 解决办法 |
| --- | --- |
| 图标 | 确认程序包内有 `icon.bin`，并且 `src/logo.png` 的尺寸为 64×64 |
| 程序包 | 确认 `main.vue-vapor.js` 和 `.pak` 都已安装到 `bundle` 所指的目录 |
| 所需功能或桥接版本 | 设备的屏幕服务版本低于 App 的要求。移除对该功能的要求或更新设备 |
