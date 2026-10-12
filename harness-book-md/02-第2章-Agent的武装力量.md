# 第2章　Agent的武装力量

LLM仅具备推理能力还不足以成为行动型的Agent。我们需要为其构建3套核心系统。

• **连接系统**——**MCP**：解决“如何与外部世界交互”的问题，实现工具即插即用。

• **本能系统**——**Agent** **Skills**<sup>[1]</sup>：解决“如何沉淀专业经验”的问题，实现模块化封装专业经验。

[1]　Agent Skills特指为Agent封装好的、可调用外部工具并遵循特定流程完成任务的“自动化技能包”。为了表述简洁，本书所提到的Skills均指Agent Skills。当提及具体的技能时，本书统一用Skill。

• **协作系统**——**SubAgent**：解决“如何处理复杂工程”的问题，通过分而治之破解上下文困境。

本章将从MCP入手，介绍如何通过Skills赋予Agent专家本能，并指挥SubAgent去攻克万行级的复杂代码工程。

## 2.1　MCP

回顾AI工程化的发展历程，MCP无疑是一个关键的转折点——它终结了早期AI应用中“胶水代码”泛滥的混乱局面，建立了一套通用的连接标准。接下来，本节将从MCP的概念入手，并通过一个完整的天气查询示例，带你深入理解MCP。

### 2.1.1　什么是MCP

MCP（Model Context Protocol，模型上下文协议）是由Anthropic于2024年11月推出的开源协议，旨在实现LLM与外部数据源、工具之间的标准化集成。通俗地说，MCP就像AI领域的“USB-C接口”。无论你使用哪种AI应用（如Claude、OpenCode、Cursor等），只要它支持MCP，就能“即插即用”地连接遵循MCP标准的外部数据源和工具。

MCP出现之前，AI应用与外部系统的连接处于混乱状态：连接Salesforce、GitHub、本地数据库均需各自定制代码。更棘手的是，每个AI应用（如Claude、ChatGPT、Cursor）都要为每个数据源重复开发类似的集成代码。这种集成困境导致开发成本呈爆炸式增长，同时维护困难、安全隐患丛生。

MCP正是为了解决这一困境而生的。它借鉴了现代软件工程中的“接口优先”理念，定义了一套完整的协议栈。

• **宿主（Host）**：Agent运行时的环境，负责发起请求、管理会话、执行安全策略。

• **客户端（Client）**：协议解析与路由层，负责将Agent的意图转换为标准化调用。

• **服务器（Server）**：外部系统或工具的协议适配器，用于暴露资源（Resource，数据/状态）、工具（Tool，可执行操作）、提示词（Prompt，模板化交互）三类核心抽象。

• **传输层（Transport）**：支持STDIO、HTTP+SSE等多种通道，适配本地部署与云端服务。

通过MCP，Agent无须关心数据库类型（无论是PostgreSQL还是MongoDB）或浏览器差异（无论是Chrome还是Firefox），只需向MCP 服务器查询可用的资源与工具，通过标准化的JSON-RPC风格通信进行能力协商，即可在统一的协议空间内完成交互。这种“协议即抽象”的设计，彻底解耦了模型能力与外部生态。

### 2.1.2　MCP实战：构建天气查询服务

为了直观理解MCP的运作机制，我们将1.2.3节中基于Function Calling实现的“实时天气查询”功能，改用MCP重新实现。在Harness体系中，这类能力被称为外部上下文感知。我们将构建一个MCP服务器，让Agent能够通过标准协议获取最新的外部状态，从而打破大模型训练数据的时滞限制。具体步骤如下。

#### 1. 环境准备

开发MCP服务器，推荐使用Python 3.10或更高版本。通过官方提供的MCP SDK和增强工具FastMCP，可大幅简化开发流程。

#### 2. 代码实现：构建天气MCP服务器

以下代码展示了如何利用FastMCP快速搭建一个基于stdio传输模式的本地天气服务。

``` 代码无行号1
from  mcp.server.fastmcp import FastMCP
import requests
　
# 一、创建FastMCP类
mcp = FastMCP("获取天气信息")
　
# 二、自定义工具（stdio模式）
@mcp.tool("get_weather")
def get_weather(city) -> str:
    """
    获取天气信息
　
    参数:
    city (str):城市名称
　
    返回:
    city_weather :当前城市的天气信息
    """
    url = f"https://wttr.in/{city}?format=3&lang=zh-cn"
    try:
        response = requests.get(url)
        response.raise_for_status()
        return response.text.strip()
    except Exception as e:
        return f"获取天气信息失败:{e}"
```

``` 代码无行号1
　
# 三、初始化MCP服务器
if __name__ == '__main__':
    # print
    print("MCP Server is running...")
    mcp.run(transport='stdio')
    print("MCP exist")
```

#### 3. 配置与连接：打通Agent的感知链

在OpenCode等支持MCP的客户端，我们需要在配置文件（如`opencode.json`）中注册该服务。配置内容如下（注意将配置中的路径替换为本地实际路径）。

``` 代码无行号1
  "mcp":{
    "weather":{
      "type":"local",
       "command":[
        "python",
        "/Users/frank/Desktop/code/HarnessEngineering/chapter2/mcp_weather_server.py"
      ],
      "enabled":true
    }
  }
```

配置完成后，重启客户端。在对话框中输入/，选择`/mcp`命令（见图2-1），即可看到`weather`服务已显示为“已连接”。这意味着Agent的子进程已经成功挂载Python脚本。

![](images/file4.jpg)

图2-1　在OpenCode中输入`/mcp`命令

配置完天气MCP客户端后，当我们在对话框中询问城市天气时，LLM能够理解意图，成功调用 MCP工具并返回实时天气信息（见图2-2）。

![](images/file5.png)

图2-2　在OpenCode中调用MCP工具

本案例旨在展示一种可复用的模式：定义工具→启动服务器→配置客户端→Agent自动发现。同样地，该模式也可用于接入编译器、监控系统、测试框架。

### 2.1.3　MCP的通信机制：父子进程模型

MCP的stdio本地运行模式本质上是一种受控的父子进程的进程间通信（Inter-Process Communication，IPC）。MCP客户端（父进程）根据配置启动MCP服务器（子进程），两者之间建立3条通信管道，具体如下。

• `stdin`：MCP客户端写入、MCP服务器读取，用于MCP客户端向MCP服务器发送请求。

• `stdout`：MCP服务器写入、MCP客户端读取，用于MCP服务器向MCP客户端返回响应。

• `stderr`：MCP服务器专用的日志输出通道，不会干扰正常的MCP消息流。

该架构既保证了服务隔离（子进程崩溃不会拖垮父进程），又实现了高效通信（纯文本流式传输，无序列化开销）。

为了深入理解MCP，可通过打印通信内容进行观察。直接在原MCP服务器代码中添加打印语句会污染用于数据传输的`stdout`通道，解决方案是在原MCP服务器外部包装一个拦截脚本`mcp_logger.py`。该脚本充当“中间人”，一边转发消息，一边把消息内容打印到控制台。

修改`opencode.json`中的配置，让原MCP服务器脚本作为`mcp_logger.py`的参数，具体如下。

``` 代码无行号1
  "mcp":{
    "weather":{
      "type":"local",
       "command":[
        "python",
        "/Users/frank/Desktop/code/HarnessEngineering/chapter2/mcp_logger.py",
        "python",
        "/Users/frank/Desktop/code/HarnessEngineering/chapter2/mcp_weather_server.py"
      ],
      "enabled":true
    }
  }
```

完整代码详见本书配套GitHub仓库的chapter2目录。

启动后的通信流程如下：MCP客户端发送JSON-RPC请求→`mcp_logger.py`拦截并打印请求内容→转发给`mcp_weather_server.py`→MCP服务器处理并返回响应→`mcp_logger.py`拦截并打印响应内容→转发回MCP客户端。

通过观察打印的日志，可以清晰地看到MCP的每一次握手、每一个工具调用、每一条错误信息。这是理解MCP工作原理最直观的方式。

### 2.1.4　通过日志解析MCP

通过拦截通信日志，我们可以清晰地看到MCP通信的完整生命周期。这并非简单的数据传输，而是一套严谨的“三次握手”流程，分为初始化、发现、执行3个阶段。MCP客户端与MCP服务器交互全景如图2-3所示。

#### 1. 第一阶段：初始化

这是连接建立的第一步，核心在于确定双方的“沟通语言”与“能力边界”，通过MCP客户端和MCP服务器之间的三次握手实现。

![](images/file6.jpg)

图2-3　MCP客户端和MCP服务器交互全景

（1）MCP客户端→MCP服务器：发送`initialize`请求，声明协议版本及MCP客户端能力。

（2）MCP服务器→MCP客户端：响应`initialize`，确认协议版本，并声明自身能力（如是否支持工具调用、资源列表等）。

（3）MCP客户端→MCP服务器：发送`initialized`通知，标志着连接正式激活。

#### 2. 第二阶段：发现

连接建立后，MCP客户端需要全面掌握MCP服务器的具体能力，包括工具枚举和资源枚举能力。

（1）工具枚举：MCP客户端调用`tools/list`，MCP服务器返回所有可用工具的详细`Schema`（如`get_weather`及其参数定义）列表。

（2）资源枚举：MCP客户端调用`prompts/list`或`resources/list`，MCP服务器返回可用的数据源或预设的提示词。

#### 3. 第三阶段：执行

这是最活跃的阶段，涉及LLM的深度推理与现实世界的真实交互，其工作流程包含以下4个步骤。

（1）意图产生：LLM根据用户需求，决定调用特定工具（如`get_weath``er`）。

（2）工具调用：MCP客户端发送`tools/call`请求，携带参数（如`{``＂city＂:＂`上海`＂``}`）。

（3）物理操作：MCP服务器执行代码，调用外部API获取真实数据。

（4）结果反馈：MCP服务器将结果封装回传，MCP客户端将其注入LLM上下文，生成最终的自然语言回复。

以天气查询为例，一个完整的MCP交互涉及用户、LLM、MCP客户端、MCP服务器以及外部API这5个角色。

MCP通信的生命周期设计遵循了“先协议，再发现，后执行”的原则。这与USB设备的“枚举、配置、传输”三阶段如出一辙。这种分层设计保证了协议的可扩展性和互操作性，是MCP能够成为Agent工具集成标准的基础。

## 2.2　Skills：让Agent拥有“专业本能”

在早期的Agent实践中，领域知识通常以提示词片段的形式硬编码在系统指令中，例如输入“你是财务专家，请按照以下步骤核对发票：第一步检查发票号码是否连续，第二步验证税额计算是否正确，第三步确认收款账户是否在白名单中……”

这种方式的脆弱性显而易见，具体如下。

• **难以维护**：修改一个步骤需要重新调试整个提示词。

• **无法复用**：同样的逻辑要在多个项目中重复编写。

• **上下文膨胀**：叠加三个专业领域的提示词就能轻易“撑爆”上下文窗口，导致溢出。

• **逻辑与幻觉边界模糊**：复杂的条件分支极易使模型产生幻觉。

Skills正是为解决这些问题而设计的。

### 2.2.1　什么是Skills

Skill是一个包含`SKILL.md`核心说明文件及相关脚本、模板、资源的文件夹。其核心设计哲学可以概括为：让Agent像人类专家一样，拥有随时查阅专业手册并调用配套工具的能力。

我们先以Anthropic的PDF Skill为例，介绍Skills规范。首先，PDF Skill的目录结构要满足如下形式。

``` 代码无行号1
  .claude/
  ├── skills/
  │   └── pdf/
  │       ├── SKILL.md
  │       ├── forms.md
  │       └── scripts/
  │           ├── check_fillable_fields.py
  │           ├── convert_pdf_to_images.py
  │           ├── extract_form_field_info.py
  │           ├── fill_fillable_fields.py
  │           └── fill_pdf_form_with_annotations.py
```

`.claude/skills/`是Anthropic的默认路径。由于Claude Code具有先发优势，OpenCode、Cursor等主流Agent工具都兼容这一约定。这意味着你为一个工具编写的Skill可以直接迁移到其他工具。

其次，需要定义`SKILL.md`文件。该文件采用Markdown格式，由两部分组成，第一部分是YAML头元数据信息，示例如下。

``` 代码无行号1
---
name:pdf
description:Comprehensive PDF manipulation toolkit for extracting text and tables, creating new PDFs, merging/splitting documents, and handling forms. Use this skill whenever you need to fill in a PDF form or programmatically process PDF documents.
---
```

Agent启动时仅加载`name`和`description`这两行元数据，而非加载整个文件，从而让Agent能够知道上百个Skill的存在，而不会导致“撑爆”上下文窗口。第二部分是正文，位于YAML头元数据下方，用于阐述PDF操作规范。部分内容如下（完整代码请参考Anthropic的官方仓库）。

``` 代码无行号1
# PDF Processing Guide
　
## Overview
　
This guide covers essential PDF processing operations using Python libraries and command-line tools. For advanced features, JavaScript libraries, and detailed examples, see reference.md. If you need to fill out a PDF form, read forms.md and follow its instructions.
　
## Python Libraries
　
### pypdf - Basic Operations
　
#### Merge PDFs
　
from pypdf import PdfWriter, PdfReader
　
writer = PdfWriter()
for pdf_file in ["doc1.pdf", "doc2.pdf", "doc3.pdf"]:
    reader = PdfReader(pdf_file)
    for page in reader.pages:
        writer.add_page(page)
　
with open("merged.pdf", "wb") as output:
    writer.write(output)
　
# 省略其他内容
```

Skill本质上是把专家的经验打包成一个文件夹。Agent不需要记住所有专业知识，只需要知道“当遇到PDF问题时去翻阅PDF Skill的手册”即可。这种设计使Agent的能力可以无限扩展——每新增一个Skill，Agent就多一项专业技能，且不会让它的“大脑”（上下文窗口）不堪重负。例如，填写PDF表单时，LLM会进一步读取更多内容，并调用`extract_form_field_info.py`和`fill_fillable_fields.py`等脚本完成PDF表单填写。

### 2.2.2　渐进式披露

2.2.1节中仅加载元数据信息的方式称为渐进式披露（progressive disclosure），这是解决“上下文危机”的关键创新。如果没有Skills，将多个专业领域的操作指南全部塞入System Prompt会导致上下文窗口“爆炸”。例如，同时加载PDF处理、图像识别、自然语言分析这3个领域的详细手册，Token消耗将不可控，LLM也会因信息过载而降低推理质量。

Skills通过3层加载机制有效地解决了这一问题。

• **第一层**——**发现Skill**：会话启动时，Agent只加载所有可用Skill的`name`和`description`（通常在几十到几百个Token内）。这相当于在Agent的认知中建立一个“技能目录”，让它知道哪些技能可用，但不涉及具体操作细节。

• **第二层**——**理解技能**：当用户提出任务后，Agent判断需要调用某个Skill，因而加载该Skill的完整`SKILL.md`文件。例如，用户要求“从这个PDF中提取所有表格，并统计每个表格的行数和列数”，Agent识别并匹配PDF Skill，加载其完整指南（可能需要数千Token），获取详细的操作方法论，包括如何定位PDF中的表格对象、解析表格结构、处理跨页表格等。

• **第三层**——**按需加载资源**：在执行某个Skill的过程中，如果需要额外的资源（如脚本、模板、参考文档），Agent将按需加载这些资料。例如，PDF Skill可能需要加载一个提取表格的Python脚本模板、一个处理加密PDF的解密工具，以及一个针对扫描件PDF的OCR配置模板。

这种渐进式加载机制极大地提升了上下文使用效率。

从工程实现角度看，Skill的封装遵循“从提示词到Skill”的演进路径。初期，开发者可能通过自然语言在对话中指导Agent完成某个专业任务。例如“帮我从这个PDF中提取第3页到第10页的内容，转成Markdown格式，保留原有的标题层级和表格结构，图片单独保存到images文件夹”。当这套指令被反复使用且验证有效后，就可以将其固化为一个Skill。

固化的过程如下：提取指令中的通用模式，编写`SKILL.md`文件（包含元数据、触发条件、执行步骤、输出规范），必要时添加辅助脚本（如调用`PyPDF2`、`pdfplumber`、`pymupdf`等PDF处理库的Python脚本），以及提供示例模板。Skill创建完成后，Agent就可以在任何相关场景中通过名称调用它——用户只需说“使用PDF Skill处理这个合同文件”，而无须重复解释提取范围、输出格式、图片处理方式等细节。

这种“从对话到自动化”的转变是Agent能力演进的关键。Skills不仅是知识的封装，更是经验沉淀与能力复用的载体。

### 2.2.3　实现带有Skills功能的Agent

与MCP类似，Skills也是Anthropic制定的规范，但并不强制绑定Claude Code。只要遵循Skills规范（完整内容请查阅官方网站），其核心内容会变得非常简洁，关键在于定义Skills的文件结构与发现机制。基于此，要实现一个支持Skills功能的Agent并非难事。

首先，Agent需要具备发现Skills的能力。在Claude Code中，Claude会自动扫描以下两个目录，把里面的`skills`文件夹加载进来。

• **全局Skills**：`~/.claude/skil``ls/`。

• **项目Skills**：`.claude/skil``ls/`。

如果自行实现Agent，那么主目录不一定是`.claude/`，主目录可以任意命名。不过，由于Anthropic的规范已被广泛采用，很多Agent工具（如OpenCode）都会兼容`.claude`这一路径。

其次，需要从`SKILL.md`读取元数据信息。以下代码展示了获取元数据信息的方法。

``` 代码无行号1
function parseMetadata(skillPath):
content = readFile(skillPath + "/SKILL.md")
frontmatter = extractYAMLFrontmatter(content)
　
return {
    name:frontmatter.name,
    description:frontmatter.description,
    path:skillPath
}
```

最后，Agent需要根据任务需求，通过渐进式披露，按需加载相关文档或者脚本引用，以丰富LLM的上下文，使其具备完成用户任务所需的能力。需要注意的是，Skills调用结束后应及时清理上下文。例如，完成PDF表单填写任务后，`forms.md`的内容就可以从上下文中释放，从而保证上下文简洁。

### 2.2.4　编写高质量Skills的实战心法

一个Skill的“好坏”，直接决定Agent能否正确、高效地使用它。一个优秀的Skill不仅要包含完整的技术内容，更要能被Agent精准发现、正确理解、高效执行。以下是经过实战检验的4条心法。

• **单一职责原则：**“原子化”是精准的前提。不要试图打造“全能工具箱”。将代码质量审计与自动化部署强行揉合在一个Skill中，会导致`SKILL.md`篇幅过大，不仅挤占上下文，还会让Agent在决策时左右为难。相反，原子化的Skill（如`eslint-checker`、`deploy-pilot`）像乐高积木一样，更容易被Agent精准选中。

• **描述即触发器：**决定一个Skill的“生死”。`description`字段的质量直接决定该Skill能否被正确调用。避免使用“帮助处理项目”这种模糊的描述，应使用“当用户需要审查ReAct代码或检查ESLint错误时使用”这样包含具体触发词的描述。要把`description`看作搜索引擎的关键词，而非通用的功能介绍。

• **示例驱动：**提供思维模板。在`examples.md`或`SKILL.md`中提供“输入—思考—输出”的完整案例（即少样本提示），是让Agent快速掌握Skill的最短路径。明确的示例能消除歧义，让Agent模仿你的思维模式进行推理。

• **负向约束：**划定“禁飞区”。明确告诉Agent不要在哪些场景下使用某个Skill。例如，“不要在处理Python后端代码时加载这个Skill”。有时候，告诉Agent“不做什么”比告诉它“做什么”更能减少幻觉和误操作。

一个Skill本质上是对专业技能的模块化封装。但如果要实现更高级的上下文管理（如严格的上下文隔离、自动化的上下文清理），仅靠Skills本身是不够的。当面对跨越前后端、数据库与中间件的大型任务时，单智能体的上下文窗口依然会面临崩溃压力。灵活使用SubAgent进行多智能体协同，将复杂任务拆解给不同的专家角色，是我们进阶路上必须掌握的技能。

## 2.3　SubAgent与多智能体协同：分治法的AI实践

当一个Agent需要同时处理多个不同性质的任务时，不同任务的上下文会相互干扰，导致“上下文污染”。例如，安全检查的记录可能被性能分析的上下文覆盖，代码审查的规范可能与架构设计的约束产生冲突。那么，任务执行完毕后遗留的上下文又该如何清理？

单智能体难以回答这些问题。SubAgent（子智能体）与多智能体协同架构，正是为破解这一困局而生的。

该方法源于计算机科学中的经典方法论——分治法（Divide and Conquer）。其核心思路是：将复杂任务拆解为多个相对独立的子任务，交由专门的SubAgent在隔离的上下文中独立处理，最后将精炼后的结果汇总输出，由此实现三重收益。

• **上下文隔离**：每个SubAgent独立加载知识，互不干扰。

• **专注度提升**：每个SubAgent只承担单一职责，发挥专家级能力。

• **并行效率**：无依赖的子任务可并行执行。

SubAgent本质上是分治法在AI领域的工程化落地。它将一个“全能但角色混乱”的单智能体拆解为一支“各司其职、协同作战”的专家团队。

### 2.3.1　单智能体难以应对复杂任务

处理简单任务时，单智能体尚能游刃有余。但当任务升级为“千万行级工业代码的全面审查”时，单智能体会迅速触及物理与认知的双重天花板。此类任务需要同时满足6个维度的严苛标准，这6个维度分别是代码风格、逻辑正确性、安全漏洞、性能基准、依赖冲突以及文档合规。如果强令单智能体独自支撑，将会陷入以下三重灾难性的困境。

#### 1. 困境一：上下文污染

Agent需要同时加载代码变更、编码规范文档、安全检查清单、性能基准数据、依赖图谱等内容，这些内容相互挤占有限的上下文窗口。Agent可能在专注于安全分析时忽略性能影响，或者在分析深层逻辑时遗忘顶层架构约束。研究发现，当上下文窗口利用率超过70%时，LLM的信息召回准确率会显著下降。

#### 2. 困境二：角色混乱

若单个System Prompt中叠加多重人设要求（如“你有多重身份，你同时担任严格的审计员、性能优化专家、架构师和文档工程师”），则LLM容易陷入“角色混淆”。例如，安全审查模式要求风险零容忍，而性能优化模式要求权衡取舍，这两种思维模式难以在同一推理路径中无缝切换。其结果往往是输出质量下降。

#### 3. 困境三：串行效率低下

如果Agent按顺序执行各项分析——安全扫描（40s）→性能评估（30s）→代码风格检查（15s）→依赖分析（25s），则总耗时为110s。若改为并行执行，则总耗时为40秒。对于千万行级代码，完整多维度分析在串行模式下可能耗时数分钟乃至更久，这会给用户带来不好的体验。

### 2.3.2　SubAgent架构：首席架构师+领域专家

在实践中，最成熟的多智能体模式是“首席架构师（Supervisor）+领域专家（SubAgent）”的层级架构，也称为“俄罗斯套娃”模式。如图2-4所示，该架构借鉴了人类社会的分工逻辑：首席架构师负责意图识别与任务拆解、依赖解析与执行规划、语义要素校验、结果汇总与用户交互等，各领域专家专注于执行具体的子任务。

![](images/file7.jpg)

图2-4　首席架构师与领域专家协作过程

下面详细介绍首席架构师承担的职责。

• **意图识别与任务拆解**：分析用户输入的复杂需求，将其转化为结构化的子任务列表。在企业级实现中，这一环节通常引入能力卡片（Capability Card）机制——每个SubAgent将其能力描述、输入输出`Schema`、所需语义要素交给Supervisor。Supervisor根据这些能力卡片动态判断任务拆分方式，而非依赖硬编码规则。

• **依赖解析与执行规划**：识别子任务之间的依赖关系，规划执行顺序（串行、并行或混合）。例如，部署代码依赖于构建产物和配置环境，这两个前置任务可以并行执行，但部署代码必须等待前置任务完成。在复杂场景中，这种依赖关系可以建模为有向无环图（Directed Acyclic Graph，DAG），由Supervisor进行拓扑排序和并发调度。

• **语义要素校验**：在将任务下发给SubAgent之前，验证用户的输入是否包含SubAgent所需的必要信息（如时间范围、目标环境、输入文件路径）。如果信息缺失，那么Supervisor会直接向用户询问并要求其补充，避免无效的SubAgent调用。这种前置校验机制避免了无效路由和资源浪费。

• **结果汇总与用户交互**：收集各SubAgent的执行结果，并将其整合和精练，最终以用户友好的格式输出。Supervisor还会标注子任务的成功、失败情况以及需要补充的信息，形成完整的任务报告。

所有SubAgent各司其职，分别拥有独立的System Prompt、工具集、模型选型，甚至独立的权限边界。以下配置示例分别对应安全漏洞专家SubAgent、测试执行工程师SubAgent、性能分析师SubAgent。

``` 代码无行号1
subagents_config = {
    'security-auditor':{
        'description':'安全漏洞专家，专注于SQL注入、XSS、权限绕过检测',
        'prompt':'你是一名严谨的安全审计员，只关注安全问题，不作功能或性能评价',
        'tools':['read_file', 'grep'], # 只读工具，不允许修改代码
        'model':'claude-3.5-sonnet' # 使用最强模型进行深度分析
    },
    'test-runner':{
        'description':'测试执行工程师，运行测试套件并报告结果',
        'prompt':'你是QA工程师，任务是运行测试、分析失败日志、报告通过率',
        'tools':['bash', 'read_file'], # 允许执行命令
        'model':'claude-3-haiku'     # 使用快速模型执行任务
    },
    'performance-analyst':{
        'description':'性能分析师，评估代码变更对延迟和吞吐量的影响',
        'prompt':'你是性能分析专家，关注CPU、内存、I/O指标',
        'tools':['read_file', 'run_benchmark'],
        'model':'claude-3.5-sonnet'
    }
}
```

### 2.3.3　SubAgent架构的核心优势

SubAgent架构绝非简单的任务拆分，而是一套经过工业级验证的分布式Agent协作模式。它通过为每个SubAgent提供独立的上下文、专属的模型选择、细粒度的权限控制，从根本上解决了单智能体面临的三重困境。以下是SubAgent架构的五大核心优势。

• **上下文隔离**：每个SubAgent运行在独立的上下文中。安全漏洞专家SubAgent可以加载OWASP Top 10检查清单、常见漏洞模式库等大量安全知识，而不会“污染”性能分析师的上下文。SubAgent完成任务后，只向Supervisor返回精炼摘要（如“发现3个SQL注入漏洞，严重等级：高”），而不是返回原始的数千行日志，从而大幅降低Supervisor的上下文负担，使其能够处理更长程、更复杂的任务。

• **专业化调优**：不同的SubAgent可以选择不同的基座模型。安全漏洞专家SubAgent需要深度推理能力，适合使用Claude-3.5-Sonnet这类高性能模型；测试执行工程师SubAgent执行的多为确定性操作，使用Claude-3-Haiku即可满足需求，成本更低、延迟更小。这种策略在保证质量的同时优化了性能，节省了成本。

• **独立权限控制**：安全漏洞专家SubAgent仅具备只读权限，无法修改代码；测试执行工程师SubAgent可以运行`bash`命令，但仅限于测试环境；性能分析师SubAgent拥有生产环境的操作权限，但每次调用都需要额外的人工审批。这种权限最小化原则显著降低了误操作的次数并缩小了恶意攻击的损失半径。

• **并行执行与效率提升**：当子任务之间没有依赖关系时，Supervisor可以并行调用多个SubAgent。例如，在代码审查场景中，安全扫描、性能分析、风格检查可以同时进行，总耗时等于最慢的单项任务执行时间，而非各项任务执行时间之和。在实际测试中，这种并行调度能将万行级代码的审查时间从数分钟压缩到30秒以内。

• **动态注册与热插拔**：在成熟的工程实践中，Supervisor支持SubAgent的动态注册——通过YAML配置文件即可增、删、改SubAgent，而无须重启系统或修改核心代码。这使得平台具有极高的可扩展性，新的专业能力可以随时接入而不会影响已有工作流。

SubAgent架构的最佳适用场景包括：任务具有开放性（无预设流程）、已有可复用的专业Agent，以及允许探索式执行（多个Agent尝试不同路径，只要有一个成功即可）。

不适用的场景包括：需要稳定成功率（如合规审查）、流程具有强层级依赖，或时间敏感不允许重试。这提醒我们，SubAgent架构并非万能灵药，需要根据任务特性审慎选择。

## 2.4　本章小结

如表2-1所示，MCP、Skills和SubAgent这三个能力层相互配合，可实现Agent从个体智能向群体智能的完整进化。

表2-1　Agent三大能力层

|          |                        |                            |              |
|----------|------------------------|----------------------------|--------------|
| 能力层   | 核心机制               | 解决的核心问题             | 类比         |
| MCP      | 协议标准化（JSON-RPC） | 工具集成的碎片化           | USB-C接口    |
| Skills   | 渐进式披露（三层加载） | 专业知识的上下文管理       | 职业技能证书 |
| SubAgent | 分治+上下文隔离        | 复杂任务的协同与上下文污染 | 团队协作     |

Agent是Harness工程的基石，MCP、Skills、SubAgent在Harness工程中具有不可替代的作用。

• **MCP**：提供Harness自动化反馈通道——Agent通过MCP稳定连接到编译器、调试器、监控系统，建立运行与观测的闭环。

• **Skills**：承载专业评判逻辑——代码质量评估、性能分析、安全审查等能力能以Skills的形式沉淀为可复用资产。

• **SubAgent：**驱动持续进化——不同SubAgent分别扮演“出题人”“解题人”“裁判员”的角色，在Harness工程中驱动各项能力螺旋提升。

在正式学习Harness工程之前，我们还需要掌握Coding Agent（OpenCode）。
