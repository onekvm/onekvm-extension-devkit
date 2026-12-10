# 发布插件

[English](../en/release.md) | 简体中文

## 版本

- 安装后的清单中，`version` 取自配方的 `PV`，对应配方文件名中的 `_<version>.bb` 部分。
  每次发布都要提升版本号。
- 同时修改 Makefile 中的 `VERSION ?=` 并用 `git mv` 重命名配方文件，使 `onekvm-ext pack` 与配方的版本一致。
- 开发期间不必提升版本号：`deploy` 在版本相同时也会替换已安装的包，浏览器每次打开页面都会重新检查页面文件。
- `PR`（软件包修订号）用于在仅修改打包方式时重新构建同一版本。
- 工作树构建会在修订号后加上 `.debug<UTC time>`。请勿发布这类构建。
- `onekvm-ext pack` 从 Makefile 的 `VERSION ?=`（或 `--version`）读取版本号，
  不加 `--release` 时在修订号后加上精确到毫秒的 `.local<UTC time>`。这类开发包同样不要发布。

## 固定提交构建

发布包使用固定提交构建。Web 页面加 Shell 的插件不需要固定提交构建：检出标签后运行
`tools/onekvm-ext pack --release <extension directory>`，生成的一个软件包适用于所有机型。

1. 提交插件改动并打标签（`git tag v0.2.0`）。
2. 如果 `PV` 有变更，将配方文件名改为新版本。
3. 运行 `onekvm-ext register <extension directory>`，将提交写入 `kas/components-local.lock`。
4. 取消设置 `ONEKVM_DEBUG_WORKTREES`，再运行 `make ONEKVM_MACHINE=<machine> build extension <key>`。
5. 对支持的每个软件包架构重复第 4 步，见[开发环境](environment.md#机型)。

如果仓库已公开，请在配方中将 `ONEKVM_COMPONENT_GIT_URI` 设为仓库的 HTTPS Git URL，
并在锁文件的对应行使用同一 URL（`https://…`），以便他人构建同一个提交。

## 分发方式

| 方式 | 谁可以安装 | 所需条件 |
| --- | --- | --- |
| 给测试者提供 IPK 文件 | 能通过 SSH 以 root 身份登录设备的用户 | 发送 `.ipk`、对应的 `.ipk.asc` 和你的公钥（`tools/onekvm-ext key > key.asc`）。测试者先运行一次 `onekvm-ext trust root@<device IP> key.asc`，再按[实机调试](debugging.md#安装开发版本)中的步骤安装 |
| 自建软件源 | 在 **插件市场** 中添加该软件源的用户 | Web 服务器和 OpenPGP 签名密钥 |
| OneKVM 软件源 | 所有 OneKVM 用户 | 通过 OneKVM 项目审核 |

设备会验证签名。常规安装接受来自以设备信任的密钥签名的软件源的包，也接受以 OneKVM 软件源密钥签名的离线包（IPKS）。
未签名包须由 root 为本次开机开放安装权限才能安装。

### 自建软件源

软件源是通过 HTTPS 提供的 opkg 软件源目录，包含 IPK、索引和索引的分离签名。

```text
https://example.com/onekvm/aarch64_cortex-a53/
├── Packages        此目录中的 IPK 索引
├── Packages.gz     同一索引的 gzip 压缩文件
├── Packages.asc    Packages 的 ASCII 装甲格式 OpenPGP 分离签名
└── onekvm-extension-weather_0.2.0-r0_aarch64_cortex-a53.ipk
```

1. 创建一次签名密钥，将私钥保存在服务器之外。运行 `gpg --quick-generate-key "Weather extension feed" ed25519 sign never`。
2. 用 opkg 索引工具构建索引。例如使用 opkg-utils 中的 `opkg-make-index`，运行 `opkg-make-index . > Packages && gzip -k9 Packages`。
3. 运行 `gpg --armor --detach-sign --local-user <key ID> --output Packages.asc Packages` 为索引签名。
4. 运行 `gpg --armor --export <key ID> > feed-key.asc` 导出公钥。
5. 每个软件包架构发布一个目录。

用户在 **插件市场** 页面添加软件源时，需要提供你的公钥，并为每个架构填写一行软件源配置。以下配置以 aarch64 架构为例。

```text
src/gz weather https://example.com/onekvm/aarch64_cortex-a53
```

配置行的格式为 `src/gz <name> <URL>`（也可用 `src`），名称可包含字母、数字、`-`、`_` 和 `.`。
自定义软件源必须提供签名密钥对应的公钥，设备才会接受。
保存后，插件会在市场中显示，安装和更新方式与内置插件相同。

### OneKVM 软件源

OneKVM 软件源收录的插件列在发行版的 `kas/components-extensions.lock` 中，由 OneKVM 项目签名。
请在 [`onekvm-distro`](https://github.com/onekvm/onekvm-distro) 提交 issue 或 pull request，提供公开仓库、提交、
已测试的机型和插件功能。审核涉及权限、能力和网络访问。

## 发布检查清单

1. `tools/onekvm-ext check <extension directory>` 检查通过。
2. `resource_limits` 来自用 `onekvm-ext usage` 测量的结果，见[设置资源限制](debugging.md#设置资源限制)。
3. 每个支持的架构均能完成固定提交构建，且没有 QA 警告；或 `pack --release` 成功。
4. 在设备上全新安装、从上一版本升级、禁用、启用和移除均正常，升级后设置和数据得以保留。
5. 每个方法、页面和屏幕 App 在英文、简体中文和繁体中文下均正常工作。
6. 权限和能力仅限插件实际所需。
7. 已提升版本号，并在变更日志或发布说明中记录改动。
