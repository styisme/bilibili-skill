"""离线单元测试：只测纯函数，不实例化 BiliClient，不访问 B 站。

运行：
    python -m unittest discover -s tests -v
"""

import hashlib
import json
import os
import sys
import tempfile
import unittest
import urllib.parse
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import bili  # noqa: E402


class ParseAccountsTest(unittest.TestCase):
    def test_kv_string_keeps_only_cookie_keys(self):
        accounts = bili.parse_accounts("SESSDATA=a%2Cb; bili_jct=tok; accessKey=secret; foo=bar")
        self.assertEqual(len(accounts), 1)
        self.assertEqual(accounts[0]["cookies"], {"SESSDATA": "a%2Cb", "bili_jct": "tok"})
        self.assertIsNone(accounts[0]["mid"])

    def test_pilipus_json_groups_by_mid(self):
        raw = json.dumps({"123456": {"cookies": {"SESSDATA": "s", "bili_jct": "j"}, "accessKey": "x"}})
        accounts = bili.parse_accounts(raw)
        self.assertEqual(accounts, [{"mid": "123456", "cookies": {"SESSDATA": "s", "bili_jct": "j"}}])

    def test_browser_cookie_array(self):
        raw = json.dumps([{"name": "SESSDATA", "value": "s"}, {"name": "bili_jct", "value": "j"},
                          {"name": "other", "value": "no"}])
        accounts = bili.parse_accounts(raw)
        # 数组形态按浏览器插件原样收下，不清洗键名（保持导出内容的完整性）
        self.assertEqual(accounts[0]["cookies"], {"SESSDATA": "s", "bili_jct": "j", "other": "no"})

    def test_netscape_cookies_txt(self):
        raw = ".bilibili.com\tTRUE\t/\tTRUE\t0\tSESSDATA\ts\n.bilibili.com\tTRUE\t/\tTRUE\t0\tbili_jct\tj\n"
        accounts = bili.parse_accounts(raw)
        self.assertEqual(accounts[0]["cookies"], {"SESSDATA": "s", "bili_jct": "j"})

    def test_empty_and_garbage(self):
        self.assertEqual(bili.parse_accounts(""), [])
        self.assertEqual(bili.parse_accounts("foo=bar"), [])
        self.assertEqual(bili.parse_accounts(None), [])

    def test_bad_json_exits(self):
        with self.assertRaises(SystemExit):
            bili.parse_accounts("{not json")


class VideoIdTest(unittest.TestCase):
    def test_bvid_forms(self):
        for raw in ("BV1xx411c7mD", "https://www.bilibili.com/video/BV1xx411c7mD?p=1", "  BV1xx411c7mD  "):
            self.assertEqual(bili.bvid_or_aid(raw), ("bvid", "BV1xx411c7mD"))

    def test_av_and_digits(self):
        self.assertEqual(bili.bvid_or_aid("av170001"), ("aid", 170001))
        self.assertEqual(bili.bvid_or_aid("170001"), ("aid", 170001))
        self.assertEqual(bili.vid_param("AV170001"), {"aid": 170001})

    def test_unrecognised_exits(self):
        with self.assertRaises(SystemExit):
            bili.bvid_or_aid("not-a-video")


class FormattingTest(unittest.TestCase):
    def test_duration(self):
        self.assertEqual(bili.dur_str(0), "0:00")
        self.assertEqual(bili.dur_str(65), "1:05")
        self.assertEqual(bili.dur_str(3661), "1:01:01")
        self.assertEqual(bili.dur_str("bad"), "")

    def test_timestamp_is_cst(self):
        self.assertEqual(bili.ts_str(0), "1970-01-01 08:00:00")
        self.assertEqual(bili.ts_str(None), "")

    def test_to_int_and_compact(self):
        self.assertEqual(bili.to_int("12"), 12)
        self.assertEqual(bili.to_int(None, 7), 7)
        self.assertEqual(bili.compact({"a": 1, "b": None, "c": "", "d": [], "e": 0}), {"a": 1, "e": 0})

    def test_clean_html(self):
        self.assertEqual(bili.clean_html('<em class="keyword">罗小黑</em>&amp;战记'), "罗小黑&战记")
        self.assertEqual(bili.clean_html(None), None)


class NormaliseTest(unittest.TestCase):
    def test_norm_video(self):
        out = bili.norm_video({
            "bvid": "BV1xx411c7mD", "aid": 1, "title": "t", "desc": "", "duration": 65,
            "pubdate": 0, "owner": {"mid": 2, "name": "up", "face": None},
            "stat": {"view": 3, "like": 0}, "videos": 1,
            "pages": [{"cid": 9, "page": 1, "part": "P1", "duration": 65}],
            "subtitle": {"list": []},
        })
        self.assertEqual(out["duration_str"], "1:05")
        self.assertEqual(out["pub_time_str"], "1970-01-01 08:00:00")
        self.assertEqual(out["url"], "https://www.bilibili.com/video/BV1xx411c7mD")
        self.assertFalse(out["subtitle"])
        self.assertEqual(out["pages_count"], 1)
        self.assertNotIn("desc", out)          # 空串被 compact 掉
        self.assertEqual(out["owner"], {"mid": 2, "name": "up"})
        self.assertEqual(out["stat"], {"view": 3, "like": 0})  # 0 是有效值，不能被丢掉


class SecretsTest(unittest.TestCase):
    def test_mask_csrf_nested(self):
        masked = bili._mask_csrf({"csrf": "SECRET", "nested": {"csrf": "SECRET2", "keep": 1}, "list": [{"csrf": "x"}]})
        self.assertEqual(masked["csrf"], "***(已自动带上)")
        self.assertEqual(masked["nested"]["csrf"], "***(已自动带上)")
        self.assertEqual(masked["nested"]["keep"], 1)
        self.assertEqual(masked["list"][0]["csrf"], "***(已自动带上)")

    def test_bilierror_masks_csrf_in_url(self):
        err = bili.BiliError(20082, "too many", "https://api.bilibili.com/x?csrf=TOKEN&a=1")
        self.assertEqual(err.code, 20082)
        self.assertNotIn("TOKEN", err.url)
        self.assertIn("csrf=***", err.url)

    def test_write_dry_run_never_calls_client(self):
        class NoNetwork:
            def request(self, *a, **kw):
                raise AssertionError("dry-run 不应该发请求")

        args = SimpleNamespace(yes=False)
        out = bili._write(NoNetwork(), args, "POST", "https://example.com", params={"csrf": "TOKEN"})
        self.assertTrue(out["dry_run"])
        self.assertEqual(out["params"]["csrf"], "***(已自动带上)")
        self.assertNotIn("TOKEN", json.dumps(out, ensure_ascii=False))


class WbiSignTest(unittest.TestCase):
    def test_sign_is_deterministic_and_matches_md5(self):
        class Dummy:
            @staticmethod
            def mixin_key():
                return "0123456789abcdef0123456789abcdef"

        with mock.patch.object(bili.time, "time", return_value=1700000000):
            signed = bili.BiliClient.sign(Dummy(), {"foo": "b ar", "num": 1, "skip": None})
        self.assertEqual(signed["wts"], "1700000000")
        self.assertNotIn("skip", signed)
        query = urllib.parse.urlencode(
            {"foo": "b ar", "num": "1", "wts": "1700000000"},
            quote_via=urllib.parse.quote, safe="",
        )
        expected = hashlib.md5((query + "0123456789abcdef0123456789abcdef").encode()).hexdigest()
        self.assertEqual(signed["w_rid"], expected)

    def test_sign_filters_risky_chars(self):
        class Dummy:
            @staticmethod
            def mixin_key():
                return "m" * 32

        with mock.patch.object(bili.time, "time", return_value=1):
            signed = bili.BiliClient.sign(Dummy(), {"q": "a!'()*b"})
        self.assertEqual(signed["q"], "ab")


class NewToolingTest(unittest.TestCase):
    def test_safe_filename(self):
        self.assertEqual(bili.safe_filename('a/b:c*?"<>|  d'), "a_b_c_  d")
        self.assertEqual(bili.safe_filename("..."), "video")

    def test_srt_time_and_cues(self):
        self.assertEqual(bili.srt_time(65.25), "00:01:05,250")
        cues = [{"from": 1.2, "to": 3.4, "content": "第一行"}, {"from": 4, "to": 5, "content": ""}]
        self.assertIn("00:00:01,200 --> 00:00:03,400", bili.srt_from_cues(cues))
        self.assertEqual(bili.srt_from_cues(cues).count("第一行"), 1)

    def test_pick_dash_prefers_height_then_bandwidth(self):
        video = [{"height": 1080, "id": 80, "codecs": "avc1", "bandwidth": 1000},
                 {"height": 720, "id": 64, "codecs": "avc1", "bandwidth": 900},
                 {"height": 1080, "id": 80, "codecs": "avc1", "bandwidth": 2000}]
        audio = [{"id": 30280, "bandwidth": 128000}, {"id": 30232, "bandwidth": 64000}]
        v, a = bili.pick_dash(video, audio, 1080)
        self.assertEqual(v["bandwidth"], 2000)
        self.assertEqual(a["id"], 30280)
        v2, _ = bili.pick_dash(video, audio, 720)
        self.assertEqual(v2["height"], 720)

    def test_creator_report_from_jsonl(self):
        import tempfile
        rows = [
            {"date": "2026-11-29", "type": 1, "bvid": "BV1", "title": "a", "incr": 10},
            {"date": "2026-11-30", "type": 1, "bvid": "BV1", "title": "a", "incr": 20},
            {"date": "2026-11-30", "type": 8, "bvid": "BV2", "title": "b", "incr": 5},
        ]
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            path = f.name
        try:
            out = bili.cmd_creator_report(None, SimpleNamespace(
                store=path, days=7, type=0, limit=3, out=None))
            self.assertTrue(out["found"])
            self.assertEqual(out["totals"], {1: 30, 8: 5})
            self.assertIn("## 总增量", out["markdown"])
        finally:
            import os
            os.remove(path)


class SecurityTest(unittest.TestCase):
    def test_safe_url_accepts_bilibili(self):
        for url in ("https://api.bilibili.com/x/web-interface/nav",
                    "https://www.bilibili.com/video/BV1xx411c7mD",
                    "https://b23.tv/abc"):
            self.assertEqual(bili.assert_safe_url(url), url)

    def test_safe_url_rejects_external_and_internal(self):
        for url in ("https://example.com/x", "http://127.0.0.1/x",
                    "http://localhost/x", "file:///etc/passwd", "javascript:alert(1)"):
            with self.assertRaises(bili.BiliError):
                bili.assert_safe_url(url)

    def test_csv_formula_escape(self):
        self.assertEqual(bili.csv_safe("=1+1"), "'=1+1")
        self.assertEqual(bili.csv_safe("+SUM(A1)"), "'+SUM(A1)")
        self.assertEqual(bili.csv_safe("普通文本"), "普通文本")
        self.assertEqual(bili.csv_safe(3), 3)

    def test_profile_path_blocks_traversal(self):
        self.assertTrue(bili._profile_path("main").endswith("main.txt"))
        self.assertEqual(os.path.basename(bili._profile_path("../../etc/passwd")), "etc-passwd.txt")


class RenderTest(unittest.TestCase):
    def test_table_and_markdown(self):
        out = {"count": 2, "items": [{"bvid": "BV1", "title": "a"}, {"bvid": "BV2", "title": "b"}]}
        table = bili.render_output(out, "table")
        self.assertIn("bvid", table)
        self.assertIn("BV1", table)
        md = bili.render_output(out, "markdown")
        self.assertTrue(md.startswith("|"))

    def test_json_default(self):
        self.assertEqual(json.loads(bili.render_output({"a": 1}, "json")), {"a": 1})


class CliSurfaceTest(unittest.TestCase):
    def test_version_is_semver(self):
        parts = bili.VERSION.split(".")
        self.assertEqual(len(parts), 3)
        self.assertTrue(all(p.isdigit() for p in parts))

    def test_subcommand_count(self):
        parser = bili.build_parser()
        # argparse 私有结构，只在测试里摸一次；数量变了说明命令表被误改
        self.assertEqual(len(parser._subparsers._group_actions[0].choices), 118)


class RelationHistoryTest(unittest.TestCase):
    def test_relation_user(self):
        out = bili.norm_relation_user({
            "mid": 42, "uname": "up", "attribute": 6, "mtime": 0,
            "tag": [1], "special": 0, "official_verify": {"desc": "认证"},
            "vip": {"vipStatus": 1},
        })
        self.assertEqual(out["attribute_text"], "互粉")
        self.assertEqual(out["url"], "https://space.bilibili.com/42")
        self.assertEqual(out["official"], "认证")

    def test_history_item_archive(self):
        out = bili.norm_history_item({
            "title": "t", "author_name": "up", "view_at": 0, "progress": -1, "duration": 65,
            "covers": None, "history": {"oid": 7, "bvid": "BV1xx411c7mD", "business": "archive"},
        })
        self.assertEqual(out["url"], "https://www.bilibili.com/video/BV1xx411c7mD")
        self.assertNotIn("progress_str", out)
        self.assertEqual(out["duration_str"], "1:05")

    def test_history_item_article_uses_oid(self):
        out = bili.norm_history_item({"title": "a", "history": {"oid": 123, "business": "article"}})
        self.assertEqual(out["url"], "https://www.bilibili.com/read/cv123")

    def test_toview_item(self):
        out = bili.norm_toview_item({"bvid": "BV1xx411c7mD", "title": "t", "duration": 65,
                                     "progress": 0, "owner": {"name": "up"}})
        self.assertEqual(out["progress_str"], "0:00")
        self.assertEqual(out["upper"], "up")

    def test_fav_folder_collected_has_no_default_flag(self):
        out = bili.norm_fav_folder({"id": 1, "title": "t", "attr": 22, "ctime": 0}, with_cover=True)
        self.assertNotIn("default", out)
        self.assertNotIn("ctime", out)
        self.assertFalse(out["private"])

    def test_series_item_kind_and_url(self):
        out = bili.norm_series_item({"meta": {"season_id": 10, "name": "合集"}}, 42)
        self.assertEqual(out["kind"], "合集")
        self.assertEqual(out["url"], "https://space.bilibili.com/42/channels/collection/10")
        out2 = bili.norm_series_item({"meta": {"series_id": 11, "name": "系列"}}, 42)
        self.assertEqual(out2["url"], "https://space.bilibili.com/42/channels/series/11")


class MoreReadOnlyTest(unittest.TestCase):
    def test_collection_archive(self):
        out = bili.norm_collection_archive({
            "bvid": "BV1xx411c7mD", "aid": 1, "title": "t", "pic": "c", "duration": 65,
            "pubdate": 0, "stat": {"view": 7, "danmaku": 2}, "interactive_video": False,
        })
        self.assertEqual(out["duration_str"], "1:05")
        self.assertEqual(out["view"], 7)
        self.assertEqual(out["url"], "https://www.bilibili.com/video/BV1xx411c7mD")
        self.assertFalse(out["interactive"])

    def test_view_point(self):
        out = bili.norm_view_point({"from": 0, "to": 65, "content": "开场", "img_x": 1, "img_y": 2})
        self.assertEqual(out["from_str"], "0:00")
        self.assertEqual(out["to_str"], "1:05")

    def test_bangumi_index_item(self):
        out = bili.norm_bangumi_index_item({
            "season_id": 10, "media_id": 20, "title": "番", "score": "9.9",
            "season_type": 1, "link": "https://www.bilibili.com/bangumi/play/ss10",
        })
        self.assertEqual(out["type_name"], "番剧")
        self.assertEqual(out["url"], "https://www.bilibili.com/bangumi/play/ss10")

    def test_timeline_episode(self):
        out = bili.norm_timeline_episode({
            "season_id": 10, "episode_id": 99, "title": "第1话", "pub_index": "第1话",
            "ep_cover": "c", "cover": "old", "published": 1, "delay": 0,
        })
        self.assertEqual(out["cover"], "c")
        self.assertEqual(out["url"], "https://www.bilibili.com/bangumi/play/ep99")
        self.assertFalse(out["delay"])

    def test_live_area(self):
        out = bili.norm_live_area({"id": 1, "name": "娱乐", "list": [
            {"id": 21, "name": "唱见", "parent_id": 1, "pic": "p"},
        ]})
        self.assertEqual(out["children"][0]["id"], "21")
        self.assertEqual(out["count"], 1)

    def test_live_room_prefers_keyframe(self):
        out = bili.norm_live_room({"roomid": 5, "title": "t", "uname": "up",
                                   "keyframe": "k", "cover": "c", "online": 10})
        self.assertEqual(out["cover"], "k")
        self.assertEqual(out["url"], "https://live.bilibili.com/5")

    def test_audio_item(self):
        out = bili.norm_audio_item({"id": 7, "title": "歌", "uname": "up", "duration": 65,
                                    "passtime": 0})
        self.assertEqual(out["sid"], 7)
        self.assertEqual(out["duration_str"], "1:05")
        self.assertEqual(out["url"], "https://www.bilibili.com/audio/au7")


class RemainingReadOnlyTest(unittest.TestCase):
    def test_get_data_falls_back_to_result(self):
        class FakeClient:
            @staticmethod
            def get_json(url, params=None, wbi=False, raw_response=False):
                return {"result": {"main_section": {"episodes": [1]}}}

        data, body = bili._get_data(FakeClient(), "https://example.com")
        self.assertEqual(data["main_section"]["episodes"], [1])
        self.assertIn("result", body)

    def test_article_item(self):
        out = bili.norm_article_item({
            "id": 123, "title": "<em>标题</em>", "summary": "摘要",
            "author": {"mid": 7, "name": "up"}, "stats": {"view": 9, "like": 2},
            "publish_time": 0,
        })
        self.assertEqual(out["title"], "标题")
        self.assertEqual(out["url"], "https://www.bilibili.com/read/cv123")
        self.assertEqual(out["mid"], 7)

    def test_live_status_item(self):
        out = bili.norm_live_status_item({
            "room_id": 5, "uid": 7, "title": "t", "area_name": "唱见",
            "online": 10, "live_status": 1, "live_time": 0,
        })
        self.assertEqual(out["live_status_text"], "直播中")
        self.assertEqual(out["url"], "https://live.bilibili.com/5")

    def test_list_out_limit(self):
        out = bili._list_out([{"a": 1}, {"a": 2}], lambda x: x, limit=1)
        self.assertEqual(out["count"], 1)
        self.assertEqual(out["items"], [{"a": 1}])


class ApiCatalogTest(unittest.TestCase):
    def test_catalog_size_and_methods(self):
        self.assertEqual(len(bili.CATALOG), 477)
        methods = [row[4] for row in bili.CATALOG]
        self.assertEqual(methods.count("GET"), 318)
        self.assertEqual(methods.count("POST"), 159)
        self.assertNotIn("?", methods)

    def test_member_hosts_are_covered(self):
        rows = [r for r in bili.CATALOG if r[3].startswith("member.bilibili.com/")]
        self.assertGreaterEqual(len(rows), 30)
        creative = [r for r in bili.CATALOG if r[2] == "创作中心"]
        self.assertEqual(len(creative), 39)
        self.assertIn("x-web-data-archive", {r[0] for r in creative})

    def test_slugs_unique(self):
        slugs = [row[0] for row in bili.CATALOG]
        self.assertEqual(len(slugs), len(set(slugs)))

    def test_api_list_filter(self):
        p = bili.build_parser()
        a = p.parse_args(["api-list", "--search", "top-arc", "--detail"])
        out = bili.cmd_api_list(None, a)
        self.assertEqual(out["count"], 1)
        self.assertEqual(out["items"][0]["slug"], "x-space-top-arc")
        self.assertTrue(out["items"][0]["params"])

    def test_post_defaults_to_dry_run(self):
        class FakeClient:
            csrf = ""

        p = bili.build_parser()
        a = p.parse_args(["api", "x-dynamic-feed-dyn-thumb", "--param", "dyn_id=1"])
        out = bili.cmd_api(FakeClient(), a)
        self.assertTrue(out["dry_run"])
        self.assertEqual(out["method"], "POST")


if __name__ == "__main__":
    unittest.main()

class BatchCommandsTest(unittest.TestCase):
    class FakeViewClient:
        def view(self, value):
            return {"bvid": "BV1xx411c7mD", "aid": 123, "title": "测试视频",
                    "owner": {"mid": 1, "name": "UP"}, "pubdate": 1700000000,
                    "stat": {"view": 10, "danmaku": 2, "reply": 3, "favorite": 4,
                             "coin": 5, "share": 6, "like": 7, "now_rank": 0, "his_rank": 0}}

    class FakeCreatorClient:
        csrf = "jct"
        s = SimpleNamespace(cookies=SimpleNamespace(get=lambda *a, **k: "sess"))

        def __init__(self, pages=None, survey=None):
            self.pages = pages or {}
            self.survey = survey or {}

        def get_json(self, url, params=None, **kwargs):
            if "archives/sp" in url:
                return {"code": 0, "data": self.pages.get((params or {}).get("pn"), {})}
            if "data/survey" in url:
                return {"code": 0, "data": self.survey}
            return {"code": 0, "data": {}}

    def test_video_stats_batch(self):
        p = bili.build_parser()
        a = p.parse_args(["video-stats", "BV1xx411c7mD,BV1xx411c7mD"])
        out = bili.cmd_video_stats(self.FakeViewClient(), a)
        self.assertEqual(out["count"], 1)
        self.assertEqual(out["failed"], 0)
        self.assertEqual(out["items"][0]["stat"]["like"], 7)

    def test_creator_archives_pagination_and_stats(self):
        page1 = {"page": {"pn": 1, "ps": 2, "count": 3},
                 "arc_audits": [{"Archive": {"aid": 1, "bvid": "BV1", "title": "A"},
                                 "stat": {"view": 10, "like": 2, "coin": 3, "favorite": 4,
                                          "share": 5, "danmaku": 6, "reply": 7, "dislike": 0}},
                                {"Archive": {"aid": 2, "bvid": "BV2", "title": "B"},
                                 "stat": {"view": 20, "like": 3, "coin": 4, "favorite": 5,
                                          "share": 6, "danmaku": 7, "reply": 8, "dislike": 0}}]}
        page2 = {"page": {"pn": 2, "ps": 2, "count": 3},
                 "arc_audits": [{"Archive": {"aid": 3, "bvid": "BV3", "title": "C"},
                                 "stat": {"view": 30, "like": 4, "coin": 5, "favorite": 6,
                                          "share": 7, "danmaku": 8, "reply": 9, "dislike": 0}}]}
        c = self.FakeCreatorClient(pages={1: page1, 2: page2})
        p = bili.build_parser()
        a = p.parse_args(["creator-archives", "--ps", "2", "--all"])
        out = bili.cmd_creator_archives(c, a)
        self.assertEqual(out["count"], 3)
        self.assertEqual(out["pages_fetched"], 2)
        self.assertEqual(out["archives"][0]["play"], 10)
        self.assertEqual(out["archives"][0]["coin"], 3)

    def test_creator_daily_store_dedupes(self):
        survey = {"20261129": {"arc_inc": [{"aid": 1, "bvid": "BV1xx411c7mD", "title": "A", "incr": 6}],
                                "total_inc": 6}}
        p = bili.build_parser()
        with tempfile.TemporaryDirectory() as td:
            store = os.path.join(td, "daily.jsonl")
            a = p.parse_args(["creator-daily", "BV1xx411c7mD", "--store", store])
            c = self.FakeCreatorClient(survey=survey)
            first = bili.cmd_creator_daily(c, a)
            second = bili.cmd_creator_daily(c, a)
            self.assertEqual(first["count"], 1)
            self.assertEqual(first["total_inc"], 6)
            self.assertEqual(second["count"], 1)
            self.assertEqual(second["store_records"], 1)

