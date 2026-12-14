#!/usr/bin/env python3
"""Regression tests for purpose-driven-deck-architect scripts and contracts."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
STYLE_PACKS = ROOT / "assets" / "style-packs"

SAMPLE_DECK = {
    "deck_title": "核心订单系统云迁移上线前预审",
    "subtitle": "架构就绪度、实测压测结论与割接窗口拍板",
    "presenter": "平台架构交付组",
    "date": "2026-12-14",
    "skeleton_id": "01-inverted-pyramid",
    "slides": [
        {
            "id": "S01",
            "type": "cover",
            "kicker": "GO-LIVE READINESS REVIEW",
            "action_title": "核心订单系统云迁移已具备本周六凌晨割接条件",
            "subtitle": "双活演练零数据丢失，峰值吞吐提升 2.6 倍，请求拍板 2 小时切换窗口",
            "speaker_notes": "各位领导上午好，今天用 8 分钟汇报云迁移上线预审结论：技术验证已全部过关，核心需要拍板本周六凌晨 02:00 的割接窗口。",
            "duration_sec": 45
        },
        {
            "id": "S02",
            "type": "data",
            "kicker": "STRESS TEST EVIDENCE",
            "action_title": "云上新架构在 3 倍峰值流量下 P99 延迟下降 62%，彻底消除大促队列积压",
            "callout_stat": {
              "value": "48ms",
              "label": "3x 峰值 P99 响应",
              "delta": "较旧机房下降 62%"
            },
            "chart": {
              "kind": "column",
              "unit": "ms",
              "categories": ["日常 1x", "活动 2x", "大促峰值 3x"],
              "series": [
                {"name": "旧机房", "values": [64, 98, 126]},
                {"name": "云上新架构", "values": [29, 38, 48]}
              ],
              "annotations": [
                "旧机房在 3x 峰值出现连接池排队，P99 突破 126ms 告警线",
                "云上读写分离 + 弹性节点使 P99 稳定控制在 48ms 以内"
              ]
            },
            "speaker_notes": "直接看压测硬数据：模拟 3 倍大促峰值，旧机房 P99 延迟飙到 126ms，云上新架构稳定在 48ms，下降 62%。",
            "duration_sec": 90
        },
        {
            "id": "S03",
            "type": "architecture",
            "kicker": "CUTOVER TOPOLOGY",
            "action_title": "灰度双写 + 秒级流量回切拓扑确保异常可在 90 秒内无损回滚",
            "nodes": [
              {"layer": "01 流量接入", "title": "全局灰度网关", "detail": "按 5% -> 30% -> 100% 切流，异常一键回拨", "metric": "回切 < 30s"},
              {"layer": "02 业务计算", "title": "订单核心微服务集群", "detail": "跨可用区双活部署，自动扩容上限 40 实例", "metric": "可用性 99.99%"},
              {"layer": "03 数据一致", "title": "双向准实时校验链路", "detail": "割接前 72 小时双写比对，抽样校验 100% 一致", "metric": "差异数 0"}
            ],
            "speaker_notes": "大家最担心切换失败怎么办。我们在接入层、应用层和数据层做了三道保险，最坏情况 90 秒内无损切回旧机房。",
            "duration_sec": 90
        },
        {
            "id": "S04",
            "type": "comparison",
            "kicker": "RISK & BOUNDARY",
            "action_title": "本次割接覆盖全部在线订单链路，离线报表迁移按计划延后至二期",
            "table": {
              "headers": ["评估项", "本次割接范围", "风险兜底措施", "责任方"],
              "rows": [
                ["在线下单与支付", "100% 切换至云上双活集群", "保留旧机房热备 7 天随时可回切", "订单研发组"],
                ["第三方物流回调", "切流前完成白名单双端放行", "网关层双发重试队列防丢单", "运维与合作方"],
                ["历史离线报表", "本期保持原库只读（二期迁移）", "与核心交易库物理隔离零相互影响", "数据平台组"]
              ]
            },
            "speaker_notes": "边界在这里一次说清：在线交易全量切云，历史离线报表留在二期，避免战线拉太长引入非必要风险。",
            "duration_sec": 75
        },
        {
            "id": "S05",
            "type": "decision",
            "kicker": "DECISION ASK",
            "action_title": "请评审会确认本周六 02:00 割接窗口并授权两项跨部门配合资源",
            "asks": [
              "拍板割接窗口：2026-12-19（周六）02:00–04:00 执行灰度切换（业务只读窗口 <= 3 分钟）。",
              "确认运维值守：基础运维组配合保留旧机房热备环境 7 天（至 12-26 晚释放）。",
              "确认通知口径：客服与业务运营于周五 18:00 前发布例行维护公告。"
            ],
            "speaker_notes": "最后需要领导现场拍板三件事：周六凌晨两点的窗口、旧机房保留 7 天热备，以及周五晚上的维护公告。",
            "duration_sec": 60
        }
    ]
}


def run_cmd(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


class DeckArchitectScriptsTests(unittest.TestCase):
    def test_style_pack_list_show_and_save_custom_pack(self):
        res = run_cmd([sys.executable, str(SCRIPTS / "style_pack.py"), "list"])
        self.assertEqual(res.returncode, 0, res.stderr)
        for pack_id in ("consulting-rational", "enterprise-editorial", "keynote-minimal-stage", "engineering-blueprint"):
            self.assertIn(pack_id, res.stdout)

        with tempfile.TemporaryDirectory() as tmp:
            custom_dir = Path(tmp) / "styles"
            src = STYLE_PACKS / "consulting-rational.json"
            save = run_cmd([
                sys.executable, str(SCRIPTS / "style_pack.py"),
                "save", "--from", str(src), "--id", "my-custom-pack", "--store", str(custom_dir)
            ])
            self.assertEqual(save.returncode, 0, save.stderr)
            self.assertTrue((custom_dir / "my-custom-pack.json").is_file())

    def test_build_3way_preview_html_has_distinct_styles_and_zero_cdn(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            deck_json = root / "deck.json"
            preview_html = root / "preview.html"
            deck_json.write_text(json.dumps(SAMPLE_DECK, ensure_ascii=False), encoding="utf-8")

            res = run_cmd([
                sys.executable, str(SCRIPTS / "build_preview_html.py"),
                "--content", str(deck_json),
                "--packs", "consulting-rational,keynote-minimal-stage,engineering-blueprint",
                "--out", str(preview_html),
            ])
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            html = preview_html.read_text(encoding="utf-8")
            self.assertIn("consulting-rational", html)
            self.assertIn("keynote-minimal-stage", html)
            self.assertIn("engineering-blueprint", html)
            self.assertNotIn("https://", html)

    def test_dual_track_build_brand_inspect_and_qa_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            deck_json = root / "deck.json"
            spec_json = root / "spec-lock.json"
            html_out = root / "deck.html"
            pptx_out = root / "deck.pptx"
            frames_dir = root / "frames"

            deck_json.write_text(json.dumps(SAMPLE_DECK, ensure_ascii=False), encoding="utf-8")
            spec_json.write_text((STYLE_PACKS / "consulting-rational.json").read_text(encoding="utf-8"), encoding="utf-8")

            build = run_cmd([
                sys.executable, str(SCRIPTS / "build_deck.py"),
                "--content", str(deck_json),
                "--spec", str(spec_json),
                "--html-out", str(html_out),
                "--pptx-out", str(pptx_out),
                "--freeze", "S01,S02",
            ])
            self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
            self.assertTrue(html_out.is_file())
            self.assertTrue(pptx_out.is_file())

            # Inspect brand from generated PPTX roundtrip
            brand_out = root / "brand.json"
            insp = run_cmd([
                sys.executable, str(SCRIPTS / "inspect_pptx_brand.py"),
                str(pptx_out), "--out", str(brand_out)
            ])
            self.assertEqual(insp.returncode, 0, insp.stdout + insp.stderr)
            brand = json.loads(brand_out.read_text(encoding="utf-8"))
            self.assertEqual(brand["slide_count"], 5)
            self.assertAlmostEqual(brand["aspect_ratio"], 16 / 9, places=2)

            # Run Post-Render QA (HTML 1920x1080 overflow + PPTX native editability + frozen slide check)
            qa = run_cmd([
                sys.executable, str(SCRIPTS / "qa_deck.py"),
                "--content", str(deck_json),
                "--spec", str(spec_json),
                "--html", str(html_out),
                "--pptx", str(pptx_out),
                "--frames-dir", str(frames_dir),
            ])
            self.assertEqual(qa.returncode, 0, qa.stdout + qa.stderr)
            self.assertIn("result=passed", qa.stdout)
            self.assertEqual(len(list(frames_dir.glob("slide-*.png"))), 5)

            # Mutating a frozen slide (S01) MUST cause QA to fail!
            mutated = json.loads(deck_json.read_text(encoding="utf-8"))
            mutated["slides"][0]["action_title"] = "擅自修改了已冻结的封面标题"
            deck_json.write_text(json.dumps(mutated, ensure_ascii=False), encoding="utf-8")
            qa_fail = run_cmd([
                sys.executable, str(SCRIPTS / "qa_deck.py"),
                "--content", str(deck_json),
                "--spec", str(spec_json),
                "--pptx", str(pptx_out),
            ])
            self.assertNotEqual(qa_fail.returncode, 0, "Mutating frozen slide S01 must fail QA")
            self.assertIn("S01", qa_fail.stderr)


if __name__ == "__main__":
    unittest.main()
