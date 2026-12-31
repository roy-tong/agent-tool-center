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
import unicodedata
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
    (r"有多相反", "ERROR", "说清两边具体怎么做，别把程度词逐字译回来。"),
    (r"是多么的?[^，。！？\n]{1,8}", "WARN", "欧化感叹/程度从句（how X it is）：改为地道动补短句"),
    (r"从一边(?:换|跳|走|转)到另一边", "ERROR", "硬机翻空间指代（from one side to the other）：直接写具体行业/公司切换（如“从软件跳到硬件”）"),
    (r"(?:一堆|多个)?智能体终端", "ERROR", "生硬汉化伪术语（agent terminals）：改为日常真词“AI 窗口 / 黑框命令行”或直接用 Agent"),
    (r"多智能体(?:工具|编排|协同框架|工作台)", "WARN", "半洋汉化复合词（multi-agent tools/orchestration）：日常文章优先说“同时开几个 AI 助手 / 让几个 AI 分工配合”"),
    (r"受控自动化(?:框架|机制)?", "ERROR", "硬译工程词（controlled automation）：直接写具体人机配合动作（如“AI 备好草稿，人看一眼点发送”）"),
    (r"零修改通过率", "ERROR", "自造机翻指标（zero-edit acceptance）：直接写“多少比例的草稿一字未改直接发出”"),
    (r"批下来的范围", "ERROR", "拙劣直译（approved scope）：直接用准确日常词“权限设计 / 审批权限”"),
    (r"直接盖过去", "ERROR", "明确谁做了什么。若模型已经能做某项工作，写出那项工作。"),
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
    (r"(?:AI\s*)?兜底执行", "ERROR", "写明哪件事交给 AI，哪件事还要人决定。"),
    (r"(?:把|将)[^。！？\n]{0,22}(?:灵感|发现|观察|好奇心|洞察|思考|火花|想法)[^。！？\n]{0,8}喂给(?:了)?\s*(?:大模型|AI|模型)", "WARN", "把比喻还原成动作。想法具体是什么？告诉 AI 后，哪一步跟着变了？"),
    (r"(?:大脑|脑子|人脑).{0,6}(?:扩容|打补丁|系统更新|装插件)|(?:扩容|打补丁).{0,8}(?:人脑|脑子|大脑)", "WARN", "别替模型和人硬凑一组工程比喻。写人读到哪一步跟不上了。"),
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
    (r"老实去医院查[，,]?不能硬撑", "HINT", "确认这句是否属于作者原话。保留必要的安全信息，避免擅自替作者加一句说教。"),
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
    if re.search(r"<(?:section|p|div|article|figure|figcaption|sup|h[1-6]|svg|img|strong|li|script|style)\b", raw, re.I):
        raw = re.sub(r"<!--.*?-->", "", raw, flags=re.S)
        text = re.sub(r"<script\b[^>]*>.*?</script>", "", raw, flags=re.S | re.I)
        text = re.sub(r"<style\b[^>]*>.*?</style>", "", text, flags=re.S | re.I)
        # Keep visible SVG labels and image descriptions. Never scan embedded image bytes.
        text = re.sub(r"""<img\b[^>]*?\balt\s*=\s*(["'])(.*?)\1[^>]*>""",
                      lambda m: "\n\n图注 " + m[2] + "\n\n" if m[2] else "", text, flags=re.I|re.S)
        text = re.sub(r"<figcaption\b[^>]*>", "\n\n图注 ", text, flags=re.I)
        text = re.sub(r"<h1\b[^>]*>", "\n\n# ", text, flags=re.I)
        text = re.sub(r"<h[2-6]\b[^>]*>", "\n\n## ", text, flags=re.I)
        text = re.sub(r"<sup\b[^>]*>(.*?)</sup>", r"〔sup:\1〕", text, flags=re.S | re.I)
        text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
        text = re.sub(r"</(?:p|div|section|article|h[1-6]|li|blockquote|figcaption|figure|text|svg|tr)>", "\n\n", text, flags=re.I)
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
    in_references = False

    for idx, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        # Detect start of trailing reference section
        heading_clean = re.sub(r"^[#>*\-\s\d.、]+|[：:*]+$", "", stripped)
        if heading_clean in (*REFERENCE_SECTION_HEADERS, "参考来源与数据说明", "参考资料与说明", "参考文献与注释"):
            if buf:
                paragraphs.append((buf_line, " ".join(buf)))
                buf = []
            ref_start_line = min(ref_start_line, idx)
            in_references = True
            # Continue scanning. A reference heading must not hide a later section.
            buf_line = 0
            continue
        if in_references and re.match(r"^(?:\[\d+\]|\d+[.、]|[-*]\s+|https?://)", stripped):
            continue
        if stripped:
            in_references = False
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
    for line_no, title in title_candidates:
        if title in seen_titles:
            continue
        seen_titles.add(title)
        clauses = [c.strip() for c in re.split(r"[，,；;：:]", title) if c.strip()]
        substantive_clauses = [c for c in clauses if _char_count(c) >= 5]
        if len(substantive_clauses) >= 3:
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
    no_links = re.sub(r"(\[[^\]]+\])\([^)]+\)", r"\1", para)

    if domain == "daily":
        # 1. Inline academic citation markers like [1], [1,2], 【1】, 〔1〕, [E01], ¹, <sup>
        cite_m = re.findall(
            r"(?:[\[［【]\s*(?:\^|注|来源)?\s*\d+(?:\s*[-,，、–]\s*\d+)*\s*[\]］】]"
            r"|〔(?:sup:)?[^〕\n]{1,8}〕"
            r"|\[E\d{2,3}\]"
            r"|[（(]\s*(?:注|来源)\s*\d{1,2}\s*[）)]"
            r"|[¹²³⁰⁴-⁹]+"
            r"|<sup\b)",
            no_links,
            flags=re.I,
        )
        if cite_m:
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

    financial = re.sub(r"(?:运费|金额|单价|费用|工时|利息|总价|成本|工资)(?:又|重新)?算了两遍", "", plain)
    for pat, lvl, msg in LEDGER_TEMPLATE_PATTERNS:
        if re.search(pat, financial):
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
        if pat == "缓冲带" and re.search(r"(?:公路|道路|路边|高速|绿化|河岸|绿地|生态|隔离|防火).{0,8}缓冲带", plain):
            continue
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
                message="长文未见加粗。检查正文里是否有值得重读的原句，可原地加粗，无需凑数或另做摘录卡。",
            ))


def _normalize_frame(sentence: str) -> str:
    """Normalize common synonym slots to catch structural sandwich repetition."""
    s = re.sub(r"^(?:但|可|而|不过|其实|然而|如今|现在|今天|这几年|最近)+", "", sentence.strip())
    s = re.sub(r"(?:很多人|大家|不少人|大多数人|普通人|外人|人们)", "<CROWD>", s)
    s = re.sub(
        r"(?:一堆|满屏的?|十几个|多个|各种)?\s*(?:多智能体工具|多窗口工具|智能体终端|AI\s*工具|AI\s*窗口|AI\s*助手|终端窗口|命令行)",
        "<AITOOL>",
        s,
    )
    s = re.sub(r"一看见|一看到|看见|面对|看着|望着", "看到", s)
    s = re.sub(r"心里发毛|打怵|发怵|心里没底", "发怵", s)
    s = re.sub(r"头一个反应|第一反应|下意识", "第一反应", s)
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
            if _char_count(sent) < 8:
                continue
            cjk, grams = _content_ngrams(sent, n=4)
            if len(grams) >= 4 or ("器" in cjk and "众" in cjk and len(grams) >= 3):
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
            # CJK-only features lose quantities. A measured change deserves to stay.
            units = r"\d+(?:\.\d+)?\s*(?:%|％|元|人|张|件|秒|分(?:钟)?|小时|天|台|份|次|单|个|万|亿)"
            values_i, values_j = (re.findall(units, s) for s in (s_i, s_j))
            if values_i and values_j and values_i != values_j:
                # Different measurements may be a useful comparison. Changing a
                # window count should not excuse repeating a whole reaction.
                if "发怵" not in cjk_i or "发怵" not in cjk_j:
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
                        f"对读第 {ln_i}、{ln_j} 行。"
                        f"L{ln_i}「{_snippet(s_i, 36)}」 vs L{ln_j}「{_snippet(s_j, 36)}」。"
                        f"后句若只复述前面的判断就删掉。保留新动作、证据或结论。"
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

def _check_reader_editing(lines: Sequence[Tuple[int, str]], issues: List[Issue],
                          credits: Sequence[Tuple[str, str]]) -> None:
    """Review cues, not assertions about the author's intent or factual accuracy."""
    plain = [(ln, _clean_plain(p).strip()) for ln, p in lines]
    for account, title in credits:
        # A mention anywhere in a bibliography does not establish which title belongs to whom.
        pair = re.compile(re.escape(account) + r'[」”】]?\s*(?:公众号)?\s*(?:的|在|发表的|[·｜:：])?\s*《'
                          + re.escape(title) + '》')
        if not any(pair.search(p) for _, p in plain):
            issues.append(Issue("ERROR", "missing_article_credit", 0,
                                f"请核对署名，未找到「{account}」与《{title}》的对应关系。"))

    for ln, p in plain:
        def report(level: str, category: str, message: str) -> None:
            issues.append(Issue(level, category, ln, message, _snippet(p)))

        if re.search(r"(?:^|\s|[✦★])(?:金句高亮|金句摘录|高亮金句|本节金句|金句卡)(?:\s|[·｜:：]|$)", p):
            report("ERROR", "detached_highlight", "去掉金句标签与重复摘录，直接在正文原句上加粗。")
        if re.search(r"(?:牌桌备忘|管理落地速查|[一二三四五六七八九十\d]+维边界表|生存[一二三四五六七八九十\d]+律)", p):
            report("WARN", "summary_insert", "这块速查表是否重复了上文？随笔里只保留新信息，独立清单另行处理。")
        if re.search(r"[（(][^）)]{8,}(?:均?受其启发|均?出自该文|引自该文|引用自|参考了|引用了)[^）)]*[）)]", p):
            report("WARN", "credit_explanation", "保留公众号名和篇名，把逐段借用说明移到编辑资料。")
        if re.search(r"(?:^|\s|、)(?:图[注说片]?\s*\d*|插图|配图|封面)\s*[.·：:｜| 、]|[（(]定制编辑部", p):
            abstractions = set(re.findall(r"底座|牌桌|吹泡泡|海军|陆军|条条|裂痕|沉默长高|重资产|经营归因|长周期|短周期|收权|周期考核|全链路", p))
            if len(abstractions) >= 2 or "定制编辑部" in p:
                report("WARN", "caption_abstraction", "遮住正文再读图注。能说清谁在做什么吗？删去制作标签和需要猜的比喻。")
        if re.search(r"(?:^|[。！？])换(?:成|作)?我[，,]我也(?:挺|很|特别)?(?:喜欢|愿意|认同|同意)[。！]?(?:$|\s)", p):
            report("WARN", "empty_reaction", "先试删这句附和。若没有新判断，直接进入作者要问的问题。")
        if re.search(r"我更想知道[，,]", p):
            report("HINT", "spoken_cadence", "朗读后半句。引出具体追问时，作者亲改用过“我更想知道的是，……”。")
        if re.search(r"条件(?:好|宽裕)[，,]可以多(?:挑|选|看)几个[。，]", p):
            report("HINT", "missing_object", "让没看过上文的读者试读。挑几个什么？这条建议是否回答了家长的选择？")
        if re.search(r"(?:当然|显然|自然).{0,16}(?:看不出|不能说明|不能证明|说明不了).{0,45}我只(?:是|想)觉得", p):
            report("HINT", "unsupported_pivot", "前句否定了证据的解释力，下一句又凭感觉转向建议。试删掉这项研究，看建议本身有没有依据。")
        if (re.match(r"^(?:比方说|举个例子|假设|比如说|打个比方)", p) and _char_count(p) >= 160
                and len(re.findall(r"[。？！]", p)) >= 5):
            report("HINT", "long_example", "把例子缩成两句话试读。它支持哪个判断？若要再讲一个故事才能接回主题，先删支线。")

        # Repetition inside one paragraph is outside the cross-paragraph comparison.
        seen = set()
        for sentence in re.split(r"[。！？!?]", p):
            key = re.sub(r"[\s，,、]", "", sentence)
            if len(key) >= 9 and key in seen:
                report("WARN", "within_paragraph_echo", "同一段重复了完整句子。保留信息更清楚的一处。")
                break
            seen.add(key)

    # Do not automatically rewrite a transition. Show the two passages for comparison.
    section_start = 0
    for i, (ln, p) in enumerate(plain):
        if re.match(r"^(?:#{1,6}\s+|[一二三四五六七八九十]+、)", lines[i][1]):
            section_start = i + 1
            continue
        pivot = re.search(r"(?:^|[。！？]\s*)(?:不过|可是|但是|所以|因此|说到底)[，,]?"
                          r"[^。！？]{0,45}(?:考试|考核|每周交|交作业|打分|提满|规定.{0,8}问题)", p)
        if pivot:
            prior = " ".join(s for _, s in plain[max(section_start, i-3):i]) + p[:pivot.start()]
            if re.search(r"并行|同时(?:管|惦记|开|做)|分头|多线", prior) and not re.search(
                    r"考核|考试|作业|打分|评判|衡量|考察|评估", prior):
                issues.append(Issue("HINT", "topic_shift", ln,
                                    "前面谈分工或并行，这里转到考核。两者有什么关系？若只为结尾的笑话，考虑挪段或删除。",
                                    _snippet(prior[-36:], 36) + " → " + _snippet(p[pivot.start():].lstrip("。！？ "), 42)))
        if not re.search(r"发散(?:性)?思维|ADHD|注意缺陷|多动症", p, re.I):
            continue
        prior = plain[max(section_start,i-9):i]
        for j, (start, paragraph) in enumerate(prior):
            if not re.match(r"(?:比方说|举个例子|假设|比如说|打个比方)", paragraph):
                continue
            setup = "".join(s for _, s in prior[j:])
            if (_char_count(setup) >= 95 and re.search(r"走神|分心|坐不住", setup)
                    and not re.search(r"发散|ADHD|注意缺陷|多动症", setup, re.I)):
                issues.append(Issue("HINT", "example_to_claim", ln,
                                    f"从第 {start} 行铺垫到这里才提出判断。例子能说明哪件事？不要把一次分心推成诊断或能力优势。",
                                    _snippet(paragraph, 36) + " → " + _snippet(p, 42)))
                break


def _comparison_text(value: str) -> str:
    """Ignore emphasis, full-width typography and spaces, not words or numbers."""
    value = unicodedata.normalize("NFKC", _clean_plain(value))
    value = re.sub(r"(?<!\d)[.,]|[.,](?!\d)", "", value)
    return re.sub(r"[\s，。！？、；：!?;:「」“”\"'‘’…—]", "", value)


def _apply_edits(paragraphs, meta_lines, edits, issues):
    """Author corrections apply to this draft. Never save them as global preferences."""
    if not isinstance(edits, dict) or set(edits) - {"keep", "drop", "replace"}:
        raise ValueError("改稿记录应为仅含 keep、drop、replace 的 JSON 对象")
    keep, drop, changes = edits.get("keep", []), edits.get("drop", []), edits.get("replace", {})
    if not isinstance(keep, list) or not isinstance(drop, list) or not isinstance(changes, dict):
        raise ValueError("keep 和 drop 用数组，replace 用原句到亲改句的映射")
    phrases = [*keep, *drop, *changes, *changes.values()]
    if not all(isinstance(s, str) and _comparison_text(s) for s in phrases):
        raise ValueError("每一条编辑要求都要有可核对的文字")
    # Check replacements in the body, not in metadata, quoted instructions or a title.
    body = [_comparison_text(p) for _, p in paragraphs if not p.startswith(("#", ">"))]
    visible = [(ln, _comparison_text(p)) for ln, p in sorted([*paragraphs, *meta_lines])]
    wanted = [*keep, *changes.values()]
    for phrase in wanted:
        needle = _comparison_text(phrase)
        if not any(needle in p for p in body):
            issues.append(Issue("ERROR", "author_edit_missing", 0,
                                "正文没找到指定保留的亲改。核对原话，别让摘要或标题代替正文。", _snippet(phrase)))
    for old in dict.fromkeys([*drop, *changes]):
        needle = _comparison_text(old)
        replacement = _comparison_text(changes.get(old, ""))
        _, deleted_grams = _content_ngrams(old, n=3)
        for ln, p in visible:
            # A correction can extend the original phrase, e.g. adding 的是.
            remaining = p.replace(replacement, "") if replacement else p
            if needle in remaining:
                issues.append(Issue("ERROR", "author_edit_reverted", ln,
                                    "此处仍有作者删过或改过的说法。检查附近的铺垫、引语和后文结论。", _snippet(old)))
            elif len(deleted_grams) >= 9 and remaining:
                # Near matches are candidates for review, not mechanical deletions.
                _, current = _content_ngrams(remaining, n=3)
                if len(current & deleted_grams) / len(deleted_grams) >= 0.65:
                    issues.append(Issue("HINT", "possible_edit_echo", ln,
                                        "这段和删过的原句仍有较长重合。检查是否换词重说，或确实有新信息。",
                                        _snippet(old)))


def _check_attribution(paragraphs, source, issues):
    """Surface first-person claims that need source review. Absence is not proof."""
    original = _comparison_text(_strip_html_if_needed(source))
    for ln, p in paragraphs:
        if p.startswith(("#", ">")):
            continue
        for sentence in re.split(r"(?<=[。！？])", _clean_plain(p)):
            sentence = sentence.strip()
            if not sentence or re.search(r"假如|假设|要是|如果|比方说|想象一下", sentence):
                continue
            if not re.search(r"我(?:也)?(?:原本|原来|起初|最初|一直以为|当时以为|本以为|后来才|突然|这才|才意识到|意识到|从没想过|曾经|亲自|亲眼|亲身|试过|做过|测过|女儿|儿子|家孩子|跟.{1,10}说|对.{1,10}说)"
                             r"|(?:对方|老师|同事|朋友|客户|她|他)(?:接着|又|突然|转头)?(?:反问|追问|问了?|告诉|对)我", sentence):
                continue
            claim = _comparison_text(sentence)
            if len(claim) >= 5 and claim not in original:
                issues.append(Issue("HINT", "verify_attribution", ln,
                                    "材料里没找到同样的说法。请核对是谁的经历、话或想法。转述可以保留，不能替作者补情节。",
                                    _snippet(sentence)))


def _check_flow(paragraphs, issues):
    """Flag possible gaps for review, without guessing an author's position."""
    section = []
    for ln, raw in paragraphs:
        p = _clean_plain(raw).strip()
        if re.match(r"^(?:#{1,6}\s+|[一二三四五六七八九十]+、)", raw):
            section = []
            continue
        if not p or p.startswith(("图注 ", "本文参考了", "本文引用了")):
            continue
        # Long detours are often several very short paragraphs, not one long string.
        if re.match(r"^(?:比如[说呢]?|比方说|举个例子|打个比方|假设|假如)", p):
            section = [(ln, p)]
        elif section:
            section.append((ln, p))
            if re.match(r"^(?:我想[，,]|我的意思是|我想说的|我更想知道|我觉得|这说明|所以|这才是|这就是|这也是|也就是说)", p):
                setup = "".join(text for _, text in section[:-1])
                # A short sequence of complete scenes may bury the point as much as one long example.
                setup_length = _char_count(setup)
                full_sentences = len(re.findall(r"[。！？]", setup))
                if (len(section) >= 4 and (setup_length >= 110 or (setup_length >= 85 and full_sentences >= 3))
                        and not any(
                            it.line == ln and it.category == "example_to_claim" for it in issues)):
                    issues.append(Issue("HINT", "delayed_point", ln,
                                        f"第 {section[0][0]} 行开始举例，经过 {len(section)-1} 段才出现这句判断。先试读判断，再保留能支持它的细节。",
                                        _snippet(section[0][1], 32) + " → " + _snippet(p, 46)))
                section = []
            elif len(section) > 12:
                section = []
        if re.search(r"(?:实验|研究|筛查|调查|测试|样本)", p) and re.search(
                r"(?:以后|未来|所以|因此|可见|这说明|足以|这意味着|由此|到了).{0,60}(?:占了优势|更适合|更擅长|更会|更容易|一定能|注定|都能|天生)", p):
            issues.append(Issue("HINT", "evidence_scope", ln,
                                "把实验实际测的事和后一句预测各说一遍。换了人群、任务或场景，要交代中间依据，或只保留可支持的结论。",
                                _snippet(p, 100)))
        if re.search(r"(?<!不是)(?<!以为)(?:这类|这些|所有|任何|不管|无论|只要)[^。！？]{0,35}(?:全栽在|肯定|永远|一定|必然|注定|都[会能得]|绝对|根本不可能)|(?:AI|大模型|它)(?:却|可|也)?永远(?:不|没)", p):
            issues.append(Issue("HINT", "claim_strength", ln,
                                "这里把判断推广到了所有人或所有情形。核对作者有没有说得这么绝对，例子支持多大范围？", _snippet(p)))
        if re.search(r"(?:真正|其实|归根结底).{0,14}(?:取决于|关键在于|考验的|最稀缺的|拉开差距的|决定.{0,6}的|最重要的)", p):
            issues.append(Issue("HINT", "abstract_recap", ln,
                                "先遮住这句。若上文已说清同一件事，直接删，不要再提炼一句口号。", _snippet(p)))


def _reading_order(paragraphs: Sequence[Tuple[int, str]]) -> List[dict]:
    """Extract a short, verbatim reading path. No generated rationale or quality score."""
    groups = []
    heading, body = "", []
    for ln, raw in paragraphs:
        if re.match(r"^(?:#{1,6}\s+|[一二三四五六七八九十]+、)", raw):
            if body:
                groups.append((heading, body))
                body = []
            heading = _clean_plain(raw).strip()
            continue
        text = _clean_plain(raw).strip()
        if text and not re.match(r"^(?:图注 |图\s*\d+\s*[·.：:]|本文(?:参考|引用)了|公众号[「“])", text):
            body.append((ln, text))
    if body:
        groups.append((heading, body))
    rows = []
    for i, (heading, block) in enumerate(groups):
        first, last = block[0], block[-1]
        nxt = groups[i+1][1][0] if i+1 < len(groups) else None
        rows.append(dict(heading=heading, line=first[0], first=_snippet(first[1], 100),
                         last_line=last[0], last=_snippet(last[1], 100),
                         next_line=nxt[0] if nxt else None, next_opening=_snippet(nxt[1], 100) if nxt else ""))
    return rows


def check_text(
    raw_text: str,
    domain: str = "daily",
    allow_references: bool = False,
    credits: Sequence[Tuple[str, str]] = (),
    review: bool = False,
    edits: Optional[dict] = None,
    source: Optional[str] = None,
) -> Dict[str, object]:
    if domain not in ("daily", "work"):
        raise ValueError(f"domain must be 'daily' or 'work', got {domain!r}")
    normalized_text = _strip_html_if_needed(raw_text)
    lines = normalized_text.splitlines()
    paragraphs, meta_lines, ref_start = _extract_body_paragraphs(lines)

    issues: List[Issue] = []
    if edits is not None:
        _apply_edits(paragraphs, meta_lines, edits, issues)
    if source is not None:
        _check_attribution(paragraphs, source, issues)
    # Source names must survive editing unchanged. Check the surrounding text normally.
    prose = [(ln, re.sub(r"《[^《》\n]+》", "《原题》", p)
              if re.search(r"参考了|引用了|摘自|引自|出自|公众号|[」”]的《", p) else p)
             for ln, p in paragraphs]
    _check_title_quality(prose, meta_lines, issues)
    _check_patterns(prose, meta_lines, domain=domain, allow_references=allow_references, issues=issues)
    _check_repetition(prose, issues)
    if domain == "daily":
        _check_reader_editing(paragraphs, issues, credits)
        _check_flow(paragraphs, issues)
    elif credits:
        raise ValueError("credits are for daily articles only")

    credit_only = (ref_start < len(lines)
                   and re.fullmatch(r"[#*\s]*(?:参考来源|参考资料|资料来源)[*：:\s]*", lines[ref_start-1])
                   and all(re.fullmatch(r"(?:公众号)?[「“]?[^《》\n]{1,30}[」”]?(?:的|[·｜:：])?《[^《》]+》[。；]?", line.strip())
                           for line in lines[ref_start:] if line.strip())
                   and any(line.strip() for line in lines[ref_start:]))
    if domain == "daily" and not allow_references and not credit_only and ref_start <= len(lines):
        issues.append(Issue(
            level="WARN",
            category="trailing_reference_in_reader_copy",
            line=ref_start,
            message="文献链接和详细口径移到编辑资料。保留实际引用的公众号名与篇名。资料归档可用 --allow-references。",
            snippet=_snippet(lines[ref_start - 1]),
        ))

    counts = {"ERROR": 0, "WARN": 0, "HINT": 0}
    for it in issues:
        counts[it.level] = counts.get(it.level, 0) + 1

    body_chars = sum(_char_count(_clean_plain(p)) for _, p in paragraphs if not p.startswith("#"))
    report = {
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
    if review:
        report["review_count"] = len(issues)
        report["reading_order"] = _reading_order(paragraphs)
    return report


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="my-voice deterministic anti-AI, anti-translationese & anti-repetition checker")
    parser.add_argument("path", help="Path to Markdown, plain text, or HTML draft")
    parser.add_argument("--domain", choices=("daily", "work"), default="daily", help="Target register: daily (WeChat/Blog/XHS) or work (BP/GTM/Report)")
    parser.add_argument("--allow-references", action="store_true", help="Allow trailing reference section in archival blog drafts")
    parser.add_argument("--json", action="store_true", help="Output structured JSON report")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on WARN as well as ERROR")
    parser.add_argument("--review", action="store_true", help="列出各节的开头、结尾和下节开头，供逐段复读")
    parser.add_argument("--source", type=Path, help="对照作者原材料，列出需核实的亲历、对话和自述")
    parser.add_argument("--edits", help="本轮亲改的 JSON 文件，传 - 可从标准输入读入")
    parser.add_argument("--credit", nargs=2, action="append", default=[], metavar=("ACCOUNT", "TITLE"),
                        help="核对指定公众号名和篇名，可重复传入，篇名不带书名号")
    args = parser.parse_args(argv)
    if args.credit and args.domain != "daily":
        parser.error("--credit 仅适用于 daily")

    target = Path(args.path).expanduser()
    if not target.is_file():
        print(f"File not found: {target}", file=sys.stderr)
        return 2

    try:
        edits = None
        if args.edits:
            edits = json.loads(sys.stdin.read() if args.edits == "-" else
                               Path(args.edits).expanduser().read_text(encoding="utf-8"))
            if not isinstance(edits, dict):
                raise ValueError("--edits 需要 JSON 对象")
        report = check_text(
            target.read_text(encoding="utf-8"),
            domain=args.domain,
            allow_references=args.allow_references,
            credits=args.credit,
            review=args.review,
            source=args.source.expanduser().read_text(encoding="utf-8") if args.source else None,
            edits=edits,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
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
            print("  未命中已知表达问题。")
        if args.review:
            print("  复读时逐一核对作者原意、证据和每节的前后关系。HINT 需要判断，不参与退出码。")
        for row in report.get("reading_order", []):
            print(f"\n  {row['heading'] or '开头'}\n  起 L{row['line']}  {row['first']}")
            if row['last_line'] != row['line']:
                print(f"  止 L{row['last_line']}  {row['last']}")
            if row['next_line']:
                print(f"  接 L{row['next_line']}  {row['next_opening']}")

    if report["counts"]["ERROR"] > 0:
        return 1
    if args.strict and report["counts"]["WARN"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
