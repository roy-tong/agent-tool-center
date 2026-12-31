"""Examples of edits and counterexamples. No live drafts, network or account access."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

from tests.test_voice_manifest import _load_checker


class EditorialReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tool = _load_checker()

    def cats(self, text, **options):
        return {i["category"] for i in self.tool.check_text(text, **options)["issues"]}

    def test_highlight_in_place(self):
        self.assertIn("detached_highlight", self.cats("✦ 金句高亮 · 手艺人挽歌"))
        self.assertFalse(self.cats("**只要我还在等回复，这件事就没做完。**"))

    def test_no_detached_summary_in_essay(self):
        for heading in ["2027 牌桌备忘 · 三线合一之后的生存三律", "## 管理落地速查 · 四维边界表"]:
            self.assertIn("summary_insert", self.cats(heading))
            self.assertNotIn("summary_insert", self.cats(heading, domain="work"))

    def test_caption_in_text_html_and_alt(self):
        for text in ["图 1 · 底座沉默长高，牌桌上还在吹泡泡。",
                     "<figcaption>海军与陆军的信任裂痕。</figcaption>",
                     '<img alt="收权后经营归因模糊（定制编辑部版画）" src="a.png">']:
            self.assertIn("caption_abstraction", self.cats(text))
        self.assertFalse(self.cats("图 1 · 两个团队都要用这批显卡，谁先用？"))

    def test_citation_formats_in_titles_and_art(self):
        for s in ["# 一次实验［12］", "<svg><text>测试[3]</text></svg>", "[1](https://example.org)",
                  "<h2>实验<sup>2</sup></h2>", "图注 **说明**【1，2】", "## 参考资料\n\n[1] 数据\n\n## 正文\n\n结果[2]"]:
            self.assertIn("inline_citation_marker", self.cats(s))
        self.assertFalse(self.cats("<script>var s='[3]'</script><p>测试结束了。</p>"))
        self.assertFalse(self.cats("这是一次实验[1]。", domain="work"))

    def test_credit_pair_not_unrelated_mentions(self):
        sample = "本文参考了「甲刊」的《算错了一笔账》和「乙刊」的《去年的夏天》。"
        self.assertFalse(self.cats(sample, credits=[("甲刊", "算错了一笔账"), ("乙刊", "去年的夏天")]))
        self.assertIn("missing_article_credit", self.cats(sample, credits=[("甲刊", "去年的夏天")]))
        self.assertFalse(self.cats("参考来源\n\n「甲刊」的《记一次出差》"))

    def test_credit_explanation(self):
        s = "本文参考了「甲刊」的《上班》。\n\n（本文第一部分对团队调整的观察、第三节的几句原话均出自该文）。"
        self.assertIn("credit_explanation", self.cats(s))
        self.assertFalse(self.cats("没有引用别人的文章。"))

    def test_preferred_edit_not_hard_ban(self):
        self.assertIn("empty_reaction", self.cats("换我，我也喜欢。"))
        self.assertIn("spoken_cadence", self.cats("我更想知道，他想学什么。"))
        self.assertFalse(self.cats("我更想知道的是，他想学什么。"))
        self.assertIn("missing_object", self.cats("家里条件好，可以多挑几个。"))

    def test_example_drift_only_prompts_a_reread(self):
        s = ("比方说，孩子想给物业提个建议，想在那条小路上铺砖，还去楼下数了两天。\n\n"
             "数着数着，他又走神了，盯着一辆婴儿车看了好久。推车的人上不了台阶，掉头绕远了。\n\n"
             "这个人到底算不算？要是只看一张表，光看这几个数字，恐怕谁也想不到还有人想走却没走过。\n\n"
             "我觉得发散思维很有用。")
        hit = next(i for i in self.tool.check_text(s)["issues"] if i["category"]=="example_to_claim")
        self.assertEqual(("HINT",7), (hit["level"],hit["line"]))
        self.assertNotIn("example_to_claim", self.cats(s.replace("我觉得发散思维很有用。","这项调查漏掉了一群人。")))

    def test_parallel_tasks_to_homework(self):
        s = "我想学会同时管好几件事。\n\n不过，千万别让孩子每周交十个问题。"
        self.assertIn("topic_shift", self.cats(s))
        self.assertNotIn("topic_shift", self.cats(s.replace("同时管好几件事","怎么考核孩子")))

    def test_single_newlines_still_preserve_pivot(self):
        sample = "可以让几个助手分头整理材料。\n不过，千万别让孩子每周交十个问题。"
        self.assertIn("topic_shift", self.cats(sample))

    def test_experiment_to_advice(self):
        self.assertIn("unsupported_pivot", self.cats("这个实验当然看不出谁更会设计产品。我只是觉得，得多上几门课。"))
        self.assertNotIn("unsupported_pivot", self.cats("这个实验只能测出速度。大家写的程序后来有没有人用，还得回访。"))

    def test_long_example_is_only_a_hint(self):
        sample = "比如说，" + "".join(f"第{i}天，大家在楼下数了半个小时过路的人，又问了物业，了解这段路一直没有修好的原因。" for i in range(6))
        self.assertTrue(any(it["category"] == "long_example" and it["level"] == "HINT"
                            for it in self.tool.check_text(sample)["issues"]))
        self.assertNotIn("long_example", self.cats("比如说，楼下这段路坏了。孩子问我能不能修一修。"))

    def test_literally_true(self):
        for text in ["运费算了两遍，发现多收了 28 元。", "路边的缓冲带有五米宽。",
                     "上个月客服团队平均每人处理了 20 张工单。\n\n这个月客服团队平均每人处理了 46 张工单。"]:
            self.assertFalse(self.cats(text))
        self.assertFalse(self.cats("本次试验记录了高速公路缓冲带的宽度。",domain="work"))

    def test_repeated_within_paragraph(self):
        self.assertIn("within_paragraph_echo",self.cats("我们先把报告都读一遍。我们先把报告都读一遍。"))

    def test_reading_order(self):
        s = "# 题目\n\n开头。\n\n第一件事。\n\n## 第二节\n\n第二件事。\n\n结论。"
        rows = self.tool.check_text(s,review=True)["reading_order"]
        self.assertEqual((3,5,9,"第二件事。"),tuple(rows[0][k] for k in ["line","last_line","next_line","next_opening"]))
        self.assertIsNone(rows[1]["next_line"])
        self.assertNotIn("reading_order",self.tool.check_text(s))

    def test_cli_review_and_credit(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"sample.md"
            p.write_text("今天去了公园。\n\n本文参考了「甲刊」的《散步》。",encoding="utf-8")
            cmd=[sys.executable,self.tool.__file__,str(p),"--json","--review","--credit","甲刊","散步"]
            r=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(json.loads(r.stdout)["reading_order"][0]["last"],"今天去了公园。")
            self.assertEqual(subprocess.run(cmd[:-1]+["游泳"], capture_output=True).returncode,1)
