# 第9章　Harness实践：遗留“棕地项目”

在第8章中，我们以金融CRM“绿地项目”为试验场，验证了Harness飞轮在“纯净环境”下的加速效应：从`AGENTS.md`软约束到ArchUnit硬闸门，从Plugin确定性工具链到CI/CD质量守门员，我们成功将AI的生成行为收敛于受控轨道。

然而，现实世界中并非总是“绿地”。

在大多数企业里，真正占据核心地位的往往是那些历经多年、耦合严重、缺乏测试的系统，即所谓的“棕地项目”（Brownfield Project）。这些系统承载着关键业务逻辑，却因技术债堆积而变得难以维护、难以扩展。当新需求到来时，我们对系统的维护绝非“白纸上作画”的自由，而是“在泥潭中前行”的窘迫。

本章讲解如何在不中断业务的前提下，利用Harness工程的核心理念与Agent的能力，局部重构系统以满足新需求，具体涵盖以下实践。

• **AI辅助领域知识抽取**：从上千行“面条代码”中挖掘隐式业务规则。

• **构建测试防护网**：以单元测试和集成测试作为重构的“安全气囊”。

• **局部重构**：引入策略模式实现定价逻辑的可扩展性，快速交付新需求。

• **绞杀者模式**：通过特性开关与防腐隔离，零停机完成旧模块的彻底替换。

在本章的实践中，第8章所构建的`AGENTS.md`规范与Harness飞轮并不会因为代码“陈旧”而失效。相反，它们将成为你指挥Agent在“泥潭”中精准冲锋的最高行动准则。

## 9.1　传统遗留系统

在金融CRM系统中，订单业务非常复杂：不仅包括多样的客户身份、繁杂的产品类目，还必须在秒级时间内完成严苛的合规校验。而我们的任务，就是接手一个典型的CRM订单上古遗留系统（Legacy System）。

### 9.1.1　走进“大泥潭”

这个CRM订单业务被形象地称为“大泥潭（Big Ball of Mud）”。它由早期的JDBC直接实现，主体代码`LegacyOrderService`宛如一团乱麻，业务逻辑、数据库访问与外部调用被高度压缩在一个方法内。

其核心类`LegacyOrderService`的代码（简化后）如下。

``` 代码无行号1
// CRM订单业务订单服务 —— 典型的大泥潭代码
public class LegacyOrderService {
    private DataSource dataSource;
　
    // 缓存：永不过期，暗藏风险
    private static final Map<String, Double> DISCOUNT_RULE_CACHE = new ConcurrentHashMap<>();
　
    public void processOrder(OrderRequest request) {
        Connection conn = null;
        PreparedStatement stmt = null;
        try {
            conn = dataSource.getConnection();   // 手动获取连接
            conn.setAutoCommit(false);        // 手动事务
　
            // 1. 硬编码 SQL 与业务逻辑混合
            String sql = "SELECT * FROM customer WHERE id = ?";
            stmt = conn.prepareStatement(sql);
            stmt.setString(1, request.getCustomerId());
            ResultSet rs = stmt.executeQuery();
            if (!rs.next()) throw new Exception("客户不存在");
            String riskLevel = rs.getString("risk_level");
　
            // 2. 合规校验固定在 if-else 中
            if ("HIGH".equals(riskLevel)) {
                // 调用外部风控系统（同步，在事务中）
```

``` 代码无行号1
                boolean pass = handleRiskSync(request);
                if (!pass) {
                    // 风控失败居然放行 —— 重大合规隐患
                    System.out.println("风险放行");
                }
            }
　
            // 3. 折扣计算逻辑也混在事务里
            double discount = calculateDiscount(request, riskLevel);
　
            // 4. 插入订单（省略具体 SQL）
            String insertSql = "INSERT INTO orders ...";
            stmt = conn.prepareStatement(insertSql);
            stmt.executeUpdate();
　
            conn.commit();   // 手动提交
        } catch (Exception e) {
            if (conn != null) try { conn.rollback(); } catch (SQLException ex) {}
            throw new RuntimeException(e);
        } finally {
            // 手动清理资源，极易遗漏
            if (stmt != null) try { stmt.close(); } catch (SQLException e) {}
            if (conn != null) try { conn.close(); } catch (SQLException e) {}
        }
    }
```

``` 代码无行号1
　
    private double calculateDiscount(OrderRequest request, String riskLevel) {
        // 折扣规则硬编码，且使用了永不过期的缓存
        Double rule = DISCOUNT_RULE_CACHE.get(request.get ProductId());
        if (rule != null) return rule;
        // 从数据库查询折扣率（略）
        double rate = queryDiscountRate(request.getProductId(), riskLevel);
        DISCOUNT_RULE_CACHE.put(request.getProductId(), rate);
        return rate;
    }
　
    private boolean handleRiskSync(OrderRequest request) {
        // 模拟外部同步调用，可能超时或失败
        return true;
    }
}
```

这段代码经过多位开发者的“堆砌”，早已无人敢动。这些复杂的“遗留代码”既是软件复杂度飙升的根源，也是令无数程序员“风中凌乱”的罪魁祸首。

上述代码集中暴露了以下7个层面的系统性缺陷。

• **架构级耦合**：JDBC直接在Service层操作`Connection、Prepared``-``S``tatement`。业务逻辑中混杂大量SQL字符串，任何数据库变更都会导致业务代码大面积崩塌。

• **手动事务**：依赖程序员手动`commit/rollback`。这种“原始”做法极易因异常处理不当致使连接泄露或事务悬挂。

• **不可测试性**：强依赖底层连接和静态变量，Agent或开发者无法在脱离数据库的情况下编写单元测试，导致重构风险呈指数级上升。

• **不可扩展性**：合规准入（AML/KYC）和折扣算法全固定在`if-else`中。业务调整需经历“修改—编译—发布”的长周期，无法响应金融市场的快速变动。

• **无效缓存**：`DISCOUNT_RULE_CACHE`属于永不过期缓存。当数据库规则更新时，系统会持续产生错误的计费结果，引发严重的业务客诉。

• **鲁棒性差**：将不稳定的外部风控系统（handleRiskSync）放在数据库事务内执行。外部系统一旦响应迟滞，就会迅速耗尽CRM连接池，导致系统“雪崩”。

• **合规风险**：风控失败后竟然选择“跳过并下单”。这种“放行”逻辑在审计时属于重大合规隐患，极易导致业务牌照受损。

### 9.1.2　新需求的降临

就在这个“摇摇欲坠”的系统之上，产品团队提出了一个新需求：

“高净值客户专属理财折扣”：对于VIP客户，如果购买基金（FUND）且金额超过1万元，则可享受10%专属折扣。

这个需求看起来很简单。但问题是，你需要将其嵌入那个“千疮百孔”的`DiscountServic``e`中。

如果你是这个项目的维护者，你会选择什么样的处理方案？下面是两种看似合理、实则危险的处理方案。

第一种方案是“硬刚到底”——直接在现有代码中新增若干`if-else`条件语句，把折扣逻辑加到代码里。如此几分钟就能写完代码，然后提交、合并、上线业务。代价是什么？技术债又“厚”了一层。下次再来一个新需求，你会更难下手。代码宛如一团乱麻，难以理清。

第二种方案是“推倒重来”——彻底重写整个促销模块，引入设计模式、规则引擎和最新潮的架构。这样做最好不过，实现的代码优雅、扩展性强。但代价同样沉重：业务不允许中断，因为风险巨大，而且团队可能没有足够的时间和人手去实现这样的代码。

面对这个两难困境，Harness工程给出了第三条路：既不逃避也不蛮干，而是用可控的工程方法进行局部重构——在不中断业务的前提下，逐步将混乱的程序转化为可维护的代码。

具体怎么做？核心思路是：先用测试把现有行为“冻住”，确保业务重构过程中不引入新的Bug；然后小步提取核心逻辑，每次改动都保持代码可运行；最后将遗留代码逐步替换为整洁的、符合Harness约束的新代码。整个过程宛如一场精密的“心脏外科手术”——一边维持生命体征，一边切除病变组织。

在9.2节，我们将从建立测试防护网开始，迈出业务重构的第一步。这是整个业务重构过程中最关键的一环——没有这张“防护网”，任何对业务代码的改动都无异于“在悬崖边跳舞”。

## 9.2　局部重构：完成新需求的同时偿还技术债

面对“高净值客户专属理财折扣”的新需求，我们的策略是“先止血、后手术”——在不中断业务的前提下，通过局部重构为模块植入可扩展的骨架，同时安全地交付新功能。

### 9.2.1　第一步：AI辅助领域知识抽取

这个模块已经在生产环境中运行了多年，积累了无数隐式的业务规则——哪些逻辑是定价策略？哪些是合规校验？哪些是风控检查？这些概念在代码里被混在一起，像一团乱麻。手动梳理不仅耗时，而且容易遗漏——有些规则藏在深层`if-else`里，有些规则依赖特定的调用顺序，单靠人工检查很难完全弄清代码中的逻辑。

这时候，AI的价值就体现出来了。给它下达一个指令，不需要它修改代码，只需要它分析现状。我们可以输入下面的提示词：

``` 代码无行号1
请分析LegacyOrderService的代码，识别其中隐含的领域概念（如折扣、合规、风控等），并给出这些概念当前是如何被混在一起的。不需要修改代码。
```

AI返回的分析结果让人眼前一亮。从这些混乱代码中，它识别出了5个隐式领域概念。

• **定价策略**：采用硬编码`if-else`实现，还搭配了一个永不过期的缓存——想改个价格都费劲，毫无扩展性。

• **合规规则**：风控调用被直接“塞”在数据库事务里——一旦风控接口响应变慢，整个事务就被拖垮，鲁棒性极差。

• **折扣规则**：直接从数据库读取配置，没有任何抽象层——想写单元测试？难上加难。

• **风险校验**：采用同步HTTP调用，阻塞了整个业务主流程——风险校验慢，下单也慢。

• **客户画像**：直接查询数据库获取`risk_level`字段——业务逻辑和数据库表结构深度耦合在一起。

人工梳理数百行混乱代码，很容易疲劳、走神。AI则不然——它能在这样的代码中反复扫描，精准定位核心概念。这就像给代码库做了一次“CT扫描”，把那些潜藏于代码角落的隐式规则一一“点亮”。有了这份分析报告，我们就可以进行下一步：用整洁的代码把这些概念显式地表达出来。

### 9.2.2　第二步：构建单元测试防护网

重构是在不改变代码外在行为的前提下，调整内部结构。这句话的关键在于前半句——“不改变代码外在行为”。如何证明代码外在行为未变？靠测试。所以测试和重构是孪生兄弟：没有测试，任何修改都是“盲目乱改”。

然而，`LegacyOrderService`的可测试性极差。它强依赖数据库：想算个折扣，得先连数据库查配置。它还有静态缓存：一次调用后就把结果存起来，下次直接返回。这意味着，如果你想写一个单元测试，必须先搭建数据库环境并准备好缓存数据——测试还没写，数据库环境搭建就已经把人搞崩溃了。

为了让测试能够运行，我们做了一个临时调整：把数据库中的折扣规则“搬”到代码里，作为测试用的临时桩。这样单元测试就可以在纯内存中执行，不依赖任何外部环境。这个调整不是最终方案（后续会被重构掉），却为编写测试扫清了障碍。

数据库环境问题解决后，让AI为`calculateFinancialDiscount`方法生成单元测试。指令很简单，具体如下所示。

``` 代码无行号1
为 calculateFinancialDiscount 方法编写单元测试，覆盖：
- 正常折扣计算
- VIP客户折扣计算
- 高风险客户折扣计算
- 缓存命中场景
不依赖真实数据库，使用 Mock 或内存 stub。
```

AI生成的测试代码质量不错。例如，测试VIP客户大额订单折扣的代码如下。

``` 代码无行号1
@Test
void shouldApply10Percent_whenVipAndAmountExceeds10000() {
    LegacyOrderDTO req = buildRequest(new BigDecimal ("20000"), "VIP", "LOAN");
    BigDecimal discount = service.calculateFinancialDiscount (req);
    assertEquals(expectedDiscount(new BigDecimal("20000"), "0.10"), discount);
}
```

每个测试只关注一个场景，且命名清晰，断言明确。有了这些测试，后续的修改就有了“安全气囊”。

需要强调的是，测试防护网必须先于重构代码建立。哪怕只是几个覆盖核心场景的测试，也比完全没有强。先抓住最重要的几条业务路径作为“底线防线”，随着重构的深入，再逐步补充更多测试。没有测试的重构，就像没有安全绳的高空作业。

### 9.2.3　第三步：引入PricingPolicy封装定价逻辑

有了测试这道“安全网”，我们就可以放心地重构代码了。第一步，也是最关键的一步：把定价逻辑从“大泥潭”中剥离出来。

回看AI帮我们梳理的那张表。在识别出的5个隐式概念中，“定价策略”是最核心也是最混乱的：硬编码的`if-else`、永不过期的缓存、散落在各处的折扣计算逻辑。而这次新需求“VIP客户基金折扣”恰好就落在这个“定价策略”上。因此，从定价逻辑入手，既解决了当下的痛点，也为后续扩展代码打下了基础。

我们给AI下达了明确的重构指令，具体如下。

``` 代码无行号1
重构 calculateFinancialDiscount 方法：
1. 新建 PricingPolicy 接口，定义 calculate() 方法
2. 修改 LegacyOrderService，将定价逻辑委托给 PricingPolicy
3. 确保原有测试都能通过
```

注意，这个指令有几个关键点：明确了“要做什么”（新建接口、委托调用），但没有明示“具体怎么做”（代码怎么写）。这符合我们之前总结的原则——告诉AI目标，而不是具体步骤。

进入Plan模式后，Agent没有直接写代码，而是先给出了详细的实施方案：

• 创建`PricingPolicy`接口，定义`calculate(OrderContextcontext)`方法；

• 创建`DefaultPricingPolicy`实现类，将原有的折扣逻辑从`LegacyOrderService`中迁移过来；

• 修改`LegacyOrderService`，通过构造函数注入`PricingPoli``cy`；

• 保持`calculateFinancialDiscount`方法签名不变，内部逻辑直接委托给`pricingPolicy.calcula``te()`。

这个方案的核心价值在于：对外接口不变，对内结构重组。调用方感知不到任何变化，但代码的“内脏”已然焕新。

方案确认后，我们切换到Build模式。Agent按照Plan逐条执行：创建接口、迁移逻辑、修改调用方。整个过程自动化完成，我们只需要在旁边观察运行情况。

最激动人心的时刻到了：运行所有单元测试——全部通过。

这说明什么？说明重构没有破坏原有行为。测试这道“安全网”经受住了考验。原来依赖`LegacyOrderService`的那些模块，依然正常工作；但代码内部，定价逻辑已经从“大泥潭”中剥离出来，蜕变为独立、可测试、可扩展的领域抽象。

### 9.2.4　第四步：实现新需求（VIP客户专属折扣）

有了`PricingPolicy`这个清晰的抽象概念，新需求的实现方式发生了根本性转变。

在没有重构代码之前，要实现“VIP客户基金折扣”，开发者的操作通常是这样的：打开`LegacyOrderService.java`，找到那个拥有几百行代码的`calculateFinancialDiscount`方法，在某个`if-else`分支中添加一段逻辑。代码如下所示。

``` 代码无行号1
if ("VIP".equals(customerLevel) && amount > 10000 && "FUND".equals(productType)) {
    discount = amount * 0.10;
} else if ("VIP".equals(customerLevel) && amount > 10000) {
    discount = amount * 0.05;
} else if ...
```

这段代码改起来很快，但代价是什么？是折扣规则继续膨胀，条件判断越来越复杂。这就是典型的“修改式扩展”——每次新增需求都直接修改现有代码，技术债像滚雪球一样越滚越大。

重构之后，`PricingPolicy`采用了策略模式：每个折扣规则都是一个独立的类，实现统一的`DiscountRule`接口，由`PricingPolicy`按顺序调用。新增需求时，不修改任何现有代码，而是新增一个类。这种方式好在哪里？

第一，符合开闭原则（对扩展开放，对修改关闭）。要加新规则？定义一个新类就好。原有的规则和调用逻辑都不用改。这意味着新规则不会引入Bug到旧规则中。

第二，每个规则独立可测。你可以单独为`VipHighAmount- DiscountRule`写单元测试，覆盖各种边界情况，而不用担心干扰其他规则。

第三，规则清晰可见。打开一个类，只看这个类的代码，就知道这条规则什么时候生效、生效后折扣多少。不需要在几百行代码里翻找、补充条件分支。

回看这个过程，你会发现一种全新的研发节奏。产品经理以为我们只是添加了一个小功能，但实际上，我们不仅安全地交付了业务价值，还顺手将那段让人头疼的遗留“面条代码”重塑成了一套高内聚、低耦合的符合现代设计模式的代码典范。

## 9.3　绞杀者重构：飞着飞机换引擎

完成了紧急业务需求后，旧模块的技术债依然如巨石压顶。我们只是给旧代码“打了个补丁”，但旧代码本身还在那里——代码依然混乱，依赖依然复杂，改动此模块依然让开发者心惊胆战。

为了彻底根治“大泥潭”式的代码，我们必须发起总攻。但问题是，这个模块每天都在被调用，业务不能停。你不能说“各位用户，我们要重构代码了，系统要停运两周”——没有用户会答应。

怎么办？答案是：不换引擎，而是加一台引擎。让它慢慢接管动力，等旧引擎自然退场。在软件工程中，这个模式有一个形象的名字——绞杀者模式（Strangler Fig Pattern）。

### 9.3.1　绞杀者模式概述

绞杀者模式这个术语源于热带雨林中的“绞杀榕”。它的生长过程是一个精妙的自然隐喻。

绞杀榕的种子落在老树的枝杈上，在那里生根发芽。起初，它只是一株不起眼的小苗，依靠老树获取阳光和养分。然后，气根开始向下生长，沿着树干逐渐包裹老树。随着时间的推移，气根越来越粗、越来越密，最终像笼子一样把老树紧紧箍住。老树得不到阳光，慢慢枯萎死去。而绞杀榕已经长成一棵参天大树，它根系独立、树干挺拔——彻底取代了老树。

这个过程与软件的渐进式重构惊人地相似。这一模式在软件工程中的落地，可以总结为4个核心原则。

• **原则一：渐进替代**——不推倒重来，而是按业务切片逐个替换。好比拆一栋旧楼，不用爆破，而是一块砖一块砖地拆，拆下来的砖被马上砌到新墙上。业务不中断，价值持续交付。

• **原则二：流量路由**——通过特性开关动态分发请求。新功能上线后，可以让1%的用户用新服务，99%的用户继续用旧服务。该运作没问题的话，再逐渐把用新服务的用户比例提升到10%、50%、100%；有问题的话，则一键切回。这种灰度验证能力，是推倒重来式重构无法提供的。

• **原则三：防腐隔离**——新服务与旧系统通过明确的接口交互，就像国家之间设有海关和边检机构。新代码不会因为要调用旧系统就被“污染”，开发者可以用最优雅的设计写新服务，只在旧代码的边界处做必要的适配。

• **原则四：可逆操作**——每次替换都支持快速回滚。这不是开发者胆小，而是理性。重构最大的风险不是“改错了”，而是“改错了不知道、知道了没法返回”。有了可逆机制，团队方能放手去改。

绞杀者模式的核心思想是让新系统和旧系统共存，新系统慢慢长大，旧系统自然退场。整个修改过程业务无感知，停机时间接近于零，风险被控制在一个个小的“替换切片”中。

### 9.3.2　第一步：搭建绞杀者框架（特性开关）

理论讲完了，现在开始动手实践。我们选择订单入口——`OrderController.process()`方法——作为“绞杀点”。之所以选这里，是因为所有订单请求都从这个方法经过，它是一个天然的流量枢纽。在这里做路由控制，“一刀切下去”，新旧系统就能被清晰地分开。

在`OrderController`中引入特性开关（Feature Flag）：

``` 代码无行号1
@RestController
public class OrderController {
    @Autowired
    private LegacyOrderService legacyOrderService;
    @Autowired
    private NewOrderService newOrderService;
　
    @Value("${feature.new-order-processing.enabled:false}")
    private boolean useNew;
　
    @PostMapping("/order/process")
    public OrderResult process(@RequestBody OrderRequest request) {
        if (useNew) {
            // 新系统 —— 基于 COLA 架构，整洁、可测试
            return newOrderService.process(request);
        } else {
            // 旧系统 —— 遗留的“大泥潭”式的代码
            return legacyOrderService.process(request);
        }
    }
}
```

这段代码的核心逻辑很简单：一个开关，两条分支。开关关闭，请求走旧系统，一切照旧；开关打开，请求走新系统，体验“新世界”。

在上面的示例中，开关值来自配置文件（`application.properties`）。这种方式存在一个局限：修改开关需要重启服务。在生产环境中，重启意味着系统短暂不可用，而且操作成本较高。

更好的做法是把开关放在配置中心（如Apollo、Nacos、Consul）。这样做的价值在于：系统运行时动态切换，无须重启。灰度验证时发现问题，可以瞬间切回旧系统，业务几乎无感知。

在实际生产环境中，开关往往需要进行更精细的控制。例如，只对特定用户开放（灰度发布）、按百分比随机路由（A/B测试）、基于请求属性（如地域、会员等级）进行路由。这些都可以通过扩展条件判断来实现，核心思路不变。

搭建好特性开关后，我们的“绞杀”基础设施就位了。现在，新系统和旧系统可以同时在线，请求可以在两者之间平滑切换。接下来，我们将把遗留的业务逻辑迁移到新系统中，让新系统真正开始“干活”。

### 9.3.3　第二步：构建集成测试防护网

替换整个订单模块，风险比之前的局部重构高出不止一个量级。局部重构时，改的是一个方法，对系统的影响范围有限；而替换整个订单模块，则涉及数据库、消息队列、外部调用等多个环节，任何一个环节出错，都可能引发生产事故。

因此，我们需要一张更结实的“安全网”——集成测试防护网。目标是确保新旧系统在外部行为上完全一致：同样的请求进来，返回同样的结果，产生同样的作用（数据库写相同的数据、发相同的消息）。

以下是一个典型的集成测试用例。它模拟了一个完整的订单处理请求，验证旧系统（`LegacyOrderService`）正常情况下能否返回预期的结果，具体实现程序如下。

``` 代码无行号1
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class OrderLegacyControllerIntegrationTest {
　
    @Autowired
    private MockMvc mockMvc;
　
    @MockitoBean
    private LegacyOrderService legacyOrderService;
　
    @Test
    void process_shouldReturnSuccessWhenLegacyServiceSucceeds() throws Exception {
        LegacyOrderDTO request = buildLegacyOrderDTO();  
        // 构造请求
　
        mockMvc.perform(post("/api/orders/process")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.code").value("200"))
            .andExpect(jsonPath("$.data.customerId").value(1));
    }
}
```

上述测试用例验证了：当旧系统正常返回时，Controller返回的HTTP状态码是200，响应中的业务码是200，`customerId`的值是1。

此外，我们还需要验证异常场景——当旧系统抛出异常时，Controller能否将其正确转换成合适的错误响应。具体实现程序如下。

``` 代码无行号1
@Test
void process_shouldReturnErrorWhenLegacyServiceThrowsException() throws Exception {
    LegacyOrderDTO request = buildLegacyOrderDTO();
    when(legacyOrderService.processOrder(any()))
            .thenThrow(new RuntimeException("交易失败"));
　
    mockMvc.perform(post("/api/orders/process")
                .contentType(MediaType.APPLICATION_JSON)
                .content(objectMapper.writeValueAsString(request)))
        .andExpect(status().isOk())
        .andExpect(jsonPath("$.code").value("500"))
        .andExpect(jsonPath("$.message").value("交易失败"));
}
```

这里要注意，测试先行是必需的。如果先开发新系统、再补测试，就很容易掉入一个陷阱：测试是按照新系统而不是旧系统的行为写的。结果就是，你验证的是“新系统没变”，而不是“新旧系统行为一致”——两者有本质区别。

集成测试防护网建立后，我们就有了一张“行为对照表”。未来无论新系统内部怎么重构，只要在系统上运行一遍这些测试，我们就能立刻知道新系统和旧系统的行为是否一致。这让我们给“飞着的飞机换引擎”时，手里多了一个高度可靠的仪表盘——它会告诉你引擎换对了没有。

### 9.3.4　第三步：防腐隔离——新旧系统划清边界

特性开关搭好了，集成测试也准备好了。现在可以开始写新系统了。

但这里有一些需要注意的事项：新系统虽然是“新”的，但它可能需要调用旧系统的某些功能——比如发送短信、查询用户信息、调用风控接口。如果直接依赖旧系统的代码，新系统的代码很快就会被“污染”，重蹈旧系统的覆辙。这就是为什么我们需要防腐层（Anti-Corruption Layer，ACL）。

防腐层是新旧系统之间的一道“防火墙”。它的职责是：让新系统用自己舒服的方式定义接口，然后在防腐层内部完成对旧系统的适配。旧系统再怎么乱，也污染不到新系统的核心代码。

实践中，防腐层须遵循以下3条铁律。

• **第一条：旧系统的输入必须转换**。旧系统传来的`LegacyOrder` `Request`不能直接进入新系统内部。它必须在入口处就转换为新系统的领域对象`OrderDTO`。转换逻辑可能很烦琐，但转换只发生在防腐层，不会污染系统内部。

• **第二条**：**新系统的核心逻辑绝不依赖旧系统的任何类**。你在`domain`包中绝对看不到`LegacyOrderService`、`LegacyDiscountRule`这些旧类。新系统只依赖自身定义的接口，这些接口暗示着“新系统认为这个世界应该是什么样子”，而不是“旧系统现在是什么样子”。

• **第三条**：**对外部依赖使用Gateway模式进行抽象**。无论是调用旧系统的短信服务，还是调用外部的风控API，都在Domain层定义接口（`Gateway`），在Infrastructure层实现。新系统的业务逻辑只依赖接口，不关心实现细节。

假设旧系统有一个发送通知的组件`LegacyNotificationService`，新系统的业务逻辑需要发送短信和邮件。我们不会直接在`NewOrder Service`中调用`LegacyNotificationService.send()`，而是采取如下做法。

先在Domain层定义接口——这是新系统自己的“语言”。

``` 代码无行号1
// domain/gateway/CustomerNotifyGateway.java
public interface CustomerNotifyGateway {
    void sendNotification(String customerId, String message);
}
```

然后在Infrastructure层实现这个接口，将适配逻辑收敛于防腐层内部。

``` 代码无行号1
// infrastructure/gateway/CustomerNotifyGatewayImpl.java
@Component
public class CustomerNotifyGatewayImpl implements CustomerNotifyGateway {
    @Override
    public void sendNotification(String customerId, String message) {
        // 调用旧系统的组件，或全新实现
        LegacyNotificationService.send(customerId, message);
    }
}
```

这样一来，`NewOrderService`的代码只依赖`Customer``Notify Gateway`接口，完全无视`LegacyNotificationService`的存在。未来如果旧系统下线或通知服务换成新的，只需要修改`Customer NotifyGatewayImpl`这个类即可，新系统的业务逻辑可纹丝不动。

防腐层是绞杀者模式中容易被忽视但又极其关键的一环。

### 9.3.5　第四步：重构核心业务逻辑（合规校验与折扣计算）

防腐层搭好了，新系统的骨架已经立起来了。现在，我们要把最核心的业务逻辑——合规校验与折扣计算——迁移到新系统中。

这两块业务是旧系统中最混乱的地方：合规规则散落在各处，折扣计算被`if-else`语句层层包裹。但好消息是，经过前面的分析（见9.2.1节）和局部重构（见9.2.3节），我们已经对它们有了清晰的认识。现在要做的，是把它们用整洁的方式重新表达出来。

在旧系统中，合规校验是这样的：一个几百行代码的方法，里面有各种`if`判断——客户状态对不对？有没有超出限额？所有逻辑混在一起，分不清边界。

在新系统中，我们采用策略模式来重构合规校验。首先，在Domain层定义一个策略接口，如下所示。

``` 代码无行号1
// domain/compliance/ComplianceRule.java
public interface ComplianceRule {
    boolean check(OrderContext context);
}
```

这个接口只有一个方法，作用是：给定订单上下文，判断返回是否合规。

然后，每个具体的合规规则都作为一个独立的类实现这个接口。例如，客户状态合规规则如下所示。

``` 代码无行号1
// domain/compliance/rules/CustomerStatusComplianceRule.java
public class CustomerStatusComplianceRule implements ComplianceRule {
    @Override
    public boolean check(OrderContext context) {
        // 只有活跃状态的客户才能下单
        return context.getCustomer().isActive();
    }
}
```

再比如，产品限制合规规则——某些高风险理财产品只允许有资质的投资者购买——如下所示。

``` 代码无行号1
// domain/compliance/rules/ProductRestrictionComplianceRule. java
public class ProductRestrictionComplianceRule implements ComplianceRule {
    @Override
    public boolean check(OrderContext context) {
        if ("HEDGE_FUND".equals(context.getProduct().getType())) {
            return context.getCustomer().isQualifiedInvestor();
        }
        return true;  // 非对冲基金产品，不受此限制
    }
}
```

重构不是重写代码，而是把混乱的代码整理成整洁的代码，同时保持系统行为不变。我们做的每一步——抽离规则、定义接口、策略链编排——都是在旧系统的行为范围内进行的。测试这道防护网始终“守在那里”，确保我们没有在新系统中引入任何Bug。

至此，新系统的核心业务逻辑已经就位。接下来，我们要做最后的“绞杀”——将流量从旧系统彻底迁移到新系统。

### 9.3.6　第五步：最后的绞杀

前面所有的铺垫——特性开关、集成测试、防腐层、合规策略、折扣策略——都是为了这一刻。现在，我们要真正完成“绞杀”：在新服务中编排完整的下单流程，然后把流量迁移过去，让旧系统慢慢“退场”。

`NewOrderService`是新系统的核心。它不像旧系统那样把一切逻辑塞进一个巨型方法，而是像一位“总指挥”——协调各个领域组件完成各自的职责，具体实现程序如下。

``` 代码无行号1
@Service
public class NewOrderService {
    private final CompliancePolicy compliancePolicy;
    private final PricingPolicy pricingPolicy;
    private final CustomerRepository customerRepo;
    private final OrderRepository orderRepo;
　
    @Transactional
    public OrderResult process(OrderRequest request) {
        // 1. 获取客户（重建仓储，可能调用 Customer Center）
        Customer customer = customerRepo.findById(request.getCustomerId());
　
        // 2. 合规校验（策略链）
        if (!compliancePolicy.check(new OrderContext (customer, request))) {
            throw new ComplianceException("合规校验失败");
        }
　
        // 3. 折扣计算（策略链）
        double discount = pricingPolicy.calculate(request);
　
        // 4. 创建订单领域对象
        Order order = new Order(customer, request.getProduct(), request.getAmount(), discount);
        order.calculateTotal();
　
        // 5. 持久化订单
```

``` 代码无行号1
        orderRepo.save(order);
　
        // 6. 发送通知（通过 Gateway）
        notifyGateway.sendNotification(customer.getId(), 
"订单已创建");
　
        return OrderResult.from(order);
    }
}
```

这段代码的每一行都在“说话”：第一步获取客户，第二步合规校验，第三步计算折扣，第四步创建订单对象，第五步保存（持久化订单），第六步发送通知。任何一个刚接手项目的开发者，都能在30秒内看懂整个下单流程。这就是整洁代码的力量。

值得注意的是，Agent在生成上述代码时，自动遵循了我们早期在`AGENTS.md`中定义的规范——每个方法逻辑行数不超过50行、复杂逻辑用组合方法模式拆分、核心业务代码有中文注释。前期构筑的规范约束，后期正在持续产出价值。这就是Harness飞轮的复利效应。

新服务写完了，但不能直接把流量迁移给新系统。我们需要一套验证流程，确保新系统和旧系统的行为完全一致。

• **第一步是单元测试**。运行`CompliancePolicy`和`PricingPolicy`的纯单元测试，验证每个策略组件在隔离环境下是否正确。这一步很快，几秒钟就能运行完成。

• **第二步是集成测试**。运行9.3.3节建立的集成测试防护网，确保新系统（通过特性开关切换到新服务）的输出与旧系统的历史基准完全一致。这一步运行稍慢，但至关重要。

• **第三步是灰度发布**。将特性开关`useNew`设置为`true`，但只对内部测试用户开放。让一少部分用户先“享受”新系统，观察日志、监控、业务指标。如果有问题，影响的只是极少数用户。

• **第四步是扩大灰度**。内部测试通过后，逐步放开灰度比例：1%的真实用户、5%的真实用户、20%的真实用户、50%的真实用户。每一步都观察一段时间，确认没有系统异常后再继续。

• **第五步是全量切换**。当灰度达到100%且系统稳定运行一段时间后，将所有流量迁移到新服务（新系统）。此时，旧系统的`LegacyOrderService`已经没有任何流量了。

• **第六步是下线旧模块**。确认新系统稳定运行后（通常观察一周到一个月），删除`LegacyOrderService`及相关遗留代码。

这就是Harness 工程在遗留系统重构中的应用——用工程化的手段，将风险控制在可接受的范围内，逐步把“大泥潭”变成“坚固的地基”。

## 9.4　本章小结

本章以金融CRM订单系统为实战载体，完整验证了Harness工程在遗留“大泥潭”中的破局路径。我们不仅以最小爆炸半径完成了“VIP客户专属折扣”这一紧急业务需求，更沉淀了一套“可观测、可回滚、可度量”的渐进式架构替换范式。面对运行多年的遗留代码，Harness不再仅仅是“绿地项目”中的约束框架，而是化身为在混沌中建立确定性的工程操作系统。具体来说，本章展示了Harness的4种核心能力。

• **第一种是Agent辅助分析**。AI从数百行混乱代码中精准识别出5个隐式领域概念——定价策略、合规规则、折扣规则、风险校验、客户画像。这些概念一直存在于代码中，但从未被显式命名。AI像一台CT扫描仪，把潜藏在代码角落里的业务逻辑一一“点亮”。

• **第二种是测试防护网**。在触碰任何代码之前，我们先让AI辅助生成了单元测试和集成测试。这些测试像一张安全网，确保重构过程中“外在行为不变”。没有这张安全网，任何修改都是盲目冒险；有了它，我们才敢放手重构系统。

• **第三种是AI辅助编码**。无论是抽离`PricingPolicy`接口，还是实现`ComplianceRule`策略链，都是通过自然语言提示词完成的。AI生成的代码自动契合我们在`AGENTS.md`中预置的规范——单个方法的代码不超过50行、复杂逻辑用组合方法模式拆分、核心代码有中文注释。

• **第四种是规范约束**。早期在`AGENTS.md`中定义的编码规范，在棕地重构中被Agent自觉遵循。这印证了一个重要的观点：规范不是一次性的文档，而是可重复执行的约束。每定义一次规范，AI都会遵守。

本章最有说服力的证明是：早期在“绿地项目”中构建的Harness能力，竟然在棕地重构中被Agent自动遵循。这意味着团队对Harness的投入不是“一次性成本”。你不会因为换了项目、代码库，就得从零开始重新定义规范。规范沉淀于`AGENTS.md`和Harness套件中，跟随团队、项目、Agent，持续产生价值。

虽然我们用Harness完成了棕地项目，也解决了遗留系统的问题，但一个完备的Harness体系还需要更多支撑：测试如何分层？环境如何隔离？CI/CD门禁如何设置？如何保证每一次代码提交都是“安全的”？

这些问题的答案，将在第10章揭晓。我们将系统地建立保障整个Harness工程的完整质量体系，让每一次交付都像堡垒一样坚固。
