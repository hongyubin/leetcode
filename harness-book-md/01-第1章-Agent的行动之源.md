# 第一部分　Agent基础认知

# 第1章　Agent的行动之源

如果说传统AI是一本只会按目录回答问题的“问答手册”，那么Agent<sup>[1]</sup>则是一位能感知环境、自主决策并熟练使用工具的“数字员工”。它不再被动等待你的下一行提示词，而是主动理解你的架构意图，调用你定义的API，甚至在代码报错时展现出近乎直觉的自我反思与修正能力。

[1]　Agent指能感知并行动的广义实体（含规则脚本）；AI Agent特指以大模型为大脑，具备推理、规划与工具调用能力的智能体，是Agent在AI时代的高级形态。为了表述简洁，本书所提到的Agent均指AI Agent。

本章将带你打破对话框的“囚笼”，从最基础的Function Calling出发，逐步深入理解Agent的核心运作机制——Agent Loop与ReAct框架，最终引导你亲手构建一个具备读写文件与执行命令能力的简易版编程助手。

## 1.1　Agent：交互范式的质变

Agent是一种具备环境感知、自主规划与任务执行能力的智能系统。与基于固定规则的标准作业程序（Standard Operating Procedure，SOP）不同，传统自动化是逻辑预设的（如`if-then`条件分支），而Agent是目标驱动的，不再死守预设的步骤。

一个完整的Agent系统需构建以下支撑体系。

• **LLM：**相当于Agent的“大脑”，通过其强大的语义理解、推理与泛化能力，让Agent在动态环境下自主规划路径、调用工具并实时修正策略。

• **感知模块**：相当于Agent的“感官”，通过API、实时检索，与文件系统接入多维外部信息。

• **工具集**：相当于Agent的“四肢”，通过Function Calling与MCP，将逻辑影响力延伸至真实软件环境。

• **记忆模块**：相当于Agent的“经验库”，利用向量数据库或记忆流（Memory Stream）维护上下文连贯性，支撑长周期的决策规划。

## 1.2　Function Calling：AI连接现实世界的接口

简单来说，Function Calling并非让LLM直接运行代码，而是让LLM能够根据用户意图，结构化地选择工具并生成调用参数。它让LLM从“文本生成”走向“逻辑执行”。

### 1.2.1　Function Calling是Agent的灵魂

在没有Function Calling之前，AI只能在已有的训练数据中“脑补”答案（即大模型的“幻觉”）。通过该接口，我们实现了交互范式的升维。相较于传统API调用，Function Calling提供了更大的灵活性，两者的对比如表1-1所示。

表1-1　传统API调用与Function Calling的对比

<table style="width:99%;"><colgroup><col style="width: 33%" /><col style="width: 33%" /><col style="width: 33%" /></colgroup><tbody><tr class="header header"><th><p>维度</p></th><th><p>传统API调用</p></th><th><p>Function Calling</p></th></tr><tr class="odd odd"><td><p>执行逻辑</p></td><td><p>如<code>if-else</code>预设，流程僵化</p></td><td><p>根据上下文对话按需选择工具</p></td></tr><tr class="even even"><td><p>参数感知</p></td><td><p>依赖严格格式，正则解析困难</p></td><td><p>语义提取，能从模糊指令中提炼参数</p></td></tr><tr class="odd odd"><td><p>异常恢复</p></td><td><p>接口报错则程序崩溃</p></td><td><p>模型根据报错信息反思并修正参数重试</p></td></tr><tr class="even even"><td><p>扩展成本</p></td><td><p>每添加一个功能都要改主进程<br />
代码</p></td><td><p>仅需注册工具Schema，模型无缝接入</p></td></tr></tbody></table>

### 1.2.2　选择并配置你的“中央处理器”

构建Agent的第一步是选择一个在服从性与逻辑性之间取得平衡的大模型。目前，DeepSeek凭借其对工程逻辑的深度理解和极高的Token性价比，成为开发者构建Agent的首选。

我们需要在DeepSeek开放平台完成注册，并获取API密钥（API Key）。这将支撑我们完成前期的基础代码生成与简单的Agent任务。具体步骤如下。

（1）访问DeepSeek开放平台（platform.deepseek.com）。

（2）完成账号注册并进入控制台。

（3）在“API Keys”页面创建一个新的密钥，并妥善保存。

以下是“Hello World”程序，我们可以先通过简单的Python脚本验证环境是否就绪。注意，为了适应某些网络环境，我们使用了`httpx`库并暂时禁用了SSL证书验证。

``` 代码无行号1
import os
import httpx
from dotenv import load_dotenv
from openai import OpenAI
　
load_dotenv()
client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
    http_client=httpx.Client(verify=False) # 禁用SSL证书验证
                                           # （仅用于测试）
)
　
response = client.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role":"system", "content":"You are a helpful 
assistant"},
        {"role":"user", "content":"Hello"},
    ],
    max_tokens=1024,
    temperature=0.7,
    stream=False  # 关闭流式输出（逐步返回生成的文本），简化处理逻辑
)
　
```

``` 代码无行号1
print(response.choices[0].message.content)
　
```

注意，`DEEPSEEK_API_KEY`需放在当前目录下的.env文件中，请读者自行配置。运行脚本（输入指令`python deepseek.py`），如果看到如下输出，则说明已经可以正常调用大模型了。

``` 代码无行号1
Hello! How can I assist you today?
```

### 1.2.3　实战演练：赋予AI实时天气查询能力

如果没有Function Calling，那么当你问AI“北京今天天气怎么样？”时，它可能会回答训练数据中的旧信息。而有了Function Calling后，交互流程就会包含如下4个环节。

• **意图识别**：LLM判断出用户需要实时数据。

• **工具检索**：LLM从你提供的`tools`列表中找到`get_weather`函数。

• **参数映射**： LLM将“北京”映射为函数参数`{"city": "Bei jing"}`。

• **执行闭环**：外部系统运行函数，将结果传回，LLM润色后输出人类可读的回答。

实现该流程的代码示例如下。

``` 代码无行号1
import os
import json
import httpx
import requests
from dotenv import load_dotenv
from openai import OpenAI
　
load_dotenv()
　
client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
    http_client=httpx.Client(verify=False),
)
　
tools = [
    {
        "type":"function",
        "function":{
            "name":"get_weather",
            "description":"获取指定城市的天气信息",
            "parameters":{
                "type":"object",
                "properties":{
                    "city":{
```

``` 代码无行号1
                        "type":"string",
                        "description":"城市名称，支持中文或英文",
                    }
                },
                "required":["city"],
            },
        },
    }
]
　
　
def get_weather(city):
    url = f"https://wttr.in/{city}?format=3&lang=zh-cn"
    try:
        response = requests.get(url)
        response.raise_for_status()
        return response.text.strip()
    except Exception as e:
        return f"获取天气信息失败:{e}"
　
　
def run(messages):
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
```

``` 代码无行号1
        tools=tools,
        tool_choice="auto",
    )
　
    message = response.choices[0].message
　
    if message.tool_calls:
        tool_call = message.tool_calls[0]
        fn_name = tool_call.function.name
        fn_args = json.loads(tool_call.function.arguments)
　
        print(f"模型调用函数:{fn_name}({fn_args})")
　
        if fn_name == "get_weather":
            result = get_weather(**fn_args)
        else:
            result = f"未知函数:{fn_name}"
　
        messages.append(message)
        messages.append(
            {
                "role":"tool",
                "tool_call_id":tool_call.id,
                "content":result,
            }
```

``` 代码无行号1
        )
　
        final_response = client.chat.completions.create(
             model="deepseek-chat",
             messages=messages,
        )
        return final_response.choices[0].message.content
　
    return message.content
　
　
if __name__ == "__main__":
    messages = [
        {"role":"system", "content":"你是一个有用的助手，可以查询天气信息。"},
        {"role":"user", "content":"北京今天天气怎么样？"},
    ]
    answer = run(messages)
    print(answer)
```

运行上述代码，由于使用了Function Calling，我们可以获得北京实时的天气情况。LLM除了返回天气信息，还给出了出行建议，具体如下。

``` 代码无行号1
根据查询结果，北京今天的天气情况如下。
　
　
-**温度**：+15℃
-**天气状况**：晴朗
　
　
北京今天天气不错，温度适宜，适合外出活动。建议您根据个人体感适当增减衣物。
```

Function Calling赋予了Agent“伸手”的能力，但要让它在复杂任务中“走得稳、不迷路”，我们还需要Agent Loop。

## 1.3　Agent Loop：Agent的核心

在1.2.3节的示例中，Function Calling虽然可以访问工具，但只能进行一次对话。然而，现实中的任务很少像查询天气这样，一次调用就能完成。因此，我们需要引入Agent Loop，通过循环机制来处理复杂的用户任务。

Agent Loop（Agent循环）可以将复杂目标拆解为可追踪的执行步骤：每次完成动作后，会实时捕获工具返回的结果，让模型进行“反思”（Reflection），并据此动态调整后续路径。这种循环使Agent变成了“目标驱动型的执行引擎”。

Agent Loop是Agent（如CodeArts、Claude、Codex、OpenCode、OpenClaw等）必须具备的核心运作机制。

### 1.3.1　手搓计算器Agent：理解Agent Loop

下面让我们通过一个支持“乘法”与“除法”的计算器Agent示例，来一步步解释Agent Loop是如何运作的。其核心逻辑在于通过XML标签（如`<tool>`）来控制执行流。Agent Loop本质上是一个循环，其执行逻辑的伪代码如下。

``` 代码无行号1
while iteration < max_iterations:
    # 1. 发送包含历史记录的messages给LLM
    response = call_model(messages)
    
    # 2. 检查AI是否要求使用工具
    if tool_call := parse_tool(response):
        # 执行工具并获得观察值
        observation = execute(tool_call)
        # 将工具结果回传给历史记录，准备下一次循环
        messages.append({"role":"user", "content":
f"<observation>{observation}</observation>"})
    
    # 3. 检查是否有最终答案
    elif final_answer := parse_final(response):
        return final_answer
```

完整代码请参阅本书配套GitHub仓库中的源码`chapter1/calculator_agent.py`。Agent Loop的执行逻辑如图1-1所示。

![](images/file2.jpg)

图1-1　Agent Loop的执行逻辑

### 1.3.2　深度剖析Agent与LLM的交互模式

我们以算式123**×**45**÷**23为例，了解Agent经历的3次“意识觉醒”——每一次模型调用，都是一次从“无知”到“有知”的跃迁。

第一阶段：意图识别——“我需要先做什么？”

Agent接收到用户的指令后，并不急于给出一个可能错误的答案，而是首先进行意图识别。

当第一次调用模型时，Agent将包含System Prompt（系统提示词）和工具定义的上下文发送给LLM。Agent发送给LLM的内容如下。

``` 代码无行号1
[
    {
        "role":"system",
        "content":" 当用户问计算相关问题……<工具使用说明>"
    },
    {
        "role":"user",
        "content":"123*45/23"
    }
]
```

LLM的思维黑盒如下。

“用户输入了一个混合运算表达式。根据四则运算规则（先乘除后加减，从左至右），我必须优先处理最左侧的乘法部分。我不能直接算出最终结果，我需要调用`multiply`工具。”

LLM输出的决策是`<tool>multiply(123,45)</too``l>`。

第二阶段：环境反馈与状态衔接——“乘法已完成，接下来处理除法。”

在此阶段，Agent会在本地拦截`multiply`指令，运行Python函数计算出5535.0。紧接着，Agent将这一环境反馈作为新的用户消息，连同之前的对话历史，再次“回传”给LLM。

当第二次调用模型时，Agent发送给LLM的内容如下。

``` 代码无行号1
[
    {
        "role":"system",
         "content":" 当用户问计算相关问题……<工具使用说明>"
    },
    {
        "role":"user",
        "content":"123*45/23"
    },
    {
        "role":"assistant",
        "content":"<tool>multiply(123,45)</tool>"
    },
    {
        "role":"user",
        "content":"<tool_output>5535.0</tool_output>"
    }
]
```

LLM的思维黑盒如下。

“我回顾了一下历史记录。刚才我请求了乘法，现在系统告诉我结果是5535.0。很好，原算式123\*45/23现在简化为5535/23。为了得到最终答案，我需要进行下一步：除法运算。”

LLM输出的决策是`<tool>divide(5535,23)</too``l>`。

第三阶段：任务收敛与最终交付——“所有步骤都已完成，生成最终报告。”

随着`divide`指令的发出，Agent再次介入执行，得到结果240.652。当这个结果被送回LLM时，闭环即将完成。

当第三次调用模型时，Agent发送给LLM的内容如下。

``` 代码无行号1
[
    {
        "role":"system",
        "content":" 当用户问计算相关问题……<工具使用说明>"
    },
    {
        "role":"user",
        "content":"123*45/23"
    },
    {
        "role":"assistant",
        "content":"<tool>multiply(123,45)</tool>"
    },
    {
        "role":"user",
        "content":"<tool_output>5535.0</tool_output>"
    },
    {
        "role":"assistant",
        "content":"<tool>divide(5535.0,23)</tool>"
    },
    {
        "role":"user",
        "content":"<tool_output>240.652</tool_output>"
    }
```

``` 代码无行号1
]
```

LLM的思维黑盒如下。

“现在的上下文非常完整。乘法做了，除法也做了，最后的结果是240.652。我不再需要调用任何工具，任务链条已闭合。现在，我可以向用户汇报最终结果了。”

LLM输出的最终决策是`<final_result>240.652</final_resul``t>`。

通过这3次交互，Agent成功地将一个数学问题拆解为“思考—行动—观察”的循环。

LLM之所以识别到`<final_result>`就知道任务已经完成，是因为我们在System Prompt中使用了如下提示词，其中`<final_result>`明确标识了最终答案。

``` 代码无行号1
# 工具使用说明
tool_use = """      
    当用户询问计算相关话题时，若有必要可以使用工具，每个工具都是函数。
    使用工具的方式为输出 "<tool>使用工具指令</tool>"。
    使用工具后，你要等待回传结果 "<tool_output>工具回传的结果
</tool_output>"。
    最后，输出最终结果"<final_result>最终答案</final_result>"
　
    可用工具：
    multiply(a,b):返回 a 乘 b
    divide(a,b):返回 a 除以 b
    """
```

而Agent之所以知道如何结束任务，是因为我们在Agent Loop中编写了如下代码。通过搜索`<final_result>`，可以判断任务是否结束。

``` 代码无行号1
# 检查是否有最终结果
final_match = re.search(r'<final_result>([^<]*)</final_result>', assistant_content)
if final_match:
    final_answer = final_match.group(1).strip()
    print(f"\n最终答案:{final_answer}")
```

这虽然是一个简单的示例，却展示出了Agent与LLM的基本交互模式。本案例使用XML形式来标识工具调用，你也可以使用JSON形式。

本节中的案例揭示了一个事实：LLM没有任何“记忆”。每一次调用模型时，LLM看到的都是一个全新的上下文窗口。Agent维护这个窗口的完整性——确保每一次调用模型时，窗口中都涵盖了到目前为止发生的所有事情。

这种设计既有代价，又有收益。代价是每次都要重复发送历史对话，Token消耗呈线性增长；收益则是只要历史对话还在上下文窗口里，就能随时回溯之前的每一步操作。

## 1.4　ReAct：通用的任务处理框架

细心的读者可能已经发现，1.3节的计算器Agent中已经隐含着ReAct（Reasoning and Acting，先推理后行动）的基本范式，当LLM输出`<tool>multiply(123,45)</tool>`时，它完成了“思考”（识别出需要先算乘法）；当Agent返回`<tool_output>`后，LLM再次输出`<tool>divide(5535,23)</tool>`，这正是ReAct中“观察后重新思考”的体现。

然而，该实现仍缺失关键一环：我们从未让LLM显式输出思考过程。而ReAct框架的核心贡献就是将推理过程暴露出来，让Agent的决策可解释、可调试。

本节将正式介绍ReAct框架（以下简称ReAct），并在1.3节示例的基础上，将其真实的“思考”过程显式输出。

### 1.4.1　ReAct起源

ReAct的思想源自经典论文“ReAct: Synergizing Reasoning and Acting in Language Models”（Yao et al., 2022）。该论文指出，人类在解决复杂问题时，并非直接行动，而是在大脑中搭建一个“内心小剧场”（Inner Speech）进行推演。

想象一下你正在修理一台不熟悉的设备。

“屏幕不亮，但电源灯是亮的。可能是背光模组坏了。先拆开后盖，检查排线。排线没有松动。那可能是驱动板的问题，用万用表测一下电压。电压正常。难道是屏幕本身坏了？”

在这个过程中，你并非机械地执行“拆后盖→查排线→测电压”的固定步骤，而是在每一轮行动之后推理，根据观察结果动态调整下一步计划。这种“推理—行动—观察—再推理”的循环，正是人类解决复杂问题的核心机制。

ReAct的核心贡献是将这种“内心小剧场”显式引入LLM的推理过程。传统思维链（Chain-of-Thought，CoT）只进行推理，不与外部环境交互；传统仅行动模式（Act-Only）只执行动作，不进行显式推理。ReAct将两者结合，使LLM在生成推理轨迹的同时，通过调用工具与外部世界交互。

### 1.4.2　基于ReAct的结构化闭环

ReAct将Agent的思维过程从“文字创作”约束为标准化的逻辑循环。在该循环中，思考（Thought）、行动（Action）、观察（Observation）构成三位一体的逻辑链。

• **思考：深度思考。**Agent暂停执行，开始思考两个问题。

① 进度对齐：根据已有执行记录，当前进展到了哪一步？

② 差距分析：为了达成目标，最欠缺什么信息？

• **行动：精准执行。**这是Agent连接现实世界的唯一方式。基于思考结论，从工具箱中调用具体指令。行动必须满足两个要求。

① 确定性：必须是具体的、可参数化的命令（如`read_file`、`run_test`），严禁模糊意图。

② 最小化：倾向于执行“最小原子操作”，以便出错时快速回溯。

• **观察：环境反馈。**这是Agent的“数字触觉”，也是消除幻觉的关键。观察具有两重价值。

① 客观真实：反馈来自编译器报错、测试失败日志或文件系统的真实状态，而非模型推测。

② 输入转化：模型接收原始反馈后，将其转化为下一轮思考的关键变量。

三者形成闭环：思考决定行动，行动产生观察，观察驱动下一轮思考。这个循环持续进行，直至任务完成或人工中断。

### 1.4.3　案例解析：从“静态幻觉”到“动态求真”

为了直观理解ReAct的价值，我们用一个传统模型几乎无法完成的任务作对比：获取训练数据截止日期之后的最新信息。假设用户提出：“总结iPhone 16的3项核心技术革新。”在非ReAct模式和ReAct模式下，LLM将输出截然不同的结果。

#### 1．非ReAct模式：静态幻觉

在纯文本生成逻辑下，模型仅依赖内部权重（Internal Weight）进行预测。由于无法感知外部环境，模型为维持对话连贯性，会基于iPhone 14或iPhone 15的信息进行推测，从而产生如“搭载A17 Pro芯片”（实际为A18芯片）或“潜望式长焦全面普及”等的幻觉。其缺陷在于模型被困在知识的“时间胶囊”里，但它不知道自己“不知道”。

#### 2．ReAct模式：动态求真

开启ReAct模式后，Agent能将任务拆解为多轮实验。

（1）思考1（识别盲区）：用户需要最新机型信息，当前知识库存在时滞风险。决策：必须调用搜索工具获取一手资料。

（2）行动1（主动干预）：`Search`［＂`iPhone 16`官方发布会参数＂］。

（3）观察1（接收反馈）：获取关于“相机控制按键”和“A18芯片”的零散信息。

（4）思考2（评估缺口）：已知有新按键和新芯片，但“第三项”核心技术革新尚不明确（是屏幕刷新率还是电池？）。决策：避开二手新闻，直接深入阅读官方技术文档。

（5）行动2（精准深度读取）：`Read_Page`［＂`Apple`官网`iPhone` `16`详情页＂］。

（6）观察2（锁定事实）：确认基于生成式AI的“Apple Intelligence”是软硬件结合的重头戏。

（7）最终答案：基于上述观察结果，给出精准总结。

通过这个案例，我们可以清晰地看到：思考为行动提供方向，行动为推理提供依据，观察为认知提供反馈。三者构成的闭环使Agent能够在不确定的信息环境中持续挖掘真相，而不是在幻觉的泥潭中越陷越深。

## 1.5　Agent实战：从零开始构建一个简易版编程助手

本节将基于ReAct框架，使用Python从零开始构建一个具备读写本地文件与执行终端命令能力的简易版编程助手。

### 1.5.1　编写“宪法”：ReAct System Prompt

Agent的所有理智与行为边界，都源于其System Prompt。

为了让LLM摆脱纯文本生成的惯性，我们需要定义一套严格的XML协议，强制模型遵循“思考—行动—观察”的循环来输出。以下System Prompt声明了Agent的ReAct模式，以及Agent与LLM之间的通信协议。

``` 代码无行号1
react_system_prompt_template = """
你是一个具备文件操作能力的Coding Agent。请按以下流程解决问题。
1. <thought>：分析当前环境，复盘已完成的步骤，计划下一步。
2. <action>：从工具箱中选择工具并执行。格式：tool_name("arg1", "arg2")
3. <observation>：观察工具执行返回的真实结果。
4. <final_answer>：所有任务完成后，向用户提交最终结果。
　
可用工具：
${tool_list}
　
当前环境：
操作系统：${operating_system} | 目录：${working_directory}
目录下文件：${file_list}
"""
```

上述提示词构建了一个结构化的交互闭环。

• **强制思考**：要求模型在执行任何具体操作前，必须先进行逻辑推演。这不仅能有效减少幻觉，还能让开发者清晰地看到AI的决策路径，极大地提升了系统的透明度与可调试性。

• **标准化行动**：通过规定`tool_name``(``＂``ar``g``＂``)`的格式，将自然语言转化为机器可解析的指令，为后续Python代码解析并执行真实的系统命令奠定了基础。

• **环境感知**：在提示词中动态注入当前的操作系统、工作目录及文件列表，让Agent能根据真实的物理环境做出准确判断。

### 1.5.2　实现“核心调度器”：ReActAgent类

`ReActAgent`类是访问LLM并利用ReAct循环处理函数调用的类。其核心执行流程包含以下4个步骤。

（1）**初始化**：加载DeepSeek API等底层大模型服务。

（2）**渲染**：将当前目录下的真实文件列表动态注入提示词，让Agent具备环境感知能力。

（3）**循环**：实时监测LLM的输出，一旦检测到&lt;action&gt;标签，就利用Python内置函数getattr或函数映射机制执行本地工具。

（4）**解析**：精准处理多行字符串转义，确保模型写入的代码格式完全正确。

主程序的文件名是`simple_claude_agent.py`，它通过Python函数为Agent定义了以下本地工具。

• `read_file(path)`：使Agent具备读取现有代码库的能力。

• `write_to_file(path,content)`：使Agent具备编写文件（编码）的能力。

• `run_terminal_command(cmd)`：赋予Agent在Shell中运行代码、安装依赖的最高权限。

这些Function Calling核心功能的完整实现代码如下。

``` 代码无行号1
import os
　
import click
　
from react_agent import ReActAgent
　
　
def read_file(file_path):
    """用于读取文件内容"""
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()
　
　
def write_to_file(file_path, content):
    """将指定内容写入指定文件"""
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content.replace("\\n", "\n"))
    return "写入成功"
　
　
def run_terminal_command(command):
    """用于执行终端命令"""
    import subprocess
    run_result = subprocess.run(command, shell=True, capture_output=True, text=True)
    return "执行成功" if run_result.returncode == 0 else run_result.stderr
```

``` 代码无行号1
　
　
@click.command()
@click.argument('project_directory',
                type=click.Path(file_okay=False, dir_okay= True))
def main(project_directory):
    # 确保项目目录存在，如果不存在则创建
    if not os.path.exists(project_directory):
        os.makedirs(project_directory)
　
    project_dir = os.path.abspath(project_directory)
　
    tools = [read_file, write_to_file, run_terminal_ommand]
    agent = ReActAgent(tools=tools, model="deepseek-chat", project_directory= project_dir)
　
    task = input("请输入任务：")
　
    final_answer = agent.run(task)
　
    print(f"\n\n Final Answer：{final_answer}")
　
　
if __name__ == "__main__":
    main()
```

在这段代码中，我们不仅完成了工具的注册，还通过`click`库初始化了项目目录。

### 1.5.3　运行体验：让Agent写“贪吃蛇”游戏

接下来，我们通过命令行正式启动我们亲手打造的简易版编程助手，见证其从零生成一个完整的贪吃蛇游戏的过程。

首先，我们在终端启动Agent。

``` 代码无行号1
# 设置API密钥（如果还没设置）
export DEEPSEEK_API_KEY="your-api-key"
　
# 开启调试模式运行（可以看到每次请求的详细内容）
python simple_claude_agent.py ~/Desktop/code/temp/ --debug
```

紧接着，在控制界面输入任务指令。

``` 代码无行号1
请输入任务：写一个贪吃蛇游戏，使用HTML、CSS和JS实现，代码分别放在不同的文件中。
```

按“回车键”后，终端将清晰展示Agent的完整思考与执行链路。

``` 代码无行号1
思考:用户需要我写一个贪吃蛇游戏，包含三个独立文件。我需要先检查目录下是否已有相关文件，避免重复生成。
执行:run_terminal_command("ls")
观察:index.html  style.css  script.js
　
思考:发现已存在三个文件。我应该先读取它们，检查其是否已经完整实现了贪吃蛇游戏。
执行:read_file("/Users/xxx/Desktop/code/temp/index.html")
观察:<!DOCTYPE html>……（文件内容）
　
思考:index.html 已经包含了游戏结构。继续检查CSS和JS文件……
（略）
　
思考:所有三个文件都已存在且功能完整。无需重复生成。
最终答案：贪吃蛇游戏已经完整实现，用户可以使用方向键控制蛇的移动……
```

如果在空目录中运行，Agent执行`ls`发现目录为空后，会直接调用`write_to_file`依次生成`index.html`、`style.css`和`script.js`这3个文件。打开生成的`index.html`，即可在浏览器中运行完整的贪吃蛇游戏（见图1-2）。

值得注意的是，由于LLM生成的结果具有随机性，如果你多次运行该任务，会发现每次生成的页面风格，甚至代码实现细节都会有所不同。

![](images/file3.png)

图1-2　生成的贪吃蛇游戏

为了进一步验证Agent的智能程度，我们来进行一个有趣的对照实验。在贪吃蛇游戏的代码已经完整生成的情况下，我们在相同的目录下再次运行完全相同的任务指令。

传统的自动化脚本会无差别地覆盖已有的代码文件。然而，我们编写的Agent表现出了令人惊喜的“自我意识”，它默默进行了如下思考。

“用户要求创建贪吃蛇游戏。但在当前环境中，我感知到`script.js`已经存在。我需要先执行`read_file`检查它的功能是否完备，而不是盲目重写。”

这种不需要硬编码就能实现的动态逻辑判断，正是Agent独有的“柔性处理”能力。它不再是一个只会执行命令的机器，而是像一个经验丰富的程序员一样，先观察环境现状，再决定下一步动作。

该实验包含了编程助手的全部核心要素：通过`ls`命令感知环境（观察），判断文件是否存在（思考），以及决定是读取已有文件还是生成新文件（行动），然后执行读写操作，最终交付可运行的游戏。整个循环透明可见，每一轮的思考、行动、观察都被输出，这让Agent的行为不再是“黑盒魔法”，而是成为可追踪、可理解、可调试的工程过程。这正是ReAct的魅力所在。

## 1.6　本章小结

本章完成了一场从思维到实践的深度重构。

思考、行动、观察为Agent注入了一个动态的“内心小剧场”。这种将推理与行动紧密耦合的模式，已成为解决复杂工程问题、实现柔性决策的标准范式。

通过从零开始构建简易版编程助手，我们深刻体会到了传统编程与AI编程的本质区别。

• **传统编程（硬编码驱动）**：需要预定义所有可能的分支，用`if-else`逻辑去定义现实边界。

• **AI编程（目标驱动）**：只需赋予LLM清晰的目标、基础的信息与得力的工具，它便能在动态环境中自主感知、试错并自我修正，直至达成目标。

这种从“规定每一步怎么走”到“只需告知要去哪里”的范式跃迁，是Agent带给软件工程领域最激动人心的成果。接下来，我们将继续深入探索，看看如何让Agent拥有更强大的记忆能力并为其配备更精密的工具，使其能更轻松地攻克复杂业务难题。
