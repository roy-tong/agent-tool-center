#!/usr/bin/env python3
"""Deterministic style, anti-AI, anti-translationese, and anti-repetition checker for my-voice.

Zero third-party dependencies. Can be used as a CLI tool or imported in tests/pipelines:
    python3 scripts/check_my_voice.py <article.md> --domain daily
    python3 scripts/check_my_voice.py <proposal.md> --domain work --json
"""
from __future__ import annotations

import argparse
import html as html_mod
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class Issue:
    level: str          # "ERROR" | "WARN" | "HINT"
    category: str       # category slug
    line: int           # 1-based line number (0 if global)
    message: str
    snippet: str = ""


# ---------------------------------------------------------------------------
# Pattern Dictionaries (grounded in empirical bad cases from writing sessions)
# ---------------------------------------------------------------------------

TRANSLATIONESE_PATTERNS: Sequence[Tuple[str, str, str]] = (
    (r"有多相反", "ERROR", "硬机翻直译（how opposite）：中文不说“有多相反”，改用“差得有多远 / 有多么不同 / 完全不是一回事”"),
    (r"是多么的?[^，。！？\n]{1,8}", "WARN", "欧化感叹/程度从句（how X it is）：改为地道动补短句"),
    (r"从一边(?:换|跳|走|转)到另一边", "ERROR", "硬机翻空间指代（from one side to the other）：直接写具体行业/公司切换（如“从软件跳到硬件”）"),
    (r"(?:一堆|多个)?智能体终端", "ERROR", "生硬汉化伪术语（agent terminals）：改为日常真词“AI 窗口 / 黑框命令行”或直接用 Agent"),
    (r"多智能体(?:工具|编排|协同框架|工作台)", "WARN", "半洋汉化复合词（multi-agent tools/orchestration）：日常文章优先说“同时开几个 AI 助手 / 让几个 AI 分工配合”"),
    (r"受控自动化(?:框架|机制)?", "ERROR", "硬译工程词（controlled automation）：直接写具体人机配合动作（如“AI 备好草稿，人看一眼点发送”）"),
    (r"零修改通过率", "ERROR", "自造机翻指标（zero-edit acceptance）：直接写“多少比例的草稿一字未改直接发出”"),
    (r"批下来的范围", "ERROR", "拙劣直译（approved scope）：直接用准确日常词“权限设计 / 审批权限”"),
    (r"直接盖过去", "ERROR", "生造伪白话动补（covered over）：改为“顺手解决了 / 一口吞掉了 / 淘汰了”"),
    (r"一起晃松了|把[^，。！？\n]{1,12}晃松了", "ERROR", "生造伪白话动补（shook loose）：改为“把……全打破了 / 动摇了”"),
    (r"刚好满载", "WARN", "工程直译词（hits full capacity）：日常表达改为有体感的人话（如“就已经炸了 / 彻底转不动了”）"),
    (r"被我重复算了", "ERROR", "西式被动句（was double-counted by me）：改为主动自然句，且严禁硬拗算账谜语"),
    (r"被[^，。！？\n]{1,14}所(?:驱动|赋能|定义|重塑|支配|决定|裹挟)", "WARN", "欧化“被……所……”被动结构：改为主动句，说明谁做了什么"),
    (r"我老想起这道门槛|想起这(?:道门槛|套机制|种张力|一维度)", "WARN", "抽象英文回指词（this threshold/mechanism/tension）：日常中文直接说“想起这件事 / 这一幕”"),
    (r"(?:该维度|这一张力|此种范式)", "WARN", "翻译腔抽象回指词：换回具体对象或日常人话"),
    (r"基于[^。；\n]{1,35}(?:通过|利用|借助)[^。；\n]{1,35}(?:实现|完成|达成)", "WARN", "典型翻译腔框套“基于 X 通过 Y 实现 Z”：先直说结果 Z，再视需要补一句怎么做"),
    (r"对于[^，。；\n]{1,22}而言", "WARN", "欧化介词垫词“对于……而言”：多数可直接删掉，让主语直接出场"),
    (r"在[^，。；\n]{1,24}的背景下", "WARN", "公文/翻译框套“在……的背景下”：删掉框套，直接写发生了什么变化"),
    (r"进行(?:了)?[^，。；\n]{0,12}(?:优化|分析|提升|梳理|重构|评估|建设|拆解|赋能)", "WARN", "动词名词化“进行了……优化/分析”：还原为真动词（如“把流程改顺了 / 查了一遍”）"),
    (r"实现(?:了)?[^，。；\n]{1,18}的(?:显著)?(?:提升|增长|优化|改善|闭环|飞跃)", "WARN", "动词名词化“实现了……的提升”：直接写快了多少、省了什么事"),
)

SECOND_GEN_AI_PATTERNS: Sequence[Tuple[str, str, str]] = (
    # 一代高频套话
    (r"值得注意的是|值得一提的是|需要指出的是|需要说明的是|不可否认的是|毋庸置疑", "ERROR", "AI 元话语开场套话：直接删掉，让事实自己说话"),
    (r"综上所述|总而言之|归根结底|简而言之|换句话说|说白了", "ERROR", "AI 总结/重述过渡废话：前文说清了就不必“换句话说/总而言之”，直接删"),
    (r"赋能|抓手|颗粒度|组合拳|降维打击|底层逻辑|心智占领|生态闭环", "ERROR", "AI/互联网空泛黑话：翻译成具体的人、动作和业务结果"),
    # 二代高隐蔽 AI 味：账本腔、伪隐喻、假顿悟、报幕串场、情景剧收尾
    (r"本来就是[两兩二三四几\d]+本(?:完全不同的)?[账帐]", "ERROR", "高危二代 AI“算账”模板词：直接写具体区别，禁用“本来就是两本账/四本账”"),
    (r"我最初也是这么想的[。，]?\s*后来", "ERROR", "表演式“假顿悟”模板：删掉思考表演过场，更严禁替作者编造未曾有过的旧想法"),
    (r"顺着[^，。！？\n]{1,12}推了一遍[，,]?\s*发现自己漏掉了", "ERROR", "表演式“假顿悟”AI 腔：直接陈述新发现，不演“推了一遍发现漏掉最要紧一环”"),
    (r"突然发现自己算错了一步", "ERROR", "二代 AI 假顿悟+算账套路：严禁硬演“算错了一步”，有判断直说"),
    (r"接住那把[^，。！？\n]{1,8}|稳稳地?接住(?:你|他|她|孩子|情绪|脆弱|所有人)", "ERROR", "二代 AI 伪文艺“接住”腔：删掉悬空象征道具或心理安抚姿态，改写具体动作"),
    (r"拿第[一二三四五六七八九十\d]+个星期发生的事[^。！？\n]{0,20}打分", "ERROR", "绕弯算术谜语修辞：一步到位写大白话，不要让读者做阅读理解"),
    (r"白白吃了两次亏|吃了两次亏", "WARN", "伪精巧算术修辞：容易让读者看不懂哪两次亏，直接把具体吃亏处说清"),
    (r"说回[^，。！？\n]{1,15}[。，]\s*先讲件", "WARN", "报幕员式生硬串场：删掉报幕词，直接讲事"),
    (r"沿着这个方向再多想一步|聊到这儿[，,]?还有一个绕不开|就没表面看着那么神", "WARN", "AI 讲稿报幕过渡腔：删掉过渡垫话，直接亮下一层问题或事实"),
    (r"把电脑上[^。！？\n]{0,18}窗口关掉了?一半", "WARN", "初级情景剧式收尾套路：避免硬演“想通道理→关掉一半窗口/合上电脑”的幼稚动作呼应"),
    (r"基础款机器", "ERROR", "外行泛化大词（如把量产机扎古写成“基础款机器”）：请使用该圈层母语真词与准确设定"),
)

LEDGER_TEMPLATE_PATTERNS: Sequence[Tuple[str, str, str]] = (
    (r"[两兩二三四几\d]+(?:本|笔)(?:完全不同的|经济|时间|教育|商业|家庭|人效|精力|注意力)?[账帐]", "ERROR", "高频“算账”模板套话（两本账/一笔XX账）：真谈花钱只写“这笔钱/这笔学费”，谈区别直接写具体差异"),
    (r"(?:算错了?|算清楚|算一算|算一笔|算细|算总|算大).{0,6}[账帐]", "ERROR", "高频“算账”模板套话（算错了一笔账/算细账/算清楚这笔账）：彻底删掉算账外壳，直给痛点与事实"),
    (r"(?:时间|教育|商业|经济|人效|精力|注意力|情绪)[账帐]", "ERROR", "生造抽象“XX账”模板词：改回具体的时间、学费、成本或日常处境"),
    (r"同一笔(?:商业|经济|时间|教育)?[账帐]", "ERROR", "高频“算账”模板套话（同一笔账）：直接说明两件事哪里相通"),
    (r"(?:重复)?算了两遍", "ERROR", "绕弯算账谜语（算了两遍）：一步到位用日常大白话讲清因果"),
)

CONTRIVED_METAPHOR_PATTERNS: Sequence[Tuple[str, str, str]] = (
    (r"便宜得像自来水|像自来水一样便宜", "ERROR", "公众号 AI 造作比喻（“便宜得像自来水”）：改回平实聊天口语（如“随手就能用 / 跟大模型说句话就写出来了”）"),
    (r"把[^，。！？\n]{0,16}火星喂给(?:大模型|AI)|抓?表外的?新?火星|统计表外的?火星", "ERROR", "公众号 AI 造作比喻（“把统计表外的火星喂给大模型”）：删掉悬浮比喻，直接写具体人与事"),
    (r"(?:人脑|大脑)[^，。！？\n]{0,10}升级包|发过升级包|打个?升级包", "ERROR", "公众号科技造作比喻（“人脑没发过升级包”）：直接写人的真实生理体感（如“一小时大脑就过载 / 吃不消了”）"),
    (r"缓冲带", "ERROR", "公众号工程化造作比喻（“缓冲带”）：日常聊天不说“缓冲带”，直接写“歇口气 / 留点余地”"),
    (r"顺势托举|托举(?:孩子|普通人|个体|学生)", "ERROR", "公众号造作鸡汤词（“顺势托举/托举”）：改为平实日常动作（如“帮一把 / 找个好老师”）"),
    (r"(?:端|给|喂|塞)得太满", "ERROR", "公众号造作比喻（“端得太满/给得太满”）：直接写具体分寸（如“别把答案全塞给他 / 别规定每周交十个问题”）"),
    (r"硬骨头", "ERROR", "公众号高频套话比喻（“硬骨头”）：改回具体卡在哪件难事上的平实口语"),
    (r"(?:AI\s*)?兜底执行", "ERROR", "互联网黑话套词（“AI 兜底执行”）：直接写具体分工动作（如“让 AI 分头去画图、算钱”）"),
    (r"顺风顺水的活(?:儿)?", "ERROR", "公众号套话（“顺风顺水的活”）：直接写具体是什么容易做的事"),
    (r"轰轰烈烈", "WARN", "浮夸成语腔（“轰轰烈烈”）：日常平实叙事少用夸张四字词，改写具体动作与结果"),
    (r"查漏补缺", "WARN", "教辅/公文四字套词（“查漏补缺”）：改写为具体动作（如“看看哪儿没弄懂”）"),
    (r"反客为主", "WARN", "成语套话（“反客为主”）：日常聊天少掉成语书袋，直接写谁替谁干活或谁听谁的"),
    (r"完全是两回事", "WARN", "空洞总结断语（把“两本账”换成“完全是两回事”同样多余）：前面例子已讲清楚时直接整句删掉"),
)

FAUX_COLLOQUIAL_PATTERNS: Sequence[Tuple[str, str, str]] = (
    (r"老想起", "WARN", "拿腔口癖（“老想起”）：建议改用干净平实的现代口语“总是想起”"),
    (r"犯嘀咕", "WARN", "拿腔伪方言口癖（“犯嘀咕”）：建议改用平实现代口语“有些犹豫 / 拿不准”"),
    (r"犯不着", "WARN", "拿腔伪方言口癖（“犯不着”）：建议改用平实现代口语“真没必要 / 用不着”"),
)

DAILY_FORBIDDEN_DISCLAIMER_PATTERNS: Sequence[Tuple[str, str, str]] = (
    (r"[（(][^）)\n]{0,45}(?:实证来检验|假设算例|实测均值|具体行业实测|样本局限|不构成商业|仅供参考)[^）)\n]{0,30}[）)]", "ERROR", "大众文章正文夹带学术/合规免责括号：严重打断阅读！删掉括号，算例在句中用“假设”二字即可"),
    (r"还远不足以宣布|不能全部归因于|体现的是相关关系[，,]?还不能", "WARN", "大众文章出现论文审稿人找补腔：用平实一句话带过事实边界，不要写审稿免责段"),
    (r"老实去医院查[，,]?不能硬撑|请及时就医", "ERROR", "AI 安全对齐爹味叮嘱：面向成年读者删掉多余健康说教"),
)

WORK_GATE_PATTERNS: Sequence[Tuple[str, str, str]] = (
    (r"\bhuman\s+gate\b|\bquality\s+gate\b|人工门禁|前置门禁|多级门禁|风控拦截", "WARN", "工作/商务文本门禁风控腔：改用正面业务表达（如“关键节点负责人一键确认”），不拿门禁刷屏"),
    (r"尚未验证|尚不能证明|不能证明商业|不构成(?:商业化)?承诺|未知项清单", "WARN", "工作/商务文本保守拆台腔：把缺失清单改为正向增长路线图，口径注只在角落交代一次"),
    (r"底层原语|契约校验|链路落盘|确定性内核", "WARN", "内部工程黑话外溢：翻译成客户与投资人秒懂的业务动作与商业回报"),
)

LEDGER_METAPHOR_RX = re.compile(
    r"(?:这笔[账帐]|[两兩二三四几\d]+(?:本|笔)(?:完全不同的|经济|时间|教育|商业|家庭|人效)?[账帐]|同一笔(?:商业|经济|时间|教育)?[账帐]|(?:算错了?|算清楚|算一算|算一笔|算细).{0,6}[账帐]|(?:时间|教育|商业|经济|家庭|人效|精力|注意力)[账帐])"
)

BINARY_CONTRAST_RXES: Sequence[re.Pattern[str]] = (
    re.compile(r"不是[^，。！？；\n]{1,28}[，,]?\s*(?:而是|是)"),
    re.compile(r"不仅仅?是[^，。！？；\n]{1,28}[，,]?\s*(?:更是|而是)"),
    re.compile(r"与其[^，。！？；\n]{1,28}[，,]?\s*不如"),
    re.compile(r"是一回事[，,；;]\s*[^。！？\n]{1,32}又是另一回事"),
)

CONNECTOR_TICS: Dict[str, int] = {
    "反倒": 2,
    "反而": 3,
    "偏偏": 2,
    "恰恰": 2,
    "某种程度上": 1,
    "挺有意思": 2,
    "说来有趣": 1,
}

# Distinctive vivid words that immediately feel repetitive if echoed across paragraphs
VIVID_ECHO_WORDS: Sequence[str] = (
    "发怵", "硬骨头", "哈哈镜", "紧箍咒", "吃灰", "腰斩", "胸闷",
    "草台班子", "屠龙术", "定心丸", "挡箭牌", "救火", "背锅", "手足无措",
    "步履蹒跚", "心惊肉跳", "汗流浃背", "面面相觑", "一针见血",
)

REFERENCE_SECTION_HEADERS = (
    "参考来源", "资料来源", "参考文献", "延伸阅读", "参考资料", "数据来源", "文献与数据来源",
)


# ---------------------------------------------------------------------------
# Helpers: Markdown/HTML stripping & paragraph segmentation
# ---------------------------------------------------------------------------

def _strip_html_if_needed(raw: str) -> str:
    if "<section" in raw or "<p" in raw or "<div" in raw or "<article" in raw:
        text = re.sub(r"<script\b[^>]*>.*?</script>", "", raw, flags=re.S | re.I)
        text = re.sub(r"<style\b[^>]*>.*?</style>", "", text, flags=re.S | re.I)
        text = re.sub(r"<svg\b[^>]*>.*?</svg>", "", text, flags=re.S | re.I)
        text = re.sub(r"<sup\b[^>]*>(.*?)</sup>", r"〔sup:\1〕", text, flags=re.S | re.I)
        text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
        text = re.sub(r"</(?:p|div|section|article|h[1-6]|li|blockquote)>", "\n\n", text, flags=re.I)
        text = re.sub(r"<strong\b[^>]*>(.*?)</strong>", r"**\1**", text, flags=re.S | re.I)
        text = re.sub(r"<[^>]+>", "", text)
        return html_mod.unescape(text)
    return raw


def _extract_body_paragraphs(lines: Sequence[str]) -> Tuple[List[Tuple[int, str]], List[Tuple[int, str]], int]:
    """Return (body_paragraphs, meta_lines, ref_start_line)."""
    paragraphs: List[Tuple[int, str]] = []
    meta_lines: List[Tuple[int, str]] = []
    buf: List[str] = []
    buf_line = 0
    in_code = False
    ref_start_line = len(lines) + 1

    for idx, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        # Detect start of trailing reference section
        heading_clean = re.sub(r"^[#>*\-\s\d.、]+|[：:*]+$", "", stripped)
        if len(heading_clean) <= 18 and (
            any(heading_clean == h or heading_clean.startswith(h) for h in REFERENCE_SECTION_HEADERS)
            or ("参考" in heading_clean and any(k in heading_clean for k in ("来源", "资料", "文献", "说明")))
        ):
            if buf:
                paragraphs.append((buf_line, " ".join(buf)))
                buf = []
            ref_start_line = idx
            break
        # Collect metadata blockquotes (备选标题 / 封面 / 渠道) separately so they are audited for banned phrases
        # without polluting body paragraph echo or character counts
        if idx <= 10 and stripped.startswith(">") and any(k in stripped for k in ("渠道", "备选标题", "封面")):
            meta_lines.append((idx, stripped.lstrip(">").strip()))
            continue
        if not stripped:
            if buf:
                paragraphs.append((buf_line, " ".join(buf)))
                buf = []
                buf_line = 0
            continue
        if stripped.startswith("#"):
            if buf:
                paragraphs.append((buf_line, " ".join(buf)))
                buf = []
                buf_line = 0
            paragraphs.append((idx, stripped))
            continue
        if buf_line == 0:
            buf_line = idx
        buf.append(stripped)

    if buf:
        paragraphs.append((buf_line, " ".join(buf)))
    return paragraphs, meta_lines, ref_start_line


def _clean_plain(text: str) -> str:
    # Remove markdown links [label](url) -> label, bold markers, etc.
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    s = re.sub(r"[*_`#>]", "", s)
    return s


def _char_count(text: str) -> int:
    return len(re.sub(r"[\s，。！？、；：,.!?;:（）()\[\]【】“”‘’\"'*_`#>\-]", "", text))


def _snippet(text: str, limit: int = 76) -> str:
    s = re.sub(r"\s+", " ", text).strip()
    return s if len(s) <= limit else s[: limit - 1] + "…"


# ---------------------------------------------------------------------------
# Core Checkers
# ---------------------------------------------------------------------------

def _check_title_quality(
    paragraphs: Sequence[Tuple[int, str]],
    meta_lines: Sequence[Tuple[int, str]],
    issues: List[Issue],
) -> None:
    title_candidates: List[Tuple[int, str]] = []
    for line_no, para in paragraphs[:3]:
        if para.startswith("# "):
            title_candidates.append((line_no, para.lstrip("# ").strip()))
            break
    for line_no, meta in meta_lines:
        if meta.startswith("备选标题"):
            parts = [p.strip() for p in re.split(r"[｜|]", meta) if p.strip()]
            for cand in parts[1:]:
                title_candidates.append((line_no, cand))

    seen_titles: set[str] = set()
    for idx, (line_no, title) in enumerate(title_candidates):
        if title in seen_titles:
            continue
        seen_titles.add(title)
        clauses = [c.strip() for c in re.split(r"[，,；;：:]", title) if c.strip()]
        substantive_clauses = [c for c in clauses if _char_count(c) >= 5]
        if idx == 0 and len(substantive_clauses) >= 3:
            issues.append(Issue(
                level="WARN",
                category="title_telegraph_calque",
                line=line_no,
                message=f"标题分成 {len(clauses)} 个实质分句（疑似电报式对仗/硬机翻拼贴）：建议改为单一主语或单冲突一口气贯通的反常识提问",
                snippet=title,
            ))
        if re.search(r"为什么反着做|那个星期[一二三四五六日天]归谁|这觉到底睡不睡", title):
            issues.append(Issue(
                level="ERROR",
                category="title_isolated_context",
                line=line_no,
                message="标题含冷读者无法自解释的悬空指代或拗口直译",
                snippet=title,
            ))
        if LEDGER_METAPHOR_RX.search(title):
            issues.append(Issue(
                level="ERROR",
                category="title_ledger_cliche",
                line=line_no,
                message="标题套用“算账”陈旧模板词（如“算错了一笔账”）：请直接给切身痛点与反常识冲突",
                snippet=title,
            ))


def _check_inline_and_phrase_bans(
    line_no: int,
    para: str,
    domain: str,
    allow_references: bool,
    is_heading: bool,
    issues: List[Issue],
) -> None:
    no_links = re.sub(r"\[[^\]]+\]\([^)]+\)", "", para)

    if domain == "daily":
        # 1. Inline academic citation markers like [1], [1,2], 【1】, 〔1〕, [E01], ¹, <sup>
        cite_m = re.findall(
            r"(?:\[\s*(?:\^|注|来源)?\s*\d{1,2}(?:\s*[-,，、–]\s*\d{1,2})*\s*\]"
            r"|【\s*\d{1,2}\s*】"
            r"|〔(?:sup:)?[^〕\n]{1,8}〕"
            r"|\[E\d{2,3}\]"
            r"|[（(]\s*(?:注|来源)\s*\d{1,2}\s*[）)]"
            r"|[¹²³⁰⁴-⁹]+"
            r"|<sup\b)",
            no_links,
            flags=re.I,
        )
        if cite_m and not is_heading:
            issues.append(Issue(
                level="ERROR",
                category="inline_citation_marker",
                line=line_no,
                message=f"个人媒体读者可见文本残留引用角标 {', '.join(cite_m)}：应零角标，出处自然融入句子、链接与口径移入独立事实台账",
                snippet=_snippet(para),
            ))
        # Bare or embedded http(s) URLs in reader-facing copy
        url_target = no_links if allow_references else para
        if re.search(r"https?://[^\s）)\]>\"']+", url_target):
            issues.append(Issue(
                level="WARN",
                category="bare_url_in_daily",
                line=line_no,
                message="个人媒体读者可见文本出现外部 URL 链接：出处请在句中自然交代，原始链接移入独立事实台账（资料归档型 Blog 可传 --allow-references）",
                snippet=_snippet(para),
            ))
        # 2. Academic disclaimer parentheses & preachy safety lines
        if not is_heading:
            for pat, lvl, msg in DAILY_FORBIDDEN_DISCLAIMER_PATTERNS:
                if re.search(pat, para):
                    issues.append(Issue(lvl, "academic_disclaimer_in_daily", line_no, msg, _snippet(para)))
            if re.search(r"留个问题[：:]", para):
                issues.append(Issue(
                    level="WARN",
                    category="mechanical_cta_tail",
                    line=line_no,
                    message="套路化互动尾巴“留个问题：”：个人随笔与公众号无需每篇挂同款提问尾巴，把最后一句判断落稳即停",
                    snippet=_snippet(para),
                ))

    plain = _clean_plain(para)
    for pat, lvl, msg in TRANSLATIONESE_PATTERNS:
        if re.search(pat, plain):
            issues.append(Issue(lvl, "translationese_and_calque", line_no, msg, _snippet(plain)))

    for pat, lvl, msg in SECOND_GEN_AI_PATTERNS:
        if re.search(pat, plain):
            issues.append(Issue(lvl, "ai_second_gen_cliche", line_no, msg, _snippet(plain)))

    for pat, lvl, msg in LEDGER_TEMPLATE_PATTERNS:
        if re.search(pat, plain):
            issues.append(Issue(lvl, "ledger_template_cliche", line_no, msg, _snippet(plain)))
    if domain == "daily" and re.search(r"这笔[账帐]", plain):
        issues.append(Issue(
            level="ERROR",
            category="ledger_template_cliche",
            line=line_no,
            message="“这笔账”套话：真谈花钱直接写实指的“这笔钱 / 这笔学费”，谈取舍直接写具体利弊",
            snippet=_snippet(plain),
        ))

    for pat, lvl, msg in CONTRIVED_METAPHOR_PATTERNS:
        if re.search(pat, plain):
            eff_lvl = lvl if domain == "daily" else "WARN"
            issues.append(Issue(eff_lvl, "contrived_wechat_metaphor", line_no, msg, _snippet(plain)))

    if domain == "daily":
        for pat, lvl, msg in FAUX_COLLOQUIAL_PATTERNS:
            if re.search(pat, plain):
                issues.append(Issue(lvl, "faux_colloquial_tic", line_no, msg, _snippet(plain)))


def _check_patterns(
    paragraphs: Sequence[Tuple[int, str]],
    meta_lines: Sequence[Tuple[int, str]],
    domain: str,
    allow_references: bool,
    issues: List[Issue],
) -> None:
    ledger_hits: List[Tuple[int, str]] = []
    binary_hits: List[Tuple[int, str]] = []
    em_dash_count = 0
    excl_lines: List[int] = []
    bold_sentences = 0
    list_bold_lines: List[Tuple[int, str]] = []

    for line_no, meta in meta_lines:
        _check_inline_and_phrase_bans(
            line_no=line_no,
            para=meta,
            domain=domain,
            allow_references=allow_references,
            is_heading=False,
            issues=issues,
        )

    for line_no, para in paragraphs:
        is_heading = para.startswith("#")
        _check_inline_and_phrase_bans(
            line_no=line_no,
            para=para,
            domain=domain,
            allow_references=allow_references,
            is_heading=is_heading,
            issues=issues,
        )

        plain = _clean_plain(para)
        # Long pre-modifier chain with >=3 "的" inside one short clause
        for clause in re.split(r"[，。！？；：,.!?;:]", plain):
            if len(clause) <= 34 and clause.count("的") >= 3:
                issues.append(Issue(
                    level="HINT",
                    category="long_modifier_chain",
                    line=line_no,
                    message=f"单分句连续出现 {clause.count('的')} 个“的”（欧化长定语链嫌疑）：建议拆成两句主动短句",
                    snippet=clause.strip(),
                ))

        # 5. Work-domain defensive gate repetition
        if domain == "work":
            for pat, lvl, msg in WORK_GATE_PATTERNS:
                if re.search(pat, plain, flags=re.I):
                    issues.append(Issue(lvl, "work_defensive_gate_tone", line_no, msg, _snippet(plain)))

        # 6. Accumulate ledger metaphors & binary contrasts
        for m in LEDGER_METAPHOR_RX.finditer(plain):
            ledger_hits.append((line_no, m.group(0)))

        for brx in BINARY_CONTRAST_RXES:
            for m in brx.finditer(plain):
                binary_hits.append((line_no, m.group(0)))

        # 7. Punctuation & bold golden sentence checks for daily articles
        if domain == "daily" and not is_heading:
            em_dash_count += plain.count("——")
            if "！" in plain or "!" in plain:
                excl_lines.append(line_no)
            if re.match(r"^(?:[-*\d.、]+\s*)?\*\*[^*：:\n]{1,20}[：:]\*\*", para):
                list_bold_lines.append((line_no, _snippet(para)))
            bold_spans = re.findall(r"\*{2,}([^*\n]{6,})\*{2,}", para)
            bold_sentences += len(bold_spans)

    if len(ledger_hits) >= 2:
        sample = "、".join(f"L{ln}「{w}」" for ln, w in ledger_hits[:5])
        issues.append(Issue(
            level="ERROR" if domain == "daily" else "WARN",
            category="ledger_metaphor_overuse",
            line=ledger_hits[0][0],
            message=f"全文出现 {len(ledger_hits)} 处“算账”模板表达（{sample}）：必须彻底清零比喻性“XX账/算X账”，改回实指的“这笔钱/这笔学费”或具体差异",
        ))

    total_chars = sum(_char_count(_clean_plain(p)) for _, p in paragraphs)
    max_binary = max(2, total_chars // 1400)
    if len(binary_hits) > max_binary:
        sample = "；".join(f"L{ln}「{_snippet(w, 24)}」" for ln, w in binary_hits[:4])
        issues.append(Issue(
            level="WARN",
            category="binary_contrast_density",
            line=binary_hits[0][0],
            message=f"二元对比骨架全文共 {len(binary_hits)} 处（建议上限 ≤ {max_binary} 处）：{sample}。请将次要处改为直给正向陈述",
        ))

    if domain == "daily":
        if em_dash_count > 1:
            issues.append(Issue(
                level="WARN",
                category="em_dash_overuse",
                line=0,
                message=f"日常文章出现 {em_dash_count} 处破折号“——”（默认要求极少用或零破折号）：请拆成短句或改用逗号/冒号",
            ))
        if excl_lines:
            issues.append(Issue(
                level="WARN",
                category="exclamation_in_daily",
                line=excl_lines[0],
                message=f"日常文章在行 {excl_lines[:5]} 使用了感叹号（默认以句号和问号为主，零情绪感叹号）",
            ))
        for ln, snip in list_bold_lines:
            issues.append(Issue(
                level="WARN",
                category="mechanical_list_bold",
                line=ln,
                message="检测到 AI 说明书式“**小标题：**”机械加粗：日常文章应改为自然散文推进，加粗只留给独立成句的点睛金句",
                snippet=snip,
            ))
        if total_chars >= 1200 and bold_sentences == 0:
            issues.append(Issue(
                level="HINT",
                category="missing_golden_bold",
                line=0,
                message="长文未检测到任何粗体金句：公众号/长文建议精选 3–6 句独立成句的核心反差判断加粗（或高亮），方便手机读者抓锚点",
            ))


def _normalize_frame(sentence: str) -> str:
    """Normalize common synonym slots to catch structural sandwich repetition."""
    s = re.sub(r"^(?:但|可|而|不过|其实|然而|如今|现在|今天|这几年|最近)+", "", sentence.strip())
    s = re.sub(r"(?:很多人|大家|不少人|大多数人|普通人|外人|人们)", "<CROWD>", s)
    s = re.sub(
        r"(?:一堆|满屏|十几个|多个|各种)?(?:多智能体工具|智能体终端|AI\s*工具|AI\s*窗口|AI\s*助手|终端窗口|命令行)",
        "<AITOOL>",
        s,
    )
    s = re.sub(r"[，,、\s“”\"'‘’（）()]", "", s)
    return s


def _content_ngrams(sentence: str, n: int = 4) -> Tuple[str, set[str]]:
    norm = _normalize_frame(sentence)
    # Keep CJK characters and normalized slot tags collapsed into single tokens ("众", "器")
    compact = norm.replace("<CROWD>", "众").replace("<AITOOL>", "器")
    cjk = "".join(ch for ch in compact if ("\u4e00" <= ch <= "\u9fff"))
    if len(cjk) < n:
        return cjk, set()
    stop_grams = {"这个时候", "在这件事", "在这样的", "更重要的", "与此同时", "在这个过"}
    grams = {cjk[i : i + n] for i in range(len(cjk) - n + 1) if cjk[i : i + n] not in stop_grams}
    return cjk, grams


def _span_count_and_max(cjk: str, shared_grams: set[str], n: int = 4) -> Tuple[int, int]:
    covered = [False] * len(cjk)
    for g in shared_grams:
        start = 0
        while True:
            pos = cjk.find(g, start)
            if pos == -1:
                break
            for k in range(pos, pos + n):
                covered[k] = True
            start = pos + 1
    spans = 0
    max_len = 0
    cur = 0
    for flag in covered:
        if flag:
            cur += 1
            if cur > max_len:
                max_len = cur
        else:
            if cur > 0:
                spans += 1
                cur = 0
    if cur > 0:
        spans += 1
    return spans, max_len


def _shared_span_stats(cjk_a: str, cjk_b: str, shared_grams: set[str], n: int = 4) -> Tuple[int, int, bool]:
    """Return (min_disjoint_spans, min_max_span_len, touches_normalized_slot)."""
    if not shared_grams:
        return 0, 0, False
    touches_slot = any(("众" in g or "器" in g) for g in shared_grams)
    spans_a, max_a = _span_count_and_max(cjk_a, shared_grams, n=n)
    spans_b, max_b = _span_count_and_max(cjk_b, shared_grams, n=n)
    return min(spans_a, spans_b), min(max_a, max_b), touches_slot


def _check_repetition(paragraphs: Sequence[Tuple[int, str]], issues: List[Issue]) -> None:
    # Include un-hashed body headings and paragraphs for echo checks (exclude top H1 title)
    body_paras = [(ln, _clean_plain(p)) for idx, (ln, p) in enumerate(paragraphs) if not (idx == 0 and p.startswith("# "))]
    total_chars = sum(_char_count(p) for _, p in body_paras)

    # 1. Cross-paragraph sentence frame & 4-gram collision (catches sandwich echo while allowing single topic-noun continuity!)
    sent_records: List[Tuple[int, int, str, str, set[str]]] = []  # (para_idx, line_no, raw_sent, cjk, ngrams)
    for p_idx, (ln, para) in enumerate(body_paras):
        for sent in re.split(r"[。！？!?]", para):
            sent = sent.strip()
            if _char_count(sent) < 10:
                continue
            cjk, grams = _content_ngrams(sent, n=4)
            if len(grams) >= 4:
                sent_records.append((p_idx, ln, sent, cjk, grams))

    reported_pairs: set[Tuple[int, int]] = set()
    for i in range(len(sent_records)):
        p_i, ln_i, s_i, cjk_i, g_i = sent_records[i]
        for j in range(i + 1, len(sent_records)):
            p_j, ln_j, s_j, cjk_j, g_j = sent_records[j]
            if p_i == p_j:
                continue
            shared = g_i & g_j
            if len(shared) < 2:
                continue
            spans, max_span_len, touches_slot = _shared_span_stats(cjk_i, cjk_j, shared, n=4)
            # Ignore a single short literal topic-noun phrase (<=9 chars, no synonym-slot frame, <42% of shorter sentence)
            shorter_cjk = max(1, min(len(cjk_i), len(cjk_j)))
            if spans == 1 and not touches_slot and max_span_len <= 9 and (max_span_len / shorter_cjk) < 0.42:
                continue
            min_grams = max(1, min(len(g_i), len(g_j)))
            para_gap = abs(p_j - p_i)
            is_near_echo = para_gap <= 4 and (
                touches_slot or spans >= 2 or max_span_len >= 9 or (len(shared) / min_grams >= 0.30)
            )
            is_global_echo = len(shared) >= 4 and (spans >= 2 or max_span_len >= 10) and (len(shared) / min_grams >= 0.30)
            if (is_near_echo or is_global_echo) and (ln_i, ln_j) not in reported_pairs:
                reported_pairs.add((ln_i, ln_j))
                issues.append(Issue(
                    level="ERROR" if is_near_echo else "WARN",
                    category="cross_paragraph_sentence_echo",
                    line=ln_j,
                    message=(
                        f"跨段表达/句架重复（与第 {ln_i} 行高度撞车，相隔 {para_gap} 段）："
                        f"L{ln_i}「{_snippet(s_i, 36)}」 vs L{ln_j}「{_snippet(s_j, 36)}」。"
                        f"同一切入画面或论点只准出场一次，请删并其中一处"
                    ),
                    snippet=_snippet(s_j),
                ))

    # 2. Connector tic density (e.g., 反倒 / 反而 / 偏偏 / 恰恰)
    scale = max(1.0, total_chars / 2500.0)
    full_body = "\n".join(p for _, p in body_paras)
    fandao_total = full_body.count("反倒") + full_body.count("反而")
    fandao_cap = int(round(3 * scale))
    if fandao_total > fandao_cap:
        lines_hit = [ln for ln, p in body_paras if ("反倒" in p or "反而" in p)]
        issues.append(Issue(
            level="WARN",
            category="connector_tic_echo",
            line=lines_hit[0] if lines_hit else 0,
            message=(
                f"转折口癖粘滞：“反倒/反而”全文共出现 {fandao_total} 次（建议上限 ≤ {fandao_cap} 次，出现在行 {lines_hit[:6]}）。"
                f"请删掉部分显性转折词或与“却 / 结果 / 可”自然轮换"
            ),
        ))

    for tic, base_cap in CONNECTOR_TICS.items():
        if tic in ("反倒", "反而"):
            continue
        cnt = full_body.count(tic)
        cap = max(base_cap, int(round(base_cap * scale)))
        if cnt > cap:
            lines_hit = [ln for ln, p in body_paras if tic in p]
            issues.append(Issue(
                level="WARN",
                category="connector_tic_echo",
                line=lines_hit[0] if lines_hit else 0,
                message=f"口癖词“{tic}”全文出现 {cnt} 次（建议上限 ≤ {cap} 次，行 {lines_hit[:5]}），避免单一连接词刷屏",
            ))

    # 3. Vivid predicate / metaphor echo across paragraphs (e.g., 发怵 used twice in 3 paragraphs)
    for word in VIVID_ECHO_WORDS:
        hit_paras = [(idx, ln, p) for idx, (ln, p) in enumerate(body_paras) if word in p]
        total_occurrences = sum(p.count(word) for _, _, p in hit_paras)
        if total_occurrences >= 2:
            # Check if within 6 paragraphs of each other or >=3 globally
            close_pair = any(
                abs(hit_paras[k + 1][0] - hit_paras[k][0]) <= 6
                for k in range(len(hit_paras) - 1)
            )
            if close_pair or total_occurrences >= 3 or len(hit_paras) == 1:
                lines_str = ", ".join(f"L{ln}" for _, ln, _ in hit_paras)
                issues.append(Issue(
                    level="WARN",
                    category="vivid_word_echo",
                    line=hit_paras[-1][1],
                    message=(
                        f"特色词“{word}”重复出现了 {total_occurrences} 次（{lines_str}）："
                        f"具象状态词/比喻词在邻近段落复读会暴露 AI 词汇粘滞，全文原则上只用 1 次"
                    ),
                    snippet=_snippet(hit_paras[-1][2]),
                ))


# ---------------------------------------------------------------------------
# Public API & CLI Entrypoint
# ---------------------------------------------------------------------------

def check_text(
    raw_text: str,
    domain: str = "daily",
    allow_references: bool = False,
) -> Dict[str, object]:
    if domain not in ("daily", "work"):
        raise ValueError(f"domain must be 'daily' or 'work', got {domain!r}")
    normalized_text = _strip_html_if_needed(raw_text)
    lines = normalized_text.splitlines()
    paragraphs, meta_lines, ref_start = _extract_body_paragraphs(lines)

    issues: List[Issue] = []
    _check_title_quality(paragraphs, meta_lines, issues)
    _check_patterns(paragraphs, meta_lines, domain=domain, allow_references=allow_references, issues=issues)
    _check_repetition(paragraphs, issues)

    if domain == "daily" and not allow_references and ref_start <= len(lines):
        issues.append(Issue(
            level="WARN",
            category="trailing_reference_in_reader_copy",
            line=ref_start,
            message="个人媒体读者正文末尾挂有“参考来源/参考文献”区块：面向公众号/小红书/X 读者交付时，应将文献链接与数据口径移入独立的编辑事实台账（资料归档型 Blog 可传 --allow-references）",
            snippet=_snippet(lines[ref_start - 1]),
        ))

    counts = {"ERROR": 0, "WARN": 0, "HINT": 0}
    for it in issues:
        counts[it.level] = counts.get(it.level, 0) + 1

    body_chars = sum(_char_count(_clean_plain(p)) for _, p in paragraphs if not p.startswith("#"))
    return {
        "schema": "my-voice.check/1",
        "domain": domain,
        "allow_references": allow_references,
        "body_chars": body_chars,
        "paragraph_count": len([p for _, p in paragraphs if not p.startswith("#")]),
        "reference_section_line": ref_start if ref_start <= len(lines) else None,
        "counts": counts,
        "ok": counts["ERROR"] == 0 and counts["WARN"] == 0,
        "issues": [asdict(it) for it in issues],
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="my-voice deterministic anti-AI, anti-translationese & anti-repetition checker")
    parser.add_argument("path", help="Path to Markdown, plain text, or HTML draft")
    parser.add_argument("--domain", choices=("daily", "work"), default="daily", help="Target register: daily (WeChat/Blog/XHS) or work (BP/GTM/Report)")
    parser.add_argument("--allow-references", action="store_true", help="Allow trailing reference section in archival blog drafts")
    parser.add_argument("--json", action="store_true", help="Output structured JSON report")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on WARN as well as ERROR")
    args = parser.parse_args(argv)

    target = Path(args.path).expanduser()
    if not target.is_file():
        print(f"File not found: {target}", file=sys.stderr)
        return 2

    report = check_text(
        target.read_text(encoding="utf-8"),
        domain=args.domain,
        allow_references=args.allow_references,
    )
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        counts = report["counts"]
        print(
            f"[my-voice check] domain={report['domain']} chars={report['body_chars']} "
            f"ERROR={counts['ERROR']} WARN={counts['WARN']} HINT={counts['HINT']}"
        )
        for item in report["issues"]:
            loc = f":L{item['line']}" if item["line"] else ""
            print(f"  {item['level']}{loc} [{item['category']}] {item['message']}")
            if item["snippet"]:
                print(f"      -> {item['snippet']}")
        if not report["issues"]:
            print("  PASS: zero AI-cliché, translationese, or repetition warnings detected.")

    if report["counts"]["ERROR"] > 0:
        return 1
    if args.strict and report["counts"]["WARN"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
