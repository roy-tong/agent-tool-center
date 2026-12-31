# My Voice 3.3.0

个人写作与审稿工具。入口是 [SKILL.md](SKILL.md)，口吻偏好和写作模块各为 2.3.0。两者都能单独加载。Folovo 与 OVO Content 仍可按原来的模块名读取。版式与绘图由 my-taste 等视觉工具处理。

## 这一版怎么改稿

先读 [改稿与复读](references/editorial-review.md)。动笔前确认作者在回答谁的问题。改完后把相邻两节连起来读，检查例子能否支持结论、转场是否跳题、结尾是否为了包袱又起了一个话题。每次修改同时检查标题、图注和其他渠道的同类表述。

个人媒体保留正文中自然的粗体，也保留引用公众号的账号和篇名。检查器会标记另起的金句卡、突兀的总结块、部分抽象图注、引文角标和冗长的引用说明。对于商务方案、融资材料、研究报告，用工作语域，保留行业用语、必要条件和引用规范。

## 一次改稿如何保留前几轮意见

助手从对话整理已确认的亲改，分开指定保留、删除和替换。只对这篇稿生效。无需作者手填表格。正文保留项不能只出现在备选标题里。删除项同时检查正文与标题。长句的近似重合只提醒复读。检查忽略常见标点、空格与加粗格式，逐字要求和语义仍须回读。

```bash
python3 scripts/check_my_voice.py 稿件.md --source 作者原话.md --review --strict --edits - <<'JSON'
{
  "keep": ["正文中明确要留的句子"],
  "drop": ["明确要删的句子"],
  "replace": {"我更想知道，": "我更想知道的是，"}
}
JSON
```

只传手头有的材料，可分别省略上述选项。程序不保存对话。原话文件不要混入助手草稿、待删反例或其他人的叙述。对照结果是复读线索，转述未必有错。引文真伪、删句后是否换词复述、故事是否支持结论，都需另外判断。内部核验稿和读者稿分开，个人媒体的角标检查只用于读者稿。

## 用法

在本目录执行，支持 UTF-8 的 Markdown、纯文本与静态 HTML，无第三方运行依赖。

```bash
python3 scripts/check_my_voice.py 稿件.md --domain daily --review --strict
python3 scripts/check_my_voice.py 稿件.md --credit 甲刊 文章甲 --credit 乙刊 文章乙 --json
python3 scripts/check_my_voice.py 方案.md --domain work --strict
python3 -m unittest discover -s tests -v
```

- `--review` 列出各节首尾段与下一节首段摘录，JSON 对应 `reading_order`，`review_count` 统计含提示在内的所有待复核项。只抽取原文。HTML 行号指提取后的可见文本行号。
- `--credit 公众号名 篇名` 按已核实的来源逐对检查。篇名参数不带书名号。支持“本文参考了「甲刊」的《文章甲》。”没有传入清单时不推测文章引用了谁。工具不验证来源真伪。
- `--allow-references` 供归档型 Blog 保留文献区，正文仍检查角标。图片像素或脚本动态生成的文案需另提供实际文字。
- `ERROR` 会使程序返回 1，`--strict` 下 `WARN` 也返回 1。`HINT` 只提示复读。原有 JSON 字段和默认调用方式保留。零命中不说明事实、文风和逻辑已获作者认可。

完整规则见 [口吻校准](references/voice-calibration.md)、[常见病句](references/anti-ai-translation-repetition.md)、[个人媒体](references/social.md) 与 [商务表达](references/business-language.md)。
