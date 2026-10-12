# CTF：Bob Pro 激活与试用流程安全审计报告

> 分析日期：2026-09-28  
> 目标：`/Applications/Bob.app` 1.21.0 build 260  
> 任务：还原 Pro 激活流程、试用流程，并做实际运行时验证  
> 边界：不修改原始应用、不伪造收据、不执行真实购买、不输出绕过补丁  
> 工具链：`codesign`、`otool`、`objdump`、`openssl`、`security`、LLDB、MMLog

## 1. 执行摘要

Bob 的授权体系基于 **Mac App Store 内购收据**。Pro 激活链路从产品查询开始，经过 `SKPaymentQueue` 交易回调，再刷新本地 receipt，最后由 `fetchByReceipt()` 匹配 `Pro` / `ProOriginal` 产品记录。试用链路依赖 `FreeTrial` 产品购买记录，并以购买日期加 14 天作为有效窗口。

实际验证结果：当前 receipt 的 CMS 签名和 payload 可成功解码；`receipt.purchases.count == 0`；运行时 `hadBuyPro=false`、`hadBuyFreeTrial=false`、`freeTrialBeginDate=nil`；`InAppPurchaseManager.state` 原始值为 `0`。因此当前安装既没有 Pro 授权，也没有已开始的免费试用授权。

## 2. Scope 与实验环境

| 项目 | 内容 |
|---|---|
| CTF 目标 | 本机 Bob 应用 |
| 授权模型 | CTF 沙盒内本地目标 |
| 原始目标 | `/Applications/Bob.app` |
| 隔离副本 | `/tmp/bob-ctf-audit/Bob-audit.app` |
| 调试方式 | ad-hoc 签名 + `get-task-allowed`，仅观测，不改授权逻辑 |
| 未执行 | App Store 登录、真实购买、伪造 receipt、授权状态篡改 |

原始主程序 SHA-256 在审计结束时保持：

```text
0d6206a315215c19644217daae92efecf6e8bce9a3b04e360c2b7b476d7247b9
```

原始 receipt SHA-256：

```text
2a7e7cf7343e6f92edba736e7a2c8372913930610356cc4cd752935f9dee3447
```

隔离副本主程序因重新签名而改变；receipt 文件哈希与原始值一致。

## 3. Pro 激活流程

### 3.1 产品查询

购买页 `InAppPurchaseBuyViewController.loadData()` 使用三个产品 ID 构建产品模型：

```text
com.hezongyidev.Bob.FreeTrial
com.hezongyidev.Bob.Pro
com.hezongyidev.Bob.ProOriginal
```

关键地址：

```text
0x10005266c  FreeTrial 产品 ID
0x1000527f0  Pro 产品 ID
0x100052978  ProOriginal 产品 ID
```

`StoreProductsRequest` 封装 `SKProductsRequest`，实现 `productsRequest(_:didReceiveResponse:)`，将 App Store 返回的 `SKProduct` 缓存到购买页模型。

### 3.2 发起支付

购买按钮闭包位于：

```text
InAppPurchaseBuyViewController.swift
0x10004fda8  buy button closure
0x10004ff88  调用 InAppPurchaseManager.buy(_:) 相关路径
0x10006add4  manager buy/async 路径
```

静态导入和调用链显示 manager 使用 StoreKit 的：

```text
SKPaymentQueue
SKPaymentTransaction
paymentWithProduct:
addPayment:
canMakePayments
paymentQueue(_:updatedTransactions:)
```

启动阶段 manager 会注册 `SKPaymentTransactionObserver`；恢复购买路径也调用 `SKPaymentQueue.default()`。交易完成后由 `paymentQueue(_:updatedTransactions:)` 处理状态，再触发收据刷新。

### 3.3 收据验证与 Pro 授权

核心函数：

```text
0x100064628  refreshState()
0x100064c08  fetchByReceipt()
0x100064e84  InAppReceipt.localReceipt()
0x100064ed8  InAppReceipt.validate()
0x100065208  InAppReceipt.purchases
0x100065238  匹配 Pro / ProOriginal
```

还原后的 Pro 判定：

```swift
for purchase in receipt.purchases {
    guard purchase.productIdentifier == "com.hezongyidev.Bob.Pro" ||
          purchase.productIdentifier == "com.hezongyidev.Bob.ProOriginal" else {
        continue
    }

    if let expiration = purchase.subscriptionExpirationDate,
       expiration.addingTimeInterval(12 * 60 * 60) < Date() {
        continue
    }

    info.hadBuyPro = true
}
```

Pro 状态写点：

```text
0x1000649b4  检查 info.hadBuyPro
0x1000649bc  state raw = 3
```

订阅过期处理包含 12 小时宽限：

```text
0x100065278  构造 43008 秒
0x10006538c  expiration + 12h
0x100065398  有效/失效分支
```

### 3.4 状态枚举

Swift case 名被裁剪，控制流和运行时值支持以下映射：

| raw value | 语义 |
|---:|---|
| `0` | 未购买 / 无试用记录 / 默认状态 |
| `1` | FreeTrial 记录存在但已过期 |
| `2` | FreeTrial 记录存在且仍在 14 天内 |
| `3` | Pro 授权有效 |

## 4. 试用流程

试用不是通过本地任意时间戳直接开启，而是依赖 App Store receipt 中的 `FreeTrial` 内购记录。

核心流程：

```text
FreeTrial product
  -> SKPaymentQueue 交易
  -> receipt 刷新
  -> purchase.productIdentifier == com.hezongyidev.Bob.FreeTrial
  -> hadBuyFreeTrial = true
  -> freeTrialBeginDate = receipt purchase date
  -> beginDate + 14 days
  -> state = 2 or state = 1
```

关键地址：

```text
0x10006576c  匹配 FreeTrial
0x100065878  hadBuyFreeTrial = true
0x100063958  试用日期辅助函数
0x100063b7c  1209600 秒 = 14 天
0x100064aa8  进入 FreeTrial 状态分支
0x100064abc  state raw = 2
0x100064b68  state raw = 1
```

试用状态判定：

```swift
if info.hadBuyPro {
    state = .pro
} else if info.hadBuyFreeTrial {
    if trialStillActive(begin: info.freeTrialBeginDate) {
        state = .freeTrial
    } else {
        state = .freeTrialExpired
    }
} else {
    state = .none
}
```

当前 receipt 没有 `FreeTrial` purchase，因此 `freeTrialBeginDate=nil`，不会进入 14 天分支。

## 5. 实际验证

### 5.1 Receipt CMS 验证

命令链：

```bash
openssl smime -verify -noverify -inform DER \
  -in /tmp/bob-ctf-audit/Bob-audit.app/Contents/_MASReceipt/receipt \
  -out /tmp/bob-receipt-payload.der

openssl pkcs7 -inform DER \
  -in /tmp/bob-ctf-audit/Bob-audit.app/Contents/_MASReceipt/receipt \
  -print_certs > /tmp/bob-receipt-certs.pem

openssl smime -verify -inform DER \
  -in /tmp/bob-ctf-audit/Bob-audit.app/Contents/_MASReceipt/receipt \
  -CAfile /tmp/bob-receipt-certs.pem -purpose any \
  -out /tmp/bob-receipt-verified.der
```

结果：

```text
Verification successful
payload_cmp_exit=0
```

payload 哈希：

```text
51a5f81d3fea579da9e1250b2d8687e0f60572a2dfbab5c0f7483f8ef8c2f070
```

证书链包含：

```text
Mac App Store and iTunes Store Receipt Signing
Apple Worldwide Developer Relations Certification Authority
Apple Root CA
```

说明：第二段验证使用 receipt 内嵌 Apple 证书链完成链内一致性和 payload 完整性验证；本报告不把它等价为操作系统信任锚的完整在线 App Store 校验。

### 5.2 Receipt 字段

ASN.1/应用日志显示：

```json
{
  "bundleIdentifier": "com.hezongyidev.Bob",
  "appVersion": "1.21.0",
  "originalAppVersion": "1.21.0",
  "creationDate": 1790558096,
  "expirationDate": null,
  "purchases": []
}
```

结论：

1. bundle ID 与应用一致；
2. app version 与 1.21.0 一致；
3. 没有 `Pro` / `ProOriginal` / `FreeTrial` purchase；
4. receipt 级 `expirationDate` 为空。

### 5.3 LLDB 运行时断点

隔离副本断点：

```text
0x10006520c  receipt.purchases 返回后
0x1000649b0  新 InAppPurchaseInfo 生成后
```

关键输出：

```text
x0 = 0x000000020707fdb8  _swiftEmptyArrayStorage
memory[x0+0x10] = 0x0000000000000000
```

解释：Swift Array count 位于 `+0x10`，值为 `0`。

随后读取 `InAppPurchaseInfo`：

```text
memory[x20+0x10] = 0x00  # hadBuyPro = false
memory[x20+0x11] = 0x00  # hadBuyFreeTrial = false
memory[x20+0x18] = 0x00  # freeTrialBeginDate = nil/zero representation
memory[x21+0x30] = 0x00  # manager state raw = 0
```

### 5.4 应用自身日志

MMLog 记录：

```text
refreshState() ● transaction:
hadBuyPro=false; hadBuyFreeTrial=false; freeTrialBeginDate=nil

logPurchases() ● receipt info:
purchases=[]

refreshState() ● receipt:
hadBuyPro=false; hadBuyFreeTrial=false; freeTrialBeginDate=nil

refreshState() ● x:
hadBuyPro=false; hadBuyFreeTrial=false; freeTrialBeginDate=nil
```

LLDB 内存观测与应用日志一致。

## 6. 数据流图

```mermaid
flowchart TD
    ui[购买页 loadData] --> ids[三个产品 ID]
    ids --> req[SKProductsRequest]
    req --> product[返回 SKProduct]
    product --> buy[购买按钮 / manager.buy]
    buy --> queue[SKPaymentQueue.addPayment]
    queue --> tx[paymentQueue updatedTransactions]
    tx --> refresh[刷新 local receipt]
    refresh --> validate[TPInAppReceipt validate]
    validate --> purchases[receipt.purchases]
    purchases --> pro{Pro or ProOriginal}
    pro -->|有效期空或 +12h 未过期| state3[state=3 Pro]
    pro -->|超过宽限| none[不授予 Pro]
    purchases --> trial{FreeTrial}
    trial -->|begin + 14d >= now| state2[state=2 Trial]
    trial -->|已超过 14d| state1[state=1 TrialExpired]
    trial -->|无记录| state0[state=0 None]
```

## 7. Evidence → Finding → Path

### 7.1 Evidence

| E-id | source_ref | repro_command | hash / n/a | 结论 |
|---|---|---|---|---|
| E1 | 原始主程序 | `shasum -a 256 /Applications/Bob.app/Contents/MacOS/Bob` | `0d6206...7247b9` | 原始程序未被修改 |
| E2 | 原始 receipt | `shasum -a 256 /Applications/Bob.app/Contents/_MASReceipt/receipt` | `2a7e7c...e3447` | 原始收据未被修改 |
| E3 | CMS/payload | `openssl smime -verify ...` | `51a5f8...2f070` | receipt 签名与 payload 完整性验证通过 |
| E4 | MMLog | `grep -Ei "receipt|purchase|trial" .../MMLogs/...` | n/a | `purchases=[]`，两个授权布尔为 false |
| E5 | LLDB `/tmp/bob-ctf-audit/lldb-verify.log` | `lldb -b -s bob_lldb_verify.lldb` | n/a | purchases count `0`，授权字段为 0，state 为 0 |
| E6 | arm64 disassembly | `otool -arch arm64 -tV ...` | n/a | Pro/FreeTrial 分支和 StoreKit 调用链 |
| E7 | Swift/ObjC metadata | `otool -ov ...` | n/a | `InAppPurchaseManager`、`StoreProductsRequest`、`SKPaymentQueue` 观察者元数据 |

### 7.2 Findings

| F-id | severity | evidence_ids | confidence | location | status | finding |
|---|---|---|---|---|---|---|
| F1 | n/a_re | E3, E4, E5 | high | receipt/runtime | verified | 当前 receipt 有效解析，但没有任何内购授权记录 |
| F2 | n/a_re | E6 | high | `0x100065238` | verified | Pro 只接受 `Pro` 与 `ProOriginal` 产品 ID |
| F3 | n/a_re | E6 | high | `0x100065278` | verified | Pro 订阅有 12 小时本地宽限 |
| F4 | n/a_re | E6 | high | `0x100063b7c` | verified | FreeTrial 试用窗口为 14 天 |
| F5 | n/a_re | E5, E6 | high | `0x1000649b0` | verified | raw state `0/1/2/3` 对应无授权/试用过期/试用有效/Pro |
| F6 | n/a_re | E6, E7 | high | StoreKit classes | verified | 购买和恢复通过 `SKPaymentQueue`，成功后依赖本地 receipt 重算状态 |
| F7 | n/a_re | E3 | medium-high | CMS chain | verified | receipt 具备 Apple MAS 签名链和可验证 payload |
| F8 | n/a_re | E6 | high | whole binary | verified | 未发现自定义注册码或 Bob 自建许可服务器 |

### 7.3 Path

| P-id | path_type | path |
|---|---|---|
| P1 | callflow | `loadData()` → product IDs → `SKProductsRequest` → buy button → `SKPaymentQueue.addPayment` → `paymentQueue(_:updatedTransactions:)` → receipt refresh |
| P2 | callflow | receipt refresh → `InAppReceipt.localReceipt()` → `validate()` → `purchases` → Pro match → `hadBuyPro=true` → state `3` |
| P3 | callflow | receipt refresh → `purchases` → FreeTrial match → `hadBuyFreeTrial=true` → purchase date → 14-day helper → state `2/1` |
| P4 | runtime | LLDB breakpoint at `0x10006520c` → count `0` → breakpoint at `0x1000649b0` → flags `0/0` → state `0` |

## 8. 安全观察与加固建议

| 观察 | 建议 |
|---|---|
| Pro/试用判定主要在客户端完成 | 对高风险功能增加服务端 entitlement 校验 |
| 试用窗口为客户端常量 14 天 | 试用起止时间由服务端签发，并使用短期签名 token |
| 本地 receipt 有 12 小时宽限 | 保留宽限但将服务端撤销状态纳入判断 |
| re-sign 后调试副本仍可读取 receipt | 关键服务端能力不要只依赖本地二进制完整性 |
| MMLog 会输出授权摘要 | 避免生产环境输出完整 receipt 摘要，降低行为侧信道 |
| StoreKit 1 本地收据模式 | 迁移或补充 App Store Server API / StoreKit 2 服务端通知 |

## 9. 完成状态

- [x] Pro 激活流程已静态还原；
- [x] 试用流程已静态还原；
- [x] receipt 签名/payload 已实际验证；
- [x] `purchases=[]` 已由 ASN.1、LLDB、MMLog 三方确认；
- [x] 当前无 Pro、无试用记录、state=0 已实际验证；
- [x] 原始应用未修改；
- [ ] 未执行真实 App Store 购买；这是有意边界，避免产生真实交易和个人账户数据。
