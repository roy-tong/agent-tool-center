from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_checker():
    checker_path = ROOT / "scripts" / "check_my_voice.py"
    spec = importlib.util.spec_from_file_location("check_my_voice", checker_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_my_voice"] = module
    spec.loader.exec_module(module)
    return module


class VoiceManifestTest(unittest.TestCase):
    def test_voice_manifest_declares_only_language_and_writing_modules(self):
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual("my-voice.modules/1", manifest["schema"])
        self.assertRegex(manifest["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual({"voice_profile", "writing_engine"}, set(manifest["modules"]))
        for name, spec in manifest["modules"].items():
            with self.subTest(module=name):
                self.assertRegex(spec["version"], r"^\d+\.\d+\.\d+$")
                self.assertTrue(spec["inputs"])
                self.assertTrue(spec["outputs"])
                entry = ROOT / spec["entry"]
                self.assertTrue(entry.is_file())
                text = entry.read_text(encoding="utf-8")
                self.assertIn("name: my-voice-" + name.replace("_", "-"), text)
                for ref in spec.get("references") or []:
                    self.assertTrue((ROOT / ref).is_file(), f"missing reference {ref}")
                for exe in spec.get("executables") or []:
                    self.assertTrue((ROOT / exe).is_file(), f"missing executable {exe}")

    def test_voice_module_paths_stay_inside_modules_dir(self):
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        for spec in manifest["modules"].values():
            path = (ROOT / spec["entry"]).resolve()
            self.assertIn((ROOT / "modules").resolve(), path.parents)

    def test_essay_style_anchor_and_anti_ai_manual_are_declared_and_present(self):
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        anchor = "references/essay-style-anchor.md"
        manual = "references/anti-ai-translation-repetition.md"
        self.assertTrue((ROOT / anchor).is_file())
        self.assertTrue((ROOT / manual).is_file())
        anchor_text = (ROOT / anchor).read_text(encoding="utf-8")
        self.assertIn("Blog、文章与公众号", anchor_text)
        self.assertIn("明确不影响", anchor_text)
        for author in ("王小波", "史铁生", "当年明月", "刘慈欣"):
            self.assertIn(author, anchor_text)
        for name in ("voice_profile", "writing_engine"):
            refs = manifest["modules"][name].get("references") or []
            self.assertIn(anchor, refs)
            self.assertIn(manual, refs)
        self.assertIn("scripts/check_my_voice.py", manifest["modules"]["writing_engine"].get("executables") or [])

    def test_work_and_daily_calibration_anchors_present(self):
        calibration = (ROOT / "references/voice-calibration.md").read_text(encoding="utf-8")
        business = (ROOT / "references/business-language.md").read_text(encoding="utf-8")
        for token in ("去 AI 味", "去技术味", "投资人", "用户视角", "未来可能性", "门禁", "翻译腔", "三明治回环"):
            self.assertIn(token, calibration)
        for token in ("用户 / 客户视角", "投资人视角", "未来可能性", "门禁"):
            self.assertIn(token, business)

    def test_single_file_and_module_entries_embed_operational_rules(self):
        for rel in ("SKILL.md", "modules/voice-profile/SKILL.md", "modules/professional-writing/SKILL.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            for required in (
                "有多相反",
                "智能体终端",
                "本来就是两本账",
                "算错了一笔账",
                "便宜得像自来水",
                "把统计表外的火星喂给大模型",
                "顺势托举",
                "端得太满",
                "缓冲带",
                "发过升级包",
                "三明治回环",
                "[1]",
                "参考来源与数据说明",
            ):
                self.assertIn(required, text, f"{rel} missing operational redline {required}")

    def test_standalone_entries_keep_module_roles_and_script_paths(self):
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        profile_spec = manifest["modules"]["voice_profile"]
        writing_spec = manifest["modules"]["writing_engine"]
        profile = (ROOT / profile_spec["entry"]).read_text(encoding="utf-8")
        writing = (ROOT / writing_spec["entry"]).read_text(encoding="utf-8")
        for token in profile_spec["outputs"]:
            self.assertIn(token, profile)
        for token in writing_spec["outputs"]:
            self.assertIn(token, writing)
        self.assertNotEqual(profile.split("---", 2)[-1].strip(), writing.split("---", 2)[-1].strip())
        for token in (
            "值得注意的是", "综上所述", "赋能", "抓手", "闭环",
            "时间账", "教育账", "这笔账", "不是…而是",
        ):
            self.assertIn(token, writing, f"standalone writing_engine missing {token}")
        for rel in ("SKILL.md", profile_spec["entry"], writing_spec["entry"]):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("../../scripts/check_my_voice.py", text)
            self.assertNotIn("/Users/", text)
            self.assertIn("python3 scripts/check_my_voice.py", text)


class CheckMyVoiceScriptTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checker = _load_checker()

    def test_catches_sandwich_repetition_and_calque_from_gundam_case(self):
        sample = (
            "# 同时开十个 AI 干活，代码没崩，人先崩了\n\n"
            "今天很多人看着一堆智能体终端发怵，第一反应是怪自己脑子不够快。《高达 SEED》里其实早就演过这一幕。\n\n"
            "剧里总工程师请基拉重写了一套适配自然人的辅助驾驶系统，普通机师照样开上了前线。\n\n"
            "今天大家看着多智能体工具发怵，就像图形界面出来前看着 DOS 命令行发怵一样，多半不是机师笨，是驾驶舱还太原始。\n"
        )
        rep = self.checker.check_text(sample, domain="daily")
        cats = {it["category"] for it in rep["issues"]}
        self.assertIn("translationese_and_calque", cats)
        self.assertIn("cross_paragraph_sentence_echo", cats)
        self.assertIn("vivid_word_echo", cats)
        self.assertGreater(rep["counts"]["ERROR"], 0)

    def test_catches_translationese_second_gen_ai_and_inline_citations(self):
        sample = (
            "# 软件改错只需下一版，硬件开模上千万，好产品为什么反着做？\n\n"
            "从一边换到另一边，更让我吃惊的是它们有多相反。过不了多久也会被变强的基础模型直接盖过去，AI 把这几条规矩一起晃松了。\n\n"
            "我最初也是这么想的。后来顺着日常场景推了一遍，发现自己漏掉了最要紧的一环。身边没人接住那把螺丝刀。\n\n"
            "犹他大学早年找过 200 个人做测试[1]（仅用于说明利润变动机制，不代表具体行业实测数据）。身体报警自然得老实去医院查，不能硬撑。\n\n"
            "开了多少个窗口，和做完了多少事，本来就是两本账。这笔账我自己就算得过来。\n"
        )
        rep = self.checker.check_text(sample, domain="daily")
        cats = {it["category"] for it in rep["issues"]}
        self.assertIn("title_telegraph_calque", cats)
        self.assertIn("title_isolated_context", cats)
        self.assertIn("translationese_and_calque", cats)
        self.assertIn("ai_second_gen_cliche", cats)
        self.assertIn("inline_citation_marker", cats)
        self.assertIn("academic_disclaimer_in_daily", cats)
        self.assertIn("ledger_metaphor_overuse", cats)

    def test_reader_facing_daily_warns_on_trailing_references_unless_allowed(self):
        clean_daily = (
            "# 在字节和大疆都做过产品后，我才看懂软硬件差得有多远\n\n"
            "过去几年，我先后在大疆和字节跳动工作过。真在两家公司都干过一圈，最让我吃惊的，是两边的产品路数差得有多远。\n\n"
            "刚从软件跳到硬件那阵子，过去攒了好些年的产品经验突然不太灵了。**软件靠实验把答案测出来，硬件靠克制把爆品押出来。**\n\n"
            "要说以后开不了高达的人都得去修机器人，我也不敢下这个结论。\n\n"
            "不过，替开不了高达的人想了半天出路，倒把开得了高达的人给忘了。\n\n"
            "犹他大学早年找过 200 个人做双任务测试，绝大多数人一分心，两头表现立刻往下掉。\n\n"
            "参考来源\n\n"
            "[1] 犹他大学多任务实验：https://pubmed.ncbi.nlm.nih.gov/20702865/\n"
        )
        strict_rep = self.checker.check_text(clean_daily, domain="daily")
        self.assertEqual(0, strict_rep["counts"]["ERROR"])
        self.assertIn("trailing_reference_in_reader_copy", {it["category"] for it in strict_rep["issues"]})

        archival_rep = self.checker.check_text(clean_daily, domain="daily", allow_references=True)
        self.assertEqual(0, archival_rep["counts"]["ERROR"], f"unexpected errors: {archival_rep['issues']}")
        self.assertEqual(0, archival_rep["counts"]["WARN"], f"unexpected warns: {archival_rep['issues']}")

    def test_catches_all_ledger_templates_and_contrived_wechat_metaphors_from_2ed8c785(self):
        # Every single ledger cliché and contrived metaphor removed in 2ed8c785 final stages must be caught
        ledger_phrases = [
            "# AI 时代给孩子报班，很多家长算错了一笔账\n\n今天聊聊这事。",
            "开了多少窗口和做完多少事，本来就是两本账。",
            "背后的时间账和教育账，其实跟软件普及是同一笔商业账。",
            "如果我们坐下来算细账，就会发现被重复算了两遍。",
        ]
        for sample in ledger_phrases:
            with self.subTest(sample=sample):
                rep = self.checker.check_text(sample, domain="daily")
                cats = {it["category"] for it in rep["issues"]}
                self.assertTrue(
                    {"title_ledger_cliche", "ledger_template_cliche", "ai_second_gen_cliche"} & cats,
                    f"failed to catch ledger template in: {sample} -> {rep['issues']}",
                )
                self.assertGreater(rep["counts"]["ERROR"], 0)

        contrived_phrases = [
            "算力便宜得像自来水，顺风顺水的活早就交给机器了。",
            "谁能把统计表外的火星喂给大模型，谁就能顺势托举孩子。",
            "课程不能端得太满，得留出大脑喘气的缓冲带，毕竟人脑没发过升级包。",
            "每个窗口都轰轰烈烈干了半截，剩下的硬骨头还得靠人查漏补缺，别让工具反客为主，AI 兜底执行就行。",
            "这几个月我老想起这事，心里直犯嘀咕，其实犯不着。两者完全是两回事。\n\n留个问题：你怎么看？",
        ]
        for sample in contrived_phrases:
            with self.subTest(sample=sample):
                rep = self.checker.check_text(sample, domain="daily")
                self.assertFalse(rep["ok"], f"expected failure for contrived sample: {sample}")
                cats = {it["category"] for it in rep["issues"]}
                self.assertTrue(
                    {"contrived_wechat_metaphor", "faux_colloquial_tic", "mechanical_cta_tail"} & cats,
                    f"unexpected categories for {sample}: {cats}",
                )

    def test_catches_candidate_title_ledger_and_html_superscript_citations(self):
        md_with_bad_candidate = (
            "# 当 AI 两秒就能出答案，最吃亏的是只会刷题的孩子\n\n"
            "> 备选标题｜当 AI 两秒就能出答案，最吃亏的是只会刷题的孩子｜给孩子报班，很多家长算错了一笔账\n\n"
            "前两天跟一位做儿童培训的老师聊天，聊到孩子应该学点什么。\n"
        )
        rep = self.checker.check_text(md_with_bad_candidate, domain="daily")
        self.assertIn("title_ledger_cliche", {it["category"] for it in rep["issues"]})

        html_with_sup = "<article><p>犹他大学找了 200 个人做测试<sup>1</sup>，结果很明显。</p></article>"
        rep_html = self.checker.check_text(html_with_sup, domain="daily")
        self.assertIn("inline_citation_marker", {it["category"] for it in rep_html["issues"]})

    def test_work_domain_catches_gate_and_defensive_hedging(self):
        work_bad = (
            "# 客服助手商业方案\n\n"
            "本系统采用受控自动化与人工门禁（Human Gate）机制，实现了 38% 的零修改通过率。"
            "需要说明的是，目前尚未验证客户留存，不构成商业化承诺。\n"
        )
        rep = self.checker.check_text(work_bad, domain="work")
        cats = {it["category"] for it in rep["issues"]}
        self.assertIn("work_defensive_gate_tone", cats)
        self.assertIn("translationese_and_calque", cats)

    def test_cli_json_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            clean_file = Path(tmp) / "clean.md"
            clean_file.write_text(
                "# 为什么客服团队越忙越接不住单？\n\n"
                "旺季一到，中小跨境店铺最怕客服回不过来。我们的助手连上店铺政策和订单记录，先把回复草稿备好，客服看一眼点发送就行。\n",
                encoding="utf-8",
            )
            res = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "check_my_voice.py"), str(clean_file), "--domain", "work", "--json", "--strict"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(0, res.returncode, res.stdout + res.stderr)
            payload = json.loads(res.stdout)
            self.assertTrue(payload["ok"])


if __name__ == "__main__":
    unittest.main()
