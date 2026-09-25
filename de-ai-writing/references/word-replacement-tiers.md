# 词汇替换三层表

**当文本含 AI 高频词、需要按词替换时读取。** 中文高频词目录见 `detection-catalog.md` 第 5 类。
英语文本按下表处理；中文文本遇到等价词按同样逻辑处理。

---

## Tier 1 - 总是标记（AI文本中出现频率高5-20倍）

| 替换 | 使用 |
|---|---|
| delve / delve into | explore, dig into, look at |
| landscape (隐喻) | field, space, industry, world |
| tapestry | （描述实际复杂性） |
| realm | area, field, domain |
| paradigm | model, approach, framework |
| embark | start, begin |
| beacon | （完全重写） |
| testament to | shows, proves, demonstrates |
| robust | strong, reliable, solid |
| comprehensive | thorough, complete, full |
| cutting-edge | latest, newest, advanced |
| leverage (动词) | use |
| pivotal | important, key, critical |
| underscores | highlights, shows |
| meticulous / meticulously | careful, detailed, precise |
| seamless / seamlessly | smooth, easy, without friction |
| game-changer / game-changing | 描述具体改变了什么以及为什么重要 |
| utilize | use |
| watershed moment | turning point, shift（或描述改变了什么） |
| marking a pivotal moment | （陈述发生了什么） |
| the future looks bright | （删掉——说具体的，或什么都不说） |
| only time will tell | （删掉——说具体的，或什么都不说） |
| nestled | is located, sits, is in |
| vibrant | （描述什么让它活跃，或删掉） |
| thriving | growing, active（或引用数字） |
| despite challenges… continues to thrive | （说出挑战和回应，或删掉） |
| showcasing | showing, demonstrating（或删掉从句） |
| deep dive / dive into | look at, examine, explore |
| unpack / unpacking | explain, break down, walk through |
| bustling | busy, active（或引用什么让它忙碌） |
| intricate / intricacies | complex, detailed（或说出具体复杂性） |
| complexities | （说出实际复杂性，或用"problems"/"details"） |
| ever-evolving | changing, growing（或描述如何变化） |
| enduring | lasting, long-running（或引用多久） |
| daunting | hard, difficult, challenging |
| holistic / holistically | complete, full, whole（或描述包含什么） |
| actionable | practical, useful, concrete |
| impactful | effective, significant（或描述影响） |
| learnings | lessons, findings, takeaways |
| thought leader / thought leadership | expert, authority（或描述实际贡献） |
| best practices | what works, proven methods, standard approach |
| at its core | （删掉——直接陈述） |
| synergy / synergies | （描述实际组合效果） |
| interplay | relationship, connection, interaction |
| in order to | to |
| due to the fact that | because |
| serves as | is |
| features (动词) | has, includes |
| boasts | has |
| presents (膨胀用法) | is, shows, gives |
| commence | start, begin |
| ascertain | find out, determine, learn |
| endeavor | effort, attempt, try |
| keen (作为强调词) | interested, eager, enthusiastic（或删掉——直接陈述兴趣） |
| symphony (隐喻) | （描述实际协调或组合） |
| embrace (隐喻) | adopt, accept, use, switch to |

## Tier 2 - 成簇出现时标记（同一段出现2+个）

| 替换 | 使用 |
|---|---|
| harness | use, take advantage of |
| navigate / navigating | work through, handle, deal with |
| foster | encourage, support, build |
| elevate | improve, raise, strengthen |
| unleash | release, enable, unlock |
| streamline | simplify, speed up |
| empower | enable, let, allow |
| bolster | support, strengthen, back up |
| spearhead | lead, drive, run |
| resonate / resonates with | connect with, appeal to, matter to |
| revolutionize | change, transform, reshape（或描述改变了什么） |
| facilitate / facilitates | enable, help, allow, run |
| underpin | support, form the basis of |
| nuanced | specific, subtle, detailed（或说出实际细微差别） |
| crucial | important, key, necessary |
| multifaceted | （描述实际方面，或删掉） |
| ecosystem (隐喻) | system, community, network, market |
| myriad | many, numerous（或给出数字） |
| plethora | many, a lot of（或给出数字） |
| encompass | include, cover, span |
| catalyze | start, trigger, accelerate |
| reimagine | rethink, redesign, rebuild |
| galvanize | motivate, rally, push |
| augment | add to, expand, supplement |
| cultivate | build, develop, grow |
| illuminate | clarify, explain, show |
| elucidate | explain, clarify, spell out |
| juxtapose | compare, contrast, set side by side |
| paradigm-shifting | （描述实际转变了什么） |
| transformative / transformation | （描述改变了什么以及如何改变） |
| cornerstone | foundation, basis, key part |
| paramount | most important, top priority |
| poised (to) | ready, set, about to |
| burgeoning | growing, emerging（或引用数字） |
| nascent | new, early-stage, emerging |
| quintessential | typical, classic, defining |
| overarching | main, central, broad |
| underpinning / underpinnings | basis, foundation, what supports |

## Tier 3 - 高密度时标记（占文本3%+）

| 词汇 | 处理方式 |
|---|---|
| significant / significantly | 用一些具体信息替换：数字、对比、例子 |
| innovative / innovation | 描述实际新的是什么 |
| effective / effectively | 说如何有效或引用指标 |
| dynamic / dynamics | 说出实际的力量或变化 |
| scalable / scalability | 描述什么可以扩展以及扩展到多少 |
| compelling | 说它为什么有说服力 |
| unprecedented | 说出它打破的 precedent（或删掉） |
| exceptional / exceptionally | 引用什么让它成为例外 |
| remarkable / remarkably | 说什么是值得注意的 |
| sophisticated | 描述复杂性 |
| instrumental | 说它扮演了什么角色 |
| world-class / state-of-the-art / best-in-class | 引用基准或对比 |
