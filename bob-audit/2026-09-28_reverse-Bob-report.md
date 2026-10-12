# Bob for macOS 许可验证逻辑逆向分析报告

> 分析日期：2026-09-28  
> 分析人员：Codex  
> 目标：本机 `/Applications/Bob.app`  
> 工具链：`codesign`、`plutil`、`otool`、`nm`、`strings`、`lipo`、`objdump`  
> 报告类型：普通 Mach-O 逆向，`flavor = null`  
> 结论状态：静态分析完成；未修改、未补丁、未运行动态 Hook

## 1. 执行摘要

Bob 1.21.0 的桌面端许可不是自定义序列号或许可文件验证，而是 **Mac App Store / StoreKit 内购收据验证**。核心实现位于 `Bob/InAppPurchase.swift`，收据解析与验证边界是静态链接的 `TPInAppReceipt`。

验证流程为：读取本机 `_MASReceipt/receipt` → 调用 `InAppReceipt.localReceipt()` 和 `validate()` → 遍历 `purchases` → 匹配 Bob 的三个产品 ID → 生成 `InAppPurchaseInfo` → `refreshState()` 根据布尔结果写入内部授权状态。订阅类 Pro 权益允许收据过期时间有 **12 小时宽限**；免费试用使用 **14 天** 窗口。未发现 Bob 私有许可服务器、序列号算法或本地注册码校验。

## 2. Scope 摘要

| 项目 | 内容 |
|---|---|
| 用户指定目标 | `软件 Bob` |
| 实际解析目标 | `/Applications/Bob.app` |
| 分析范围 | 本地静态逆向许可/内购验证逻辑 |
| 排除项 | 不修改应用、不生成绕过补丁、不解码个人收据交易明细 |
| 网络行为 | 未发起外联测试；静态证据显示刷新收据走 StoreKit |
| case 文件 | 本次未创建独立 case 目录，Scope 以本节内嵌记录为准 |

## 3. 目标概述

| 属性 | 值 |
|---|---|
| 文件名 | `/Applications/Bob.app/Contents/MacOS/Bob` |
| 文件类型 | Mach-O universal binary，`x86_64` + `arm64` |
| 应用版本 | 1.21.0 / build 260 |
| Bundle ID | `com.hezongyidev.Bob` |
| 主二进制大小 | 40,648,016 bytes |
| MD5 | `776f08056d7e7bf7aea7b7ab80bab829` |
| SHA-256 | `0d6206a315215c19644217daae92efecf6e8bce9a3b04e360c2b7b476d7247b9` |
| 收据 | `Contents/_MASReceipt/receipt`，4,868 bytes |
| 签名状态 | Team ID `7V7KE8TM86`，Hardened Runtime `flags=0x10000(runtime)` |
| 分析架构 | arm64 thin slice，未重定位基址 `0x100000000` |

`spctl -a -vv` 在本机返回 Code Signing subsystem internal error；本报告不将该结果扩大为应用被篡改的结论，只记录为环境校验异常。

## 4. 静态分析

### 4.1 包体与导入信息

应用包内存在 `Contents/_MASReceipt/receipt`，这是 Mac App Store 分发形态的强特征。主程序动态符号表导入以下 `TPInAppReceipt` 接口：

```text
InAppReceipt.localReceipt()
InAppReceipt.validate()
InAppReceipt.purchases
InAppReceipt.bundleIdentifier
InAppReceipt.appVersion
InAppReceipt.originalAppVersion
InAppReceipt.creationDate
InAppReceipt.expirationDate
InAppPurchase metadata
IARError metadata
```

同时还导入 StoreKit 的 `SKPaymentQueue`、`SKProductsRequest`、`SKReceiptRefreshRequest`、`SKPaymentTransaction` 等类，说明购买、恢复和收据刷新均围绕 App Store 内购完成。

### 4.2 关键类型与字段

`otool -ov` 显示 Swift 类元数据：

| 类型 | 关键字段/含义 |
|---|---|
| `Bob.InAppPurchaseInfo` | `hadBuyPro`、`hadBuyFreeTrial`、`freeTrialBeginDate` |
| `Bob.InAppPurchaseManager` | `timer`、`hasRegisteredForNotifications`、`disabledAutoRefreshReceipt`、`receipt`、`info`、`state`、`delegate` |
| `Bob.StoreReceiptRefresher` | 收据刷新辅助对象 |
| `Bob.StoreReceiptRefreshSession` | 持有 `receiptRefreshRequest` |
| `Bob.StoreProductsRequest` | 查询 App Store 产品 |

字符串证据还原出以下产品 ID：

| 产品 ID | 用途推断 |
|---|---|
| `com.hezongyidev.Bob.Pro` | 当前订阅/买断 Pro 权益 |
| `com.hezongyidev.Bob.ProOriginal` | 旧版/原始 Pro 权益 |
| `com.hezongyidev.Bob.FreeTrial` | 免费试用资格或试用购买记录 |

### 4.3 `fetchByReceipt()` 核心流程

arm64 slice 中核心函数为 `0x100064c08`，源码诊断字符串指向 `Bob/InAppPurchase.swift` 的 `fetchByReceipt()`。

关键指令链：

```text
0x100064e84  call InAppReceipt.localReceipt()
0x100064ed8  call InAppReceipt.validate()
0x100065208  call InAppReceipt.purchases
0x100065238  开始匹配 Pro / ProOriginal
0x10006576c  开始匹配 FreeTrial
```

可还原的高层伪代码如下：

```swift
func fetchByReceipt() throws -> InAppPurchaseInfo {
    var info = InAppPurchaseInfo(
        hadBuyPro: false,
        hadBuyFreeTrial: false,
        freeTrialBeginDate: Date()
    )

    do {
        let receipt = try InAppReceipt.localReceipt()
        try receipt.validate()
    } catch let error as IARError {
        // 只在未禁用自动刷新时触发一次，避免循环刷新。
        if !disabledAutoRefreshReceipt {
            disabledAutoRefreshReceipt = true
            autoRefreshReceiptIfNeed()
        }
        throw error
    }

    for purchase in receipt.purchases {
        guard purchase.productIdentifier == "com.hezongyidev.Bob.Pro" ||
              purchase.productIdentifier == "com.hezongyidev.Bob.ProOriginal" else {
            continue
        }

        // subscription expiration is accepted for another 12 hours
        if let expiration = purchase.subscriptionExpirationDate,
           expiration.addingTimeInterval(12 * 60 * 60) < Date() {
            continue
        }

        info.hadBuyPro = true
    }

    for purchase in receipt.purchases {
        guard purchase.productIdentifier == "com.hezongyidev.Bob.FreeTrial" else {
            continue
        }

        info.hadBuyFreeTrial = true
        info.freeTrialBeginDate = purchase.purchaseDate
    }

    return info
}
```

伪代码中的 `purchaseDate` 表达的是收据购买日期字段；原始汇编在匹配 FreeTrial 后连续取两个字段并做日期可用性处理，具体源码字段名可能是 `purchaseDate` / `originalPurchaseDate` 的组合，但“以收据中的购买日期作为试用起点”这一结论由后续 14 天计算和字段偏移共同支撑。

### 4.4 Pro 过期宽限

在 `0x100065278` 处构造双精度立即数 `0x40e5000001800000`，其值为 `43008.00018310547` 秒，约 **12 小时**。随后：

```text
0x10006538c  expiration + 12h
0x100065390  compare expiration with 0
0x100065394  compare expiration + 12h with now
0x100065398  valid -> 0x100065710
0x100065710  set hadBuyPro = true
```

因此判定规则是：

```text
未设置过期时间              -> 视为有效，适合非消耗型/旧买断
expiration + 12h >= now    -> 视为有效
expiration + 12h <  now    -> 该条购买不授予 Pro
```

这说明 Bob 对订阅收据时间做了本地宽限，避免短时时钟偏差或收据更新延迟立即撤销授权。

### 4.5 免费试用窗口

`refreshState()` 在没有 Pro 时调用 `0x100063958` 的试用日期辅助函数。该函数中出现 `1209600` 秒，即 **14 天**：

```text
0x100063b7c  load 1209600.0
0x100063b90  construct Date(timeInterval:since:)
```

该辅助函数使用 `freeTrialBeginDate`、当前时间、14 天终点以及约 1 小时的日期边界容差计算试用状态。随后 `refreshState()` 分支为：

```text
0x1000649b0  if info.hadBuyPro == true
0x1000649bc      state raw value = 3

0x100064a9c  else if info.hadBuyFreeTrial == true
0x100064aa8      call trial-state helper
0x100064ab4      if trial still active
0x100064abc          state raw value = 2
0x100064b64      otherwise
0x100064b68          state raw value = 1
```

内部枚举 case 名已被裁剪，状态语义按控制流命名为：

| 原始值 | 语义 |
|---:|---|
| `3` | 已拥有 Pro |
| `2` | 免费试用有效 |
| `1` | 免费试用已过期或不再有效 |
| 默认/其他 | 未进入试用或等待状态刷新 |

### 4.6 收据刷新与错误处理

验证失败时，函数将错误动态转换为 `TPInAppReceipt.IARError`。在特定错误形态且 `disabledAutoRefreshReceipt == false` 时：

1. 将 `disabledAutoRefreshReceipt` 写为 `true`；
2. 调用 `autoRefreshReceiptIfNeed()`；
3. `refreshReceipt(completion:)` 创建/复用 `StoreReceiptRefresher`；
4. 底层通过 `SKReceiptRefreshRequest` 请求 StoreKit 刷新本地收据；
5. 刷新成功后重新执行 `refreshState()`。

这一设计是一次性防循环刷新，而不是每次失败都无限请求 StoreKit。

### 4.7 验证边界与算法定位

未发现以下内容：

- 自定义序列号解析器；
- 本地 license key /公钥校验；
- Bob 自建许可验证 HTTP API；
- Paddle/FastSpring 等非 App Store 授权 SDK 字符串；
- 主程序内对自身 Mach-O 代码签名的额外校验函数。

`TPInAppReceipt.validate()` 是库边界。静态导入证明 Bob 调用该函数完成本地收据校验；本报告未继续反汇编 `TPInAppReceipt` 内部 ASN.1/PKCS#7 实现。因此对“Apple 根证书、bundle identifier、app version”等校验细节的描述限定在 `TPInAppReceipt` 常规职责层面，不宣称已还原库内部每一行实现。

## 5. 数据流图

```mermaid
flowchart TD
    start[refreshState] --> old[读取旧 InAppPurchaseInfo]
    old --> fetch[fetchByReceipt]
    fetch --> local[InAppReceipt.localReceipt]
    local --> validate[InAppReceipt.validate]
    validate -->|error| are[IARError]
    are --> auto[autoRefreshReceiptIfNeed]
    auto --> refresh[SKReceiptRefreshRequest]
    refresh --> start
    validate -->|success| purchases[receipt.purchases]
    purchases --> pro{Pro or ProOriginal?}
    pro -->|yes| expiry{nil or expiration + 12h >= now?}
    expiry -->|yes| hadPro[hadBuyPro = true]
    expiry -->|no| nextPurchase[continue]
    pro -->|no| nextPurchase
    purchases --> trial{FreeTrial?}
    trial -->|yes| hadTrial[hadBuyFreeTrial = true<br/>record begin date]
    trial -->|no| state[refreshState]
    hadPro --> statePro[state = Pro]
    hadTrial --> trialState{14-day window}
    trialState -->|active| stateTrial[state = FreeTrial]
    trialState -->|expired| stateExpired[state = TrialExpired]
```

## 6. Evidence → Finding → Path

### 6.1 Evidence

| E-id | source_ref | repro_command | content_hash / n/a | 关键内容 |
|---|---|---|---|---|
| E1 | `/Applications/Bob.app/Contents/Info.plist`、主二进制 | `plutil -p /Applications/Bob.app/Contents/Info.plist; file /Applications/Bob.app/Contents/MacOS/Bob` | `0d6206a315215c19644217daae92efecf6e8bce9a3b04e360c2b7b476d7247b9` | Bob 1.21.0，Bundle ID `com.hezongyidev.Bob` |
| E2 | 主二进制动态符号表 | `/usr/bin/nm -m /Applications/Bob.app/Contents/MacOS/Bob | grep TPInAppReceipt` | n/a | `localReceipt`、`validate`、`purchases`、`IARError` 等导入 |
| E3 | Objective-C/Swift 元数据 | `/usr/bin/otool -ov /Applications/Bob.app/Contents/MacOS/Bob | grep -A30 InAppPurchaseManager` | n/a | `receipt`、`info`、`state`、`disabledAutoRefreshReceipt` 字段 |
| E4 | arm64 反汇编 `0x100064c08` | `/usr/bin/otool -arch arm64 -tV /Applications/Bob.app/Contents/MacOS/Bob | grep -A20 TPInAppReceipt` | n/a | `localReceipt`、`validate`、`purchases` 调用链 |
| E5 | arm64 反汇编 `0x100064628` | `/usr/bin/objdump --macho --function-starts=both /tmp/Bob.arm64` | n/a | `refreshState()` 状态写值 `3/2/1` |
| E6 | 字符串池 | `strings -a /Applications/Bob.app/Contents/MacOS/Bob | grep -E 'com.hezongyidev.Bob.(Pro|FreeTrial)'` | n/a | 三个内购产品 ID |

### 6.2 Findings

| F-id | severity | evidence_ids | confidence | location | status | 结论 |
|---|---|---|---|---|---|---|
| F1 | n/a_re | E1, E2, E6 | high | bundle/receipt/imports | confirmed | 许可体系是 App Store 内购收据，不是自定义注册码 |
| F2 | n/a_re | E4, E6 | high | `0x100065238` | confirmed | Pro 匹配 `Pro` 与 `ProOriginal` |
| F3 | n/a_re | E4 | high | `0x100065278`–`0x100065398` | confirmed | 订阅过期后存在 12 小时宽限 |
| F4 | n/a_re | E5 | high | `0x100063b7c` | confirmed | 免费试用计算窗口为 14 天 |
| F5 | n/a_re | E5 | medium-high | `0x1000649b0`–`0x100064b68` | confirmed | 状态原始值 `3/2/1` 分别对应 Pro/试用有效/试用失效；case 名被裁剪，语义由分支推断 |
| F6 | n/a_re | E2, E4 | high | `0x1000650b4` 后续错误处理 | confirmed | `IARError` 会触发一次自动收据刷新，并有防循环布尔位 |
| F7 | n/a_re | E1, E2 | medium | whole binary | confirmed | 未发现自有许可服务器/注册码逻辑；该结论基于静态搜索边界 |

### 6.3 Path

| P-id | path_type | steps |
|---|---|---|
| P1 | callflow | `refreshState()` → `fetchByReceipt()` → `InAppReceipt.localReceipt()` → `InAppReceipt.validate()` → `receipt.purchases` → product ID match → `InAppPurchaseInfo` → state raw `3/2/1` |
| P2 | callflow | validation error → dynamic cast `IARError` → set `disabledAutoRefreshReceipt=true` → `autoRefreshReceiptIfNeed()` → `refreshReceipt(completion:)` → `StoreReceiptRefresher` → `SKReceiptRefreshRequest` → receipt refresh → `refreshState()` |
| P3 | callflow | FreeTrial receipt → `hadBuyFreeTrial=true` → `freeTrialBeginDate` → helper at `0x100063958` → `begin + 1209600s` → active/expired branch |

## 7. 动态分析

本次未执行动态分析，原因与边界：

1. 目标启用 Hardened Runtime；
2. 用户请求为逻辑分析，未要求修改或绕过；
3. 未解码 `_MASReceipt/receipt` 中的个人交易数据；
4. 静态证据已经完整覆盖核心授权判定链。

因此本节为 `n/a`，不虚构 Hook 或运行时结果。

## 8. 复现步骤

以下命令可在同一 macOS 环境复核核心证据：

```bash
# 目标身份
plutil -p /Applications/Bob.app/Contents/Info.plist | grep -E 'CFBundleIdentifier|CFBundleShortVersionString|CFBundleVersion'
file /Applications/Bob.app/Contents/MacOS/Bob
shasum -a 256 /Applications/Bob.app/Contents/MacOS/Bob

# 签名与收据存在性
codesign -dv --verbose=4 /Applications/Bob.app
ls -l /Applications/Bob.app/Contents/_MASReceipt/receipt

# 内购/收据导入
/usr/bin/nm -m /Applications/Bob.app/Contents/MacOS/Bob 2>/dev/null | grep -E 'TPInAppReceipt|SKReceiptRefreshRequest|SKPaymentQueue'

# 关键字符串
strings -a /Applications/Bob.app/Contents/MacOS/Bob | grep -E 'com\.hezongyidev\.Bob\.(Pro|FreeTrial)'

# 分离 arm64 并列出函数起点
/usr/bin/lipo -thin arm64 -output /tmp/Bob.arm64 /Applications/Bob.app/Contents/MacOS/Bob
/usr/bin/objdump --macho --function-starts=both /tmp/Bob.arm64 | grep -n '0000000100064c08'

# 生成反汇编后检索关键调用
/usr/bin/otool -arch arm64 -tV /Applications/Bob.app/Contents/MacOS/Bob > /tmp/bob_arm64_asm.txt
grep -n 'TPInAppReceipt\|com.hezongyidev.Bob.Pro\|com.hezongyidev.Bob.FreeTrial' /tmp/bob_arm64_asm.txt
```

## 9. Timeline 摘要

| 时间 | 动作 | 结果 |
|---|---|---|
| 2026-09-28 | 确认 `/Applications/Bob.app` | 找到 universal Mach-O 主程序 |
| 2026-09-28 | 解析 `Info.plist` 与签名 | 版本 1.21.0，Hardened Runtime，Team ID `7V7KE8TM86` |
| 2026-09-28 | 检查 bundle | 发现 `_MASReceipt/receipt` |
| 2026-09-28 | 扫描导入与字符串 | 定位 `TPInAppReceipt`、StoreKit、三个产品 ID |
| 2026-09-28 | 反汇编 arm64 slice | 还原 `fetchByReceipt()` 与 `refreshState()` |
| 2026-09-28 | 计算立即数 | 确认 12 小时 Pro 宽限与 14 天试用窗口 |
| 2026-09-28 | 输出报告 | 形成 Evidence → Finding → Path 链 |

## 10. 遗留问题

1. `TPInAppReceipt.validate()` 库内部 ASN.1/PKCS#7 和 Apple 根证书校验细节未逐行还原；
2. Swift 内部枚举 case 名被裁剪，`3/2/1` 的业务名由状态分支推断；
3. FreeTrial 日期字段在源码层面的精确名称可能是 `purchaseDate` 或 `originalPurchaseDate` 组合，但 14 天计算和授权分支已确认；
4. 未进行运行时 Hook 或个人收据 ASN.1 解码，避免暴露交易标识等敏感信息。

## 11. 结论与建议

Bob 的授权判断核心可以概括为：

```text
有效 App Store 收据
  + Pro/ProOriginal purchase
  + 过期时间为空或未超过 12 小时宽限
= Pro 授权

有效 App Store 收据
  + FreeTrial purchase
  + beginDate 起尚未超过 14 天
= 免费试用授权
```

若做防御性评估，重点应放在收据校验库版本、`refreshState()` 的状态完整性、订阅撤销回调处理，以及收据刷新失败后的用户态降级策略。本次分析未修改原始应用，也未生成任何绕过材料。

## 12. 附录：工具与环境

| 工具/环境 | 版本或值 |
|---|---|
| macOS | 27.0 build 26A428 |
| CPU 架构 | arm64 |
| `codesign` | Xcode/macOS 系统工具，无 `--version` 子命令 |
| `otool` | Xcode toolchain |
| `objdump` | Apple LLVM 21.0.0 |
| 分析产物 | `/tmp/Bob.arm64`、`/tmp/bob_arm64_asm.txt`、`/tmp/bob_objc.txt` |

## 13. 完成检查清单

- [x] 记录签名/Hardened Runtime 状态
- [x] 给出地址级/符号级结论
- [x] 区分静态确认与推断
- [x] 包含 Evidence → Finding → Path
- [x] 复现命令可直接执行
- [x] 未修改目标应用
- [x] 未输出个人收据交易明细
