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
        self.assertEqual(len(parser._subparsers._group_actions[0].choices), 331)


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



class CreatorDiagnoseTest(unittest.TestCase):
    """2026-12-05 新增的创作中心诊断命令：全部用假客户端跑，不访问 B 站。"""

    class FakeMemberClient:
        csrf = "jct"
        s = SimpleNamespace(
            cookies=SimpleNamespace(get=lambda *a, **k: "sess"),
            headers={"Referer": "https://www.bilibili.com/", "Origin": "https://www.bilibili.com"},
        )

        def __init__(self, routes=None, fail=None):
            self.routes = routes or {}
            self.fail = fail or {}
            self.calls = []

        def get_json(self, url, params=None, **kw):
            params = dict(params or {})
            self.calls.append((url, params))
            for frag, (code, msg) in self.fail.items():
                if frag in url:
                    raise bili.BiliError(code, msg)
            for frag, payload in self.routes.items():
                if frag in url:
                    return {"code": 0, "data": payload(params) if callable(payload) else payload}
            return {"code": 0, "data": {}}

        def view(self, value):
            return {"bvid": "BV1xx411c7mD", "aid": 117698008908626}

    def test_pct_is_permyriad_to_percent(self):
        self.assertEqual(bili._pct(1410), 14.1)
        self.assertEqual(bili._pct(10000), 100.0)
        self.assertIsNone(bili._pct(None))
        self.assertIsNone(bili._pct("bad"))

    def test_quit_series_adds_readable_time(self):
        out = bili._quit_series([{"duration_key": 0, "num": 10}, {"duration_key": 75, "num": 3}, "bad"])
        self.assertEqual(out[1], {"sec": 75, "time": "1:15", "value": 3})
        self.assertEqual(len(out), 2)

    def test_member_get_switches_and_restores_referer(self):
        c = self.FakeMemberClient()
        bili._member_get(c, "x/web/data/test")
        self.assertEqual(c.calls[0][0], "https://member.bilibili.com/x/web/data/test")
        # 请求结束后必须复原，否则同一个 client 后续调主站会带着 member Referer
        self.assertEqual(c.s.headers["Referer"], "https://www.bilibili.com/")
        self.assertEqual(c.s.headers["Origin"], "https://www.bilibili.com")

    def test_retention_by_cid(self):
        c = self.FakeMemberClient(routes={"analyze/graph": {
            "quit_info": {"duration": 192, "full_play_ratio": 1410, "pass_peer": True},
            "viewer_quit": [{"duration_key": 0, "num": 10}, {"duration_key": 15, "num": 4}],
            "danmaku": {"dm": 20, "peer_dm": 12},
        }})
        a = bili.build_parser().parse_args(["creator-retention", "--cid", "44015812851"])
        out = bili.cmd_creator_retention(c, a)
        self.assertEqual(out["cid"], 44015812851)
        self.assertEqual(out["quit_info"]["full_play_ratio_pct"], 14.1)
        self.assertEqual(out["viewer_quit"][1]["time"], "0:15")
        self.assertEqual(c.calls[0][1], {"cid": 44015812851})

    def test_retention_resolves_cid_from_bvid(self):
        c = self.FakeMemberClient(routes={
            "archive/videos": {"videos": [{"page": 1, "cid": 111}, {"page": 2, "cid": 222}]},
            "analyze/graph": {"quit_info": {"duration": 60}},
        })
        a = bili.build_parser().parse_args(["creator-retention", "BV1xx411c7mD", "--page", "2"])
        out = bili.cmd_creator_retention(c, a)
        self.assertEqual(out["cid"], 222)

    def test_retention_requires_cid_or_target(self):
        c = self.FakeMemberClient()
        a = bili.build_parser().parse_args(["creator-retention"])
        with self.assertRaises(bili.BiliError):
            bili.cmd_creator_retention(c, a)

    def test_archive_index_clamps_ps_to_20(self):
        c = self.FakeMemberClient(routes={"archive/index": {
            "pager": {"pn": 2, "ps": 20, "total": 1},
            "list": [{"bvid": "BV1", "title": "t", "duration": 192,
                      "stat": {"play": 100, "full_play_ratio": 1410},
                      "real_stat": {"play": 120}}],
        }})
        a = bili.build_parser().parse_args(["creator-archive-index", "--ps", "50", "--pn", "2"])
        out = bili.cmd_creator_archive_index(c, a)
        self.assertEqual(c.calls[0][1]["ps"], 20)
        self.assertEqual(c.calls[0][1]["pn"], 2)
        self.assertEqual(c.calls[0][1]["scene"], "archive_compare")
        self.assertEqual(out["page"]["ps"], 20)
        self.assertEqual(out["archives"][0]["full_play_ratio_pct"], 14.1)
        self.assertEqual(out["archives"][0]["real_play"], 120)
        self.assertIn("上限是 20", out["note"])

    def test_play_analyze_and_trans_fans_accept_aid(self):
        c = self.FakeMemberClient(routes={
            "play_analyze": {"viewer_assistant": {"play": 100}, "arc_audience": {"tip": "ok"}},
            "trans_fans_analyze": {"play_trans_fan": {"is_well": True, "viewer_play_cnt": 9}},
        })
        p = bili.build_parser()
        out = bili.cmd_creator_play_analyze(c, p.parse_args(["creator-play-analyze", "av117698008908626"]))
        self.assertEqual(out["bvid"], "BV1xx411c7mD")
        self.assertEqual(out["viewer_assistant"]["play"], 100)
        out2 = bili.cmd_creator_trans_fans(c, p.parse_args(["creator-trans-fans", "117698008908626"]))
        self.assertTrue(out2["play_trans_fan"]["is_well"])

    def test_source_and_portrayal_merge(self):
        c = self.FakeMemberClient(routes={
            "overview/source": {"play_proportion": {"new_pc": 50, "android": 30, "ios": 20},
                                "audience_proportion": {"fan": 40, "guest": 60}},
            "fans/stat/portrayal": {"fans_age": {"age_one": 10}, "fans_gender": {"male": 7},
                                    "fans_activity": [1, 2, 3]},
            "fans/stat/source": {"video": 5},
        })
        p = bili.build_parser()
        src = bili.cmd_creator_source(c, p.parse_args(["creator-source"]))
        self.assertEqual(src["play_top"][0], {"channel": "new_pc", "value": 50})
        por = bili.cmd_creator_fans_portrayal(c, p.parse_args(["creator-fans-portrayal"]))
        self.assertEqual(por["age"], {"age_one": 10})
        self.assertEqual(por["activity_24h"][2], {"hour": 2, "total_inc": 3})
        self.assertEqual(por["source"], {"video": 5})

    def test_source_empty_is_not_an_error(self):
        c = self.FakeMemberClient()
        out = bili.cmd_creator_source(c, bili.build_parser().parse_args(["creator-source"]))
        self.assertTrue(out["empty"])

    def test_reply_all_paginates_and_dedupes(self):
        pages = {
            1: {"page": {"num": 1, "size": 2, "total": 3},
                "list": [{"rpid": 1, "oid": 9, "count": 0}, {"rpid": 2, "oid": 9, "count": 2}]},
            2: {"page": {"num": 2, "size": 2, "total": 3},
                "list": [{"rpid": 2, "oid": 9}, {"rpid": 3, "oid": 9, "rcount": 1}]},
        }
        c = self.FakeMemberClient(routes={"reply/up/fulllist": lambda p: pages.get(p["pn"], {})})
        a = bili.build_parser().parse_args(["creator-reply-all", "BV1xx411c7mD", "--ps", "2", "--all"])
        out = bili.cmd_creator_reply_all(c, a)
        self.assertEqual(out["count"], 3)
        self.assertEqual(out["pages_fetched"], 2)
        self.assertEqual(out["oid"], 117698008908626)
        self.assertEqual(out["replies"][-1]["rcount"], 1)
        self.assertEqual(c.calls[0][1]["type"], 1)

    def test_dm_recent_progress_to_time(self):
        c = self.FakeMemberClient(routes={"dm/recent": {
            "page": {"num": 1, "size": 20, "total": 1},
            "result": [{"id_str": "abc", "aid": 1, "bvid": "BV1", "progress": 75, "mode": 1}],
        }})
        out = bili.cmd_creator_dm_recent(c, bili.build_parser().parse_args(["creator-dm-recent"]))
        self.assertEqual(out["danmaku"][0]["progress_str"], "1:15")

    def test_earnings_tolerates_single_section_failure(self):
        c = self.FakeMemberClient(
            routes={"index/income": {"date": {"today": 0}},
                    "show_conf": {"incomes": [{"enum": 1}]}},
            fail={"equity/info": (510002, "no permission")},
        )
        a = bili.build_parser().parse_args(["creator-earnings", "--with-conf"])
        out = bili.cmd_creator_earnings(c, a)
        self.assertEqual(out["income"], {"date": {"today": 0}})
        self.assertEqual(out["errors"][0]["section"], "equity")
        self.assertEqual(out["errors"][0]["code"], 510002)
        self.assertEqual(out["config"], {"incomes": [{"enum": 1}]})

    def test_tag_recommend(self):
        c = self.FakeMemberClient(routes={"tag/recommend": {"list": [
            {"tag": "罗小黑", "checked": 1}, {"tag": "手书", "checked": 0}]}})
        out = bili.cmd_creator_tag_recommend(c, bili.build_parser().parse_args(
            ["creator-tag-recommend", "--tid", "122"]))
        self.assertEqual(out["count"], 2)
        self.assertEqual(out["tags"][0]["tag"], "罗小黑")
        self.assertEqual(c.calls[0][1], {"typeid": 122})

    def test_tag_recommend_tolerates_bare_list(self):
        # 2026-12-05 旧号实测：data 直接就是数组，不是 {list: [...]}
        c = self.FakeMemberClient(routes={"tag/recommend": [
            {"tag": "自制", "checked": 0}, {"tag": "爱情", "checked": 0}]})
        out = bili.cmd_creator_tag_recommend(c, bili.build_parser().parse_args(
            ["creator-tag-recommend", "--tid", "122"]))
        self.assertEqual(out["count"], 2)
        self.assertEqual(out["tags"][0]["tag"], "自制")


class CreatorFullCatalogTest(unittest.TestCase):
    """2026-12-05 全量收录的创作中心接口：只测路由与空数据容错，不联网。"""

    class FakeClient:
        csrf = "jct"
        s = SimpleNamespace(
            cookies=SimpleNamespace(get=lambda *a, **k: "sess"),
            headers={"Referer": "https://www.bilibili.com/", "Origin": "https://www.bilibili.com"},
        )

        def __init__(self, routes=None, fail=None):
            self.routes = routes or {}
            self.fail = fail or {}
            self.calls = []

        def get_json(self, url, params=None, **kw):
            params = dict(params or {})
            self.calls.append((url, params))
            for frag, (code, msg) in self.fail.items():
                if frag in url:
                    raise bili.BiliError(code, msg)
            for frag, payload in self.routes.items():
                if frag in url:
                    return {"code": 0, "data": payload(params) if callable(payload) else payload}
            return {"code": 0, "data": {}}

        def view(self, value):
            return {"bvid": "BV1xx411c7mD", "aid": 117698008908626}

    def test_grey_scope_all_hits_every_path(self):
        c = self.FakeClient(routes={"data/v2/grey": {"all": 1}, "archive_diagnose/grey": {"grey": 3}})
        out = bili.cmd_creator_grey(c, bili.build_parser().parse_args(["creator-grey"]))
        self.assertEqual(len(c.calls), len(bili.GREY_SCOPES))
        self.assertEqual(set(out["scopes"]), {"data", "archive"})

    def test_home_whitelist_maps_name_to_path(self):
        c = self.FakeClient(routes={"index/tool": {"list": [1, 2]}})
        out = bili.cmd_creator_home(c, bili.build_parser().parse_args(["creator-home", "--what", "tool"]))
        self.assertEqual(out["data"], {"list": [1, 2]})
        self.assertIn("/x/web/index/tool", c.calls[0][0])

    def test_adorders_tolerates_int_status(self):
        # 2026-12-05 旧号实测：satisfy_status 是 int，不能再把它丢给 compact()
        c = self.FakeClient(routes={"archive/adorder/list": {
            "satisfy_status": 1,
            "official_declare": {"display": 1, "label_name": "花火官方合作"}}})
        out = bili.cmd_creator_adorders(c, bili.build_parser().parse_args(["creator-adorders"]))
        self.assertEqual(out["satisfy_status"], 1)
        self.assertEqual(out["official_declare"]["label_name"], "花火官方合作")

    def test_medal_510002_is_reported_not_raised(self):
        c = self.FakeClient(fail={"medal/status": (510002, "up主没有勋章资格")})
        out = bili.cmd_creator_medal(c, bili.build_parser().parse_args(
            ["creator-medal", "--what", "status"]))
        self.assertEqual(out["code"], 510002)
        self.assertIn("权限", out["note"])

    def test_drafts_give_body_length_not_body(self):
        c = self.FakeClient(routes={"draft/list": {"list": [
            {"id": 1, "mid": 2, "cid": 3, "title": "草稿", "body": "很长的正文", "mtime": 0}]}})
        out = bili.cmd_creator_drafts(c, bili.build_parser().parse_args(["creator-drafts"]))
        self.assertEqual(out["drafts"][0]["body_len"], 5)
        self.assertNotIn("body", out["drafts"][0])

    def test_dm_manage_keeps_message_text(self):
        c = self.FakeClient(routes={"danmu/recent": {
            "list": [{"id_str": "a", "aid": 1, "msg": "前方高能", "type": 1}],
            "total_items": 1, "normal_count": 1, "sub_count": 0, "spec_count": 0}})
        out = bili.cmd_creator_dm_manage(c, bili.build_parser().parse_args(["creator-dm-manage"]))
        self.assertEqual(out["danmaku"][0]["msg"], "前方高能")
        self.assertEqual(out["normal_count"], 1)

    def test_archive_view_requires_one_of_bvid_aid(self):
        c = self.FakeClient(routes={"v3/archive/view": {"bvid": "BV1", "aid": 1, "state": 0}})
        p = bili.build_parser()
        out = bili.cmd_creator_archive_view(c, p.parse_args(["creator-archive-view", "--aid", "1"]))
        self.assertEqual(out["state"], 0)
        self.assertEqual(c.calls[0][1], {"aid": 1})

    def test_leading_globals_are_rescued_before_subcommand(self):
        """写在子命令前的全局参数会被子解析器的默认值覆盖，main 必须补回来。"""
        argv = ["--cookie-file", "/tmp/x.txt", "--pretty", "--raw", "creator-drafts"]
        p = bili.build_parser()
        args = p.parse_args(argv)
        # 先确认坑真实存在：子解析器把前置值覆盖成了默认值
        self.assertIsNone(args.cookie_file)
        self.assertFalse(args.pretty)
        leading = bili._leading_globals(argv)
        self.assertEqual(leading["cookie_file"], "/tmp/x.txt")
        self.assertTrue(leading["pretty"])
        self.assertTrue(leading["raw"])
        # main 里的补救逻辑：逐项回填，且按原类型转换
        for k, v in leading.items():
            cur = getattr(args, k, None)
            setattr(args, k, True if isinstance(cur, bool) else v)
        self.assertEqual(args.cookie_file, "/tmp/x.txt")
        self.assertTrue(args.pretty)

    def test_leading_globals_stops_at_subcommand(self):
        """子命令之后的同名参数不该被当作前置值，否则会把后面的值当成全局配置。"""
        leading = bili._leading_globals(["creator-drafts", "--ps", "5", "--pretty"])
        self.assertEqual(leading, {})

    def test_drafts_tolerates_list_shaped_data(self):
        """实测 x/vupre/web/draft/list 的 data 有时直接是 list，不能只按 dict 读。"""
        c = self.FakeClient(routes={"draft/list": [
            {"id": 1, "mid": 2, "cid": 3, "title": "草稿", "body": "正文", "mtime": 0}]})
        out = bili.cmd_creator_drafts(c, bili.build_parser().parse_args(["creator-drafts"]))
        self.assertEqual(out["count"], 1)
        self.assertEqual(out["drafts"][0]["title"], "草稿")

    def test_subtitle_videos_accepts_positional_aid(self):
        c = self.FakeClient(routes={"audio/simple": {
            "simple_arc_videos": [{"archive": {"aid": 1}, "videos": [{"cid": 9, "index": 1, "title": "P1"}]}],
            "page": {"pn": 1, "ps": 1, "count": 1}}})
        p = bili.build_parser()
        out = bili.cmd_creator_subtitle_videos(c, p.parse_args(["creator-subtitle-videos", "1"]))
        self.assertEqual(out["aid"], 1)
        self.assertEqual(out["videos"][0]["cid"], 9)
        self.assertEqual(c.calls[0][1], {"aid": 1})

    def test_subtitle_videos_requires_aid_any_way(self):
        c = self.FakeClient()
        a = bili.build_parser().parse_args(["creator-subtitle-videos"])
        with self.assertRaises(bili.BiliError):
            bili.cmd_creator_subtitle_videos(c, a)


class CreatorEditWriteTest(unittest.TestCase):
    """2026-12-14 真实投稿实测后加的写操作回归：只测校验与拼包，不联网。"""

    class FakeClient:
        csrf = "jct"
        verbose = False
        s = SimpleNamespace(
            cookies=SimpleNamespace(get=lambda *a, **k: "sess"),
            headers={"Referer": "https://www.bilibili.com/", "Origin": "https://www.bilibili.com"},
        )

        def __init__(self, data=None):
            self.data = data or {}
            self.calls = []

        def request(self, method, url, params=None, json_body=None, data=None, headers=None, **_kw):
            self.calls.append((method, url, json_body))
            return {"data": self.data}

        def get_json(self, url, params=None, **_kw):
            self.calls.append(("GET", url, dict(params or {})))
            return {"code": 0, "data": self.data}

    def _edit_args(self, body):
        path = os.path.join(tempfile.mkdtemp(), "edit.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(body, f)
        return bili.build_parser().parse_args(["creator-edit", path, "--yes"])

    def test_payload_uses_pure_key_without_mp4(self):
        payload = bili._edit_payload(aid=1, cid=2, title="t", filename="n261214tx5u0mfy7g5v0d19kja7o3unc",
                                     cover="https://archive.biliimg.com/bfs/archive/x.png", tid=122,
                                     tag="调试,数码")
        self.assertEqual(payload["videos"][0]["filename"], "n261214tx5u0mfy7g5v0d19kja7o3unc")
        self.assertEqual(payload["videos"][0]["cid"], 2)
        self.assertEqual(payload["tid"], 122)
        self.assertEqual(payload["desc_format_id"], 9999)

    def test_edit_rejects_missing_filename_without_hitting_api(self):
        c = self.FakeClient()
        a = self._edit_args({"videos": [{"cid": 2, "title": "t"}]})
        with self.assertRaises(bili.BiliError) as ctx:
            bili.cmd_creator_edit(c, a)
        self.assertIn("filename", str(ctx.exception))
        self.assertEqual(c.calls, [])

    def test_edit_rejects_mp4_or_upos_form(self):
        for name in ("n261214tx5u0mfy7g5v0d19kja7o3unc.mp4", "upos://ugcfx/bup/n261214tx5u0mfy7g5v0d19kja7o3unc",
                     "ugcfx/bup/n261214tx5u0mfy7g5v0d19kja7o3unc"):
            c = self.FakeClient()
            a = self._edit_args({"aid": 1, "videos": [{"filename": name, "cid": 2}]})
            with self.assertRaises(bili.BiliError):
                bili.cmd_creator_edit(c, a)
            self.assertEqual(c.calls, [])

    def test_edit_accepts_pure_key_and_waits_between_calls(self):
        c = self.FakeClient(data={"aid": 1})
        a = self._edit_args({"aid": 1, "videos": [{"filename": "n_test", "cid": 2}], "title": "t", "tid": 122, "tag": "a"})
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(bili, "CACHE_DIR", tmp), \
                mock.patch.object(bili.time, "sleep") as sleep:
            bili.cmd_creator_edit(c, a)
            self.assertEqual(c.calls[0][0], "POST")
            self.assertIn("/x/vu/web/edit", c.calls[0][1])
            bili.cmd_creator_edit(c, a)
        self.assertTrue(sleep.called)

    def test_cover_apply_requires_filename_tid_tag_before_upload(self):
        c = self.FakeClient()
        tmp = tempfile.mkdtemp()
        img = os.path.join(tmp, "c.png")
        with open(img, "wb") as f:
            f.write(b"\x89PNG")
        base = ["creator-cover", img, "--apply", "BV1gYC9zaEJ4", "--yes"]
        with self.assertRaises(bili.BiliError) as ctx:
            bili.cmd_creator_cover(c, bili.build_parser().parse_args(base))
        msg = str(ctx.exception)
        for opt in ("--filename", "--tid", "--tag"):
            self.assertIn(opt, msg)
        self.assertEqual(c.calls, [])

    def test_cover_apply_dry_run_shows_two_steps(self):
        c = self.FakeClient()
        tmp = tempfile.mkdtemp()
        img = os.path.join(tmp, "c.png")
        with open(img, "wb") as f:
            f.write(b"\x89PNG")
        out = bili.cmd_creator_cover(c, bili.build_parser().parse_args(
            ["creator-cover", img, "--apply", "BV1gYC9zaEJ4",
             "--filename", "n_test", "--tid", "122", "--tag", "a,b"]))
        self.assertTrue(out["dry_run"])
        self.assertIn("cover/up", out["step1"]["url"])
        self.assertIn("/x/vu/web/edit", out["step2"]["url"])


class PiliPlusCommandsTest(unittest.TestCase):
    """2026-12-31 从 PiliPlus 收录的补充命令：只测参数面与纯函数，不联网。"""

    def test_new_commands_registered(self):
        parser = bili.build_parser()
        choices = parser._subparsers._group_actions[0].choices
        for name in ("video-status", "pgc-playurl", "pgc-status", "pgc-index-options",
                     "pgc-reviews", "search-trending", "history-search", "live-playurl-v2",
                     "live-danmu-info", "live-following", "live-medals", "live-rank",
                     "live-guards", "msg-at", "msg-like", "esports-match", "bgm-recommend"):
            self.assertIn(name, choices)

    def test_stream_format_does_not_shadow_global_format(self):
        # 子命令的 --stream-format 不能和全局 --format 撞名，撞了输出会退化成表格
        parser = bili.build_parser()
        args = parser.parse_args(["live-playurl-v2", "1", "--stream-format", "0,1"])
        self.assertEqual(args.stream_format, "0,1")
        self.assertEqual(args.format, "json")

    def test_pgc_playurl_required_ep_id(self):
        parser = bili.build_parser()
        with self.assertRaises(SystemExit):
            parser.parse_args(["pgc-playurl"])

    def test_im_text_unwraps_json_string(self):
        self.assertEqual(bili._im_text('{"content": "在吗"}'), "在吗")
        self.assertEqual(bili._im_text({"content": "ok"}), "ok")
        self.assertEqual(bili._im_text("{\"url\": \"x\"}"), "")
        # 不是 JSON 就原样当文本返回（老消息里有裸字符串）
        self.assertEqual(bili._im_text("not json"), "not json")

    def test_private_message_commands_registered(self):
        parser = bili.build_parser()
        choices = parser._subparsers._group_actions[0].choices
        for name in ("msg-sessions", "msg-chat", "msg-unread", "msg-reply", "msg-sys"):
            self.assertIn(name, choices)

    def test_private_message_write_commands_registered(self):
        parser = bili.build_parser()
        choices = parser._subparsers._group_actions[0].choices
        for name in ("msg-send", "msg-ack", "msg-del-session", "msg-top", "msg-dnd",
                     "msg-sys-read", "msg-sys-del", "msg-del-feed"):
            self.assertIn(name, choices)

    def test_write_dry_run_masks_tokens(self):
        plan = bili._write(None, SimpleNamespace(yes=False), "POST", "https://x/y",
                           params={"csrf": "secret", "cursor": 1},
                           form={"csrf_token": "secret2", "msg[content]": "hi"})
        self.assertTrue(plan["dry_run"])
        self.assertEqual(plan["params"]["csrf"], "***(已自动带上)")
        self.assertEqual(plan["form"]["csrf_token"], "***(已自动带上)")
        self.assertEqual(plan["form"]["msg[content]"], "hi")

    def test_msg_dev_id_is_stable(self):
        fake = SimpleNamespace(s=SimpleNamespace(headers={"User-Agent": "UA/1"}))
        first = bili._msg_dev_id(fake)
        self.assertEqual(first, bili._msg_dev_id(fake))
        self.assertEqual(len(first), 32)

    def test_pp_catalog_is_consistent(self):
        import piliplus_catalog as pp
        cmds = [e["cmd"] for e in pp.PILIPLUS]
        self.assertEqual(len(cmds), len(set(cmds)))          # 命令名唯一
        self.assertEqual(len(pp.BY_CMD), len(pp.PILIPLUS))
        for e in pp.PILIPLUS:
            self.assertTrue(e["url"].startswith("https://"), e["cmd"])
            self.assertIn(e["method"], ("GET", "POST"))
            self.assertTrue(e["cmd"].startswith("pp-"))
        parser = bili.build_parser()
        choices = parser._subparsers._group_actions[0].choices
        for cmd in cmds:
            self.assertIn(cmd, choices)

    def test_pp_app_sign_shape(self):
        signed = bili._pp_app_sign({"vmid": "1"})
        self.assertEqual(signed["appkey"], bili.APP_KEY)
        self.assertIn("ts", signed)
        self.assertEqual(len(signed["sign"]), 32)

    def test_pp_param_pairs(self):
        a = SimpleNamespace(param=["k=v", "x=1=2"])
        self.assertEqual(bili._pp_param_pairs(a), {"k": "v", "x": "1=2"})
        with self.assertRaises(bili.BiliError):
            bili._pp_param_pairs(SimpleNamespace(param=["bad"]))

    def test_like_count_accepts_int_and_dict(self):
        self.assertEqual(bili._like_count({"counts": 7}, []), 7)
        self.assertEqual(bili._like_count({"counts": {"count": 9}}, []), 9)
        self.assertEqual(bili._like_count({}, [{"mid": 1}, {"mid": 2}]), 2)
        # 整数就按服务端给的算，哪怕和 users 条数不一致
        self.assertEqual(bili._like_count({"counts": 0}, [{"mid": 1}]), 0)


if __name__ == "__main__":
    unittest.main()
