# Typora macOS 公钥替换验证

已针对本机 1.14.10 / build 7786 制作 `Typora-Test.app`，生成自有 RSA-2048 密钥和 `activation-token.txt`。

## 使用现成副本

1. 打开本目录下的 `Typora-Test.app`，确认打开的是测试副本。
2. 在许可窗口进入离线激活页面。
3. 将 `activation-token.txt` 中的整行内容粘贴到 Activation Token 输入框，保留开头 `+` 和结尾 `#`。

令牌匹配已替换公钥的程序。最初只修改测试副本；用户确认副本激活成功后，已将相同公钥替换应用到 `/Applications/Typora.app`，安装信息见下文。

## 已应用到原安装（2026-09-20）

- 安装位置：`/Applications/Typora.app`。
- 保留原 Bundle ID：`abnerworks.Typora`，未迁移测试副本的许可记录。
- 已完成双架构公钥替换与本地重签名，安装后 `codesign --verify --deep --strict` 通过。
- 安装版保留原有的三项 entitlement，没有增加测试副本的 `get-task-allow`。
- 工作目录完整备份：`backups/20260920-151312/Typora.app`。
- 原目录回滚副本：`/Applications/.Typora-before-public-key-20260920-151312.app`。
- 安装清单：`install-manifest.json`，记录安装前后散列与备份位置。

彻底退出正在运行的原程序后，从 `/Applications/Typora.app` 重新打开，再在离线激活页面输入 `activation-token.txt`。本次安装没有自动导入许可；已经运行的进程需要重启才能加载新公钥。

测试副本的 Bundle ID 为 `local.typora.license-test`。静态分析确认 `PathCommands appSupportDir` 按当前 Bundle ID 构造 Application Support 子目录。LLDB 验证时进一步将两处许可文件路径重定向到本目录的 `runtime/`。

## 已实际验证

`runtime-verification.log` 来自 LLDB 启动副本并暂停于 main 后，对副本原始函数的调用：

| 检查 | 结果 |
| --- | --- |
| 新公钥 + 新签名，OpenSSL | 接受 |
| 原公钥 + 新签名，OpenSSL | 拒绝 |
| 原始 `verifySig:` 验证自行签发的 JSON | YES |
| 原始 `quickValidateLicense:` 验证测试序列号 | YES |
| 原始 `genCheckSum:` | KL，与还原算法一致 |
| 校验和最后两位改错 | NO |
| 原始 `offlineActivation:callback:` | OFFLINE_CALLBACK=1 |
| 激活后 `hasLicense` | YES |
| 新旧许可记录 | 已写入 runtime/ 下两个非空文件 |
| `codesign --verify --deep --strict` | 通过 |

测试没有将验签函数替换为恒真。运行时修改的仅是两处文件路径 getter，以隔离测试输出；这两项修改随测试进程终止消失。许可字典在测试对象内初始化为空，未读取现有用户许可。

这是原生函数链的验证，还没有手动 GUI 点击激活或长期运行测试。篡改 email 后的 `verifySig:` 用例发生 LLDB 表达式执行中断，没有得到可靠返回值。重启和联网续期行为尚未验证，不能据此承诺永久有效；程序仍保留网络续期代码。

## 本机版本的令牌格式

```text
+Base64(JSON字段)|Base64(RSA-SHA256签名)#
```

上述第一字符是单个 `+`。许可页面先去掉首尾字符，再按 `|` 拆分，解析前半部分 JSON，将后半部分放入 `sig`，交给原生离线激活函数。

签名消息按字段名排序，排除 `sig`、`oldSig`、`oldFinger`，连接字段值。当前生成的载荷只有字符串类型的 `email` 和 `license`，不依赖尚未完全分析的复杂类型转换语义。

## 文件

- `prepare.py`：检查固定版本样本散列、创建副本、等长替换两份公钥、生成签名和令牌；拒绝覆盖现有副本。
- `verify-runtime.lldb`：本次具体样本的动态验证脚本，包含本机绝对路径。
- `test-private.pem`：本次本地测试私钥，文件权限 0600，已加入本目录 `.gitignore`。
- `test-public.pem` / `original-public.pem`：新公钥与原公钥。
- `signed-payload.json`：经原生函数验证的 JSON。
- `manifest.json`：版本散列、测试结果和副本信息。
- `runtime-verification.log`：实际运行日志。

## 从源程序重新准备

需在不含现有 `Typora-Test.app` 的单独工作目录运行脚本。脚本生成副本后需执行：

```sh
rtk proxy codesign --force --deep --sign - --entitlements typora-lab/test-entitlements.plist typora-lab/Typora-Test.app
rtk proxy codesign --verify --deep --strict --verbose=2 typora-lab/Typora-Test.app
```

原文使用 Electron 的 Node RSA publicDecrypt，本机 macOS 使用 Apple Security.framework 的签名验证；本实现按本机流程适配，没有复用原文的 JS Hook。
