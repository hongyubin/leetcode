# 第8章　Harness实践：全新“绿地项目”

在第7章中，我们基于COLA架构构建了`customer-center`服务，重点展示了AI友好型代码与架构的落地方式，以及Plan-Build模式在单模块开发中的价值。本章将把视野扩展到更复杂的企业级场景：从零开始构建一个全新的“绿地项目”。

在真实的企业级开发中，系统从来都不是孤立的。我们将在第7章构建的客户主数据中心（`customer-center`）的基础上，构建一套全新的CRM系统。这套系统的职责包括客户挖掘、营销触达和签单转化。

这是一个涉及多域协作、跨系统集成的复杂工程。具体来说，新系统将包含以下3个核心模块。

• `crm-frontend`：现代化的前端交互界面，负责营销活动的配置与数据展示。

• `crm-backend`：承载复杂营销逻辑的后端服务，包括线索评分、触达策略、转化漏斗等。

• `customer-center`：作为外部领域服务，提供权威的客户基础信息、账户状态和资产数据，CRM系统需要与之深度集成。

如图8-1所示，新系统将依赖客户主数据中心完成CRM的相关功能，并提供Web界面供用户使用。

在实践本章案例的过程中，我们将不再局限于单一服务，而是通过Harness体系，解决跨系统集成时的语义对齐、契约校验及复杂业务变更下的工程一致性问题。

你将了解到如何利用OpenSpec驱动这种多模块协作，如何通过Harness套件自动守护跨系统的接口契约，以及如何在需求快速迭代时，利用规格驱动的力量确保整个分布式系统不滑向混乱的泥潭。

![](images/file29.jpg)

图8-1　新系统和`customer-center`的关系

## 8.1　项目任务拆分

我们可能习惯了把需求全盘告诉AI，让它一次性生成整个系统。但经验证明，这条路走不通。在传统软件工程中，我们早已接纳迭代开发；在Agent-First范式中，这一原则不仅没有过时，反而变得更加重要了。

为什么不能一次性完成全部构建？原因有三。

首先源于人类的局限。没有人能在项目伊始就预见所有细节。需求需要在迭代中逐步澄清、细化和调整，这与AI能力无关，而是人类认知客观上存在局限所致。

其次源于Harness的需要。Harness工程倡导过程可控、循序渐进。Harness飞轮不是一次性配置好的，而是在迭代中逐渐生长出来的：每一次迭代中只要发现新的失控点，就补充新的约束。

最后源于AI的局限。任务链路越长，上下文越多，Agent与无状态大模型交互的复杂度就越高。超长任务易导致Token爆炸（成本激增）、中途跑偏（难以纠正），且失败后重试成本极高。

基于以上分析，我们可以提炼出Agent-First项目任务拆分的3条核心原则。

第一，小步快跑。每次迭代聚焦一个可独立交付的业务功能，而非试图在一次迭代中实现“客户管理+营销活动+订单管理”这样的多模块组合。

第二，先骨架后血肉。第一次迭代只关注项目骨架、架构、技术栈，不关注具体业务逻辑，不要一开始就去实现“客户签单”这样的复杂流程。

第三，Harness先行。每次迭代结束时，将发现的问题固化为新的Harness套件，沉淀为约束，而不是放任问题重复出现。

软件开发是一个循环迭代的过程，并不能一蹴而就，这在传统软件工程领域是常识，在Agent-First范式中同样适用，甚至更加重要。区别在于：在传统开发中，人类编写代码，代码出错了就修正，迭代是为了管理复杂度；而Agent-First开发中，AI生成代码，Harness进行约束，迭代是为了逐步构建约束体系，让AI“越跑越稳”。因此，不要期望AI一次性构建出我们想要的完整项目。迭代不是可选项，而是必选项。

本章案例按照以下5次迭代顺序展开。

• **迭代零**：搭建项目框架。这次迭代不交付任何业务功能，核心任务是为整个项目打好地基。具体包括：搭建符合COLA架构的骨架、配置`AGENTS.md`作为项目“地图”、建立基础的测试防护网。这次迭代的Harness产出是`AGENTS.md`文件和测试基础设施，为后续迭代提供统一的约束基座。

• **迭代一**：完善CRM业务功能。这次迭代需要交付真实的业务价值，实现Lead（线索，这里指潜在客户）、Opportunity（商机）、Order（订单）的基础流程。由于业务规则尚未完全沉淀，这次迭代主要采用软约束：通过`AGENTS.md`中的指令规范来引导Agent行为，避免过早引入硬性规则造成过度约束。

• **迭代二**：实现客户小记功能。这次迭代实现客户跟进记录管理功能。若在迭代一中发现Agent反复违反分层依赖规则（例如在Adapter层直接调用Infrastructure层），则在此迭代中引入架构防护（ArchUnit），将架构边界固化为可执行的测试用例。

• **迭代三**：实现客户标签功能。这次迭代实现客户打标与筛选。如果在前序迭代中发现代码风格不一致、Git提交信息不规范等问题，则在此迭代中引入编码规范（Checkstyle）和Git Hooks，将格式和提交规范固化为自动化拦截机制。

• **迭代四**：实现客户360°视图与外部集成。这次迭代实现与`customer-center`的联动，跨系统集成形成完整闭环。在此过程中，Harness能力进一步扩展，涵盖外部依赖的契约测试、Mock服务注入，以及通过Plugin机制实现集成异常的自动感知与告警。

分析上述迭代计划，我们可以发现一种清晰的模式：每一次迭代既是在完善业务功能，也是在增强Harness能力。迭代零建立基础约束，迭代一使用软约束引导行为，迭代二和迭代三根据行为引入硬约束，迭代四将约束扩展到外部依赖。这正是第6章所描述的Harness飞轮在实践中的具体落地路径：不是一次性设计好所有约束，而是让约束体系随业务一起演进。

## 8.2　SDD与OpenSpec

在深入迭代开发之前，有必要先介绍一下Harness工程关于过程可控的核心方法论：SDD以及基于OpenSpec的SDD实现。理解这一方法论，有助于你更清晰地把握探索（Explore）、提案（Proposal）、实施（Apply）、归档（Archive）4个阶段的设计意图。

规格驱动开发是一种以结构化规格说明为核心的软件开发范式。与传统开发中“需求—设计—编码”的线性流程不同，SDD将规格说明（Spec）作为贯穿整个软件开发生命周期的核心工件。开发者（或产品经理）用自然语言结合结构化约束编写Spec，AI则根据Spec生成代码、测试和文档。其核心承诺是：只要Spec足够精确，AI生成的代码就不需要人工修正。

SDD并非要取代人类，而是重新定义了人类的角色——从代码编写者转变为规格设计者。规格既是需求文档，也是契约，更是后续所有产出的唯一“事实来源”。

OpenSpec是SDD方法论的具体实现，由开源社区推动并逐步成为事实标准。它定义了一套轻量级的规格编写规范，主要包括以下3个核心要素。

• **结构化约束：**OpenSpec的基石。与传统需求文档中的自然语言描述不同，OpenSpec要求将关键约束以可验证的形式表达，例如“响应时间＜200ms”“金额字段使用BigDecimal”“仅限VIP客户调用”等。这些约束可以被自动化测试直接校验，而非依赖人类的主观判断。

• **验收标准：**每个功能都需要明确的验收标准。验收标准需采用“Given-When-Then”或类似的标准化格式，使Agent能够理解“得到什么样的产出，任务才算完成”，并在代码生成后自行验证。

• **上下文声明：**用于提供项目级别的背景信息，包括技术栈、架构模式、依赖关系等。这些声明被固化在`AGENTS.md`文件或`openspec/`目录中，成为Agent生成代码时必须恪守的“宪法”。

理解了OpenSpec之后，我们不难发现，探索、提案、实施、归档这4个阶段，正是OpenSpec协议的实践路径。OpenSpec迭代工作流如图8-2所示。探索阶段负责澄清需求、消除歧义，将其转化为结构化的规格要素；提案阶段产出`design.md`和`tasks.md`，本质上是将规格扩展为可执行的实施方案；实施阶段则严格按照规格和任务清单生成代码；归档阶段负责将完成的功能规格归档，沉淀为项目知识库的一部分，供后续迭代参考和复用。换句话说，OpenSpec定义了规格的样式，而探索、提案、实施、归档这4个阶段定义了从规格起草到落地归档的完整生命周期。

在没有OpenSpec的情况下，开发者通常依赖长提示词或口头约定来引导AI。关于这种方式的脆弱性，前几章已有详细讨论：上下文越长，Agent越容易跑偏；约束越模糊，输出越不可控。OpenSpec通过约束结构化、验收标准化、上下文声明化，从根本上提升了AI生成代码的确定性与可重复性。

![](images/file30.jpg)

图8-2　OpenSpec迭代工作流

在接下来的CRM项目实践中，我们将实际运用OpenSpec的思想，逐步构建项目的规格体系。读者可以将其视为一种“写给AI的契约”——契约写得越清晰，AI交付的质量就越高。

## 8.3　迭代零之任务一：搭建项目框架

在Agent-First项目中，迭代零的重要性不言而喻。这次迭代的成果将直接影响项目后续的开发速度。

在这次迭代中，核心目标是框架搭建和技术选型。我们要重点关注项目骨架（Scaffold）、应用架构（COLA）、技术栈（Spring Boot 3/JDK 21）等硬性标准，而暂不关注具体的业务细节。我们要为Agent设立未来生成代码时必须遵循的“物理定律”。

本章不再使用Plan-Build模式，而是遵循更加标准且严谨的SDD流程（探索—提案—实施—归档），来完成所有需求的迭代，最终实现CRM系统。

### 8.3.1　探索阶段：消除歧义

在迭代零中，我们需要在OpenCode中执行`/opsx-explore`命令，并输入项目初始化需求。

``` 代码无行号1
/opsx-explore　搭建一个前后端分离的CRM项目框架。前端放在crm-frontend，用Vue与Ant Design。后端放在crm-backend，用Java、JDK 21、Spring Boot 3、Maven、MySQL，并采用COLA应用架构。本次迭代以搭建框架为主，只实现customer的简单CRUD。
```

与OpenCode的Plan模式一样，在探索阶段，Agent不会编写任何代码。它的任务是分析需求、识别不确定性、输出需要澄清的问题清单，并评估技术风险与依赖。换句话说，这一阶段的核心目标是“消除歧义，锁定边界”。

面对上述需求，Agent会主动提出一系列问题，要求我们逐一澄清。例如，关于构建工具，Agent会问：使用Maven还是Gradle？关于Spring Boot版本，Agent会问：选择2.7.x还是3.2.x？是否需要考虑中间件的兼容性？关于Java版本，Agent会问：选择JDK 11、17还是21？关于模块策略，Agent会问：采用COLA的多模块结构，还是单模块内的Package分层？关于数据库，Agent会问：生产环境使用什么数据库？测试环境是否使用H2内存数据库？采用什么ORM（Object Relational Mapping，对象关系映射）框架（MyBatis-Plus还是JPA）？

我们的任务就是逐一回答这些问题，与Agent达成共识。图8-3所示为ORM框架选择问题示例。只有澄清这些问题，Agent才能获得足够的确定性信息以进入下一阶段。如果跳过这一步直接让Agent写代码，结果往往是：技术栈选择不符合团队规范、模块拆分方式与预期不符、测试框架配置缺失。这些问题的修复成本远高于前期的澄清投入。

![](images/file31.jpg)

图8-3　ORM框架选择问题示例

### 8.3.2　提案阶段：方案设计与任务拆解

探索阶段的工作完成后，便进入提案阶段。在这一阶段，Agent会基于已确认的需求边界，产出两份关键文档。

第一份文档是`design.md`，此为架构设计文档。它记录了技术选型的理由、模块划分方式、关键接口的定义，以及项目整体结构的设计思路。这份文档的核心作用是回答“为什么这么设计”，为后续迭代提供可追溯的设计决策依据。例如，为什么选择Spring Boot 3而不是2.7？为什么将COLA拆分为多模块而非采用单模块的Package分层？这些决策的上下文都会被记录在`design.md`中，以消除后续维护时的困惑。

第二份文档是`tasks.md`，此为任务清单。这份文档按执行顺序罗列了具体的编码任务，每个任务仅处理单个文件或方法。以下是`tasks.md`中的典型片段。

``` 代码无行号1
## 任务清单
　
- [ ] 1. 创建父 pom.xml，定义 Spring Boot 版本、JDK 版本、依赖版本
- [ ] 2. 创建 adapter 模块，添加 CustomerController 类（仅框架，无业务逻辑）
- [ ] 3. 创建 app 模块，添加 CustomerApplicationService 接口
- [ ] 4. 创建 domain 模块，添加 CustomerEntity 类（基础字段）
- [ ] 5. 创建 infrastructure 模块，添加 CustomerRepository 实现
- [ ] 6. 配置 application.yml，添加数据库连接配置
- [ ] 7. 创建启动类 CustomerCenterApplication
```

`tasks.md`的关键特征在于粒度极细。每个任务都聚焦于一个明确的小目标，任务之间依赖关系清晰。如果你的Plan足够精准，后续实施阶段生成的代码基本没有跑偏的可能，因为Agent只需要按部就班地执行这份清单，每一步都有明确的输入和预期产出。

在实际操作中，提案阶段是人类工程师介入的关键窗口。你需要仔细审查`design.md`和`tasks.md`，确认架构方向是否正确、任务拆分是否合理。如果发现偏差，可以在此时低成本地纠偏——只需在对话中提出调整意见，Agent会更新这两份文档。若方案无误，就可以进行下一阶段的代码生成了。

### 8.3.3　实施阶段：“按图施工”

在实施阶段，Agent的任务变得纯粹而明确：根据`tasks.md`这份任务清单，按序逐项生成代码。

具体来说，每开始执行一个任务，Agent就首先读取该任务的描述和要求，然后基于已有的项目上下文生成对应的代码文件或代码片段。代码生成完毕后，Agent会立即触发编译验证，这是确保代码质量的第一道防线。如果编译过程中发现错误（例如缺少依赖、类型不匹配、导入语句缺失等），Agent会尝试根据错误信息自动修复代码，无须人工介入。只有当错误无法自动修复时，它才会暂停并向开发者求助。每个任务完成后，Agent会在`tasks.md`中将该任务标记为“已完成”，然后继续执行下一个任务，直到任务清单中的所有任务都执行完毕。

到了实施阶段，建议开启一个全新的对话，而不是沿用探索阶段和提案阶段的对话。原因在于，前两个阶段已经积累了大量的讨论内容和文档，这些历史上下文会挤占Token窗口，增加不必要的成本。

开启新对话后，我们只需执行OpenSpec的`/opsx-apply`命令，Agent就会自动找到尚未完成的`tasks.md`任务，并严格按照任务要求，完成代码生成、编译、测试工作。任务完成后，我们可以通过执行`/opsx-archive`命令，将本次迭代的规格文档（`design.md`、`tasks.md`及关键决策记录）归档到项目知识库中，为后续迭代提供可追溯的上下文。

通过探索—提案—实施—归档这一完整的流程，我们实现了迭代零从需求澄清、方案设计、代码生成到规格归档的闭环。至此，我们建立了坚实的项目底盘——基于COLA架构的项目框架，为后续的功能实现奠定了基础。之后的每一次迭代都遵循相同的模式，逐步构建业务功能，同时沉淀Harness约束，让飞轮越转越稳。

## 8.4　迭代零之任务二：初步构建挽具

在8.3节中，我们通过SDD工作流完成了项目框架的搭建。但项目框架只是骨架，要让AI在后续迭代中高效、规范地工作，我们还需要一套“挽具”——Harness的初始约束体系。迭代零的另一项核心任务，就是初步构建这套挽具。

### 8.4.1　生成AGENTS.md

在OpenCode中，可以通过`/init`命令自动生成`AGENTS.md`。执行这一命令后，OpenCode会扫描项目结构，生成初始的`AGENTS.``md`。

`AGENTS.md`是Harness工程的核心工件之一，会被注入Agent的System Prompt中，拥有极高的指令优先级。

Agent是无状态的，如果每次交互都要让Agent重新探索整个代码仓库，不仅会虚耗大量Token，更会导致Agent因为上下文过载而忽视关键约束。

借鉴OpenAI在其工程报告中的实战经验，我们不应将`AGENTS.md`视为百科全书，而应将其视为一份“内容导览地图”。这份地图应具备以下3个特征。

• **拒绝冗余**：不要写入`mvn clean install`这种通识性知识。Agent对标准工具的使用已有足够认知，除非你的构建指令包含特殊参数（如内网环境需适配专属的Maven配置），否则不需要在`AGENTS.md`中说明。

• **路径索引**：明确告知Agent核心业务逻辑在Domain层，接口实现在Infrastructure层。

• **规则“置顶”**：将最容易被Agent忽略的“硬红线”置于首位。

`AGENTS.md`内容指南如表8-1所示。

表8-1　`AGENTS.md`内容指南

<table style="width:99%;"><colgroup><col style="width: 33%" /><col style="width: 33%" /><col style="width: 33%" /></colgroup><tbody><tr class="header header"><th><p>内容类型</p></th><th><p>是否写入<br />
<code style="font-weight: bold;">AGENTS.md</code></p></th><th><p>说明</p></th></tr><tr class="odd odd"><td><p>通识性知识（如<code>mvn test</code>）</p></td><td><p>不写入</p></td><td><p>Agent已经知道，无须重复</p></td></tr><tr class="even even"><td><p>项目特有配置（如特殊构建参数）</p></td><td><p>写入</p></td><td><p>Agent无法推断</p></td></tr><tr class="odd odd"><td><p>架构决策（如COLA分层）</p></td><td><p>写入</p></td><td><p>指导Agent理解代码组织结构</p></td></tr><tr class="even even"><td><p>编码规范（如测试数量限制）</p></td><td><p>写入</p></td><td><p>软约束的主要载体</p></td></tr><tr class="odd odd"><td><p>外部依赖信息（如API契约）</p></td><td><p>写入</p></td><td><p>让Agent“看见”不可见的信息</p></td></tr></tbody></table>

### 8.4.2　构建测试防护网

在Harness工程中，测试不仅是质量验证工具，更是反馈控制（Feedback Control）的核心传感器（Sensors）。对于微服务架构，我们优先构建集成测试（Integration Testing）防护网，它主要可以起到如下3个作用。

• **验证真实链路**：微服务的价值在于组件协同，集成测试能直接暴露配置冲突、依赖注入失败、序列化异常等“胶水层”问题。

• **降低Mock成本**：项目开发初期，领域逻辑尚未沉淀，过度使用Mock会掩盖真实环境缺陷，增加伪造数据的编码维护成本。集成测试复用真实依赖，能减少对Mock的使用。

• **快速建立基线**：一个可跑通的集成测试，能为后续的代码生成提供“通过”或“失败”的明确信号。

在生成`CustomerControllerIntegrationTest.java`的过程中，Agent可能会遭遇一个典型问题：H2内存数据库与Spring Boot 3.2的方言配置冲突。这是微服务开发中常见的“胶水层”问题——H2内存数据库作为测试数据库，其默认方言与生产环境中的MySQL存在差异，导致Session工厂创建失败。此时我们就会体会到Agent自愈能力的便利，图8-4展示了Agent的完整自愈流程。

![](images/file32.jpg)

图8-4　Agent的完整自愈流程

这套集成测试防护网建立起来后，它就成了Agent的“电子围栏”。在接下来的迭代中，无论Agent增加多么复杂的业务逻辑，只要测试红灯亮起，Harness就会立即拦截提交并引导Agent回到正确的轨道。

### 8.4.3　沉淀为Harness约束

集成测试成功运行后，我们面临一个关键问题：如何确保后续迭代不会退回到“无测试提交”的原始状态？答案是将这一成功经验固化为项目的第一条Harness约束。

我们可以在`AGENTS.md`中添加以下指令性约束。

``` 代码无行号1
## 测试要求
　
- 每个新增功能的 Controller 层必须有对应的集成测试
- 执行 'mvn test' 必须全部通过
- 不允许跳过测试（如严禁使用 '-DskipTests' 参数）
```

这3条约束分别回应了3个问题：应该测什么（Controller层集成测试）、如何判断代码能否成功运行（执行`mvn test`命令后结果全绿）、如何防止作弊（禁止跳过测试）。

回顾这一闭环的形成过程，我们可以清晰地看到Harness工程沉淀约束的典型模式，具体分为以下3步。

• **第一步，人工确立基线**。开发者通过人工审查确认测试规则（如“集成测试必须通过”），并将其写入`AGENTS.md`。这一步旨在构建前馈约束（Guides）。

• **第二步，Agent在反馈中完成自愈**。当Agent生成的代码违反测试规则时，测试防护网会给出明确的失败信号，Agent据此修正代码。这是反馈约束（Sensors）在发挥作用。

• **第三步，将规则沉淀为可复用约束**。无论是`AGENTS.md`中的软约束，还是未来可能升级为CI门禁的硬约束，都会被纳入项目的Harness套件库，供后续迭代时复用。

从此，项目质量保障不再依赖开发者的自觉性或代码审查，而是内化为研发过程中的约束。每一个Agent（以及每一位人类开发者）打开项目时，都会读取`AGENTS.md`中的测试要求，并在生成或修改代码时自动遵从。这正是Harness工程的核心追求——将不可靠的“人治”转化为可重复的“法治”。

随着项目的演进，可以将测试软约束升级为硬约束。例如，在CI流水线中加入门禁：当`mvn test`执行失败时，禁止合并PR；当检测到`-DskipTests`参数时，自动将构建标记为失败。这种从“建议”到“强制”的演进路径，正是Harness飞轮持续转动的体现。

## 8.5　迭代一：CRM核心业务+ Harness修复

完成关键的迭代零后，我们正式进入业务深水区。本次迭代的目标是构建CRM的核心生命周期：线索（Lead）—商机（Opportunity）—订单（Order）。这是一个长程任务，涉及跨实体的状态流转和复杂的业务规则。

### 8.5.1　关键决策与长程任务挑战

金融CRM的线索转化链路并非简单的CRUD操作，而是涉及状态机流转、跨域编排与业务规则判断的复杂流程。在探索阶段，AI主动提出了几个关键决策点，要求人类工程师明确业务意图。

• **第一个决策点与转化流程的原子性有关**。当一条线索转化时，是否需要同步创建对应的商机？这决定了系统的数据一致性边界。经过讨论，我们做出了明确决策：必须同步创建，确保线索与商机的状态强关联，避免出现“线索已转化但商机未生成”的不一致状态。

• **第二个决策点是商机与订单之间的关系**。这直接影响后续交易链路的可扩展性。我们选择了1∶*N*的关系模型——一个商机可以拆分为多笔订单，为未来分期支付、部分成交等复杂场景留出扩展空间。

• **第三个决策点涉及转化操作的可逆性**。如果允许逆转，状态机设计将变得复杂，审计追溯也会增加负担。结合业务实际，我们规定转化操作不可逆，但需要记录`conv``erted_at`的时间和操作人信息，以满足合规审计要求。

• **第四个决策点来自前端交互的需求**。本次迭代是否需要实现看板视图？考虑到资源优先级，我们明确本次迭代只完成后端API开发，看板功能在迭代三中实现。

• **第五个决策点聚焦于架构边界**。跨域调用（如调用`customer-center`）应该在哪个层级实现？我们确认应该在App层进行编排，禁止Domain层直接调用外部服务，以保持Domain层的纯粹性和可测试性。

以上5个决策点全部确认之后，需求边界才算真正锁定。任务随后进入实施阶段。然而，这个任务远比预想的要复杂——它涉及实体建模、状态机校验、App层编排以及集成测试等多个模块。初次执行时，任务耗时近40分钟，最终因模型Token配额耗尽而中断。

这一经历给我们敲响了警钟：即使是经过充分澄清的复杂任务，在长程执行中仍然面临Token限制、上下文衰减等工程挑战。这正是Harness工程需要进一步解决的问题：如何将超长任务拆解为多个可独立执行的子任务，并在每个子任务完成后进行状态持久化，避免“一次性跑到底”带来的各种风险？

### 8.5.2　代码审视：纠正AI的“平庸倾向”

当长任务执行完毕，我们拿到代码时会发现：代码确实“能跑”，但往往不够完善，离“可维护、可演进”的生产标准仍有差距。通过审视代码，笔者发现了AI的两个典型偏差。

#### 1. 过度使用`DomainServi``ce`

AI为几乎每个业务操作创建了对应的`XxxDomainService`，这样虽然看起来“架构完整”，但实际内容却经不起推敲。以下是一个典型例子。

``` 代码无行号1
// 问题：DomainService 只是对 Gateway 的简单包装
@Component
public class CustomerDomainService {
    @Autowired
    private CustomerGateway customerGateway;
　
    public CustomerEntity findById(String id) {
        return customerGateway.findById(id);  // 只是转发，
                                             // 没有业务逻辑
    }
　
    public void save(CustomerEntity customer) {
        customerGateway.save(customer);  // 只是转发，没有业务逻辑
    }
}
```

这个类的所有方法都只是把调用转发给`CustomerGateway`，没有任何真正的业务逻辑。这不符合COLA架构中“Domain层承载核心业务逻辑”的定位。

笔者在提案阶段就已经注意到了这个问题。之所以没有及时更改，是因为想观察这个问题是否会被自愈机制自动修正。现在有了明确的答案：不会被自动修正，需要人工干预。

用OpenCode的Plan-Build模式来重构代码非常高效。笔者用下面的两条提示词完成了重构。

``` 代码无行号1
请重构 CustomerDomainService、LeadDomainService、OpportunityDomainService：
- 如果 DomainService 中的方法只是对 Gateway 的简单包装（无业务逻辑），则删除该方法
- 调用方（ApplicationService）直接使用 Gateway
　
请进一步重构：
- 将与Customer 相关的状态变更逻辑封装到 CustomerEntity 中
- 例如customer.activate()、customer.updateBasicInfo()等方法
- ApplicationService只进行流程编排，不包含业务规则
```

这两条提示词之所以有效，是因为它们遵循了一个重要原则：不要说怎么改，要说改成什么样。与其告诉AI“把这几行代码移到那里”，不如告诉它“领域逻辑应该放在实体里”。验证这些提示词有效之后，我们应将其作为Harness规范的一部分，修补之前因Harness缺失而带来的问题。具体做法将在8.5.3节展示。

#### 2. 生成的单元测试不符合标准

AI生成测试的速度很快，但有时AI会抓不住重点。比如，它生成了大量Mock测试，为每个方法准备了好几个测试用例，覆盖率看起来很高，但由于过度使用Mock，实际上并没有验证真实的业务契约。

重构策略虽简单，但很有效：删减低价值的Mock Service测试，多采用基于H2内存数据库的集成测试；仅为每个核心场景编写一个覆盖全链路的Happy Path（正常路径测试），而不是堆砌大量无效的测试用例。这样既减轻了维护负担，又能在真正意义上验证代码的正确性。

上述两个问题的共同根源是：AI倾向于输出“看起来正确”而非“本质上正确”的结果。它会模仿架构模式，但往往只学到形式，没学到精髓。这正是Harness需要发挥作用的地方：通过沉淀约束和规范，让AI从一开始就走在正确的轨道上，而不是等代码输出完毕后再进行大规模重构。

### 8.5.3　迭代Harness：将经验转化为“挽具”

Harness工程的精髓在于：不犯相同的错误。

在8.5.2节中，我们通过人工重构代码，修正了AI的两个典型偏差——过度使用`DomainService`和单元测试不符合标准。但如果我们每次都人工修正偏差，Harness飞轮就转不起来。要让Harness发挥作用，就得将这些修正偏差的经验固化到Harness中，让AI下次自动遵守。

最直接的方式是在`AGENTS.md`中添加约束，使其成为项目的软性约束。这些约束不是代码，但AI每次交互时都会读取并遵循。

我们可以添加以下编码规范和测试要求。

``` 代码无行号1
## 编码规范务必遵守
1．核心业务代码必须添加中文注释
2．默认不要在DomainService中编写代码，让App层直接操作Gateway去完成CRUD。若很有必要，征求我同意后可新增逻辑
3．原子化业务逻辑要沉淀封装在领域对象内。例如'OrderService'上的方法'generateOrderNo()'和'isTerminal()'就应该封装在'LeadEntity'领域对象内，而不是封装在App层
　
## 测试要求务必满足
1．后端单元测试参考'CustomerControllerIntegrationTest', 不要在App层和DomainService上做测试
2．每一个业务功能最多写两个测试用例：一个正常流程测试用例，一个异常流程测试用例
3．一旦改动后端代码，就必须执行单元测试，且确保全部通过
```

另外，我们还应该把代码仓库结构（Codebase Structure）写入`AGENTS.md`，其形式如下。

```` 代码无行号1
## Codebase Structure
这是我们的Codebase Structure，你可以信任这个结构，如果发现Codebase与其不一致，请及时更新。
crm-frontend
```
crm-frontend/
├── dist/
│   └── assets/
└── src/
    ├── api/
    ├── assets/
    ├── components/
    ├── router/
    ├── stores/
    ├── types/
    ├── utils/
    └── views/
        ├── customer/
        ├── lead/
        ├── opportunity/
        └── order/
```
　
crm-backend:
```
crm-backend/
````

``` 代码无行号1
└── src/
├── main/
│   ├── java/com/harness/crm/
│   │   ├── adapter/web/
│   │   │   └── common/
│   │   ├── app/
│   │   │   ├── customer/dto/
│   │   │   ├── lead/dto/
│   │   │   ├── opportunity/dto/
│   │   │   └── order/dto/
│   │   ├── domain/
│   │   │   ├── customer/{entity, enums, gateway, service}/
│   │   │   ├── lead/{entity, enums, gateway, service}/
│   │   │   ├── opportunity/{entity, enums, gateway, service}/
│   │   │   └── order/{entity, enums, gateway, service}/
│   │   └── infrastructure/
│   │       ├── customer/{gateway, repository}/
│   │       ├── lead/{gateway, repository}/
│   │       ├── opportunity/{gateway, repository}/
│   │       └── order/{gateway, repository}/
│   └── resources/db/
└── test/
├── java/com/harness/crm/
│   ├── adapter/web/
│   ├── app/{lead, opportunity, order}/
```

```` 代码无行号1
│   └── domain/{lead, opportunity, order}/service/
└── resources/
```
````

为什么要把代码仓库结构也写入`AGENTS.md`？因为AI要经常访问代码。有了这张“地图”，每次交互时，AI就可以快速定位到需要修改的代码，大幅节省原本消耗在“探路”上的Token。

上面这个示例添加了`crm-frontend`和`crm-backend`的完整目录结构，包括Adapter层、App层、Domain层、Infrastructure层的组织方式。AI看到这张“地图”，就知道：与`Customer`相关的实体应该置于`domain/customer/entity/`中，与`Controller`相关的应该置于`adapter/web/`中，从而不需要每次都用`ls`和`find`去摸索定位。

本次迭代的产出超越了代码本身。我们不仅交付了CRM核心业务代码，更重要的是，还修补了Harness体系中的漏洞。通过将人工重构的经验沉淀为`AGENTS.md`中的约束，我们让AI明白了项目对领域模型和测试质量的核心要求。

下一次，当AI面对类似任务时，它不会再犯同样的错误。这就是Harness飞轮的价值所在——将每一个问题都转化为约束升级的契机，而每一次约束升级都会让下一次迭代更加顺畅。

## 8.6　迭代二：客户小记功能+飞轮验证

约束一旦沉淀，便不再需要重复提醒；飞轮一旦转动，便会自动释放加速度。

在迭代一完成领域规范与测试标准的软约束沉淀后，我们进入迭代二。本次迭代的需求可以用一句话来概括：“增加客户小记功能，支持销售记录跟进过程。”

这正是验证Harness工程是否真正起到作用的试金石：当人类不再逐行纠偏时，AI能否自动继承前置规约，交付符合架构标准的准生产级代码？

本节将完整展示从开发者人工干预到Harness飞轮自动运转的关键拐点。

### 8.6.1　需求澄清

当笔者在探索阶段输入“实现客户小记功能”这一模糊指令后，AI基于其内置的CRM领域知识，主动发起了一场需求对话。这种“主动性”是确保项目不因沟通断层而偏离轨道的关键。AI从以下4个维度展开提问。

• **字段类型**：AI会询问是否需要支持富文本，这决定了后端字段是采用简单的`VARCHAR`，还是能够承载更多信息的`TEXT`乃至`CLOB`结构。

• **审计与合规**：“小记是否支持修改”这个问题，关乎金融系统审计的核心要求。选择对记录采用“覆盖式更新”还是“保留所有版本记录”，直接影响数据库的设计。

• **关联关系的层级**：小记是仅挂在客户名下，还是可以精准关联到某个具体的商机？这决定了业务链路的深度。

• **数据权限的边界**：AI主动询问了“销售经理查看下属小记”等权限逻辑问题。这不仅涉及CRUD层面的设计，还涉及复杂ACL（访问控制列表）设计，需对其潜在风险保持警惕。

为什么AI能提出这些建设性问题？原因很简单：CRM知识是通用的领域知识，AI已经掌握。

### 8.6.2　关键输出物：tasks.md中的重要任务

在提案阶段，AI生成的`tasks.md`中有两个任务特别值得关注。

``` 代码无行号1
## 1. 后端 - 数据层
- [ ] 1.1 在 schema.sql 中新增 customer_note 表定义
- [ ] 1.2 新增 NoteCategory 枚举（domain/customer/enums/NoteCategory.java）
- [ ] 1.3 新增 CustomerNoteEntity（domain/customer/entity/CustomerNoteEntity.java），并包含 updateCustomerLastFollowUp 领域方法
　
## 4. 后端 - 单元测试
- [ ] 4.1 新增 CustomerNoteControllerIntegrationTest，包含新增小记的 Happy Case 和 Bad Case
- [ ] 4.2 运行全部测试，确保都能通过
```

第一个任务属于“后端-数据层”：在`schema.sql`中新增`customer_` `note`表定义；新增`NoteCategory`枚举；新增`Customer``NoteEntity`，并包含`updateCustomerLastFollowUp`领域方法。

第二个任务属于“后端-单元测试”：新增`CustomerNoteControl-``lerIntegrationTest`，包含新增小记的`Happy Case`和`Bad Case`；运行全部测试，确保都能通过。

这两个任务之所以意义重大，是因为它们分别体现了不同的Harness能力。第一个任务将领域能力封装到Entity中，这正是迭代一沉淀的架构规范在发挥作用。第二个任务要求创建集成测试并保证测试通过，这正是迭代一沉淀的测试规范在发挥作用。

换句话说，我们在8.5节构建的Harness能力，现在已经开始自动生效了。AI不再需要我们反复提醒“记得写集成测试”或“把业务逻辑放在实体里”，而是按照已经沉淀的规范，自动生成了符合要求的代码。这正是Harness飞轮开始转动后的显著收益——前期的约束建设使后期需要的干预越来越少。

### 8.6.3　交付即成品：享受飞轮红利

由于前序迭代打下的地基足够扎实，本次迭代的代码产出非常顺利。Agent自主完成了从数据库Schema变更、领域模型重构到前端接口暴露的全流程，几乎不需要人工干预。更重要的是，交付到笔者手中的代码不仅包含符合标准的集成测试，且全部测试都已通过。代码不是“看起来差不多”，而是真正可以提交、部署，甚至可以直接上线，如图8-5所示。

![](images/file33.jpg)

图8-5　Agent交付的代码可以提交、部署，甚至可以直接上线

回顾上述过程，最令人感慨的不是Agent完成了多少功能，而是我们几乎不需要在代码层面进行纠偏。测试规范已经内置，集成测试自动生成；架构规范已经沉淀，领域逻辑自动归入正确的位置；代码风格已经固化，不需要人工逐行审查。

至此，迭代二圆满收官。客户小记功能不仅成功交付，更重要的是，它证明了Harness飞轮的可持续性：好的约束会带来更好的代码，更好的代码会沉淀更强的约束，更强的约束会让下一次迭代更加顺畅。这就是我们所追求的“越跑越快、越跑越稳”的正向循环。

### 8.6.4　迭代Harness：增强架构防护

为了演示Harness的持续演进能力，我们假设一种场景：在本次迭代中，AI偶尔会产生“架构幻觉”，试图违反COLA的依赖原则，例如在Domain层直接调用外部的Web工具类。我们知道，Domain层不应依赖任何外部层次。这种依赖方向一旦被打破，Domain层的纯粹性就不复存在，整个架构的稳定性也会随之崩塌。

面对这个问题，我们有两种选择。第一种是继续在`AGENTS.md`中用文字强调“请注意分层”，然后寄希望于AI每次都能遵守这条约束。第二种是将这种架构共识从软约束提升为硬约束——引入自动化工具来强制校验。显然，第二种才是Harness工程的正解。

在Java生态中，有一个专门用于架构规则校验的工具——ArchUnit。它允许你通过单元测试的方式来声明和验证代码的架构依赖关系。如果代码违反了规则，测试就会失败，从而在代码构建阶段就拦截问题，而不是等到代码合并后才发现。用ArchUnit实现架构规则校验具体可分为以下两个步骤。

#### 1. 添加ArchUnit依赖

首先，在pom.xml中添加ArchUnit依赖。

``` 代码无行号1
<dependency>
    <groupId>com.tngtech.archunit</groupId>
    <artifactId>archunit-junit5</artifactId>
    <version>1.3.0</version>
    <scope>test</scope>
</dependency>
```

#### 2. 编写架构测试规则

接下来，创建`ColaArchitectureTest`测试类，将COLA的分层原则和命名规范用单元测试的方式固定下来。以下是一个精简版的示例。

``` 代码无行号1
class ColaArchitectureTest {
　
    static JavaClasses importedClasses;
　
    @BeforeAll
    static void importClasses() {
        importedClasses = new ClassFileImporter()
        .importPackages("com.harness.crm");
    }
　
    @Nested
    @DisplayName("分层依赖规则")
    class LayerDependencyRules {
　
        @Test
        @DisplayName("Domain层不依赖Adapter层")
        void domainShouldNotDependOnAdapter() {
            ArchRule rule = noClasses()
            .that().resideInAPackage("..domain..")
            .should().dependOnClassesThat()
            .resideInAPackage("..adapter..")
            .because("Domain层是核心层，不应依赖Adapter层");
　
            rule.check(importedClasses);
        }
```

``` 代码无行号1
　
        @Test
        @DisplayName("Domain层不依赖App层")
        void domainShouldNotDependOnApp() {
            ArchRule rule = noClasses()
            .that().resideInAPackage("..domain..")
            .should().dependOnClassesThat()
            .resideInAPackage("..app..")
            .because("Domain层是核心层，不应依赖App层");
　
            rule.check(importedClasses);
        }
        // ...（省略其他规则）
    }
　
    @Nested
    @DisplayName("命名规范")
    class NamingConventionRules {
　
        @Test
        @DisplayName("Controller类应位于adapter包并以Controller结尾")
        void controllerNaming() {
            ArchRule rule = classes()
                .that().resideInAPackage("..adapter.web..")
                .and().areNotNestedClasses()
```

``` 代码无行号1
                .and().haveSimpleNameNotEndingWith("Test")
                .and().haveSimpleNameNotEndingWith("Response")
                .and().haveSimpleNameNotEndingWith("ExceptionHandler")
                .and().haveSimpleNameNotContaining("Api")
                .should().haveSimpleNameEndingWith("Controller")
                .because("Adapter层的控制器类应以Controller结尾");
　
            rule.check(importedClasses);
        }
　
        @Test
        @DisplayName("App层的服务类应以Service结尾")
        void serviceNaming() {
            ArchRule rule = classes()
                .that().resideInAPackage("..app..")
                .and().areNotNestedClasses()
                .and().haveSimpleNameNotEndingWith("DTO")
                .and().haveSimpleNameNotEndingWith("Dto")
                .should().haveSimpleNameEndingWith("Service")
                .because("App层的服务类应以Service结尾");
　
            rule.check(importedClasses);
        }
        // ...（省略其他规则）
    }
```

``` 代码无行号1
}
```

ArchUnit的加入，标志着Harness工程进入了“机械化时代”。在此之前，约束AI遵循架构规则，主要靠`AGENTS.md`中的文字描述，这是一种软约束——AI能看到它，但可以选择无视。现在情况发生了变化：如果AI生成的代码违反了分层原则，ArchUnit测试会直接报错，CI流水线会失败，实施流程会被强行中断，AI必须根据错误提示重构代码。

用ArchUnit实现架构规则校验比在`AGENTS.md`中写一百遍“请注意分层”都要管用。因为文字只是“建议”，而ArchUnit是“铁律”。当AI生成的代码试图在Domain层引入Web工具类时，将收到“测试失败，请立即修正”的提示。这正是我们从软约束走向硬约束的关键一步，也是Harness飞轮持续转动的又一个里程碑。

## 8.7　迭代三：客户标签+代码质量闸门

经过迭代二的实践，我们已经验证了Harness软约束的有效性——AI在生成客户小记功能时，自动遵循了领域封装和集成测试的规范。同时，我们还首次引入了架构硬约束（ArchUnit），为分层依赖关系设置了自动化的防护围栏。

现在，让我们完成迭代三，进一步扩展Harness的能力边界。本次迭代的目标有两个：在业务层面，我们需要为CRM系统增加客户标签功能，包括给客户打标签、通过标签快速筛选客户等；在Harness层面，我们需要将质量保障从架构约束扩展到“代码质量闸门”，通过自动化工具强制校验代码风格、复杂度阈值和潜在缺陷，将“软建议”升级为“硬拦截”。

### 8.7.1　通过SDD实现业务功能

有了前3次迭代积累的经验，本次迭代依然使用SDD流程（探索—提案—实施—归档）来实现需求。

• **探索阶段**：向Agent下达“实现客户标签功能”的指令后，Agent主动提出了需要澄清的问题。这些问题聚焦于标签类型、数量上限、软删除策略、筛选逻辑、分页要求等。需求边界就此锁定。

• **提案阶段**：Agent产出`design.md`和`tasks.md`，文档内容涵盖数据层、领域层、应用层和测试层。核心产出是一份可审查的规格说明书，而非代码。

• **实施阶段**：Agent按`tasks.md`中所列的任务顺序生成代码。由于前序迭代已沉淀了测试规范、架构规范等Harness套件，生成的代码会自动遵循这些约束，无须人工干预。

• **归档阶段**：将规格文档归档至`openspec/changes/archive/`，供后续迭代参考。

经由完整的SDD流程，我们得到了一个可用的客户标签功能，几乎不需要人工调整代码。图8-6展示了客户标签功能的页面效果。

![](images/file34.png)

图8-6　客户标签功能的页面效果

回顾这一过程，前序迭代沉淀的Harness套件是本次迭代顺利交付的关键：正是因为有了测试规范、架构规范和代码风格规范，AI才能自动完成任务。SDD不能让AI变得更“聪明”，但它将人类的意图以结构化方式传递给AI，让AI的执行结果可预测、可验证、可归档。

### 8.7.2　迭代Harness：构建“前馈+反馈”双重保障

随着业务逻辑越来越复杂，我们会发现一个新问题：AI生成的代码体量开始膨胀。有些复杂业务方法超过50行，甚至更长。长方法人类阅读起来很困难，AI理解和维护起来也吃力。

针对这种情况，我们需要增加两条新的“缰绳”：前馈治理（在AI生成代码之前就确定规则）和反馈闸门（在AI生成代码后自动实施校验）。

#### 1. 前馈治理：把规则写进`AGENTS.``md`

我们在`AGENTS.md`中增加了编码规范，让AI在生成代码之前就知道该遵守什么。核心规则包括：核心业务代码必须添加中文注释；默认不要在`DomainService`中添加`CRUD`代码，让App层直接操作`Gateway`，若确有必要，征求开发者同意后再添加；原子化业务逻辑要沉淀到领域对象中，而不是散落在App层；每个函数的逻辑行数严格控制在50行以内；如果逻辑过于复杂，使用组合方法将其拆分为多个小方法；遵循单一职责原则，每个方法只做一件事。

这些规则本质上是软约束，AI看到了会尽量遵守，但偶尔可能会忽视。因此我们还需要建立第二道防线。

#### 2. 反馈闸门：用自动化工具强制执行

光靠文字形式的软约束是不够的。为了防止AI忽略软约束而导致更大的问题，我们引入了机械化的硬约束。后端使用`Checkstyle`的`MethodLength`。具体操作分为3步。

第一步，添加`Maven Checkstyle`插件。

``` 代码无行号1
<plugin>
     <groupId>org.apache.maven.plugins</groupId>
     <artifactId>maven-checkstyle-plugin</artifactId>
     <version>3.3.1</version>
     <configuration>
         <configLocation>../docs/checkstyle.xml </configLocation>
         <encoding>UTF-8</encoding>
         <consoleOutput>true</consoleOutput>
         <failsOnError>true</failsOnError>
         <linkXRef>false</linkXRef>
     </configuration>
</plugin>
```

第二步，配置规则文件，设定方法长度上限为50行。

``` 代码无行号1
<module name="Checker">
    <module name="TreeWalker">
        <module name="MethodLength">
            <property name="max" value="50"/>
            <property name="tokens" value="METHOD_DEF,
                                           CTOR_DEF"/>
            <property name="countEmpty" value="false"/>
        </module>
    </module>
</module>
```

第三步，设置Git Hooks，在代码提交前自动运行检查，不通过就不允许提交。

``` 代码无行号1
#!/bin/bash
　
echo "Running mvn checkstyle:check..."
　
cd chapter7/crm-backend && mvn checkstyle:check
　
if [ $? -ne 0 ]; then
    echo "Checkstyle check failed. Please fix the issues before committing."
    exit 1
fi
　
echo "Checkstyle check passed."
exit 0
```

现在，前馈和反馈形成了闭环：AI生成代码时，`AGENTS.md`会告诉AI“方法不要太长”；AI生成代码后，`Checkstyle`和Git Hooks会确认每个方法是否确实在50行以内。即使AI偶尔“忘记”了规则，代码提交前的检查也会拦住并要求它修正代码。这比人工审查代码高效得多——问题在进入代码库之前就被解决了。

### 8.7.3　上下文治理：从“手册”到“地图”

还记得我们在6.4.2节中提到的原则吗？`AGENTS.md`应该是“地图”而不是“手册”。随着项目推进，我们往`AGENTS.md`中加入的规则越来越多——编码规范、测试规范、架构约束、命名约定……上下文膨胀的问题也越来越明显。一份500行的`AGENTS.md`，不仅AI读起来吃力，关键的几条规则也很容易被忽略。

此时，我们可以采用渐进式披露策略对`AGENTS.md`进行重构：把编码细则、具体的API定义拆分到`docs/`目录下，而在`AGENTS.md`中只保留核心索引。重构后的内容大致如下。

``` 代码无行号1
## 编码规范务必遵守
生成代码的时候，必须参考:@docs/coding-guideline.md
　
## 测试规范也务必遵守
生成测试代码的时候，必须参考:@docs/test-guideline.md
　
## 阅读代码守则
不需要Glob代码仓库，可以直接访问 @docs/codebase-detail.md 获取代码仓库的完整文件列表。如果发现有不一致的地方，请及时更新
```

重构后的`AGENTS.md`变得极其简洁，只有几十行。它不再直接告诉AI所有规则——“方法不要超过50行”“命名要采用驼峰命名法”“异常要记录在日志中”……这些细节都已剥离至专门的文档中。`AGENTS.md`只做一件事：告诉AI“去哪里了解规则”。

这种做法的价值在于：当AI需要了解编码规范时，它会主动去读`coding-guideline.md`；当AI需要写测试时，它会主动去读`test-guideline.md`。平时，AI的上下文窗口不会被大量规则细节占据，它得以专注于当前任务。这显著降低了Token消耗，也让Agent的注意力可以聚焦在“写代码”而不是“读说明书”上。

这正是地图和手册的区别：手册试图把一切都塞给读者，地图只告诉读者方向和路径。在Harness工程中，`AGENTS.md`应该是一份地图，而不是一本越来越厚的手册。

## 8.8　迭代四：客户360°视图+外部系统集成

经过前序迭代，CRM系统已经具备了基础的客户管理、商机管理和标签筛选能力，Harness能力也日趋完善。但在金融B2C场景中，仅基于CRM系统内部的数据，还不足以形成客户的完整画像——我们需要与客户主数据中心（`customer-center`）深度集成，构建真正的“客户360°视图”。

单域治理只是起点，跨域协同才是我们要实现的目标。跨系统集成将直面AI原生开发的终极挑战：预设模型与现实数据的认知鸿沟、长程任务中的上下文熵增、软约束失效时的硬性拦截，以及外部契约的不可见性。本节将完整演示Harness工程如何跨越边界，切实提升AI生成代码的确定性、可靠性。

### 8.8.1　基于SDD的跨系统集成

迭代四的核心任务是实现客户360°视图功能，即与已有的`customer-center`进行深度集成。与之前不同，这次迭代涉及跨系统的数据对齐和契约设计，对SDD流程提出了更高的要求。

#### 1. 探索阶段

Agent在访问`customer-center`代码仓库后，其“认知”有所更新——它原本以为`customer-center`只提供基础字段，而实际上，这是一个拥有丰富客户数据的系统。通过人机交互，我们明确了数据对齐策略：字段重叠处以`customer-center`中的数据为准；行为数据来自CRM系统，金融数据来自`customer-center`；关联键改用身份证号，弃用自增ID。

#### 2. 提案阶段

Agent生成了设计方案，但初稿中拟采用`cc_id`作为关联键。笔者纠正为采用`id_number`（身份证号）作为关联键——因其跨系统稳定、业务语义明确。设计层面的调整建议在同一对话中完成。

#### 3. 实施阶段

在实施阶段，Agent执行`mvn test`时出现了错误：Domain层引用了App层的类，违反了COLA分层原则。我们在迭代二中配置的ArchUnit成功捕获了这一违规操作。Agent感知到错误后，自行做了修复，将引用的类移动到Domain层可访问的位置。另外，`Checkstyle`发现新增代码中的某个方法超过50行，Agent自动对其进行了拆分。

由此可见，Agent并没有100%遵从我们的软约束（方法不超过50行、遵循COLA分层原则），但硬约束成功地进行了拦截并做了反馈。这体现了我们在8.7节构建的“反馈闸门”的价值——让Agent能感知、能修复自己生成的错误代码。这也直观说明，硬约束的约束力强于软约束。

### 8.8.2　审视代码“草稿”：手动优化不可避免

至此，AI生成的代码还只能算是“草稿”。即便代码能运行，也通过了测试，但如果你就此打住，直接把代码合并上线，迟早会“踩坑”。为什么？因为AI生成的代码只是“草稿”——虽然解决了“能不能跑”的问题，但没有解决“好不好维护”的问题。

下面举一个真实的例子。

在设计阶段，笔者确定了一个简单的规则：调用`customer-center`失败时，重试3次，相邻两次重试的间隔时间分别为1秒、2秒、4秒。

AI的实现是这样的：创建一个延迟数组`{1000,2000,4000}`，写一个`for`循环，在循环里用`try…catch`包裹业务调用，捕获异常后`sleep`对应毫秒数，再单独写一个`sleepQuietly`方法来处理中断异常。这样一来，代码确实能运行，但读起来费劲，改起来更费劲。这就是典型的“能用，但不够好”。

然而我们心知肚明，更优雅的方案是Spring Retry，它提供了现成的重试方案，用注解声明，代码简洁得多。

``` 代码无行号1
@Retryable(
        value = {Exception.class}, // 指定需要重试的异常类型
        maxAttempts = 4,           // 最大尝试次数（包括第一次）
        backoff = @Backoff(
                delay = 1000,      // 初始延迟 1秒
                multiplier = 2,// 延迟倍数：1000, 2000, 4000
                maxDelay = 4000          // 最大延迟时间
        )
)
public void createOrSync(String name, String phone, String email, String idType, String idNumber) {
    doCreateOrSync(name, phone, email, idType, idNumber);
}
```

几行注解替代了几十行逻辑，而且更可靠、更易读、更易测试。为什么AI不直接采用最佳实践？因为AI的“潜意识”中存在固有倾向：尽快完成任务。它宛若一名急着下班的工程师——只要需求文档没有明示“必须用Spring Retry”，它就会选择自己能最快写出来的方案，而非最优方案。这不是AI的缺陷，而是其默认行为模式。人类工程师的职责，就是识别这些“能用，但不够好”的地方，然后进行打磨和优化。

所以一定要重视对AI生成代码的审视环节，测试通过了，不代表代码可以上线。你一定要打开代码看一眼：有没有重复逻辑可以抽取？有没有现成的“轮子”可以复用？有没有更好的设计模式？这些事AI不会主动去做，需要你来把关。人机协作的正确方式是：AI负责快速产出“草稿”，人类负责把“草稿”打磨成精品。

### 8.8.3　迭代Harness：提供外部信息

代码通过了本地所有集成测试，一切看起来都很完美。然而，当CRM系统与`customer-center`联调时，问题接踵而至——字段对不上、必填项遗漏、枚举值不匹配。根源其实很简单：`customer-center`的API信息（接口定义、字段含义、取值范围）不在CRM代码仓库里。Agent写代码的时候根本看不到这些细节，只能靠“猜”，猜错了自然会出问题。还记得第6章反复强调的一个原则吗？仓库是Agent的操作系统。一切Agent需要知道但不在仓库里的信息，对Agent来说就是不存在的。因此，解决方案也很直接：把外部系统依赖信息显式地补充到代码仓库中。

我们可以在`AGENTS.md`中添加以下内容。

``` 代码无行号1
## 外部系统依赖
本系统依赖客户主数据服务（customer-center），涉及系统集成，
务必参考其API：@docs/customer-center-api.yaml
```

同时，我们还需要把`customer-center`的OpenAPI规范文件`customer-``center-api.yaml`放到`docs/`目录下。自此，Agent在接手集成任务后，可以直接读取这份规范，精准掌握每个字段的类型、可选值，以及该字段是否必填。

有了完整的外部系统依赖信息，Agent处理集成任务就得心应手了。经过一轮交互，它顺利完成了集成任务。最终成果如图8-7所示：CRM系统的客户360°视图成功整合了`customer-center`的金融数据，呈现出完整的客户画像。

![](images/file35.jpg)

图8-7　CRM系统的客户360视图成功整合了`customer-center`的金融数据

这个案例揭示了一个容易被忽视的问题：Harness的约束对象不仅包括Agent的编码行为，还包括Agent对外部世界的认知。如果外部依赖是一个“黑盒”，Agent再聪明也难免犯错。把外部接口信息纳入代码仓库，本质上是在扩展Agent可观测的范围，让它能看到更多、理解得更准、犯错更少。

## 8.9　本章小结

回顾第8章，“绿地项目”经历了5次迭代，完整走过了Harness工程在真实业务场景中的落地之路。每次迭代中，我们不仅是在实现业务功能，更是在打磨Harness飞轮——通过沉淀新的套件（软约束或硬约束），逐步完善Harness能力。

通过这5次迭代，我们沉淀了以下5条经验。

经验一：迭代零决定代码质量的上限。项目框架是后续所有代码的“范本”。AI会“有样学样”——框架清晰，AI生成的代码就清晰；框架混乱，AI生成的代码就混乱。因此，首次迭代值得花时间把骨架搭好。

经验二：`AGENTS.md`是“地图”，不是“手册”。该文档最好保持在100行左右，只起索引作用，详细规范放在`docs/`目录下。宜采用渐进式披露的方式持续优化该文档。通用指令（如`mvn test`）不需要写进`AGENTS.md`，但项目特有的配置和约定必须写进去。

经验三：软约束先于硬约束，硬约束优于软约束。先用低成本的软约束（`AGENTS.md`指令）建立规范。当发现软约束失效频率攀升时，再将其升级为硬约束（`Checkstyle、ArchUnit、Gi``t` `Hooks`）。让机器执行确定性检查，而不要依赖AI的“自觉”。

经验四：AI生成的代码永远是“草稿”。即使有Harness加持，AI也仍然可能选择“能用，但不够好”的方案，而非最佳实践。人工审视和重构代码是必需环节，且重构过程中积累的经验应该沉淀为新的Harness套件，让AI不再犯同样的错。

经验五：外部依赖必须“资产化”。仓库是Agent的操作系统。`customer-center`的API信息不在仓库里，Agent就“看不见”。将接口契约、字段说明、错误码写入`AGENTS.md`或`docs/`，让Agent有据可循。

本章所述的5次迭代，展现了Harness飞轮从启动到加速的全过程。迭代零是“播种”，迭代一是“发芽”，迭代二是“生长”，迭代三是“加固”，迭代四是“扩展”——每一步都在为下一步积蓄势能。希望这些经验能帮助你在项目中少走弯路，更快地建立起属于自己的Harness体系。
