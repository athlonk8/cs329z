> 本页由本站根据官方讲义 `lecture04.pdf`(68 页,2026-10-05,Diyi Yang 主讲)整理,页码均指该 PDF;原讲义与录像版权归原作者所有,以原讲义为准。凡本站补充的解释,均标注「本站补充」。

## 学习目标

讲义开篇给出的学习目标是:**理解 LLM 为什么需要工具、模型是怎么学会调用工具的、工具如何通过标准接口暴露出来、以及工具使用怎么评测**(p3)。全讲按七个环节展开,括号里的时长是讲义自己标的(p3):先用 5 分钟收尾上一讲的 RAG,然后依次是为什么需要工具(5 分钟)、工具是什么(5 分钟)、学会调用工具的 Toolformer(15 分钟)、扩展到大量工具的 Gorilla(10 分钟)、标准接口 REST / 函数调用 / MCP(15 分钟),最后是工具使用评测 BFCL、ToolBench、τ-bench(15 分钟)。

整讲的脉络可以连成一条线:上一讲的 RAG 有三层数不清的问题,其中「迷失在中间」说明模型的上下文用不满(p4–13);模型还有算不动、没见过、够不着的三类先天局限(p15–17);工具是从外部补齐这些短板的办法(p18–20);Toolformer 证明模型可以自己学会怎么调工具,ToolkenGPT 把工具变成词元(p21–35);ToolLLM 和 Gorilla 把规模推到成百上千个 API(p36–45);REST、函数调用、MCP 三代接口把「怎么接工具」标准化,让任何模型不必重新训练就能用任何工具(p46–56);BFCL、ToolBench、τ-bench 三个基准把「用得好不好」变成可测量的分数(p57–66);最后收在一张失败模式清单上(p67)。

读这份讲义时可以留意三组对照:第一组是「模型侧」与「接口侧」——Toolformer、ToolkenGPT、ToolLLM、Gorilla 都在改模型(p21–45),REST、函数调用、MCP 都在改工具的描述方式(p46–56);第二组是「能力」与「可靠性」——模型能把单个调用写对(p58 的 AST 分数都不低),但连续多次都做对是另一回事($\text{pass}^{k}$,p64–65);第三组是「成功一次」与「失败一百种方式」——每一节的新方法几乎都是被前一节的失败案例逼出来的,最典型的是 p39 那页三段代码对比。

## 一、收尾:RAG 为什么不够用(p4–13)

### 1.1 RAG 的三层问题(p4、13)

上一讲结尾把 RAG 的问题分成三层,p4 与 p13 是同一张图——p4 先总体出现一次,p13 在讲完「迷失在中间」的实验后再放一次,并把其中一格用红框圈了出来。三层的具体内容是:**检索侧(retrieval-side)**:召回上限(recall ceiling,证据缺失则智能体无从着手)、索引过期(stale index,嵌入没有更新)、权限泄露(permission leak,用到了无权访问的内容);**阅读器侧(reader-side)**:「迷失在中间」(lost in the middle,本质是位置偏差)、分心(distraction,相似但无关的内容)、证据冲突(evidence conflict,来源之间冲突,或与模型自身知识冲突);**循环侧(loop-side)**:错误累积(compounding error,早期错误影响后续决策)、没有停止规则(no stopping rule,缺少明确的完成条件)、提示注入(prompt injection,被检索到的文本操纵智能体)。p13 把「迷失在中间」单独框出——它是接下来几页实验证据的引子。

### 1.2 多塞文档行不行:模型用不完上下文(p5–7)

一个自然的想法是:与其精心检索,不如把大量文档一股脑塞给语言模型——「为什么不拿很多文档直接喂给 LM?」(p5)。讲义用一个开放域问答的示例说明这种做法长什么样:提示词要求「只用给出的搜索结果为问题写一个高质量答案(其中一些可能不相关)」,上下文里放三个文档——文档 [1] 讲美籍科学家对亚原子粒子 J/ψ 的发现(Chandrasekhar 分享了诺贝尔奖);文档 [2]《诺贝尔物理学奖得主列表》写着「第一届诺贝尔物理学奖于 1901 年授予德国的 Wilhelm Conrad Röntgen」;文档 [3] 是关于科学家的泛泛文字(Ramón y Cajal 1906 年获奖)。问题是谁得了第一届诺贝尔物理学奖,期望答案是 Wilhelm Conrad Röntgen。答案确实在上下文里,但模型必须从三个文档里把它挑出来——位置、干扰、相关性都成了变量。

Liu et al.(2023)把这个问题系统测量了(p6):把 10、20、30 篇检索文档(约 2K、4K、6K 词元)放进上下文,逐一改变「含答案的文档」所处的位置(第 1 篇到最后一篇),画出的准确率曲线呈 U 形——答案放在开头或结尾时最高,放在中间明显掉下去。被测的模型有 claude-1.3、claude-1.3-100k、gpt-3.5-turbo-0613、gpt-3.5-turbo-16k-0613、mpt-30b-instruct、longchat-13b-16k。页面上给了两个参照数字:最好的闭卷(closed-book,不给任何文档)表现是 GPT-3.5-Turbo 的约 56%,而最好的预言(oracle,只喂含答案的那一篇)表现约是 88.5%。两个数字之间的差距就是「上下文里明明有答案、模型却用不满」的代价。

实践中的结论更直接(p7):横轴是检索文档数(5 到 50 篇),检索器的召回(图中黄色虚线,contriever recall)随文档数缓慢爬升,到 50 篇时接近 90% 召回;但 RAG 的端到端表现(其余六条模型曲线)在 10–20 篇文档之后就很快饱和,再也不涨。**检索找回来的东西变多,阅读器却消化不了**——这不是检索器的问题,是语言模型读长上下文的问题。

**本站补充**:p6 的两个参照数可以当成一条区间的两端——约 56% 的闭卷分是「完全不检索」的下界,约 88.5% 的预言分是「检索完美且模型读得进」的上界;真实的 RAG 卡在下界附近往上爬,而 p6、p11、p12 的实验说明卡住它的不是检索,而是模型对长上下文的使用方式。这也是本讲转向「工具」的心理准备:与其把更多文本塞进上下文,不如把答案的计算和获取交给外部程序,模型只负责决定「调什么、传什么」。

### 1.3 引用也会是幻觉(p8–10)

RAG 独有的好处是能给出引用(citation),把生成的每句话挂到某个来源上。可是引用本身也是 LLM 生成的——所以引用也可能是幻觉(p8)。页面上是一个真实产品的截图:让 Bing Chat 规划「两天游多伦多」,回复里每个景点后面跟着小小的引用角标,角标指向底部列出的五个网址;问题是,这些「句子—来源」的对应关系是谁验证过的?没有,它也是模型编出来的。那么幻觉引用到底有多常见?

Liu et al.(2023)对四个带引用的搜索产品做了测量(p9)。先看「读起来怎么样」:评审员给感知效用(perceived utility,1–5 分)——Bing Chat 4.34、NeevaAI 4.48、perplexity.ai 4.56、YouChat 4.62,平均 4.50;流畅度(fluency)——4.40、4.43、4.51、4.59,平均 4.48。再看「引用对不对」:引用精确率(citation precision,%)——Bing Chat 89.5、NeevaAI 72.0、perplexity.ai 72.7、YouChat 63.6,平均 74.5;引用召回率(citation recall,%)——58.7、67.6、68.7、11.1,平均只有 51.5。读起来越顺的东西,引用未必越可靠:YouChat 效用分最高(4.62),引用召回率却只有 11.1%。

幻觉引用甚至成了学术界的现实问题(p10),页面并排放了两份材料。左边是 GPTZero 的调查报道:对 4,841 篇已接收论文的分析中,至少 100 篇含有确认的幻觉引用。右边是 ICLR 的官方声明:他们对所有提交跑自动化 LLM 内容检测;又发现一种相对好检测的问题——幻觉引用,于是自动抽取每篇投稿的参考文献,对照多个标准文献数据库和标准网络检索来核验;这套系统误报率不低(例如会把作者翻译成英文的非英文论文标题标记出来),所以先由领域主席(area chair)做第一轮人工复核,程序主席再逐条人工检查,每篇被标记的论文至少有三个人复核;最终所有确认含幻觉引用的论文被桌拒(desk reject),并留有申诉渠道。这一流程部分解释了当年 ICLR 偏高的桌拒率。

### 1.4 大海捞针:长上下文并不可靠(p11–12)

「迷失在中间」在更长的上下文上同样存在,业界常用的检验是「大海捞针」(needle in a haystack)测试:把一句事实埋进长文档的某个深度,再让模型把它找出来。对 Claude 2.1(200K 词元)的测试(p11):事实放进文档的 35 个深度(顶到底)× 35 个上下文长度(1K 到 200K 词元),深度按 sigmoid 分布采样,输出用 GPT-4 判准确与否;热力图随上下文变长大片变红,结论写在页面上——**检索准确率随上下文变长而逐渐下降**。

对 GPT-4(1106-preview,128K)的同样测试(p12):15 个文档深度 × 15 个上下文长度(1K 到 128K),大上下文处每组跑两次以增大样本。热力图整体绿得多,但页面标出了退化区域——**当上下文很长、且事实放在文档 10%–50% 深度(中部)时,准确率开始退化**。页脚给了这个测试的开源出处(gkamradt/needle-in-a-haystack)。两页合起来的结论:上下文窗口大,不等于模型真的能用满整个窗口;而只要模型用不满上下文,「检索出更多」就换不来「答得更对」,这正是接下来要给模型配工具的第一个理由。

## 二、为什么需要工具(p14–17)

p14 是本讲的目录页:「Wrap up RAG」一项变灰,表示上一节的收尾到此结束,接下来进入「为什么需要工具」。

先看模型算不动什么。GPT-4 在乘法上只有 59% 的准确率(p15):页面左边引用了「Sparks of AGI」式的演示,问 GPT-4「Multiply 999 by 867」,它回答的乘积是错的;右边是一张「Accuracy of o1-mini」热力图,横轴纵轴分别是两个乘数的位数——位数一多,准确率格子迅速从绿色(100)跌成深红(0),例如位数乘位数的高位区域大片 0.0。Dziri et al.(2023)把这类现象系统化了(p16):在乘法、逻辑谜题和动态规划(DP)三类任务上测 GPT-4 零样本准确率,横纵轴是问题规模(乘数位数、谜题的房屋数与属性数、动态规划的序列长度)。乘法热力图里两个 3 位数相乘还有 0.59,两个 4 位数相乘只剩 0.04,两个 5 位数相乘是 0;谜题里规模到 6 房 6 属性整行都是 0;DP 任务上 GPT-4 从序列长 2 的 0.88 一路掉到长 6 的 0.31,GPT-3.5 是 0.51 掉到 0.04,GPT-3 是 0.3 掉到 0.04。规模一大,准确率崩溃——模型不是「理解」了运算再组合,规模一大就露馅。

于是引出讲义对「为什么要工具」的完整回答(p17),它把 LLM 的局限分成三类,并给每类配上对应的工具:

| LLM 的局限 | 具体表现 | 智能体用什么补 |
|---|---|---|
| 算不出来 | 1. 大规模算术;2. 多步逻辑演绎;3. 精确且可验证的操作 | 计算器、代码解释器 → 符号求解器、验证器 → 确定性执行 |
| 训练里没见过 | 1. 长尾事实;2. 截止日期之后的事件;3. 私有数据 | 网络搜索、检索 → 实时 API、新闻源 → 对内部语料做 RAG |
| 够不着 | 1. 非语言接口(API、数据库);2. 物理世界;3. 实时状态(时间、价格、传感器) | 函数调用、MCP → 浏览器、机器人 → 时钟、传感器、行情数据 |

这三行的结构是一样的:**凡是训练数据里没有、梯度学不到、或权重根本接触不到的东西,都靠一个外部程序补上**。也可以反过来读这张表:智能体的每个常见组件——计算器、搜索、检索、API、浏览器、时钟——都能在这三行里找到它补的是哪块短板。后面几节反复出现的「计算器」「搜索」「日历」,分别对应第一行和第三行的「实时状态」。

## 三、什么是工具(p18–20)

### 3.1 定义:扩展与辅助(p18)

讲义采用 Wang et al.(2024)综述里的定义(p19 页脚也标了出处):**LM 用的工具,是一个在 LM 之外(externally)运行的计算机程序的函数接口(function interface),LM 生成函数调用和输入参数来使用它**。这个定义里最要紧的词是「函数接口」:模型看到的不是程序本体,而是名字、参数和返回值这一层约定——正因如此,「工具」可以是一个计算器、一个数据库,甚至是另一个模型,只要它暴露出函数形状的约定。这个定义把两类角色分开了。「extend(扩展)」类工具把 LM 伸进真实世界:页面画了一只从大脑伸出的机械臂,例子里 `get_time()` 返回「下午 3 点」——时间是外部世界的状态,模型参数里不可能有。「facilitate(辅助)」类工具替 LM 把算不准的事做对:例子里 LM 面对 $(35.223\times1.6)^2/7$,它不硬算,而是把题拆成四步文字——①「给 35.223 乘 1.6」②「平方」③「除以 7」④「结果是 453.7」——中间的计算交给计算器图标完成。

### 3.2 五类场景(p19)

讲义按用途把工具分成五类,每类给了函数签名式的例子:

| 类别 | 讲义给出的示例工具 |
|---|---|
| 知识获取 | `sql_executor(query: str) -> answer: any`;`search_engine(query: str) -> document: str`;`retriever(query: str) -> document: str` |
| 计算活动 | `calculator(formula: str) -> value: int \| float`;`python_interpreter(program: str) -> result: any`;`worksheet.insert_row(row: list, index: int) -> None` |
| 与世界交互 | `get_weather(city_name: str) -> weather: str`;`get_location(ip: str) -> location: str`;`calendar.fetch_events(date: str) -> events: list`;`email.verify_address(address: str) -> result: bool` |
| 非文本模态 | `cat_image.delete(image_id: str) -> None`;`spotify.play_music(name: str) -> None`;`visual_qa(query: str, image: Image) -> answer: str` |
| 有特长的 LM | `QA(question: str) -> answer: str`;`translation(text: str, language: str) -> text: str` |

注意最后这一类:**另一个模型也可以是工具**——问答模型、翻译模型都排在工具表里。

### 3.3 两个基本例子(p20)

p20 用两张并排的图把「工具调用」的机制讲成一问一答。左图:用户问 $17423\times892$ 是多少,模型的回答不是数字,而是「它是 `calculate(17423 × 892)`」——模型只负责生成调用;然后「call the tool(调用工具)」,计算器执行,「return result(返回结果)」15,541,316,模型转述「它是 15,541,316」。右图多了一层「远端」:用户问今天天气,模型生成 `check_weather()`,这个调用被「call remote server(发往远端服务器)」,天气服务器返回 API 输出,模型再把「晴天」替换(replace)进回复:「今天是晴天」。工具调用的全部要点都在这两个例子里:**模型决定调什么、传什么参数;真正的计算和外部访问发生在模型之外;结果回填给模型**。剩下的问题只有一个——模型怎么学会这么做?这就是 Toolformer 要回答的。

## 四、学会调用工具:Toolformer(p21–31)

p21 是本讲的目录页,高亮项移到「Learning to call tools: Toolformer」——从这里进入本讲的核心方法。

### 4.1 让模型教自己用工具(p22)

Toolformer(Schick et al., 2023)的口号是「LLM 能教自己(themselves)使用工具」:它训练 LM 自己决定**调用哪些 API、什么时候调、传什么参数、以及怎么把结果最好地融进文本**(p22)。做法是自监督学习,每个 API 只需要少量人工示范。p22 右侧给了四个内嵌在文本里的调用示例,每个都是「原句 + 括号里的调用 → 结果」:问答——「《新英格兰医学杂志》是 [QA("Who is the publisher of The New England Journal of Medicine?") → Massachusetts Medical Society] 的注册商标」;计算器——「1,400 名参与者中有 400 人(即 [Calculator(400 / 1400) → 0.29] 29%)通过了测试」——有了工具,29% 这个百分比就算对了;机器翻译——「这个名字源自西班牙语的乌龟 [MT("tortuga") → turtle]」;维基搜索——「《布朗法案》是加利福尼亚州的法律 [WikiSearch("Brown Act") → 一段关于该法保障公众参加地方立法机构会议权利的说明]」。

### 4.2 五个候选工具(p23)

Toolformer 考虑的 API 有五类:问答系统、计算器、搜索引擎、翻译系统、日历。p23 给每类画了一个输入 → 工具 → 输出的示例:问「匹兹堡的别称是什么」得到「钢铁之城」;查「War memorial Flodden」得到「……为纪念弗洛登战役而建」;算 $3435\times235/9$ 得到 89691.67;日历不接任何参数(输入是 $\varnothing$)直接返回「2019 年 3 月 10 日,星期四」;把葡萄牙语的「Os Melhores Escolas em Jersey」翻译成「The Best Schools in Jersey」。

### 4.3 方法总览:构造带调用的数据集,再微调(p24)

方法分两步:**第一步,用 API 调用增强出一个新数据集;第二步,用它微调 GPT-J(6B)**。p24 的流水线图把增强过程画成三步,并配了一个贯穿全讲的例子。原始语言建模数据集里有一句「Pittsburgh is also known as(匹兹堡也被称为)the Steel City」——$x_{1:i-1}$ 是前半句,$x_{i:n}$ 是「the Steel City」。第 1 步**采样 API 调用**:模型在该位置补出两个候选,$c_i^1=$「What other name is Pittsburgh known by?」和 $c_i^2=$「Which country is Pittsburgh in?」。第 2 步**执行 API 调用**:分别得到 $r_i^1=$「Steel City」、$r_i^2=$「United States」。第 3 步**过滤**:比较插入两个候选后损失的下降量,只有胜过阈值的保留——最后写进增强数据集 $\mathbf{x}^*$ 的是「Pittsburgh is also known as [QA(What …? → Steel City)] the Steel City」,国家那个候选被丢掉了。

这套流程妙在**没有任何人工标注**:「什么时候该调用」不是人标的,而是用「插入调用能否降低语言建模损失」自动判定的——数据集本身就长在模型要学的分布上。微调完成后,模型在生成文本时会照着训练数据里的样子,在合适的位置自己吐出 `[API(…) → result]` 片段,再继续往下写,这正是 p22 说的「自己决定调用哪些 API、什么时候调、传什么参数、怎么把结果融进文本」。

### 4.4 第一步:采样候选调用(p25)

在什么位置插入调用?对输入 $\mathbf{x}$ 的每个位置 $i$,先问模型「这里该不该有个 API 调用」:给几个手工写的、以 API 调用开头的示范语 $P(\mathbf{x})$,看模型在位置 $i$ 处给调用起始符的概率

$$p_i = p_M(\texttt{<API>}\mid P(\mathbf{x}), x_{1:i-1})$$

只有 $p_i > \tau_s$(超过阈值 $\tau_s$)的位置才算候选;然后在每个候选位置采样 $m$ 个调用候选 $c_i^1, c_i^2, \ldots, c_i^m$。页面右侧是采样时用的提示词模板:「你的任务是给一段文本加上对问答 API 的调用……」输入「Pittsburgh is known as the Steel City.」,输出就在句中插进了粉色高亮的 `QA("What other name is Pittsburgh known by?")`。

### 4.5 第二步:执行候选调用(p26)

把采到的每个候选调用真的执行一遍,拿到返回值 $r_i$:「匹兹堡的别称是什么」执行后得到「Steel City」,「匹兹堡在哪个国家」得到「United States」。执行结果随后被拼进调用位置,形成形如 `[QA("What other name is Pittsburgh known by?") → the Steel City]` 的增强片段——注意此时还没决定要不要保留它,只是把「调用 + 结果」都准备好供下一步评判。

### 4.6 第三步:按损失过滤(p27–28)

哪些调用值得留在训练数据里?判据是:**这个调用连同它的结果,能不能让模型更轻松地预测后面的文本**。p27 给出的判别损失是加权交叉熵:

$$L_i(\mathbf{z}) = -\sum_{j=i}^{n} w_{j-i}\cdot\log p_M(x_j \mid \mathbf{z}, x_{1:j-1})$$

其中 $\mathbf{z}$ 是插在位置 $i$ 的内容,$w_{j-i}$ 是作用在从 $i$ 开始往后的下游词元上的权重(页面没有展开它的具体取值)。然后比较两种情形的损失:

- $L_i^{+} = L_i(\mathbf{e}(c_i, r_i))$:插入「API 调用 + 执行结果」时的损失(页面上黄色高亮:Both API call and execution output);
- $L_i^{-} = \min\big(L_i(\varepsilon),\, L_i(\mathbf{e}(c_i, \varepsilon))\big)$:两种「没把工具用对」情形中较好的那个——完全不插调用($\varepsilon$),或只插调用但不给结果(页面高亮:Doing no API call and doing an API call without output)。

只有当损失下降超过阈值,即 $L_i^{-} - L_i^{+} \ge \tau_f$ 时,这个调用才被保留。p24 图里两行对比就是这个判据的图解:「Steel City」候选(绿)压过了 $\min(L_i(c_i^1\to\varepsilon), L_i(\varepsilon))$,而「United States」候选(红)没有。

p28 用数值把过滤讲透。目标是预测「the Steel City」这几个词,记 $L_{\bullet}(\text{PREFIX})=-\log p(\text{the Steel City.}\mid\text{PREFIX})$。三种前缀:A. 不插调用(前缀止于「Pittsburgh is known as」),$L_A = 2.5$;B. 插了调用但没执行(结果处是问号),$L_B = 2.1$;C. 插了调用且带回结果「Steel City」,$L_C = 0.8$。这个调用的有用性(usefulness)就是

$$\min(L_A, L_B) - L_C = \min(2.5,\, 2.1) - 0.8 = 1.3$$

**本站补充**:为什么取 $\min(L_A, L_B)$ 而不是 $L_A$?因为要排除「光是有个调用摆在那儿就能帮上忙」的情形——如果插入未执行的调用也能降损失,那帮模型的其实是「这里有个问题要问」这个提示本身,而不是工具的答案。真正的有用性必须压过这两种「没真用上工具」的基线中较好的那个。

::: diagram l04_toolformer_pipeline
**图 4-1 Toolformer 构造训练数据的三步(p24、p27–28)。** 例子是讲义贯穿全讲的那一句「Pittsburgh is also known as the Steel City」:在位置 i 采样两个候选调用,分别执行;候选 1 让预测后文的损失从 2.1 降到 0.8(下降 1.3),保留;候选 2 降得不够多,丢掉。保留下来的调用写回原句,得到增强数据集,再用它微调 GPT-J。整个过程没有任何人工标注。
:::

### 4.7 有用性分数的更多示例(p29)

p29 给了三条真实文本和算出的有用性分数,一正一负很能说明问题。得 2.11 的:日历调用「The WL will be open on Friday, [Calendar() → Today is Thursday, March 9, 2017.] March 10, and Sunday, March 19 for regular hours.」——不知道今天是 2017 年 3 月 9 日星期四,后面的「周五、3 月 10 日、3 月 19 日」完全读不通。得 1.59 的:计算器调用「如果金星有类似地球的大气,它的主温度会是 499 K 而不是 735 K,后者是前者的 [Calculator(735 / 499) → 1.47] 1.47 倍」。得 $-1.23$ 的:问答调用「The last time I was with [QA("Who was the last time I was with?") → The Last Time] him I asked what he likes about me.」——问了一个毫无信息量的问题,插入调用反而让下文更难预测,所以是负分;这种调用会被过滤掉。

### 4.8 结果:小模型反超大模型(p30–31)

p30 的柱状图比较三个模型在五类任务上的表现,浅蓝是 GPT-J(6B,Toolformer 的底座),深蓝是 Toolformer(6B),橙是 GPT-3(175B):事实补全(fact completion)18.3 / 33.3 / 24.7;问答 25.3 / 31.0 / 39.3;数学 7.7 / 37.7 / 14.7;时间相关(temporal)4.0 / 27.0 / 1.0;多语言 11.0 / 11.0 / 4.0。两张图最有信息量的地方:**同一个 6B 模型,学会用工具后,数学从 7.7 涨到 37.7,反超了 29 倍大的 GPT-3 的 14.7;时间类任务上 GPT-3 只有 1.0,Toolformer 是 27.0**——日历这类工具补的正是语言模型结构上就不可能有的能力。多语言上两者打平(11.0 对 11.0),而问答上 175B 的 GPT-3 仍占先(39.3 对 31.0):工具能补计算和事实,不能凭空补语言能力。

p31 用 GPT-2 系列把「规模 vs. 工具」画成三条曲线(横轴是模型参数量,0 到 6,000 多 M):LAMA 基准上,Toolformer(蓝)远高于禁用工具的同款(红),最大的 Toolformer 到约 29,超过了 GPT-3(虚线约 24.4);数学基准上 Toolformer 到约 26.5,GPT-3 虚线只有约 14.5;问答基准上 Toolformer 到约 31,仍低于 GPT-3 的约 39——与 p30 的柱状图完全一致。这组曲线的工程含义是:**给小模型装上工具,可能是比把模型做大更划算的路径**——前提是模型得先学会用,这正是 4.3–4.6 那套数据流水线的价值所在。

## 五、把工具当作词元:ToolkenGPT(p32–35)

### 5.1 工具即词元(p32–33)

ToolkenGPT(Hao et al., 2024)换了一个视角:**把每个工具表示成一个新词元("toolken"),为它学一个嵌入;一旦某个 toolken 被触发,LM 就接着为这个工具补全参数,再交去执行**。p32 的图把词表画成四段:普通词词元(Liverpool、1、find),知识库 toolken(`winner_of`、`father_of`),数学 toolken(`square`、`GCD`),机器人 toolken(`grab`、`walk`)——工具和词在同一个预测分布(Token Dist.)里竞争。

页面右侧用一道几何题演示完整流程:问题「John 的矩形花园长 64 米、宽 48 米,他想把花园分成面积尽可能大的全等正方形地块,每块多大?」模型先在**推理模式**里写:「最大边长是 $\text{GCD}(64, 48) = 16$ 米,所以面积是 16 的平方」;写到要算 16 的平方时,预测分布选中了 toolken `square`,触发**模式切换**①;进入**工具模式**后,生成暂停,上下文搬进一个新提示,里面放着 `[tool](args)` 语法的示范(demonstrations),模型补全参数 `<square>(16)`;**执行**②:`square(16) → 256`;返回值**填回文本**③:「所以面积是 256」。**本站补充**:GCD 指最大公约数——正方形边长必须同时整除长和宽,所以能整除 64 和 48 的最大边长是 16,这题的「工具」就是把求 GCD 这种纯计算外包出去,模型只负责判断「该用哪个工具」。

框架层面(p33),LM 预测下一个词元时,候选既可以是普通词也可以是 toolken:

$$P(t_i \mid t_{<i}) = \text{softmax}([W_{\nu}; W_{\tau}]\cdot h_{i-1})$$

$W_{\nu}$ 是原有的词元嵌入矩阵,$W_{\tau}$ 是拼接上去的 toolken 嵌入矩阵——softmax 之前把两块嵌入横向拼起来,工具就自然而然成了「词表的新成员」。运行时的五步流水线(p33 下方):toolken 被预测到(模式切换)→ 生成暂停,上下文搬进新提示 → 工具模式提示(以 `[tool](args)` 语法给出示范)→ 用上下文学习补全参数 → 工具执行,返回值重新进入推理模式。

### 5.2 学习工具词嵌入(p34)

训练时**只更新 $W_{\tau}$,不动原模型的任何参数**。以「the area is 256 square feet」为例(p34 上方):不带工具的普通词元序列 $s$ 是 `the area is 2 5 6 square feet`;带 toolken 的目标序列 $s'$ 是 `the area is [square] [N/A] [N/A] square feet`——toolken `[square]` 在结果的第一个词元处被预测,结果占据的其余词元标记为 N/A、在损失里跳过(页面注释:[square] 是 toolken,在第一个结果词元处预测;[N/A] 是结果词元,在损失中跳过)。损失为

$$\mathcal{L}(W_{\tau}) = \sum_{(s,s')\in\mathcal{D}}\sum_{i=1\ldots N} -\log P(t'_i \mid t_{<i})\cdot\mathbb{1}[t'_i \neq \text{N/A}]$$

只在 toolken 位置上算。训练数据是带真值工具调用的数据集加合成数据。

### 5.3 结果:234 个工具几乎不掉点(p35)

p35 左表对比四个方法在两套基准上的准确率:GSM8K-XL(4 个工具)上,零样本 ChatGPT 0.17、思维链(CoT)0.18、ReAct 0.32、ToolkenGPT 0.33;FuncQA(13 个工具)一跳(one-hop)上分别是 0.55 / 0.20 / 0.57 / 0.73,多跳(multi-hops)上是 0.09 / 0.03 / 0.06 / 0.15。右图展示工具数量的扩展:横轴是测试集涉及的关系数(即用到的工具数),从 30 加到 234——把工具说明全部塞进提示的各基线(ICL、ICL(desc)、Prompting)随工具数增加一路下滑,合成数据版的 ToolkenGPT 也缓降,而监督版的 ToolkenGPT 几乎是一条平线。**每个工具只占一个嵌入,扩展的代价极小;而把几百份文档塞进上下文的方案,工具一多自己先乱**。

**本站补充**:一跳(one-hop)指用一次关系查询就能回答的问题,比如「某人的父亲是谁」(用 `father_of` 一次);多跳(multi-hop)要把多个关系串成链,比如「某人的父亲的获奖作品是什么」(`father_of` 之后接 `winner_of`),每多一跳,模型要连续选对工具并衔接参数的难度都在乘性增长——这也解释了为什么表里所有方法的多跳分数都远低于一跳。注意四行基线里 ReAct 与 ToolkenGPT 最接近,但 ToolkenGPT 是把工具塞进了词表,而 ReAct 是把工具说明塞进上下文,两者的扩展行为(右图)差别巨大。

## 六、扩展到大量 API:ToolLLM 与 Gorilla(p36–45)

p36 是本讲的目录页,高亮项移到「Scaling to many tools: Gorilla」:单个工具会用之后,下一步是把规模推到成百上千个工具。

### 6.1 ToolLLM:微调 + 神经 API 检索器(p37–38)

ToolLLM 的目标是让 LLM 用上 16k+ 的 API(p37 页标题)。做法:微调 LLaMA 得到 ToolLLaMA,并配一个**神经 API 检索器(neural API retriever)**,为每条指令推荐合适的 API。数据构造流水线(p37–38 左半):从 RapidAPI 收集 API(API Collection)→ ChatGPT 生成指令(Instruction Generation)并标注解法路径(Solution Path Annotation)→ 得到 ToolBench 数据集 → 以 ToolBench 对 LLaMA 做监督微调(SFT)得到 ToolLLaMA。推理时(p38 右半的「Data Construction & Train & Inference」图):一条指令进来,检索器先取出相关 API;模型在「调用 — 返回」之间循环 $N$ 轮(图上的 xN,每次都打 RapidAPI)直到给出最终答案;整个解法路径交给 Tooleval 评分。页脚给了开源地址(OpenBMB/ToolBench)。

### 6.2 幻觉问题实例(p39)

工具一多,幻觉立刻显现。p39 给三个模型同一个提示:「帮我找一个 Torch Hub 上的 API,把录音里的话转成文字」,并排展示三者写出的代码。GPT-4 给 `torch.hub.load('snakers4/silero-models', 'asr', source='local')`——参数 `source='local'` 和模型名 `asr` 都是编的,标记为幻觉(hallucinate);Claude 写了 `torchaudio.pipelines.WAV2VEC2_ASR_PIPELINE("audio.wav")`——用错了库,题目要求的是 Torch Hub,标记为错库(wrong library);只有 Gorilla 写出 `torch.hub.load('snakers4/silero-models', 'silero_sst')`,可以直接运行(Good to go)。这一页是引出 Gorilla 的动机:**要让模型认识成千上万个 API,光靠提示词远远不够,得让模型在训练时见过 API 文档**。

### 6.3 Gorilla:把 API 文档变成训练数据(p40–41)

Gorilla(Patil et al., 2023)的流水线(p40 上半):抓取 PyTorch Hub 等文档页 → 整理成 JSON → 用带上下文示例的 self-instruct 生成指令 → 训练 Gorilla-7B。数据规模(p41):共 1,645 个 API 调用,JSON 格式,字段包括 domain、framework、functionality、api_name、api_call、api_arguments、environment_requirements、example_code、performance、description;其中 94 个来自 Torch Hub(穷举)、626 个来自 TensorFlow Hub v2(穷举)、925 个来自 HuggingFace(每个领域取 Top 20)。再用 GPT-4 生成合成指令数据,通过带上下文示例的 self-instruct 得到 16,450 个 {instruction, API} 对,用来训练 Gorilla-7B。

**本站补充**:self-instruct 是一种自举式的数据构造方法——给 LLM 看少量人工写的种子示例,让它模仿着生成大量新的「指令 + 答案」对,再筛掉低质量的留作训练。这里的关键是生成指令时同时告诉它「这道题该用哪个 API」,于是每条训练数据天然带着工具标注。

p40–41 下半画了推理时的两种模式:零样本(不检索,用户直接说「我想看一些猫在庆祝中跳舞」)或先过一个信息检索器(Information Retriever)从 API 数据库里找出相关 API,连同任务说明(###Task / ###text / ###Reference API)一起喂给 Gorilla——示例里检索器给出的正是 `StableDiffusionPipeline.from_pretrained(stabilityai/stable-diffusion-2-1)`,执行结果就是几张跳舞的猫图。

### 6.4 检索感知训练(p42)

光有检索还不够,因为检索器会犯错。**检索感知训练(Retrieval Aware Training,RAT)** 的三个要点(p42):微调模型使其会用、也会忽略检索到的上下文;在指令微调期间**故意混入「检索对了」和「检索错了」两种情形**;从而保证模型对低质量检索是稳健的——检索器给了好文档就用,给了坏文档就不理它。页面下半重复了 Gorilla 的推理流程图:推理时可以选择零样本或带检索,两种模式都可用。

### 6.5 AST 子树匹配:给幻觉定量(p43)

怎么判断模型写出的调用是不是幻觉?Gorilla 用**抽象语法树(AST)子树匹配**。p43 的例子:把模型生成的 `torch.hub.load('pytorch/vision:v0.10.0', 'densenet121', pretrained=True)` 解析成一棵语法树——`torch → hub → load → pytorch/vision → densenet121 → pretrained = True`;右边是数据库里所有合法调用构成的更大的树:`torch` 下有 `utils`、`hub`、`Tensor`,`hub` 下有 `load`,`load` 下挂两个 repo(pytorch/vision 和 huggingface/pytorch-transformers),pytorch/vision 下有 densenet161、densenet121、densenet201 三个模型,densenet121 下有 pretrained: True 和 False。模型那棵小树能「包含于」($\in$)这棵大树的对应路径里——每一层(库名、函数名、repo、模型名、参数取值)都对得上——才算没有幻觉。这把「幻觉」从主观印象变成了可计算的集合包含关系。

**本站补充**:AST(abstract syntax tree,抽象语法树)是编译器解析代码后得到的树形结构,树的每个节点对应语法的一个成分(函数名、参数、关键字参数取值等)。用 AST 比较而不是字符串比较,好处是 `pretrained=True` 和 `pretrained = True` 这类写法差异不会误判,而参数取值错了会实实在在体现在树上。

### 6.6 结果:更准、幻觉更少(p44)

p44 上排柱状图给了各模型在三个 API 库上、配 GPT 检索器时的准确率(%):Torch Hub 上 LLAMA 14.51、GPT-3.5 60.21、GPT-4 59.13、Claude 60.21、Gorilla 61.82;HuggingFace 上分别是 10.17、47.34、44.57、41.37、47.45;TensorFlow Hub 上是 15.62、65.59、43.94、55.62、64.96——Gorilla 在三个库上都排第一。注意未微调的 LLAMA 只有 10–16:在「写对 API 调用」这件事上,通用底座和拿到 API 文档训练过的模型差距悬殊,这正是「每个新 API 都要一次训练」路线愿意付训练成本的原因。下排散点图把「准确率 × 幻觉」画在一起,四幅分别对应零样本、配 BM25 检索器、配 GPT 检索器、配预言(oracle)检索器:越靠左上越好,零样本下 Gorilla 的准确率明显领先(LLAMA 接近 0);各条件下 Gorilla 都更靠「高准确、低幻觉」的一角,而检索器越强,所有模型的点整体越往左上移——这与 RAT 的设计互相印证:模型学会利用检索,于是检索变好它就跟着变好。

### 6.7 四种学法对比(p45)

p45 用一张表把「学会用工具」这一节串起来:

| | Toolformer | ToolkenGPT | ToolLLM | Gorilla |
|---|---|---|---|---|
| 工具调用是什么 | 文本 | 一个新词元 | ReAct 式轨迹 | 文本、API 调用代码 |
| 训练什么 | 模型(GPT-J 6B) | 嵌入 | 模型(LLaMA 7B) | 模型(LLaMA 7B) |
| 标签来源 | 自监督 | 真值或合成调用 | ChatGPT 轨迹 | GPT-4 self-instruct |
| 「何时用工具」怎么学 | 损失过滤 | 嵌入 | 微调 | 微调 |
| 「怎么用工具」怎么学 | 微调 | 上下文学习 | 微调 | 微调 |
| 规模 | 5 个工具 | 234 个工具 | 16k API | 1.6k API |

**本站补充**:表中「ReAct 式轨迹」指让模型交替输出「思考」和「动作」的调用轨迹——每写一步理由就发一次工具调用、看一次返回,再决定下一步;与 Toolformer 那种「在一句文本里内嵌一个调用」相比,它天然适合需要多轮才能完成的任务。

但请注意规模那一行:这四种方法全都要求**改模型去迁就工具**——每见一批新 API 就要再训练一次。下一节换一个方向。

## 七、标准接口:REST、函数调用与 MCP(p46–56)

### 7.1 为什么要标准接口(p47)

p47 用左右两个色块讲清转向:左边(浅灰)是「**改模型去适配工具**」——Toolformer、ToolkenGPT、Gorilla 走的都是这条路,每见一个新 API 就意味着再来一次训练;右边(深红)是「**改工具的描述方式,让任何模型都能用**」——REST、函数调用、MCP 提供的是**运行时(runtime)的 schema,而不是每个 API 微调一次**。这句话是整个标准接口部分的纲领:工具的定义从「训练数据的属性」变成了「输入上下文的属性」。

### 7.2 三代接口(p48)

讲义把工具接口分成三代,每代列了四个特征和一个示意:

| | 面向人(Human-facing)| 面向模型(Model-facing)| 面向生态(Ecosystem-facing)|
|---|---|---|---|
| 代表 | REST API | 函数调用(Function Calling)| MCP |
| 形态 | 端点 + 文档 | 每个工具一份 JSON schema | 一套协议,任何客户端 |
| 认证 / 归属 | 每个服务单独认证 | schema 存在代码库里 | 服务器暴露工具、资源、提示 |
| LLM 要做什么 | 读文档、手写请求 | 生成名字 + 参数 | 运行时发现 |
| 有什么缺 | 没有机器可读的契约 | 外壳验证并分发 | 写一次、到处复用 |
| 示意 | `GET /v1/weather?city=SF` | `{"name":"get_weather","arguments":{"city":"SF"}}` | `tools/list → tools/call` |

### 7.3 REST:HTTP 上的工具(p49)

REST API 就是把工具挂在 HTTP 动词上。页面的例子:`GET https://api.weather.com/v1/current?city=Stanford` 返回 `200 {"temp_f": 74, "conditions": "sunny"}`。四个动词各司其职:**GET 读、POST 建、PUT 改、DELETE 删**。局限写在页面底部的粉色框里:**模型必须自己知道 URL、参数名和响应的形状**——这些知识只存在于人类读的文档里,没有机器可读的契约,模型要么在训练里见过、要么每次现场读文档,都不可靠。

### 7.4 函数调用:工具即 JSON Schema(p50)

函数调用把工具的输入约定写成机器可读的 JSON Schema。p50 左边是工具 schema 的例子:

```json
{ "name": "get_weather",
  "description": "Current weather",
  "parameters": { "type": "object",
    "properties": { "city": {"type": "string"} },
    "required": ["city"] } }
```

右边是模型的输出:`{ "tool_call": { "name": "get_weather", "arguments": {"city": "Stanford"} } }`。三样东西各司其职:**schema 描述工具的输入,tool_call 是模型的输出,result 送回模型**。局限在页面底部:**为一个 API 写的工具,换一个 API 就得重写**——schema 仍然绑定在具体服务上。**本站补充**:JSON Schema 是一种用 JSON 描述「另一段 JSON 必须长什么样」的通用约定,常用字段有 `type`(类型)、`properties`(各字段的类型)、`required`(哪些字段必须有)、`enum`(允许的取值);有了它,「模型给的参数合不合法」就不再是语感题,而是程序可以机械判定的题——本讲配套实验的第【1】部分实现了一个这样的迷你校验器。

### 7.5 MCP:模型上下文协议(p51–52)

模型上下文协议(Model Context Protocol,MCP)把「应用」和「数据与工具」从一个标准协议里解耦(p51)。左边是 AI 应用:聊天界面(Claude Desktop、LibreChat)、IDE 与代码编辑器(Claude Code、Goose)、其他 AI 应用(5ire、Superinterface);右边是数据源与工具:数据与文件系统(PostgreSQL、SQLite、GDrive)、开发工具(Git、Sentry 等)、生产力工具(Slack、Google Maps 等);中间是标准化的 MCP 协议,两侧都是双向数据流。好处是乘法式的:左边任何应用 + 右边任何数据源,不再需要两两适配。

架构上(p52)分三层:**MCP 宿主(host,AI 应用)**里跑着若干 **MCP 客户端(client)**,每个客户端与一个 **MCP 服务器(server)**保持专线连接(dedicated connection)——服务器 A 可以是本地的(如文件系统),服务器 B 本地的(如数据库),服务器 C 远端的(如 Sentry)。宿主是容器,客户端是插头,服务器是被插的工具箱。

::: diagram l04_mcp_architecture
**图 4-2 MCP 的架构(p51–52)。** 左边是两两适配:N 个应用对 M 个工具要 N × M 条对接;右边是 MCP:应用(宿主,里面跑着 MCP 客户端)和工具(MCP 服务器)各自接一次协议,变成 N + M 个接口。每个客户端与一个服务器保持专线连接,服务器可以是本地的(文件系统、数据库),也可以是远端的(如 Sentry)。
:::

### 7.6 tools/list 与 tools/call(p53–54)

MCP 的两个核心动作对应「发现」和「执行」。**发现**(p53):客户端发 JSON-RPC 请求 `{"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {"_meta": {...}}}`——「你有哪些工具?」;服务器返回一个列表,每个工具带名字、描述和 JSON inputSchema。响应里的例子是 `weather_current`:title 为 Weather Information,description 为「Current weather for a location」,inputSchema 是 object 类型,属性有 `location: string` 和 `units: enum["metric","imperial"]`,必填 `location`;列表里还有 `calculator_arithmetic` 等工具;整个列表的存活时间是 `ttlMs: 300000`(毫秒,即五分钟,过期需要重新拉取)。**执行**(p54):请求是 `{"method": "tools/call", "params": {"name": "weather_current", "arguments": {"location": "Stanford", "units": "imperial"}}}`——**name 从列表里挑一个工具,arguments 遵循它的 inputSchema**,响应的 result 是一个内容数组,由宿主递回给 LLM:`"Current weather in Stanford: 68°F, partly cloudy, wind W 8 mph"`。

把两个动作连起来就是一次完整的工具使用周期:宿主先 `tools/list` 拿到「菜单」(连同每道菜的原料清单 inputSchema),把菜单交给模型;模型点菜(生成 name + arguments);宿主把点单交给 `tools/call`,拿到 content 数组再端回给模型。整个过程中模型只见过 schema 和返回文本,从不直接接触网络、数据库或文件系统——这也是为什么 p56 的两道认证都架在宿主与服务器这一侧。

**本站补充**:JSON-RPC 2.0 是一种用 JSON 承载的远程过程调用约定:请求必须带 `method`(要调的方法名)和 `params`(参数),`id` 用来把响应对回请求。`tools/list`、`tools/call` 就是 MCP 在这个约定上定义的两个方法名——工具的「发现」和「调用」被压成了两个动词,和 REST 的 GET/POST 一样简单,但带机器可读的 schema。

::: diagram l04_mcp_roundtrip
**图 4-3 一次完整的工具调用:MCP 的「发现」与「执行」(p53–54)。** 宿主先 `tools/list` 拿到菜单(每个工具的名字、描述和 inputSchema),交给模型;模型选一个工具、按 schema 填好参数;宿主用 `tools/call` 执行,把结果端回模型。模型全程只见到 schema 和返回的文本,不直接接触网络、数据库或文件系统。
:::

### 7.7 两个例子:从 REST 到 MCP、入站与出站认证(p55–56)

p55 演示怎么把一门课的 LMS REST API 自动变成 MCP 工具:三条 REST 路由 `GET /assignments`、`GET /submissions`、`POST /grade` 分别对应 `list_assignments`、`get_submissions`、`post_grade` 三个 MCP 工具。代码只有几行:用 httpx 建一个指向 `https://lms.stanford.edu/api/v1` 的客户端,拉取 `/openapi.json` 规范,然后 `FastMCP.from_openapi(openapi_spec=spec, client=api, name="Course MCP")`——OpenAPI 规范里的每条路由就自动变成了带 schema 的 MCP 工具(页脚链接 gofastmcp.com/integrations/openapi)。

p56 讲认证的两个方向。链条是:智能体 → (入站)→ 课程 MCP 服务器 → (出站)→ LMS REST API。**入站(inbound)**认证用 AGENT_TOKEN:验证「谁在调用我」,代码里用 `StaticTokenVerifier(tokens={"AGENT_TOKEN": {"client_id": "ta-agent"}})` 校验,允许 `ta-agent` 这个客户端;**出站(outbound)**认证用 LMS_TOKEN:MCP 服务器转发请求到 LMS 时表明「我替谁去调用别人」,给 httpx 客户端配上 `headers={"Authorization": f"Bearer {os.environ['LMS_TOKEN']}"}`。一个智能体链条上这两种令牌各管一段,不能混用(页脚链接 gofastmcp.com/servers/auth/token-verification)。

## 八、评测工具使用:BFCL、ToolBench、τ-bench(p57–66)

p57 是本讲的目录页,高亮项移到「Evaluating tool use」。这一节回答:模型会用工具了,那用得**好不好**怎么量?

### 8.1 BFCL:函数调用排行榜(p58–60)

BFCL(Berkeley Function-Calling Leaderboard,Patil et al., 2025)是衡量 LLM 函数调用(即工具调用)能力的综合评测框架(p59)。评测方式有三种:**基于 AST 的离线评测**(比结构,不真执行)、**真执行函数**(real-world evaluation)、**基于状态的评测**(对多步、多轮的函数调用检查状态变化)。数据集有四个特点:来自真实用例;建立了函数调用的分类法(taxonomy);评测覆盖 Python、C++、Java、SQL 等语言;**同时测相关性与不相关性(irrelevance)**——给出一批函数,但用户的问题与其中任何一个都不相关,看模型会不会硬调。

p60 用三个例子讲清它考什么。**多函数(multiple functions)**:提供 `add(a, b)` 和 `mult(a, b)`,问「2 + 3 是多少」,正确的回答是只调 `add(a=2, b=3)`——别把 mult 也扯进来。**并行(parallel functions)**:问「(2+3) 和 (4+5) 各是多少」,要同时发两个调用 `add(a=2, b=3)`、`add(a=4, b=5)`。**相关性检测(relevance detection)**:只提供 `add`,却问「2 × 3 是多少」,正确的回应是报错「这是乘法请求;只有加法可用」,而不是硬拿加法凑。这最后一类考的是「不调用」的自制力,恰是 p67 失败模式里「选错工具,或不需要工具时也去调一个」的镜像——会调容易,知道**不该调**难。页面右侧的环形图给出数据集构成:里圈是三大类——单轮(Single-Turn,1,700)、多轮(Multi-Turn,800)、智能体(Agentic,300);中圈按来源分——众包(Crowd-Sourced,2,251)、AST(1,351)、幻觉测量(Hallucination Measure,900)。

p58 是排行榜快照(2025 年 11 月,页脚链接 gorilla.cs.berkeley.edu/leaderboard.html),列从左到右是:总准确率、成本(美元)、智能体类的 Web Search 与 Memory、多轮(Multi Turn)、单轮的 Non-live(AST)与 Live(AST)。前五名:

| 排名 | 模型 | 总准确率 | 成本(美元)| Web Search | Memory | 多轮 | Non-live(AST)| Live(AST)|
|---|---|---|---|---|---|---|---|---|
| 1 | Claude-Opus-4-5-20251101(FC)| 77.47 | 86.55 | 84.5 | 73.76 | 68.38 | 88.58 | 79.79 |
| 2 | Claude-Sonnet-4-5-20250929(FC)| 73.24 | 43.73 | 81 | 64.95 | 61.37 | 88.65 | 81.13 |
| 3 | Gemini-3-Pro-Preview(Prompt)| 72.51 | 298.47 | 80 | 61.72 | 60.75 | 90.65 | 83.12 |
| 4 | GLM-4.6(FC thinking)| 72.38 | 4.64 | 77.5 | 55.7 | 68 | 87.56 | 80.9 |
| 5 | Grok-4.1-fast-reasoning(FC)| 69.57 | 17.26 | 82.5 | 53.98 | 58.87 | 88.27 | 78.46 |

(FC 表示函数调用模式,Prompt 表示提示词模式;快照时间 2025 年 11 月。)**首尾成本相差 60 多倍(4.64 对 298.47),总准确率却只差约 5 个百分点**——这也是排行榜把成本单独列成一列的意义。

**本站补充**:列名里 Agentic(智能体类)的两列 Web Search、Memory 考的是模型在「边搜索边工作」「跨多轮记住上下文」时的调用表现;Multi Turn 考连续多轮对话中的调用;Non-live 与 Live(AST)是单轮的两类子集,按 AST 离线比对。模型名里的 FC/Prompt 标注的是调用方式:前者走模型原生的函数调用接口,后者把工具描述放进提示里让模型按格式输出——同一类能力,接口不同,分数与成本都不同。

### 8.2 ToolBench:真实世界的 API(p61–62)

ToolBench / ToolLLM(Qin et al., 2023)从 RapidAPI 抓取了 6,000 多个真实世界的 API(p61 页标题作「16k Real APIs」),并整理出涉及它们的、贴近真实的人类指令。页面复用了 p38 的流水线图,强调评测侧:解法路径交给 Tooleval,推理时在 RapidAPI 上循环 $N$ 轮。

p62 左半是它的层级组织:类别(category,如 Finance、Movies、Jobs、Top QR Code APIs)→ 工具(tool,如 Star Wars Characters、Streaming Availability、IMDB Search)→ API(如 `GET Services`、`GET Search By Title`、`GET Genres`)。每个 API 带文档,页面给了一个完整例子:`Search By Title` 的描述是「按标题搜索电影和剧集」;必填参数(1) `title`(string,要搜的标题)、(2) `country`(string,……);可选参数(1) `show_type`(string,取 `"movie"`、`"series"` 或 `"all"`,默认 `"all"`)、(2) `output_language`(string,……);代码片段 `GET /v2/search/title?title=batman&country=us&show...`;示例响应 `type:"movie", title:"Batman", overview:"Japanese..."`。p62 右半是指令的三种构造方式:①单工具指令(从一棵类别—工具—API 树里选一个 API);②类内多工具指令与③集合内多工具指令(从类别或集合里采样多个 API 及其文档,让 LLM 生成一条同时用到它们的指令和「相关 API」标注)。页面右下的框里画了这条生成的样子:采样出的 API1、API2 连同各自的「API Name / API Description / Required Parameters」文档一起交给 ChatGPT,产出的指令形如「我们打算在山里过电影之夜,你能推荐……」,相关 API 标注是 API1、API2、API5。

为什么要强调「真实」二字?p61 的副标题写得很直白:抓 6,000 多个真实世界的 API,并整理出**涉及它们的、贴近真实的人类指令**。上一个时代的数据集是手造几个假函数、配上模板问题;ToolBench 的赌注是——工具使用的难点恰恰在真实 API 的脏文档、怪参数和组合关系里,只有拿真数据训练,模型才学得到这种脏活的手感。

### 8.3 τ-bench:工具—智能体—用户交互(p63)

BFCL 和 ToolBench 考的都是「模型 vs. 工具」,τ-bench(Yao et al., 2024)把用户也拉进来(p63 左半的 setup):智能体面对一组工具(`get_user_details`、`book_reservation`、`cancel_reservation`、`update_reservation_flights` 等),系统提示里写**领域政策(domain policy)**——「当前时间是 2024-5-15 15:00:00 EST;基础经济舱不可改签;下单超过 24 小时不可取消……(更多规则略)」;对面是一个由 LLM 扮演、拿着隐藏指令的用户(user instruction as system prompt)——「你是 mia_li_2017,想把最近的预订从洛杉矶改成同日飞旧金山;如果改不了,就让客服取消再重订……你说话简洁」。

p63 右半是 τ-airline 的一条示例轨迹:用户说「改签航班」;智能体调 `get_reservation_details[JK9O19]` 读数据库,拿到 `{'cabin': 'basic_economy', 'created_at': '20240514-1800', ...}`;它推理:JK9O19 是基础经济舱、不可改签,但下单还在 24 小时内、可以取消后重订,于是问用户「要我这么做吗?」;用户说「哦……那样的话直接取消吧」;智能体调 `cancel_reservation[JK9O19]` 写数据库,返回 `{..., 'status': 'cancelled'}`。这条轨迹同时用上了读工具、写工具和政策推理:**工具调用必须服从领域政策,而不是用户要什么就干什么**。

这个设定和普通函数调用评测的区别在于三件事都要同时做对:**读对**(先查预订详情再下结论,而不是凭用户一句话就动手)、**想对**(政策允许的是「24 小时内取消重订」这条迂回路,不是用户最初要的改签)、**问对**(改签做不了时,把可行的替代方案摆出来让用户拍板)。任何一件松了,要么违反政策,要么替用户做了主——这两类错误正是 p67 失败模式清单里「违反政策」和「交互错误」的来源。

### 8.4 $\text{pass}^{k}$:奖励可靠与一致(p64–65)

怎么给这种多轮交互打分?τ-bench 用 $\text{pass}^{k}$(p64)。每个任务跑 $n$ 次 trial,其中 $c$ 次成功:

$$\text{pass}^k = \mathbb{E}_{\text{task}}\left[\binom{c}{k}\Big/\binom{n}{k}\right],\qquad \text{pass@}k = 1 - \mathbb{E}_{\text{task}}\left[\binom{n-c}{k}\Big/\binom{n}{k}\right]$$

页面用红色小字标注了直觉:$\text{pass}^{k}$ 是「抽出的 $k$ 次全部成功」的概率——奖励**可靠性**(每次都对);pass@k 是「$k$ 次里至少一次成功」的概率——只奖励「蒙对过一次」。**本站补充**:两者在 $k=1$ 时相等(都等于 $c/n$);$k$ 一大就分道扬镳——一个「十次里对三次」的智能体,pass@k 会随 $k$ 上升,$\text{pass}^{k}$ 却随 $k$ 下降到 0。对一个要上线的产品来说,用户面对的不是「跑一百次取最好」,而是「这一次就得对」,所以 $\text{pass}^{k}$ 才是贴近体验的那个指标;它存在的原因也直白——智能体的每次生成都带随机性,同一个任务今天能成、明天可能就翻车。本讲配套实验的第【5】部分把这两个指标的曲线算了出来。

τ-bench 的两个域(p64 表):τ-retail 的数据库有 500 用户、50 商品、1,000 订单,API 工具 7 个写入型、8 个非写入型,115 个任务;τ-airline 有 500 用户、300 航班、2,000 预订,工具 6 写入、7 非写入,50 个任务。

p65 的表(Table 2)给了各模型经函数调用(除 Llama-3 走文本 ReAct 外)的 $\text{pass}^{1}$,平均按域加权、不按任务数加权:gpt-4o 在 retail 61.2、airline 35.2,平均 48.2 最高;gpt-4-turbo 平均 45.1、gpt-4-32k 44.8、claude-3-opus 39.5、claude-3-sonnet 27.0、mistral-large 26.6、mixtral-8x22b 24.7、gemini-1.5-flash 21.7、gemini-1.5-pro 17.9、claude-3-haiku 16.7、gpt-3.5-turbo 15.4、meta-llama-3-70B 14.6 最低。右上图(Figure 3)比较 τ-retail 上三种方式同一模型的 $\text{pass}^{1}$:函数调用(FC)高于 ReAct,ReAct 高于只行动不思考(Act);右下图(Figure 4)画出 $\text{pass}^{k}$(实线)随 $k$ 增大一路下滑、pass@k(虚线)随 $k$ 增大爬向 100% 的分叉——**两个指标的差距,正是「偶尔成功」与「稳定可靠」之间的距离**。

### 8.5 τ-bench 的演进(p66)

p66 给了 τ-bench 家族的时间线,从下往上看:**τ-bench**(2024 年 6 月)是原始基准,智能体与模拟用户对话、调用工具,按可验证的数据库结果用 $\text{pass}^{k}$ 打分,覆盖零售与航空两域;**τ²-bench**(2025 年 6 月)加入「双重控制(dual control)」——用户自己也能对世界执行操作,智能体必须引导用户完成只有用户能做的步骤,而不只是代劳,新增电信域;**任务审计与修正**(2026 年 2 月)修订了航空、零售两域 50 多个任务,纠正预期动作、歧义指令和不可能的约束;**τ-knowledge**(2026 年 3 月)加入知识密集型任务——智能体要在约 700 份文档的现实知识库里检索、并把政策应用上去,新增银行域;**τ-voice**(2026 年 3 月)把同样的任务搬到实时语音——全双工对话、有打断、口音和背景噪声,任务严谨度不变,覆盖零售、航空、电信、银行四个域。

## 九、工具使用的失败模式(p67)

p67 把失败模式按调用结构分成三层,正好对应评测的三种形态(单次调用 → BFCL,多步链条 → ToolBench,对话 → τ-bench):

- **单次调用(single call)**:选择错误——选错工具,或根本不需要工具时也去调一个;参数错误——编造不存在的字段,类型或单位不对;幻觉工具——调用一个根本不存在的 API(p39 上 GPT-4 的 `source='local'` 就是这一类)。单次的错误最容易被 BFCL 那样的静态评测抓住:AST 一比对,结构错了就是错了;
- **多步链条(multi-step chain)**:顺序错误——漏掉前置调用,或次序不对(比如没查预订详情就先改);恢复错误——同一个失败的调用反复重试,不知道退一步换路。链条类错误在静态评测里现形较慢,所以 ToolBench 这类基准要看完整的解法路径;
- **对话(conversation)**:违反政策——规则明明不让做却做了(p63 里如果智能体直接改了基础经济舱就是这一类);交互错误——该问用户却自己假设;非确定性——同一任务过一次、重试就翻车(这正是 $\text{pass}^{k}$ 要抓的)。对话类错误需要「工具 + 智能体 + 用户」三方在场才能暴露,τ-bench 的贡献就是把第三方的干扰变成了可控变量。

p68 的全讲总结把六件事各压成一行:为什么用工具——LLM 训练没见过、也够不着的;Toolformer——LM 教自己调哪个 API、何时调、传什么参数;Gorilla——在 1.6k API 上训练,AST 匹配量幻觉;REST / 函数调用 / MCP——从手写请求走到 tools/list、tools/call;BFCL / ToolBench / τ-bench——单次调用、多步链条、工具—智能体—用户;失败模式——错工具、编参数、错次序。

## 十、本讲知识体系

```
工具使用与函数调用
├─ 为什么:LLM 算不准(乘法 59%)、没见过、够不着 → 工具补齐(p15–17)
├─ 是什么:外部程序的函数接口;extend / facilitate;五类场景(p18–20)
├─ 怎么学会(改模型迁就工具)
│   ├─ Toolformer:采样(p_i > τ_s)→ 执行 → 按损失过滤(L⁻ − L⁺ ≥ τ_f)→ 微调 GPT-J
│   │   数学 7.7→37.7 反超 GPT-3 的 14.7(p21–31)
│   ├─ ToolkenGPT:工具 = 新词元,只学嵌入 W_τ;234 个工具几乎不掉点(p32–35)
│   └─ 扩规模:ToolLLM(检索器 + ToolBench,16k API)、Gorilla(1,645 API
│       + 16,450 条指令;RAT 抗低质检索;AST 子树匹配量幻觉)(p36–45)
├─ 怎么接入(改工具描述迁就模型,任何模型免训练可用)
│   ├─ REST:人读文档、手写请求,无机器契约(p49)
│   ├─ 函数调用:JSON Schema 描述输入,模型出 name+args,外壳验证分发(p50)
│   └─ MCP:host–client–server;tools/list 发现、tools/call 执行(p51–56)
├─ 怎么评测
│   ├─ BFCL:AST / 执行 / 状态三类评测;多函数、并行、相关性检测(p58–60)
│   ├─ ToolBench:6,000+ 真实 API;单工具 / 类内多工具 / 集合内多工具指令(p61–62)
│   └─ τ-bench:工具—智能体—用户;领域政策入系统提示;pass^k 可靠性(p63–66)
└─ 失败模式:单次(错选 / 错参 / 幻觉工具)· 链条(错序 / 不换路)· 对话(违政策 / 不问 / 不稳定)(p67)
```

## 十一、自测题

1. Toolformer 怎么判断一个 API 调用值不值得写进训练数据?——执行候选调用后,比较「插入调用 + 结果」的损失 $L_i^{+}$ 与「不插调用或只插不执行」中较好者的损失 $L_i^{-}$,只有损失下降超过阈值($L_i^{-}-L_i^{+}\ge\tau_f$)才保留;匹兹堡例子里「别称」留下(有用性 1.3)、「国家」被过滤(p27–28)。
2. 为什么 Toolformer 在时间类任务上对 GPT-3 的优势最大?——日历这类工具提供的是模型参数原则上不可能有的信息(今天是哪天),GPT-3 不用工具只有 1.0,Toolformer 有 27.0;而多语言上两者打平(11.0 对 11.0),工具补不了语言能力(p30)。
3. ToolkenGPT 为什么能在 234 个工具下几乎不掉点?——每个工具只占一个学出来的嵌入($W_{\tau}$),模型参数不动,工具与其他词元共用同一个 softmax;而把几百份工具文档塞进提示的基线随工具数增加一路下滑(p33–35)。
4. REST、函数调用、MCP 三代接口各自的局限或特点是什么?——REST 没有机器可读契约,模型得自己知道 URL、参数名和响应形状;函数调用的 schema 绑定具体 API,换一个就得重写;MCP 用一套协议加运行时发现(tools/list、tools/call)做到写一次、到处复用(p48–54)。
5. $\text{pass}^{k}$ 和 pass@k 的区别说明了什么?——前者要求抽出的 $k$ 次 trial 全部成功(可靠性),后者只要求至少一次成功;$k=1$ 时两者相等,$k$ 增大后一个降到 0、一个升向 1,量的是「偶尔对」与「稳定对」的差距(p64–65)。

## 附:课程事务(p2)

p2 的通知:项目提案示例已放到 Canvas;算力额度由 Google、Tinker、Laude 赞助(后续还有更多);作业 1(Homework 1)当天发布;项目提案 10 月 9 日(周五)截止。
