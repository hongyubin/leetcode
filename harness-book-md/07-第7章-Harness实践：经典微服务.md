# 第三部分　Harness工程实践

# 第7章　Harness实践：经典微服务

在第二部分，我们已经系统梳理了Harness工程的理论根基、核心要素与方法论。接下来，我们将从理论走向实践。

在这一章结束时，你将拥有一个架构严谨、具备自愈潜力的主数据服务（`customer-center`）。更重要的是，你将学会如何站在“环境架构师”的高度，为第8章真正开启Harness工程的全闭环实战做好准备。

## 7.1　AI友好型代码

简单来说，AI友好型代码（AI-Friendly Code）不是为人类阅读者优化的代码，而是为方便Agent理解、操作与验证而设计的代码。它的核心目标不是“可读性”，而是“确定性”——让Agent能够以最低的认知成本准确感知代码结构、安全地执行修改，并在完成后可靠地验证结果。

传统的整洁代码让人类看得懂，而AI友好型代码让AI“改得对、验得准、跑得稳”。前者关注认知效率，后者关注执行确定性。两者并不矛盾，只是侧重点不同。

要让代码满足AI友好的要求，需要做到以下4点。

#### 1. 每个函数只做一件事，且函数名即语义边界

函数不仅是执行单元，更是Agent的最小修改单元。过大的函数会稀释AI的注意力，导致修改时产生意想不到的副作用。函数需要符合3条硬指标：函数长度控制在50行以内，确保函数完整出现在AI的上下文窗口中；参数不超过5个，超过时必须封装为对象；优先编写纯函数，相同输入永远产生相同输出。

#### 2. 注释应解释“为什么”，而非重复“是什么”

AI能读懂代码，我们不需要为“`i++`”注释“`//`递增计数器”。有价值的注释应聚焦于代码无法自表达的内容：业务逻辑背后的原因（如“根据反洗钱法合规要求……”）、技术决策的过程（如“此处必须用同步锁，因为旧系统不支持并发”）、非显性依赖（如消息队列的最终一致性延迟要求）等。

#### 3. 使用显式的错误处理方式

显式抛出语义化异常，而非返回错误码。若Agent生成的代码运行时出错，Harness会捕获错误信息。如果捕获到`-1`，Agent不知道发生了什么；如果捕获到`CustomerNotFoundException(customerId="12345")`，Agent可以立即定位问题并尝试修复。

#### 4. 采用标准化命名和统一语言

Agent的推理能力高度依赖语义一致性。若同一个概念有时叫`Customer`，有时叫`Client`，AI会陷入困惑。解决方案：使用“动作+对象+目的地”的长命名，如`syncCustomerToMasterDataCenter`；避免使用`handle`、`process`等模糊词；为不同层次的对象添加一致的后缀（`DTO、Entity、V``O`等）。

统一语言（Ubiquitous Language）对团队同样重要。术语不一致导致的误解在传统软件工程中就是一大痛点，AI的到来只是让这个问题变得不可忽略了。好的工程原则从来都是通用的。

## 7.2　AI友好型架构

如果说7.1节关注的是函数级的微观代码质量，那么本节将上升一个维度，探讨架构层面的AI友好性。在传统软件开发中，架构的主要服务对象是人——架构帮助团队成员理解系统边界、模块职责和依赖关系。但在AI驱动的开发范式中，架构有了另一个同样重要的服务对象：Agent。

一个AI友好型架构，应当让Agent在进入代码库时，就像车辆在高速公路上行驶一样——车道分明、路标清晰、出口明确，而非困于迷宫中东奔西撞。

### 7.2.1　AI友好型架构概述

传统架构主要关注模块间的依赖关系是否合理、分层边界是否清晰，以及扩展性是否满足需求。而AI友好型架构在继承这些经典原则的基础上，额外赋予了架构以下4个维度的核心价值。

• **可预测性（Predictability）**：这是指架构能够提供明确的逻辑归属预期。给定一个具体的输入或业务需求，Agent应当能够根据既定的架构规范，精准预判代码应该放置在哪个模块或文件中。

• **可发现性（Discoverability）**：这关乎Agent在代码海洋中的导航效率。优秀的架构设计能让Agent快速定位到相关的业务逻辑与接口定义，而无须遍历大量无关文件。这不仅提升了Agent的工作效率，更直接减少了在搜索和阅读无关代码过程中产生的高昂Token消耗，让AI的注意力聚焦在核心任务上。

• **可隔离性（Isolability）**：这是指模块之间高度解耦，修改一处代码不会引发不可预见的连锁反应。在AI辅助编程中，可隔离性至关重要，它能有效降低Agent修改代码的蝴蝶效应风险，确保局部优化或修复不会破坏系统其他部分的稳定性。

• **可测试性（Testability）**：这要求每个模块都能被独立验证，且具备清晰的输入输出边界。对于AI驱动的开发流程而言，具有良好可测试性的架构能为Harness反馈回路提供精准的测试触点，使得自动化测试框架能够快速捕捉Agent生成代码的逻辑偏差，并给出明确的修正信号。

以上核心价值相互支撑，共同构成了一套评估架构AI友好程度的框架。一个满足可预测性、可发现性、可隔离性与可测试性的架构，能为Agent提供一张清晰的地图、一套安全的工具和一条快速反馈的通道——这正是Harness工程得以落地的架构前提。

### 7.2.2　COLA是AI友好型架构首选

COLA是2018年开源的应用架构，目前在GitHub上已收获逾13000星，是业界使用最广泛的应用架构之一。

在AI Coding的语境下，选择COLA并非仅仅因为它是一个优秀的架构，更因为它拥有两个独特的优势。第一，COLA已被主流大模型（如Claude、GPT、DeepSeek等）广泛学习，成为其内化知识的一部分。这意味着当你让AI“按COLA架构实现”时，AI知道该怎么做，而不需要你从头解释每一层的作用。第二，COLA的分层和命名规范高度结构化，为Agent提供了清晰的“语义支架”，使其能够快速理解代码的职责边界。

可以这样说：在目前所有应用架构中，COLA最符合AI逻辑推理习惯。如果说大泥潭架构是AI的迷宫，那么COLA就是为AI铺设的高速公路。之所以如此，是因为COLA具备以下特点。

#### 1. 分而治之：用清晰的职责划分消除不确定性

AI在生成代码时，最大的敌人是不确定性。在传统的3层架构（Controller-Service-DAO）中，Service层往往会沦为逻辑的“垃圾场”——业务规则、事务控制、外部调用、数据转换混杂在一起。这使得AI无法判断一段业务逻辑究竟该写在Service层还是写在DAO层，从而产生逻辑漂移和代码错位。如图7-1所示，COLA主张一种开放的4层架构。

![](images/file25.jpg)

图7-1　COLA的4层架构

其中每层的核心职责如下。

（1）Adapter层（适配层）：只负责协议转换（接收Web请求、RPC请求两类外部请求），是系统的“大门”。

（2）Application层（应用层）：只负责用例流转、事务控制和权限校验，是业务的“编排器”。

（3）Domain层（领域层）：承载核心业务逻辑，像一座孤岛，严禁依赖外部技术细节，是系统的“心脏”。

（4）Infrastructure层（基础设施层）：只负责技术实现（如数据库映射、中间件接入），是系统的“肢体”。

这种明确的层次划分为Agent提供了很好的逻辑锚点，让Agent拥有了清晰的“位置感”。当你要求Agent“增加一条客户风险核验逻辑”时，它会基于架构契约，本能地定位到Domain层，而绝不会在Controller中进行改动。

#### 2. 基于Gateway模式的语义支架

在AI原生开发中，语义一致性是降低Agent推理成本的重要途径。COLA并未发明新概念，而是通过一套强制性的命名规范（其中约定采用DTO、Entity、DomainService、Gateway等分层标识），为Agent搭建了一套直观的语义支架。

Gateway模式是COLA对AI Coding的突出贡献。该模式在Domain层定义接口（如`CustomerGateway`），而将具体的实现（如MyBatis Mapper或REST Client）“流放”到Infrastructure层。对于Agent来说，它只需要知道调用`customerGateway.get(id)`就能获取`Client`对象，无须关心底层是查询了MySQL还是远程调用了`customer-center`。这种抽象能力使Agent在完全不理解物理环境，甚至没有配置数据库连接的情况下，依然能写出逻辑完美、符合领域契约的业务代码。

#### 3. 为反馈回路而生：Domain层的可测试性

正如我们在Harness工程理论中所探讨的，Agent需要持续、精准的反馈才能实现自我修正。COLA的Domain层不依赖外界技术框架，是进行自动化单元测试的最佳场所。

为Domain层编写测试桩（Stub）对Agent来说非常容易。当代码运行失败时，Harness系统捕获的报错信息会精准指向某个特定的Domain Service，Agent不会被数据库连接超时或SQL语法错误等信息所淹没。这种“高信噪比”的反馈，是实现Agent极速自愈的先决条件——Agent能够快速定位问题根因，而不是在各种日志中迷失方向。

COLA能成为AI友好型架构的首选，并非偶然。它通过清晰的职责划分、严格的命名规范和优雅的抽象模式，为Agent提供了可预测、可发现、可隔离、可测试的代码骨架。在7.4节中，我们将基于COLA构建一个完整的`customer-center`服务，并在此基础上逐步引入Harness的全闭环控制能力。

## 7.3　高效的Plan-Build模式

Harness工程的关键在于构建约束大模型的“挽具”，做到过程可控、结果可信。

本节介绍如何利用OpenCode的Plan-Build（计划—构建）模式编写高确定性的代码。这与我们将在第8章深入探讨的规格驱动开发（Spec-Driven Development，SDD）在本质上一脉相承，你可以将其理解为一种“敏捷版SDD”或“可控版Vibe Coding”。

#### 1. Plan阶段：先思考，后动手

在Plan阶段，Agent不直接编写任何代码，而是先产出一份实现计划（Plan）。这份计划是人类工程师与Agent之间的“军令状”。OpenCode实现Plan模式依赖两大机制。

第一是角色化思维。System Prompt会强制修改Agent的“自我认知”，使其从代码编写者转变为软件架构师。Agent被要求在生成代码前思考：请求的业务含义是什么？当前的架构边界在哪里？以下指令摘自OpenCode源码，清晰地体现了这一角色定位。

``` 代码无行号1
你是一名专家级软件架构师。你的目标是分析用户请求和代码库，创建一份全面且可落地的实现计划。请勿尝试修改任何源文件。你的职责是思考、探索和提出方案。
```

第二是权限硬约束（只读沙箱）。在Plan模式下，OpenCode会在底层屏蔽Agent的写权限。这种物理限制强制AI先通过文字表达其意图，消除了AI因急于写代码而产生的逻辑跳跃。

在后续构建`customer-center`服务的实践中，你会看到Plan模式带来的三大红利。

首先是路径预演。Agent会主动扫描COLA架构，列出涉及的Domain Service、Gateway接口以及数据库变更清单，让整个实现路径在编码开始前就已清晰可见。

其次是依赖识别。Plan会明确标出需要调用的外部系统，有效筛除AI虚构的伪API，避免后期集成时出现问题。

最后是人工审查锚点。工程师不再需要审查大量代码，而只需审查几十行逻辑路径。在Plan阶段进行纠偏，不会产生太多额外成本。

#### 2. Build阶段：按Plan施工，闭环反馈

一旦Plan获得批准，系统就进入Build阶段。此时，Agent的角色从架构师切换为精工技工——在Plan的约束下，按部就班地实现代码。

Build阶段的核心机制包括3个方面。

（1）原子化提交：Agent严格按照Plan拆分的任务序列，逐个文件、逐个方法进行构建。每一个原子产出都会触发底层的Linter和静态分析工具，从而确保产出内容满足质量标准。

（2）上下文锁定：为了防止AI“分心”，Harness系统会根据当前子任务，自动裁剪并推送最相关的代码片段。例如，当Agent编写Domain Entity（领域实体）时，系统会屏蔽无关的Web层代码，确保推理能量绝对集中在当前子任务上。

（3）即时反馈与自愈：如果生成的代码导致编译错误，OpenCode会捕获报错堆栈并自动触发一次微型重试（micro-retry）。这种基于物理环境的反馈闭环，是生成高可靠代码的重要保障。

在第8章你将看到，Plan-Build模式若搭载更严密的OpenSpec协议，就构成了软件工程的新范式——SDD。而在`customer-center`原型构建阶段，Plan-Build模式有助于实现轻量级、高确定性的协作。

## 7.4　客户主数据中心（customer-center）工程实践

本节将把所有的理论——AI友好型代码、COLA架构、Plan-Build模式——全部投入“战场”。我们将利用OpenCode，在极短时间内打造出一个符合金融领域数据要求的`customer-center`（客户主数据中心）原型。

我们将从零开始，经历项目初始化、领域建模、业务功能实现的全过程。你会看到Agent如何在Plan模式下主动澄清模糊需求，我们如何根据业务反馈调整架构方案，以及Agent如何在分层设计的保护下优雅地实现复杂金融业务。

### 7.4.1　项目初始化

实现任何软件项目的第一步都是搭建骨架。在Plan-Build模式下，我们不再需要在这一步手动创建目录、编写pom.xml，而是通过人机协同完成架构选型与技术基线对齐。

#### 1. 启动Plan模式

输入如下初始提示词。

``` 代码无行号1
按照COLA架构的要求创建一个customer-center微服务。这是面向银行金融B2C业务的客户主数据服务，提供客户信息的CRUD功能和对应的REST API。技术要求：使用JDK 21、MySQL、JPA。
```

#### 2. Agent的主动澄清

收到上述提示词后，Agent会返回一系列需要确认的问题。以下是一次真实交互中Agent提出的疑问及我们的决策过程，这些问题包括图7-2所示的工具选型问题、图7-3所示的架构选型问题，以及图7-4所示的业务领域问题。澄清这些问题对后续的设计和实现至关重要。

![](images/file26.png)

图7-2　工具选型问题

![](images/file27.jpg)

图7-3　架构选型问题

![](images/file28.png)

图7-4　业务领域问题

#### 3. 审视Agent设计结果

全部问题澄清之后，Agent会给出设计结果。我们有必要在执行（Build模式）之前，审视Agent设计结果，防止错误的设计导致错误的实现。在本案例中，笔者发现Agent采用的是COLA官方推荐的Module分层策略。

``` 代码无行号1
customer-center/
├── customer-center-adapter/       # 适配层：REST Controller
├── customer-center-app/           # 应用层：Service编排
├── customer-center-domain/        # 领域层：实体、网关接口
├── customer-center-infrastructure/# 基础设施层：网关实现、JPA
└── customer-center-start/ # 启动模块：Application+ yml配置
```

这种多模块结构虽然符合COLA规范，但对于当前规模的项目而言略显“沉重”——为实现模块间通信，我们需要维护额外的依赖关系，且开发时需要频繁在多个模块间跳转。

因此，我们可在Plan模式下继续与Agent互动，输入以下提示词：

``` 代码无行号1
请将分层策略调整为轻量级的单模块Package分层，保持COLA的分层逻辑，
但将各层放在同一模块的不同包下。
```

AI接收到上述提示词之后，会将项目结构调整如下。

``` 代码无行号1
customer-center/
├── pom.xml                                # 单模块
└── src/main/
    ├── java/com/bank/customer/
    │   ├── adapter/                      # 适配层
    │   │   └── web/
    │   │       └── CustomerController.java
    │   ├── app/                          # 应用层
    │   │   ├── CustomerService.java
    │   │   └── CustomerServiceImpl.java
    │   ├── domain/                       # 领域层
    │   │   └── customer/
    │   │       ├── Customer.java        # 领域实体
    │   │       ├── CustomerGateway.java  # 网关接口
    │   │       └── CustomerDomainService.java
    │   ├── infrastructure/               # 基础设施层
    │   │   ├── customer/
    │   │   │   ├── CustomerGatewayImpl.java
    │   │   │   ├── CustomerDO.java      # JPA实体
    │   │   │   ├── CustomerRepository.java
    │   │   │   └── CustomerConverter.java
    │   │   └── common/
    │   │       └── PageResult.java       # 分页工具
    │   └── CustomerCenterApplication.java # 启动类
    └── resources/
```

``` 代码无行号1
        └── application.yml
```

修改之后的项目结构基于轻量级的Package模式，这正是我们想要的。实际上，不管是Module模式还是Package模式，均满足COLA要求。笔者更倾向于采用Package模式，这里采用该模式主要是想借此向大家展现Plan阶段的关键优势：在Agent编码前审视它的计划和设计，并通过互动迭代，确保执行结果符合预期。

这和第8章介绍的SDD有异曲同工之妙——先有规约，后有实现；先有共识，后有代码。

### 7.4.2　领域建模：金融属性的类型化表达

在基础骨架就绪后，我们需要为`Customer`实体注入深层的金融属性，对业务规则进行强类型化约束。在Plan模式下输入以下需求。

``` 代码无行号1
丰富Customer的金融属性，包括以下内容。
- 账户状态（正常/冻结/注销）
- 会员等级（普通/白银/黄金/黑金）
- 认证等级（L1/L2/L3）
- 证件照片（存储路径或其Base64编码）
- 风险测评结果（保守型/稳健型/进取型）
- 职业类别
- 年收入范围
- 受托管理资产（Assets Under Management，AUM）
- 可用余额
- 持仓产品列表（基金/理财/保险）
- 累计收益
```

面对以上需求，Agent并未直接开始编码，而是发起了追问——这正是Plan模式的价值所在：在“动手”之前先把问题想清楚。Agent发起的追问聚焦于金融场景的核心痛点，具体包括以下3个方面。

• **账户状态（CustomerStatus）的枚举值设计**。AI会追问：账户状态应该用哪些枚举值？这背后是状态机驱动的业务流转逻辑。经过分析，落地方案确定为：`ACTIVE`（正常）、`FROZEN`（冻结）、`DEREGISTERED`（注销）、`UNDER_REVIEW`（审核中）。这4个状态覆盖了客户账户从激活到注销的完整生命周期，并为风控审核留出了明确的中间状态。

• **持仓产品的存储策略**。AI会追问：持仓产品列表应该采用关系型存储还是文档型存储？这是一个典型的数据建模决策。落地方案为：优先使用JSON字段存储（轻量、支持部分更新），当需要进行复杂报表查询时，再考虑拆分为独立的持仓明细表。这种策略既能保证开发效率，又能为未来扩展留出空间。

• **AUM金额的精度处理**。这是金融系统中不容妥协的底线问题。AI会主动追问：金额计算应该使用什么数据类型？落地方案非常明确：必须使用`java.math.BigDecimal`，配合`@Digits`校验注解，严禁使用`double`或`float`类型。这一约束将被固化为Harness套件中的硬性校验规则，确保任何金额计算都不会因浮点精度问题产生误差。

通过这一轮澄清与确认，金融属性的建模不再是简单罗列字段，而是在数据类型层面就嵌入业务规则和精度约束。这正是AI友好型代码的特点：让数据类型本身成为契约的一部分，而不是等开发者后续再补充校验逻辑。

### 7.4.3　复杂业务：账户冻结/解冻的分层实现

在银行的客户业务中，“账户冻结/解冻”是一个典型的领域逻辑密集型功能。它不仅涉及状态变更，还包含复杂的业务规则。例如，账户处于司法冻结状态，金融机构必须核验法院等有权机关出具的解除冻结文书，方能解冻，而不能擅自解冻。

#### 1. AI发起追问

在Plan模式下输入以下需求。

``` 代码无行号1
为customer-center增加账户冻结、解冻功能。如果是司法冻结，不能擅自解冻，需要核验法院等有权机关出具的解除冻结文书，核验无误后才能解冻。
```

AI提出了几个关键的业务问题，下面给出参考回答。

Agent问：“有权机关解除冻结文书核验是否有外部系统接口，还是先进行占位实现？”

回答：“外部系统尚未就绪，请使用Gateway模式进行防腐隔离，先行实现Mock版本。”

Agent问：“账户冻结期间，哪些操作应被禁止？转账、购买理财产品、修改个人信息等是否适用不同策略？”

回答：“账户冻结期间禁止所有金融交易（转账、购买、赎回等），但允许修改非敏感信息（如地址、通知方式）。”

Agent问：“是否只有‘司法冻结’一种冻结？‘风控冻结’（如异常交易触发）、‘用户主动冻结’等也属于冻结吗？”

回答：“冻结主要有3种——用户主动冻结（可自行解冻）、风控冻结（需风控部门审批）、司法冻结（需有权机关出具冻结文书）。”

#### 2. 审视AI设计结果

在澄清需求之后，Agent会输出详细的设计方案和文件清单。这份清单细化到每个类和方法，确保了后续实现在最大限度上与设计一致。本案例中的完整文件清单如表7-1所示。

表7-1　账户冻结/解冻业务的文件清单

<table style="width:99%;"><colgroup><col style="width: 33%" /><col style="width: 33%" /><col style="width: 33%" /></colgroup><tbody><tr class="header header"><th><p>文件</p></th><th><p>操作</p></th><th><p>说明</p></th></tr><tr class="odd odd"><td><p><code>domain/entity/FreezeReason.java</code></p></td><td><p>新增</p></td><td><p>冻结原因枚举值（<code>USER、FROST_CONTROL、JUDICIAL）</code></p></td></tr><tr class="even even"><td><p><code>domain/entity/         CustomerFreezeRecord.java</code></p></td><td><p>新增</p></td><td><p>冻结记录实体</p></td></tr><tr class="odd odd"><td><p><code>domain/gateway/         JudicialAuthorizationGateway.java</code></p></td><td><p>新增</p></td><td><p>文书验证网关接口（定义在Domain层）</p></td></tr><tr class="even even"><td><p><code>infrastructure/gatewayimpl/         JudicialAuthorizationGatewayImpl.java</code></p></td><td><p>新增</p></td><td><p>网关实现（Mock版本，待外部系统就绪后替换）</p></td></tr><tr class="odd odd"><td><p><code>domain/entity/Customer.java</code></p></td><td><p>修改</p></td><td><p>新增<code>freeze()</code>、<code>unfreeze()</code>、<br />
<code>canExecuteTransaction()</code>方法</p></td></tr><tr class="even even"><td><p><code>domain/service/         CustomerDomainService.java</code></p></td><td><p>修改</p></td><td><p>新增冻结/解冻领域服务</p></td></tr><tr class="odd odd"><td><p><code>app/service/         CustomerApplicationService.java</code></p></td><td><p>修改</p></td><td><p>新增冻结/解冻应用服务（事务编排）</p></td></tr><tr class="even even"><td><p><code>adapter/web/CustomerController.java</code></p></td><td><p>修改</p></td><td><p>新增<code>/freeze</code>、<code>/unfreeze</code>接口</p></td></tr><tr class="odd odd"><td><p><code>adapter/web/FreezeRequestDTO.java</code></p></td><td><p>新增</p></td><td><p>冻结请求<code>DTO</code></p></td></tr><tr class="even even"><td><p><code>adapter/web/UnfreezeRequestDTO.java</code></p></td><td><p>新增</p></td><td><p>解冻请求<code>DTO</code></p></td></tr></tbody></table>

确认无误后，便可以进入Build阶段，让AI生成代码了。

#### 3. COLA架构的价值验证

下面从4个层次逐一分析COLA架构在复杂业务场景下的优势。

（1）Domain层保持了纯粹性。

核心业务规则封装在实体方法中，不依赖任何外部技术框架（无Spring、无数据库），可独立进行单元测试，无须启动容器。示例代码如下。

``` 代码无行号1
// domain/entity/Customer.java
public void freeze(FreezeReason reason, String operator) {
    if (this.status == Status.FROZEN) {
        throw new CustomerAlreadyFrozenException(this.customerId);
    }
    this.status = Status.FROZEN;
    this.freezeReason = reason;
    this.freezeTime = LocalDateTime.now();
    this.freezeOperator = operator;
}
　
public boolean canExecuteTransaction() {
    return this.status != Status.FROZEN;
}
```

这种设计的价值在于：业务规则不会被技术框架的细节所污染；测试时不需要启动Spring容器，运行速度快、反馈周期短；Agent修改业务规则时，只需关注Domain层，不会误触其他层级。

（2）网关模式成功隔离了外部依赖。

网关模式在Domain层定义接口，将具体实现“流放”到Infrastructure层，即使不知道外部API具体细节，也不妨碍Agent开发。示例代码如下。

``` 代码无行号1
public interface JudicialAuthorizationGateway {
    boolean verifyCourtDocument(String freezeRecordId, String documentId);
}
　
@Component
@Slf4j
public class JudicialAuthorizationGatewayImpl implements JudicialAuthorizationGateway {
    @Override
    public boolean verifyCourtDocument(String freezeRecordId, String documentId) {
        // TODO：待文书系统就绪后替换为真实 HTTP 调用
        log.info("[Mock] 验证文书:freezeRecordId={}, documentId={}", freezeRecordId, documentId);
        // Mock 逻辑：非空且长度大于 10 的文书 ID 视为有效
        return documentId != null && documentId.length() > 10;
    }
}
```

这一设计符合依赖倒置原则：Domain层完全不知道“文书验证是基于HTTP还是RPC实现”，而只依赖于抽象的网关接口。这意味着Agent可以在外部系统尚未就绪时，基于Mock实现完成开发和测试，后期只需替换实现类，无须修改任何业务逻辑。

（3）App层专注于流程编排。

App层不包含业务规则（规则在Domain层），只做一件事：协调领域对象和基础设施完成用户用例。示例代码如下。

``` 代码无行号1
@Transactional
public void freezeCustomer(FreezeCommand command) {
    CustomerEntity customer = customerGateway.findById (command.getCustomerId());
    
    // 委托给领域服务处理业务规则
    customerDomainService.freeze(customer, command.getReason(), command.getOperator());
    
    // 保存变更
    customerGateway.save(customer);
    
    // 记录冻结事件（可选）
    eventPublisher.publish(new CustomerFrozenEvent(customer, command.getReason()));
}
```

这种设计的价值在于：App层只负责“串流程”，不负责“定规则”。事务边界、事件发布等横切关注点集中在此，但核心逻辑始终下沉到Domain层。Agent在修改用例流程时，不会误改业务规则；反过来，修改业务规则时也不会影响事务和事件。

（4）Adapter层处理协议转换。

Adapter层的职责是将外部请求（如HTTP请求、RPC请求、MQ请求）转换为领域能理解的`Command`对象，并将领域异常转换为合适的协议响应。典型做法包括：Controller将HTTP请求转换为`Command`对象；异常处理机制将业务异常映射为标准的HTTP状态码，例如Domain层抛出`CustomerAlreadyFrozenException`时，Adapter层可将其转换为`409 Conflict`；当用户无权限时，则返回`403 Forbidd``en`。

上述4个层次的职责划分，共同回答了一个问题：当需求变化时，代码应该改哪里？Domain层封装了“业务规则是什么”，App层决定了“业务规则何时被调用”，网关模式隔离业务规则与外部数据，Adapter层处理进入系统的外部请求。这种清晰的职责边界，不仅让人类开发者能够快速定位修改点，更让Agent在Plan阶段就能准确判断：面对一个新需求，应该修改哪一层的代码，以及不应该触碰哪些层级。这正是COLA架构AI友好性的核心体现。

## 7.5　本章小结

本章完成了Harness工程的一次相对简单的落地。我们不再停留于“为什么需要控制”，而是亲手铺设了一条让“AI跑得稳、人类管得住、系统推得动”的智能“跑道”。

沿着“微观—宏观—工作流”的路径，本章系统构建了AI友好型开发的三大支柱。

第一大支柱是AI友好型代码。这一支柱聚焦于函数级的代码质量，核心关注点是让代码具备可感知、可编辑、可验证的特性。关键产出是一套面向AI的代码规范，涵盖统一语言、意图明确的命名、类型化表达等实践。对于Harness工程而言，这为后续的控制闭环提供了高质量的“原料”——唯有代码本身足够清晰，Agent才能准确理解并安全修改。

第二大支柱是AI友好型架构。这一支柱上升到架构层面，核心关注点是定义清晰的边界与约束。我们选择COLA作为首选架构，通过分层设计、网关模式等手段，为Agent提供了可预测、可发现、可隔离、可测试的“跑道”。正如我们所展示的账户冻结/解冻案例，COLA让Agent在面对复杂业务时依然能够准确定位代码位置，避免逻辑漂移。

第三大支柱是Plan-Build模式。这一支柱聚焦于工作流控制，核心关注点是“先计划，后执行”与“即时反馈、自愈”。在Plan阶段，Agent以架构师身份产出实现计划，人类可低成本纠偏；在Build阶段，Agent按计划原子化提交，系统提供上下文锁定与自动重试功能。这一模式为Harness工程提供了可执行的“流程”，确保每一次代码生成都在受控轨道上进行。

如果说本章旨在教你“手工打造一件好用的工具”，那么第8章将引导你“把这套流程自动化、框架化、规模化”。届时，你不再需要手动检查函数长度是否超过50行，也不再需要人工确认依赖方向是否正确，更不需要反复向AI解释项目架构——这些都将由Harness框架自动完成。本章所做的一切，都是为了让第8章的自动化控制成为可能。
