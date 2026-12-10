# 实机调试

[English](../en/debugging.md) | 简体中文

任何 OneKVM 设备都可以。安装开发版本需要通过 SSH 以 root 身份登录，设置方法见下文。

## 准备设备

1. 以管理员身份登录 Web 界面。
2. 打开 **高级设置 → 服务 → SSH 设置**，在 **允许的 SSH 公钥** 中添加公钥并保存。
   SSH 仅支持公钥登录，列表为空时无法通过 SSH 登录。确认 SSH 服务正在运行。
3. 运行 `ssh root@<device IP> onekvm-extension list` 检查能否登录。
4. 运行 `tools/onekvm-ext trust root@<device IP>`，让设备接受用你的密钥签名的包。
   第一次运行 `trust`、`pack` 或 `sign` 时会在 `~/.local/share/onekvm-ext/gnupg`
   （设置了 `ONEKVM_EXT_HOME` 时为 `$ONEKVM_EXT_HOME/gnupg`）中创建你的密钥；
   `tools/onekvm-ext key` 输出它的公钥。设备把公钥保存在 `/data/onekvm-devkit/`，只供 `onekvm-ext deploy` 使用。

`onekvm-ext` 会调用你平时使用的 `ssh` 客户端。需要时在命令名后加上 `-p <port>` 或 `-i <key file>`，
也可以在 `~/.ssh/config` 中配置主机别名。

## 共用设备

本机还有其他人或编码代理使用同一台设备时，先为你的会话锁定设备：

```sh
eval "$(tools/onekvm-ext lock root@<device IP> --owner "<你的名字或任务>")"
```

锁定期间，其他会话的 `deploy`、`invoke`、`trust` 和 `untrust` 会以退出码 75 停止，并显示谁占用了设备；
`status`、`logs` 和 `screen` 仍可使用。`lock` 会在你的 shell 中设置 `ONEKVM_EXT_SESSION`，
你自己的命令据此通过。shell 不保留变量的编码代理，在每条命令前加上 `ONEKVM_EXT_SESSION=<token>`。

| 命令 | 作用 |
| --- | --- |
| `lock <dest> --for 30m` | 占用设备 30 分钟（默认 2 小时，最多 24 小时）；在会话中再次运行可延长 |
| `lock <dest> --wait 600` | 最多等 10 分钟，直到其他会话结束 |
| `lock --status <dest>` | 查看谁占用了设备 |
| `unlock <dest>` | 结束你的会话 |
| `unlock --force <dest>` | 结束其他会话；只用于已被遗弃的会话 |

没有会话时，这些命令只在运行期间占用设备。只有使用同一个锁目录的会话才能互相看到，
默认目录为 `~/.local/share/onekvm-ext/locks/`；设置 `ONEKVM_EXT_LOCK_DIR` 可以共用其他目录。
同一台设备的 SSH 别名和地址共用一把锁。

## 安装开发版本

```sh
tools/onekvm-ext deploy root@<device IP> onekvm-extension-weather_0.1.0-r0.debug20261209101500_aarch64_cortex-a53.ipk
```

`deploy` 把软件包和签名文件 `<package>.asc` 一起发到设备，签名文件由 `pack` 或 `tools/onekvm-ext sign` 生成。
没有签名文件时，`deploy` 先用你的密钥签名。设备用 `trust` 登记的公钥验签，不是其中任何一把密钥签的就不安装。

设备本身只安装用系统镜像内置密钥签名的包，root 可以在本次开机期间允许安装本地未签名包。
验签通过后，`deploy` 为这一次安装临时启用此选项，在设备上执行以下命令：

```sh
install -m 0600 /dev/null /run/onekvm/allow-unsigned-extension-packages
onekvm-extension install-local --enable-after-install=true < package.ipk
rm -f /run/onekvm/allow-unsigned-extension-packages
onekvm-extension status <id>
```

如果标记文件已存在，`deploy` 不会再创建它，也不会删除它。
同一台设备上的 `deploy`、`trust` 和 `untrust` 依次执行，后来的命令会等前一个结束。

加上 `--no-enable` 可在安装后保持禁用。`--release-bundle` 直接安装用设备系统镜像内置密钥签名的 IPKS
（例如正式发布的离线包），不需要你的签名，也不创建标记文件。

`/run/onekvm` 下的标记文件存在时，Web 界面中的
**插件 → 安装本地 IPK 或 IPKS** 也接受未签名包，大小上限为 32 MiB。重启会移除此文件。

## 编辑、构建和安装

1. 编辑插件。
2. 构建工作树：Web 页面加 Shell 的插件用 `ipk=$(tools/onekvm-ext pack <extension directory>)`，
   其他插件用 `ONEKVM_DEBUG_WORKTREES=<repository> make ONEKVM_MACHINE=<machine> build extension <key>`。
3. 运行 `tools/onekvm-ext deploy root@<device IP> <new IPK>` 安装新版本。
4. 按下文说明检查结果。

| 组成 | 安装新版本后 |
| --- | --- |
| 命令方法 | 下次调用会运行新版程序 |
| 服务和控制器 | 宿主会用新版本重启它们 |
| Web 页面 | 离开页面后重新打开即可，页面文件没有缓存 |
| 屏幕 App | 返回 App 列表并重新打开 App，即可启动新的程序包 |
| 屏幕小组件和主屏 | 程序包变化后会自动重新加载 |

## 检查

| 命令 | 显示内容 |
| --- | --- |
| `tools/onekvm-ext status <dest> <id>` | 已安装版本、启用和运行状态，以及详细信息 |
| `tools/onekvm-ext invoke <dest> <id> <method> ['<json>']` | 与 Web 页面使用相同方式调用方法，并输出 JSON 结果 |
| `tools/onekvm-ext logs <dest> <id> [-n 200] [-f]` | 插件各单元和扩展宿主的 journal 日志 |
| `tools/onekvm-ext usage <dest> <id> [--for 60]` | 插件的 CPU、内存、任务数和打开的文件数，以及建议的 `resource_limits` |
| `tools/onekvm-ext screen <dest>` | 屏幕 App 注册错误、App 故障和目录错误 |

`logs` 中没有方法的标准错误。方法以非零状态退出时，`invoke` 和 Web 页面收到的错误消息就是这段内容；其他情况下会被丢弃。只有主进程和服务写入 journal。

也可以直接在设备上运行以下命令。

```sh
onekvm-extension list
onekvm-extension detail <id>            # 清单、状态和方法
onekvm-extension health <id>
printf '{"amount":2}' | onekvm-extension invoke <id> <method>
echo '{"settings":{"step":3}}' | onekvm-extension configure <id>
onekvm-extension restart <id>
systemctl status 'onekvm-extension-<id>*'
journalctl -u 'onekvm-extension-<id>*' -u onekvm-extension-host.service -f
```

主进程在 `onekvm-extension-<id>.service` 中运行，使用套接字激活时还有 `onekvm-extension-<id>.socket`。
命令方法在 `onekvm-extension-<id>@helper.service` 中运行。
`systemctl list-units 'onekvm-extension-<id>*'` 会列出所有这些单元。
`configure` 接收 `{"settings": {...}}`，还可以传入 `"enabled": true|false`。

## 手动运行方法

命令方法从标准输入读取请求 JSON，通过命令行接收已声明的非机密参数，然后输出一个 JSON 值。
可用相同的环境直接运行程序，单独测试方法。

```sh
mkdir -p /tmp/ext-data /tmp/ext-config
printf '{"step":2}' >/tmp/ext-config/config.json
printf '{}' | ONEKVM_EXTENSION_DATA=/tmp/ext-data \
  ONEKVM_EXTENSION_CONFIG=/tmp/ext-config \
  /data/onekvm/apps/<id>/<version>/bin/<program> increment
```

通过宿主运行时，程序以无特权的插件账户运行，受清单中的 `resource_limits` 限制。
已安装的版本目录为只读，只有 `$ONEKVM_EXTENSION_DATA` 和 `$ONEKVM_EXTENSION_SOCKET` 可写。
手动运行成功、通过宿主调用却失败时，常见原因有向数据目录之外写入、超过内存限制（journal 会记录 OOM 终止）、
受 `cpu_quota` 限制运行过慢（`command timed out`），或输出了多个 JSON 值。手动运行不受这些限制。

## 设置资源限制

新插件使用宽松的开发限制，开发期间不会被拖慢：内存 32 MiB、一整个 CPU（`100%`）、32 个任务和 64 个打开的文件。
插件功能完成后，测量它实际需要的资源，并在发布前设置 `resource_limits`：

1. 安装使用开发限制的插件。
2. 运行 `tools/onekvm-ext usage root@<device IP> <id> --for 120`。运行期间使用插件的每项功能：
   打开页面、调用每个方法，并让服务完成平常的工作。
3. 将建议的 `resource_limits` 复制到 `manifest.json.in`。如果报告指出某项已达到上限，提高该项后重新安装并再测一次。
4. 用新的限制安装后再测一次，确认方法响应仍然够快。报告会估算最忙的一秒内的工作在建议的 `cpu_quota` 下需要多久。

| 列 | 含义 |
| --- | --- |
| CPU peak | 一秒内的最高 CPU 用量，以一个 CPU 为 100% |
| CPU avg | 测量期间的平均 CPU 用量 |
| Throttled | `cpu_quota` 限制插件运行的时间 |
| Memory peak、Tasks peak | 单元启动以来的最高值 |
| Open files | 单个进程最多打开的文件数 |

建议值留有余量：CPU 峰值乘 1.5，至少 25%（低于此值，运行几个程序的方法会明显变慢）；
内存乘 1.5，至少 8 MiB；任务数和打开的文件数乘 2。仍使用开发限制时，`pack --release` 会给出警告。

## Web 页面

在插件页面打开浏览器开发者工具。页面脚本加载时抛出的错误会出现在控制台中。
`props.host.invoke()` 失败时，Promise 会带着宿主返回的错误消息被拒绝。
离开页面后重新打开，页面脚本会再次加载。

## 屏幕 App

- `tools/onekvm-ext screen <dest>` 会列出 App 未注册的原因，例如缺少 `icon.bin` 或 `required_features`
  中有未知项，并显示近期的沙箱内程序故障。
- 在 Web 界面中打开 **屏幕显示 → 远程操作**，可查看设备的实际屏幕画面，并进行触摸和旋钮操作。
- **屏幕显示 → 开发者** 可查看运行中的 App 的组件树、控制台输出和错误，执行 JavaScript 表达式，以及暂停或逐帧运行。

详见[屏幕 App](screen.md#调试)。

## 常见问题

| 现象 | 原因和解决办法 |
| --- | --- |
| `deploy` 提示设备还没有登记签名密钥 | 运行 `tools/onekvm-ext trust root@<device IP>` |
| `deploy` 提示 `.asc` 文件与软件包不符 | 软件包在签名后重新构建过，运行 `tools/onekvm-ext sign <package>` 重新签名 |
| `deploy` 提示设备不信任签名的密钥 | 用 `trust root@<device IP> <key file>` 登记那把公钥，或删除 `.asc` 文件，让 `deploy` 用你的密钥签名 |
| `install-local` 拒绝未签名包 | 缺少标记文件。使用 `onekvm-ext deploy`，或先以 root 身份创建文件 |
| 安装失败并提示架构错误 | 为设备对应的机型构建，见[开发环境](environment.md#机型) |
| 方法返回 `decode method response` | 程序未向标准输出写内容，或写入了普通文本或多个 JSON 值。请将诊断信息写到标准错误 |
| 方法返回 `command timed out` | 方法运行超过 `timeout_seconds`（默认 10 秒，最大 30），它启动的后台进程仍占用标准输出或标准错误，或 `cpu_quota` 过低（见[设置资源限制](#设置资源限制)）。将耗时任务移到服务中 |
| `method … is unavailable while extension … is disabled` | 启用插件或设置 `available_when_disabled` |
| 页面仍显示旧版本 | 离开页面后重新打开，宿主只提供已安装的版本 |
| 屏幕上没有 App | 检查 `onekvm-ext screen` 的输出，并确认插件已启用 |
| App 显示 `?` 或空方框 | 程序包中的字体缺少字符，见[屏幕 App](screen.md#文字与字体) |

## 清理

```sh
ssh root@<device IP> onekvm-extension remove <id>   # 保留设置和数据
ssh root@<device IP> onekvm-extension purge <id>    # 同时删除设置和数据
```

如果手动创建了 `/run/onekvm/allow-unsigned-extension-packages`，请删除该文件或重启设备。
如果锁定了设备，运行 `tools/onekvm-ext unlock root@<device IP>` 结束会话。

不再在设备上调试时，先趁 SSH 还能用，运行 `tools/onekvm-ext untrust root@<device IP>` 删除签名公钥，
再在 **高级设置 → 服务 → SSH 设置 → 允许的 SSH 公钥** 中删除你的 SSH 公钥。
如果不再需要 SSH，请在 **高级设置 → 服务** 中停止 SSH 并关闭 **开机启动**。
每个允许的公钥和运行中的 SSH 服务都能以 root 身份进入设备。
