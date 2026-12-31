"""Revision checks use synthetic material. No external application or user files."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_voice_manifest import _load_checker

ROOT = Path(__file__).resolve().parents[1]


class RevisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tool = _load_checker()

    def cats(self, text, **options):
        return {item["category"] for item in self.tool.check_text(text, **options)["issues"]}

    def test_keep_and_drop_have_different_scope(self):
        edits = {"keep": ["我想知道的是"], "drop": ["看来我多虑了"]}
        s = "# 我想知道的是\n\n> 备选标题｜看来我多虑了\n\n今天的雨很大。"
        self.assertEqual(self.cats(s, edits=edits), {"author_edit_missing", "author_edit_reverted"})
        self.assertFalse(self.cats("**我想知道的是**，雨什么时候停。", edits=edits))

    def test_corrected_prefix_and_stale_reprise(self):
        edits = {"replace": {"我更想知道，": "我更想知道的是，"}}
        valid = "我更想知道的是，下午能不能出门。"
        self.assertFalse(self.cats(valid, edits=edits))
        self.assertIn("author_edit_reverted", self.cats(valid + "\n\n我更想知道，明天呢？", edits=edits))

    def test_rejected_claim_in_other_words(self):
        edits = {"drop": ["很多人看着满屏的 AI 窗口发怵，第一反应是怪自己脑子不够快。"]}
        sample = "大家看着多窗口工具发怵，头一个反应是怪自己脑子不够快。"
        self.assertIn("possible_edit_echo", self.cats(sample, edits=edits))
        self.assertNotIn("possible_edit_echo", self.cats("我让一个窗口查资料，另一个替我核对表格。", edits=edits))

    def test_author_cadence_is_valid(self):
        for line in ["高达世界里有个挺现实的设定。", "这几个月高频用 AI，让我总是想起这件事。",
                     "光给它们点确认就已经炸了。", "我更想知道的是，他自己想弄明白什么。"]:
            with self.subTest(line=line):
                self.assertFalse(self.cats(line))

    def test_tweaked_number_is_not_an_exact_edit(self):
        self.assertIn("author_edit_missing", self.cats("今年是 25 元。", edits={"keep": ["今年是 2.5 元"]}))

    def test_markup_and_spaces(self):
        self.assertIn("author_edit_reverted", self.cats(
            "<p>第一段</p><p>已经<strong>删掉</strong> 的话。</p>", edits={"drop": ["已经删掉的话"]}))

    def test_invalid_edits_do_not_silently_pass(self):
        for value in [{"keep": "原话"}, {"replace": []}, {"missing": []}, {"drop": [""]}]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.tool.check_text("一段文字", edits=value)

    def test_unsupported_first_person_needs_review_only(self):
        source = "前几天我跟老师聊起了孩子学什么。"
        for line in ["我原本觉得应该报个班。", "老师又问我为什么不学画画。", "我突然发现自己想错了。"]:
            r = self.tool.check_text(line, source=source)
            self.assertTrue(any(x["category"] == "verify_attribution" and x["level"] == "HINT" for x in r["issues"]))
        self.assertFalse(self.cats("假如我女儿想学画画，我会先带她去看看。", source=source))
        self.assertFalse(self.cats("我做过两轮测试。", source="我做过两轮测试。"))

    def test_same_new_verbs_different_objects(self):
        for obj in ["表格之外的现场发现", "工程师的观察", "一闪而过的想法"]:
            self.assertIn("contrived_wechat_metaphor", self.cats("把" + obj + "喂给大模型。"))
        self.assertFalse(self.cats("他把路沿的高度告诉 AI，请它重新算坡道要多长。"))

    def test_analogy_is_not_evidence_for_different_task(self):
        sample = "研究人员只测了十个人解题的速度。因此这些人未来更适合当老师。"
        self.assertIn("evidence_scope", self.cats(sample))
        self.assertNotIn("evidence_scope", self.cats("研究人员测了十个人解题的速度，每人做完了三道题。"))

    def test_long_setup_on_another_topic(self):
        setup = ["比如说，车间里有三条流水线，每条流水线都会在上午九点上工，下午四点才结束。",
                 "每个工人上班的时候都得登记领用过哪些工具和原料，把日期也写在纸上，然后交给主任。",
                 "车间主任每天中午拿着一张张纸找仓库的管理员，查了一遍又一遍，核对每把工具和每个零件。"]
        self.assertIn("delayed_point", self.cats("\n\n".join(setup + ["我想说的是，这些记录没人再看。"])))

    def test_multisection_shift_has_a_boundary(self):
        self.assertNotIn("topic_shift", self.cats(
            "让三个人分头去测。\n\n## 四、该怎么评价课程？\n\n所以，不能只看考试分数。"))

    def test_rephrased_echo(self):
        sample = ("很多人看着满屏的 AI 窗口发怵，第一反应是怪自己脑子不够快。\n\n"
                  "工程师请机师试了一次。\n\n今天大家看着多窗口工具发怵，就像刚接触电脑时一样。")
        self.assertIn("cross_paragraph_sentence_echo", self.cats(sample))
        self.assertNotIn("cross_paragraph_sentence_echo", self.cats(
            "大家看着满屏的 AI 窗口发怵。\n\n重开软件以后，大家只收到一次提醒。"))

    def test_cli_uses_stdin_and_does_not_edit_the_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            draft, source = (Path(tmp) / n for n in ("draft.md", "source.md"))
            draft.write_text("我一向喜欢下雨。", encoding="utf-8")
            source.write_text("下了一场雨。", encoding="utf-8")
            cmd = [sys.executable, self.tool.__file__, str(draft), "--source", str(source),
                   "--review", "--edits", "-", "--json"]
            result = subprocess.run(cmd, text=True, input='{"drop":["我一向喜欢下雨"]}', capture_output=True)
            self.assertEqual(1, result.returncode, result.stderr)
            self.assertEqual(1, json.loads(result.stdout)["review_count"])
            self.assertEqual(2, subprocess.run(cmd, text=True, input='[]', capture_output=True).returncode)
            self.assertEqual(draft.read_text(encoding="utf-8"), "我一向喜欢下雨。")
            self.assertEqual(set(Path(tmp).iterdir()), {draft, source})

    def test_module_loading_without_references(self):
        for file in [ROOT/"SKILL.md", *ROOT.glob("modules/*/SKILL.md")]:
            for fragment in ["亲改", "读者稿", "--edits", "标题", "原话", "核验稿", "HINT", "复述"]:
                self.assertIn(fragment, file.read_text(encoding="utf-8"), str(file))
