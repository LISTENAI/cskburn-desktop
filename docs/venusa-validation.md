# VenusA 适配验证记录

## 范围

- 芯片选择、LPK 芯片标签归一化新增 VenusA / CSK7。
- Flash XIP 基址 `0x30000000`，映射窗口 128 MiB，与上游 `cskburn/src/main.c` 的 VenusA 定义一致（不代表板载 Flash 容量）。
- 使用 `src-tauri/cskburn-cli/update.sh v1.32.0-alpha.5` 更新五个平台官方发布二进制；未使用本机临时构建替代发行文件。
- 串口命令与日志格式兼容原有路径，无需修改烧录协议或放宽 Tauri 权限。

## TDD

1. 先加入芯片模型、地址边界和内置程序测试：25 项中 13 项失败、12 项通过；失败集中于缺失 Venusa 模型及旧 sidecar 不支持 Venusa。
2. 实现模型并升级 sidecar：25 项全部通过。
3. 补充参数传递、进度、校验、结束及结构化错误码回归：27 项全部通过。
4. `npm run lint`、`npm run build`、`cargo check` 均通过。

## 开发板验证（2026-12-04）

使用应用实际打包的 macOS arm64 sidecar，参数与桌面端一致，另追加只读校验：

```bash
src-tauri/cskburn-cli/cskburn-aarch64-apple-darwin \
  -s /dev/tty.wchusbserial5C4C1627841 -b 1500000 --chip venusa \
  --verbose --chip-id --probe-timeout 1000 --reset-attempts 2 \
  --reset-delay 100 --verify 0x0:4096
```

结果：

```text
Waiting for device...
Entering update mode...
Writing RAM loader took 1.10s
chip-id: 01A02B81320D0B38
flash-id: 852018
Detected flash size: 16 MB
Verifying took 0.00s, speed 1333.33 KB/s
md5 (0x00000000-0x00001000): ddd496a3d932f39fe91b9e01c989af8e
Resetting...
Finished
```

退出码 0。已验证自动进入下载模式、RAM Loader 下载、Chip ID、Flash ID、Flash 前 4 KiB MD5 读取及复位。未擦除或写入 Flash。

## 尚未覆盖

- 尚未通过桌面 GUI 实际写入固件；需要明确的固件文件及目标地址后验证烧录和回读一致性。
- 其他平台仅检查内置文件包含支持标识；本机只执行 macOS arm64 二进制，跨平台运行由 CI 回归验证。
- 依赖安装报告 21 个审计问题（11 moderate、9 high、1 critical），本次未执行可能引入破坏性升级的 `npm audit fix`。
