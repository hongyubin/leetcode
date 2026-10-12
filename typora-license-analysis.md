# Typora 许可验证静态分析

## 分析范围与结论

- 参考文章：https://www.52pojie.cn/thread-2118831-1-1.html ，标题为《1.13.7Typora离线授权逆向》。已读取正文，未逐张核验截图。
- 本机样本：`/Applications/Typora.app/Contents/MacOS/Typora`。
- Info.plist：版本 1.14.10，build 7786；Mach-O universal，本文分析 arm64 切片。
- 使用 nm、otool 和 Mach-O 常量读取进行静态分析，未修改程序、许可文件或激活状态，未向许可服务器提交请求。
- 还原了本地序列号校验和算法，以及离线许可的主要验签调用链。没有还原官方服务端序列号签发算法，也没有取得签发私钥。

## 文章与本机版本的区别

文章针对 Electron 的 app.asar / launch.dist.js / atom.compiled.dist.jsc，使用 Node crypto.publicDecrypt。其核心是替换客户端信任的 RSA 公钥，使客户端接受作者自有私钥签发的内容，并处理完整性和二次检查。

这不是从官方公钥推导私钥，也不是生成原版程序认可的官方许可。文章声称存在 20% 概率的二次校验；该数字仅是文章描述，尚未在本机版本验证。

本机 macOS 版本使用原生 Objective-C LicenseManager 与 Apple Security.framework，不能直接套用文章的 JS Hook。

## 函数定位

以下是 arm64 静态虚拟地址，不含运行时 ASLR slide。

| 函数 | 地址 | 作用 |
| --- | --- | --- |
| -[LicenseManager genCheckSum:] | 0x100071f60 | 两位校验和 |
| -[LicenseManager quickValidateLicense:] | 0x100072078 | 格式、字符和校验和检查 |
| -[LicenseManager offlineActivation:callback:] | 0x10007299c | 解析离线 JSON |
| -[LicenseManager verifySig:] | 0x100072c0c | 构造验签消息 |
| -[LicenseManager writeLicenseInfo:with:from:] | 0x100072ee0 | 验签后保存许可 |
| +[Crypto verify:with:] | 0x100020594 | 公钥签名验证 |
| -[LicenseManager activate:with:force:callback:] | 0x100073e98 | 在线激活入口 |

## 普通序列号的本地算法

格式正则：`^([A-Z0-9]{6}-){3}[A-Z0-9]{6}$`。

去掉连字符后得到 24 个字符 s。校验和字符表 A 为：

```text
L23456789ABCDEFGHJKMNPQRSTUVWXYZ
```

该字符表长度为 32，顺序并非 RFC 4648 Base32 字符表。设 index(c) 为字符在 A 中的零基索引：

```text
c0 = A[(index(s[0]) + index(s[2]) + ... + index(s[14])) % 32]
c1 = A[(index(s[1]) + index(s[3]) + ... + index(s[15])) % 32]
本地校验和通过条件：s[22:24] == c0 + c1
```

证据：genCheckSum: 的内层偏移每次加 2，到 14 为止；外层分别使用起点 0 和 1；rangeOfString: 返回的位置累加后对字符表长度取模。quickValidateLicense: 从下标 22 取后缀，与计算结果比较。

因此下标 16 至 21 不参与这两位校验和。但不能据此认定这些位在服务端没有含义。

另有一项特殊行为：quickValidateLicense: 使用字符表构造 NSCharacterSet，分割的是带连字符的原始输入；连接后的字符串只有为空才报 contains illegal char。正常格式必含连字符，而字符表不含连字符，因此该检查不能等同于严格的字符白名单。上述公式描述全部字符属于 A 时的行为，不推断非法字符下 NSNotFound 的溢出结果。

在线入口在本地检查之后仍调用 sendPost:data:host:callback:，服务器响应再进入 writeLicenseInfo:with:from:。通过校验和不等于激活成功，客户端也没有在这里展示前 22 位的官方生成规则。

## 离线许可验签

静态调用链：

```text
offlineActivation:callback:
  -> Utils jsonStringToObject:
  -> 检查结果为 NSDictionary，读取 email 和 license
  -> writeLicenseInfo:with:from:
       -> verifySig:
            -> 字典键用 compare: 排序
            -> 排除 sig、oldSig、oldFinger
            -> 跳过 Utils nullash: 判为空的值
            -> StringUtils ensureString: 转换值并依次连接
            -> Crypto verify:with:(连接后的消息, 字典 sig)
       -> 验签成功后更新字典、保存和通知
```

注意签名消息是转换后的字段值连接，而不是直接对原始 JSON 文本验签。nullash: 与 ensureString: 的全部类型语义尚未展开，不能将其直接替换为其他语言的 str() 并声称完全等价。

Crypto verify:with: 的实测静态步骤：

1. 拒绝空消息或空签名。
2. Base64 解码签名。
3. SecItemImport 导入内置 PEM 公钥。
4. SecVerifyTransformCreate 创建验证器。
5. 将消息 UTF-8 字节设为输入。
6. 设置 kSecDigestSHA2 和 256 位摘要长度。
7. SecTransformExecute，读取 boolValue 作为结果。

内置公钥为 RSA 公钥；摘要设置明确为 SHA-256。此函数未显式设置 padding，本文不把平台默认 padding 当作已独立验证的事实。

## 结论边界

可以确定：本地两位校验和已还原；离线 JSON 的字段规范化与签名验证主要路径已定位。

不能确定：官方前 22 位序列号的分配规则、服务器数据库状态、签发私钥，以及完整的启动/续期/机器绑定检查。未做合法许可的动态对照测试。

生成满足本地格式和校验和的字符串，不等于生成有效商业许可。若签发密钥仅在服务端，客户端验签代码和公钥不足以恢复签发能力。文章通过改变信任公钥达到的结果与恢复官方签发算法是不同任务。

## 样本与证据归档

- 主程序 SHA-256：`71aebecaac7b21965c541113b6e0d9b792a095f44aa487a0a6366f224fcbb83a`
- 相邻文件 `typora-license-evidence.asm` 保存 LicenseManager/Crypto 反汇编。otool 的 bad cfstring ref 已通过 Mach-O 的 CFString 结构和虚拟地址映射人工核对关键常量。
- 已核对字符表长度与唯一性；未进行动态激活验证。

## 后续动态验证（2026-09-20）

后续已在 `typora-lab/Typora-Test.app` 中替换双架构公钥并重新签名，完成原生验签与离线激活调用链测试。`verifySig:` 返回 YES，`offlineActivation:callback:` 回调成功，`hasLicense` 返回 YES。校验和结果与本报告公式一致，错误校验和被拒绝。原安装未修改。

详细范围、运行日志和未验证项见 `typora-lab/README.md`。这里的成功来自测试副本信任了自有公钥，仍不代表取得了官方签发能力。
