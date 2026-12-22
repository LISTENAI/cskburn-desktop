cskburn-desktop
===============

[![release][release-img]][release-url] [![downloads][downloads-img]][downloads-url] [![license][license-img]][license-url] [![issues][issues-img]][issues-url] [![stars][stars-img]][stars-url] [![commits][commits-img]][commits-url]

聆思 CSK 系列芯片桌面烧录工具，支持 CSK6（Venus）、CSK7（VenusA）和 LS26（Arcs）。

![](screenshot.png)

## 系统要求

* Windows：10 或以上
* Linux：Ubuntu 22.04 或以上
* macOS：13.0 (Ventura) 或以上

## 安装

从 [Releases](https://github.com/LISTENAI/cskburn-desktop/releases) 根据所用操作系统选择对应版本下载。

#### Windows

下载 `cskburn-desktop_windows-x86_64-setup.exe` 双击安装即可。

#### Ubuntu

Linux 平台提供 `x86_64` 和 `aarch64` 两种架构的安装包，可根据需要选择。

```bash
sudo apt install --fix-broken cskburn-desktop_linux-x86_64.deb
```

你还需要为设备赋予读写权限。在终端执行 `sudo gedit /etc/udev/rules.d/99-cskburn.rules`，在弹出编辑器中输入以下内容：

```
SUBSYSTEMS=="usb", KERNEL=="ttyACM[0-9]*", MODE="0666"
SUBSYSTEMS=="usb", KERNEL=="ttyUSB[0-9]*", MODE="0666"
SUBSYSTEM=="usb", ATTR{idVendor}=="0483", ATTR{idProduct}=="0adb", MODE="0666"
```

保存并关闭编辑器，重新插拔设备即可。

#### macOS

推荐使用 [Homebrew](https://brew.sh) 安装，可自动跟随版本更新：

```bash
brew install --cask listenai/tap/cskburn-desktop
```

或手动下载安装。Mac 平台提供 `x86_64` (Intel) 和 `aarch64` (Apple Silicon) 两种架构，可根据需要选择。

1. 下载 DMG 并打开，将 `cskburn desktop.app` 拖入到 Applications 目录
2. 打开 Applications 目录找到 `cskburn desktop.app`，点击右键菜单的「打开」，在弹出的对话框中选择「打开」

如果启动应用时提示损坏，可尝试在终端中执行下面命令：

```bash
sudo xattr -r -d com.apple.quarantine '/Applications/cskburn desktop.app'
```

## GitHub Actions macOS 公证

Release tag（`v*`）会在 macOS runner 上使用 Apple Developer ID Application 证书签名，并通过 Apple notarization 公证和 stapler 固化票据。需要在 GitHub 仓库的 Actions secrets 中配置：

- `MACOS_CERT_P12_BASE64`：Developer ID Application 证书 `.p12` 文件的 Base64 内容。
- `MACOS_CERT_PASSWORD`：`.p12` 导出密码。
- `MACOS_SIGN_IDENTITY`：可选，证书名称或 SHA-1 指纹。未设置时必须只导入一个 Developer ID Application 证书。
- `APPLE_API_KEY_P8_BASE64`：App Store Connect API key `.p8` 文件的 Base64 内容。
- `APPLE_API_KEY_ID`：App Store Connect API key ID。
- `APPLE_API_ISSUER_ID`：App Store Connect API issuer ID。

API key 需要具有提交构建公证的权限。证书对应的 Team ID 必须与 App Store Connect issuer 所属团队一致。Pull request 仍使用 ad-hoc 签名，只有 `v*` tag 会强制执行签名、公证和 stapler 校验。

## VenusA / CSK7 串口烧录

1. 连接开发板烧录串口，选择对应串口及 **CSK7** 芯片。
2. 添加固件并确认烧录地址；LPK 的 `venusa`、`csk7` 或 `CSK7…` 芯片标签会自动选择 CSK7。
3. 支持原始 Flash 偏移及 `0x30000000` 起始的 XIP 地址；`0x38000000` 起始的 PSRAM 不作为 Flash 烧录区域。
4. 开始烧录并检查校验结果。默认波特率为 1500000，自动复位由 cskburn 处理。

内置 cskburn 为 **v1.32.0-alpha.5**（预发布版），五个平台统一更新，包含 VenusA Loader、自动复位和 Chip ID 修复。

## 开发

所需开发环境：

* [Rust](https://www.rust-lang.org/) >= 1.78.0
* [Node.js](https://nodejs.org/) >= 22.12（建议使用当前 LTS）

```bash
npm install
npm run tauri dev
```

运行回归测试和静态检查：

```bash
npm test
npm run lint
npm run build
cd src-tauri && cargo check
```

测试覆盖芯片标签识别、Flash 地址边界、sidecar 参数与日志回调，以及五个平台的 Venusa 支持标识；当前主机还会执行 sidecar 帮助和版本检查。实际硬件验证记录见 [Venusa 验证记录](docs/venusa-validation.md)。

主要使用了以下开源项目：

* [Tauri 2.0](https://v2.tauri.app/)
* [Naive UI](https://www.naiveui.com/)
* [Vue.js](https://vuejs.org/)
* [Vite](https://vitejs.dev/)

## 协议

[Apache-2.0 License](LICENSE)

[release-img]: https://img.shields.io/github/v/release/LISTENAI/cskburn-desktop?style=flat-square
[release-url]: https://github.com/LISTENAI/cskburn-desktop/releases/latest
[downloads-img]: https://img.shields.io/github/downloads/LISTENAI/cskburn-desktop/total?style=flat-square
[downloads-url]: https://github.com/LISTENAI/cskburn-desktop/releases
[license-img]: https://img.shields.io/github/license/LISTENAI/cskburn-desktop?style=flat-square
[license-url]: LICENSE
[issues-img]: https://img.shields.io/github/issues/LISTENAI/cskburn-desktop?style=flat-square
[issues-url]: https://github.com/LISTENAI/cskburn-desktop/issues
[stars-img]: https://img.shields.io/github/stars/LISTENAI/cskburn-desktop?style=flat-square
[stars-url]: https://github.com/LISTENAI/cskburn-desktop/stargazers
[commits-img]: https://img.shields.io/github/last-commit/LISTENAI/cskburn-desktop?style=flat-square
[commits-url]: https://github.com/LISTENAI/cskburn-desktop/commits/master
