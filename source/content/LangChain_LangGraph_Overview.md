---
title: "LangGraph Overview"
title_zh: "LangGraph 概览"
authors: LangChain
venue: "LangChain Docs"
kind: blog
tags: 框架, 编排, LangGraph, 智能体, 持久化执行
summary: LangGraph 是面向长时间运行、有状态智能体的低层编排框架与运行时,支持持久化执行、流式传输与人在回路,但不规定提示词或智能体架构。
---

## 导读

本文译自 LangChain 官方文档站的「LangGraph overview」概览页。页面把 LangGraph 定位为面向长时间运行、有状态智能体的低层(low-level)编排框架(orchestration framework)与运行时(runtime):工作流被定义为由共享状态、节点(node)与边(edge)组成的图(graph),同一张图里可混用确定性步骤与由 LLM 驱动的步骤。原文同时划出边界:LangGraph 只聚焦持久化执行(durable execution)、流式传输(streaming)、人在回路(human-in-the-loop)等编排能力,不规定提示词或智能体架构;若首先想要一个更高层的智能体循环,官方建议改用 Deep Agents 或 LangChain 的 agents。

在课程第五讲「框架与编排」专题中,这份读本与 DSPy、AutoGen 等同属框架一类:文中一方面梳理了 LangChain 各产品的分工——Deep Agents 是建于 LangGraph 之上的脚手架(agent harness),LangChain 提供模型、工具与智能体循环的抽象和集成,LangSmith 承担追踪、评估、提示词与部署;另一方面给出安装方式、最小图示例与核心能力清单,便于对照理解编排型框架能做什么、不做什么。

## 全文中译

*(LangChain 官方文档 · LangGraph overview)*

### LangGraph 概览

> 面向长时间运行、有状态智能体的低层编排框架与运行时

LangGraph 是一个面向长时间运行(long-running)、有状态(stateful)智能体的低层(low-level)编排框架(orchestration framework)与运行时。你把工作流定义为由共享状态、节点(node)与边(edge)组成的图(graph),并可以在同一张图中混用确定性步骤与由 LLM 驱动的步骤。

LangGraph 聚焦于编排能力,例如[持久化执行(durable execution)](https://docs.langchain.com/oss/python/langgraph/persistence.md)、[流式传输(streaming)](https://docs.langchain.com/oss/python/langgraph/streaming.md)与[人在回路(human-in-the-loop)](https://docs.langchain.com/oss/python/langgraph/interrupts.md)。它不规定提示词或智能体架构。

在开始之前,先学习智能体用到的构建块,尤其是[模型](https://docs.langchain.com/oss/python/langchain/models.md)与[工具](https://docs.langchain.com/oss/python/langchain/tools.md)。文档示例经常用 [LangChain](https://docs.langchain.com/oss/python/langchain/overview.md) 来做这类集成,但 LangGraph 并不要求使用 LangChain。

如果你首先想要一个更高层的智能体循环,可以使用 [Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview.md) 或 LangChain 的 [agents](https://docs.langchain.com/oss/python/langchain/agents.md)。当你需要对状态与控制流做显式控制时,则使用 LangGraph。

**LangChain 各产品如何协作**

* [Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview.md) 是一个[脚手架(agent harness)](https://docs.langchain.com/oss/python/concepts/products.md#agent-harnesses-like-the-deep-agents-sdk):在 LangGraph 之上提供规划、子智能体、文件系统工具与上下文管理。
* [LangChain](https://docs.langchain.com/oss/python/langchain/overview.md) 是智能体框架:为模型、工具与智能体循环提供抽象与集成。
* [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview.md) 是编排运行时:持久化执行、流式传输、人在回路与持久化。
* [LangSmith](https://docs.langchain.com/langsmith/observability.md) 是跨框架提供追踪、评估、提示词与部署的平台。
* [LangSmith Engine](https://docs.langchain.com/langsmith/engine.md) 检测 LangGraph 智能体轨迹(trace)中的问题并提出修复建议。你可以在 Engine 标签页中用建议的修复发起拉取请求(pull request)。
* [LangSmith Fleet](https://docs.langchain.com/langsmith/fleet/index.md) 是面向模板、集成与常规自动化的无代码智能体构建器。

关于开源技术栈的对比,参见[框架、运行时与脚手架](https://docs.langchain.com/oss/python/concepts/products.md)。

> [!TIP]
>
> [`langchain-build-agent`](https://github.com/langchain-ai/langchain-skills/tree/main/skills/langchain-build-agent) 技能可以帮助你的编码智能体在 Deep Agents、LangGraph 与 LangChain 之间做选择,并使用它们当前的 API。安装方式参见 [LangSmith 技能](https://docs.langchain.com/langsmith/skills.md)。

### 安装 *(译注:原文标题前带有一个导出残留的空格实体,原文如此)*

```bash
pip install -U langgraph
```

*(译注:原文各代码块的语言标记行带有文档站点导出残留的主题配置串,此处略去;代码内容未作改动)*

```bash
uv add langgraph
```

创建一个最小的图:

```python
from langgraph.graph import StateGraph, MessagesState, START, END

def mock_llm(state: MessagesState):
    return {"messages": [{"role": "ai", "content": "hello world"}]}

graph = StateGraph(MessagesState)
graph.add_node(mock_llm)
graph.add_edge(START, "mock_llm")
graph.add_edge("mock_llm", END)
graph = graph.compile()

graph.invoke({"messages": [{"role": "user", "content": "hi!"}]})
```

完整的计算器智能体示例,参见 [LangGraph 快速入门](https://docs.langchain.com/oss/python/langgraph/quickstart.md)。

### 能力(Capabilities)

LangGraph 为有状态、长时间运行的工作流提供运行时原语(runtime primitives)。它不抽象提示词,也不强加固定的智能体架构。

* **确定性步骤与智能体式步骤(agentic steps)**:在一张图中把手写节点与模型驱动的节点组合起来。
* [**持久化(Persistence)**](https://docs.langchain.com/oss/python/langgraph/persistence.md):对状态做检查点(checkpoint)保存,在失败或暂停之后恢复。
* [**人在回路(Human-in-the-loop)**](https://docs.langchain.com/oss/python/langgraph/interrupts.md):暂停执行,检查或编辑状态,然后继续。
* [**记忆(Memory)**](https://docs.langchain.com/oss/python/concepts/memory.md):短期线程(thread)状态,以及跨会话的更长期记忆。
* [**流式传输(Streaming)**](https://docs.langchain.com/oss/python/langgraph/streaming.md):在图运行时流式输出令牌(token)、状态更新及其他事件。

### 集成、部署与可观测性(Integrations, deployment, and observability)

LangGraph 可以独立使用。不过,你也可以把它与其他 LangChain 产品搭配:

> **[LangChain](https://docs.langchain.com/oss/python/langchain/overview.md)**
>
> 构建于 LangGraph 之上的集成与智能体抽象。

> **[LangSmith Agent Server](https://docs.langchain.com/langsmith/deploy-overview.md)**
>
> 部署并扩展有状态智能体,并可在 Studio 中进行可视化原型设计。

> **[LangSmith Observability](https://docs.langchain.com/langsmith/observability.md)**
>
> 追踪请求、评估输出并监控部署。

### 另请参阅(See also)

* [LangGraph 快速入门](https://docs.langchain.com/oss/python/langgraph/quickstart.md)
* [图 API 概览](https://docs.langchain.com/oss/python/langgraph/graph-api.md)
* [框架、运行时与脚手架](https://docs.langchain.com/oss/python/concepts/products.md)
* [纳入现有代码与其他框架](https://docs.langchain.com/langsmith/deploy-other-frameworks.md)(将非 LangGraph 的智能体包装后接入 LangSmith Agent Server)

***

[将这些文档](https://docs.langchain.com/use-these-docs.md)通过 MCP 连接到你选择的智能体,以获得实时解答。

[在 GitHub 上编辑此页](https://github.com/langchain-ai/docs/edit/main/src/oss/langgraph/overview.mdx)或[提交 issue](https://github.com/langchain-ai/docs/issues/new/choose)。

## 要点速览

- **产品定位**:LangGraph 是面向长时间运行、有状态智能体的低层编排框架与运行时,工作流被定义为由共享状态、节点与边组成的图。
- **能力边界**:只聚焦持久化执行、流式传输、人在回路等编排能力,不规定提示词或智能体架构;需要更高层的智能体循环时,官方指向 Deep Agents 或 LangChain 的 agents。
- **步骤混排**:同一张图中可把手写节点(确定性步骤)与模型驱动的节点(LLM 步骤)组合起来。
- **持久化与恢复**:对状态做检查点保存,在失败或暂停之后恢复执行;人在回路支持暂停执行、检查或编辑状态后继续。
- **记忆与流式**:提供短期线程状态与跨会话的更长期记忆;图运行时可流式输出令牌、状态更新及其他事件。
- **前置知识**:官方建议先掌握智能体的构建块,尤其是模型与工具;文档示例常用 LangChain,但 LangGraph 并不要求使用 LangChain。
- **上手方式**:`pip install -U langgraph` 或 `uv add langgraph`;用 StateGraph 定义最小图,添加节点与边后编译并调用;完整计算器智能体示例见 LangGraph quickstart。
- **搭配产品**:LangGraph 可独立使用,也可与 LangChain(集成与智能体抽象)、LangSmith Agent Server(部署扩展与 Studio 可视化原型)、LangSmith Observability(追踪请求、评估输出、监控部署)搭配。
