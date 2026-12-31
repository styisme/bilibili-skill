#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bili.py —— B 站（bilibili）公开数据查询 CLI

设计目标：
  1. 只依赖 requests（不引入第三方签名库），把 WBI 签名、buvid3 伪造、Cookie 复用这些
     "每次都要重写一遍"的脏活固化下来；
  2. 每个子命令对应 API 文档里的一个真实接口，参数名与文档一致，返回值做"轻量归一化"
     （只保留高频字段 + 友好时间/时长），加 --raw 可取完整原始 JSON；
  3. 默认输出 UTF-8 JSON，方便 Agent 直接读、再自行组织中文回答。

常用示例：
  python bili.py video BV1xx411c7mD              # 视频详情
  python bili.py playurl BV1xx411c7mD --qn 64    # 取流地址（需登录才有高清）
  python bili.py comments BV1xx411c7mD --sort 1  # 按点赞排序的评论
  python bili.py search "罗小黑战记" --type video
  python bili.py user 2                          # 用户空间信息
  python bili.py user-videos 2 --ps 5
  python bili.py live 3                          # 直播间信息
  python bili.py raw https://api.bilibili.com/x/web-interface/nav --wbi
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import html
import ipaddress
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

import requests

try:  # 文档接口目录（由 scripts/api_catalog.py 提供；缺失时只影响 api/api-list）
    from api_catalog import CATALOG
except Exception:  # pragma: no cover - 兼容手工只用 bili.py 的场景
    CATALOG = []

# ---------------------------------------------------------------- 常量与基础工具

API = "https://api.bilibili.com"          # 主站 API 域名
LIVE_API = "https://api.live.bilibili.com" # 直播 API 域名

# 版本号：发版时改这里 + git tag，遵循语义化版本（修 bug 升 patch，加命令/参数升 minor）
VERSION = "0.16.1"
def _load_pp_catalog():
    """按文件位置加载 PiliPlus 端点目录，不依赖脚本目录在 sys.path 里。"""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    try:
        from piliplus_catalog import PILIPLUS
        return list(PILIPLUS)
    except Exception:
        import importlib.util
        path = os.path.join(here, "piliplus_catalog.py")
        if not os.path.exists(path):
            return []
        spec = importlib.util.spec_from_file_location("piliplus_catalog", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return list(mod.PILIPLUS)


_PP_ENDPOINTS = _load_pp_catalog()  # 单独拷走 bili.py 时为 []，只是少了 pp-* 命令

APP_KEY = "dfca71928277209b"   # PiliPlus 客户端内置的 appkey/appsec，app 域接口要用
APP_SEC = "b5475a8825547a4fc26c7d518eaaa02e"

# WBI 签名用的字符重排表（64 位），来源：docs/misc/sign/wbi.md
MIXIN_KEY_ENC_TAB = [
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35, 27, 43, 5, 49,
    33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13, 37, 48, 7, 16, 24, 55, 40,
    61, 26, 17, 0, 1, 60, 51, 30, 4, 22, 25, 54, 21, 56, 59, 6, 63, 57, 62, 11,
    36, 20, 34, 44, 52,
]

# 默认 UA：文档多次强调 UA 不能含 curl / python / awa 等敏感子串，否则直接 -352
DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

# 常见错误码 → 给 Agent 的下一步建议（code 来自 docs/misc/errcode.md）
CODE_HINT = {
    -101: "账号未登录：需要 Cookie(SESSDATA)，用 --cookie 或 BILI_SESSDATA 传入",
    -352: "风控校验失败：UA 或 WBI 参数不合法，重试一次并确认 Referer 属于 .bilibili.com",
    -412: "请求被拦截：客户端 IP 被风控，降低频率、稍后重试或换网络",
    -403: "访问权限不足：多半需要登录或 WBI 签名",
    -400: "请求错误：检查参数名与类型（多数 id 必须是数字）",
    -404: "目标不存在或已删除；刚过审的稿件挂合集若报此码，多半是合集接口还没就绪，改走 creator-episodes-add 或等几分钟重试",
    -799: "请求过于频繁，需要等待",
    62002: "稿件不可见（可能被删除或设为私密）",
    62004: "稿件审核中",
    62012: "稿件仅 UP 主自己可见",
    12002: "评论区已关闭",
    20103: "当前合集/稿件不属于登录账号：换账号或换对象，别硬删别人的东西",
    20003: "创作中心服务端数据异常（接口当前不可用，不是参数问题）",
    20080: "该稿件已在某个合集里：一个稿件只能进一个合集，先从原合集移除",
    20085: "合集当前状态不允许编辑（常见于合集不存在 / 正在审核 / 已删除）",
    20082: "合集创建被拒（提示“合集个数太多了”）：实测 Lv0 号 0 个合集也报此码，Lv4/36 粉的小号同样报；通常是账号未达到合集开通条件（粉丝量/创作中心权限），不是真到上限",
    601: "上传被限流（406+code 601，带 v_voucher）：同一 IP 下换账号也一样报，属 IP/设备级冷却，等久一点再试，别连续预上传",
    62003: "稿件审核中/待发布：拿不到详情，也无法作为合集素材",
}

CST = timezone(timedelta(hours=8))
CACHE_DIR = os.path.join(os.environ.get("TEMP") or "/tmp", "bili_skill_cache")

# URL 白名单：只有这些后缀的域名允许被请求。用于挡住 raw/api 被注入内容诱导到
# 任意外链、内网地址或 localhost（SSRF）。下载地址额外允许 B 站 CDN。
ALLOWED_HOST_SUFFIXES = (
    ".bilibili.com", ".bilibili.tv", ".b23.tv", ".biliapi.net", ".hdslb.com",
)
DOWNLOAD_HOST_SUFFIXES = ALLOWED_HOST_SUFFIXES + (
    ".bilivideo.com", ".bilivideo.cn", ".akamaized.net",
)


def _host_matches(host: str, suffixes: tuple[str, ...]) -> bool:
    host = (host or "").lower().rstrip(".")
    return any(host == s.lstrip(".") or host.endswith(s) for s in suffixes)


def assert_safe_url(url: str, download: bool = False) -> str:
    """校验 URL：只允许 http(s)、B 站域名、非 IP/内网/本机，禁止 userinfo 和非常规端口。

    这不是可选的“建议”，而是代码级硬约束：raw / api / 视频短链 / 下载地址都要过。
    """
    raw = (url or "").strip()
    if not raw:
        raise BiliError(-400, "URL 为空")
    parsed = urllib.parse.urlsplit(raw)
    if parsed.scheme not in ("http", "https"):
        raise BiliError(-400, f"不允许的 URL scheme：{parsed.scheme or '空'}")
    if parsed.username or parsed.password:
        raise BiliError(-400, "URL 不允许包含用户名/密码")
    host = parsed.hostname or ""
    if not host:
        raise BiliError(-400, f"URL 缺少主机名：{raw[:120]}")
    if host.lower() in ("localhost", "localhost.localdomain"):
        raise BiliError(-400, "URL 指向 localhost，已拒绝")
    try:
        if ipaddress.ip_address(host).is_private or ipaddress.ip_address(host).is_loopback:
            raise BiliError(-400, "URL 指向内网/本机地址，已拒绝")
    except ValueError:
        pass
    try:
        port = parsed.port
    except ValueError:
        raise BiliError(-400, f"URL 端口不合法：{raw[:120]}")
    if port not in (None, 80, 443):
        raise BiliError(-400, f"URL 端口不允许：{port}")
    suffixes = DOWNLOAD_HOST_SUFFIXES if download else ALLOWED_HOST_SUFFIXES
    if not _host_matches(host, suffixes):
        raise BiliError(-400, f"URL 域名不在白名单：{host}")
    return raw


def csv_safe(value):
    """CSV 公式注入防护：Excel/WPS 会把 = + - @ 开头的单元格当公式执行。"""
    if not isinstance(value, str):
        return value
    if value[:1] in ("=", "+", "-", "@"):
        return "'" + value
    return value

# 创作中心（member.bilibili.com）与电磁力（studio）两个域名，单独拎出来方便读
MEMBER = "https://member.bilibili.com"
STUDIO = "https://api.bilibili.com/studio/up-rating"

# 数据看板的指标类型码（pandect / article/thirty / survey 共用）
TREND_TYPES = {1: "播放", 2: "弹幕", 3: "评论", 4: "分享", 5: "投币", 6: "收藏", 7: "充电", 8: "点赞"}
# 电磁力历史的维度码
RATING_TYPES = {1: "创作力", 2: "影响力", 3: "信用分"}

# 登录态默认落盘位置：技能脚本同目录的 bili_cookie.txt（与 Cookie 读取顺序保持一致）
DEFAULT_COOKIE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bili_cookie.txt")
ACCOUNT_DIR = os.path.expanduser("~/.bilibili-skill/accounts")
QR_GENERATE = "https://passport.bilibili.com/x/passport-login/web/qrcode/generate"
QR_POLL = "https://passport.bilibili.com/x/passport-login/web/qrcode/poll"


# ---------------------------------------------------------------- 登录态解析（导入 / 扫码共用）

# 各端导出里常见且真正需要的 cookie 名（其余 sider 字段一律忽略，避免把无用值塞进请求）
COOKIE_KEYS = {
    "SESSDATA", "bili_jct", "DedeUserID", "DedeUserID__ckMd5", "sid",
    "buvid3", "buvid4", "b_nut", "bili_ticket", "bili_ticket_expires", "CURRENT_FNVAL",
}


def _cookies_from_obj(obj) -> dict:
    """把单条账号对象拍平成 {cookie 名: 值}。兼容三种常见结构。"""
    if not isinstance(obj, (dict, list)):
        return {}
    if isinstance(obj, list):  # 浏览器插件导出：[{name, value, domain, ...}, ...]
        return {str(c.get("name")): str(c.get("value"))
                for c in obj if isinstance(c, dict) and c.get("name") and c.get("value") is not None}
    if isinstance(obj.get("cookies"), (dict, list)):  # PiliPlus / 各类客户端导出
        return _cookies_from_obj(obj["cookies"])
    # 直接就是一坨 cookie 名值对（可能混着 accessKey 等非 cookie 字段）
    return {str(k): str(v) for k, v in obj.items()
            if isinstance(v, (str, int)) and str(k) in COOKIE_KEYS}


def parse_accounts(raw: str) -> list[dict]:
    """把任意登录态文本解析成账号列表：[{mid, cookies}]。

    支持：PiliPlus 账号导出 JSON（按 mid 分组）、浏览器 cookie JSON（数组或 {cookies:{}}）、
    Netscape cookies.txt、以及最常见的 `SESSDATA=xxx; bili_jct=xxx` 串。
    """
    text = (raw or "").strip()
    if not text:
        return []
    if text[0] in "{[":
        try:
            obj = json.loads(text)
        except json.JSONDecodeError as e:
            raise SystemExit(f"JSON 解析失败：{e}")
        accounts = []
        if isinstance(obj, dict):
            # PiliPlus：{ "<mid>": {"cookies": {...}, "accessKey": ..., "refresh": ...} }
            for k, v in obj.items():
                if isinstance(v, dict) and "cookies" in v:
                    ck = _cookies_from_obj(v)
                    if ck:
                        accounts.append({"mid": str(k) if str(k).isdigit() else None, "cookies": ck})
        if accounts:
            return accounts
        ck = _cookies_from_obj(obj)
        return [{"mid": None, "cookies": ck}] if ck else []
    # Netscape cookies.txt：域名 \t 标志 \t 路径 \t 安全 \t 过期 \t 名 \t 值
    if "\t" in text:
        ck = {}
        for line in text.splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) >= 7 and parts[5] in COOKIE_KEYS:
                ck[parts[5]] = parts[6]
        if ck:
            return [{"mid": None, "cookies": ck}]
    # 纯 k=v 串
    ck = {}
    for part in re.split(r"[;\n]", text):
        if "=" in part:
            k, v = part.split("=", 1)
            if k.strip() in COOKIE_KEYS or k.strip().endswith("__ckMd5"):
                ck[k.strip()] = v.strip()
    return [{"mid": None, "cookies": ck}] if ck else []


def save_cookies(cookies: dict, path: str) -> str:
    """把 cookie 写到本地文件（k=v; k2=v2）。POSIX 上顺手收权限，Windows 依赖目录 ACL。"""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("; ".join(f"{k}={v}" for k, v in cookies.items()))
    if os.name == "posix":
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
    return path


def ts_str(ts) -> str:
    """秒级时间戳 → 'YYYY-MM-DD HH:MM:SS'（北京时间），无效返回空串。"""
    try:
        return datetime.fromtimestamp(int(ts), CST).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return ""


def dur_str(seconds) -> str:
    """秒 → 'H:MM:SS' 或 'MM:SS'，视频时长展示用。"""
    try:
        s = int(seconds)
    except Exception:
        return ""
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"


def srt_time(seconds) -> str:
    """秒 → SRT 时间：00:00:01,234。"""
    try:
        ms = max(0, int(round(float(seconds) * 1000)))
    except Exception:
        ms = 0
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    sec, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"


def ass_time(seconds) -> str:
    """秒 → ASS 时间：0:00:01.23（厘秒）。"""
    try:
        cs = max(0, int(round(float(seconds) * 100)))
    except Exception:
        cs = 0
    h, rem = divmod(cs, 360000)
    m, rem = divmod(rem, 6000)
    sec, cs = divmod(rem, 100)
    return f"{h}:{m:02d}:{sec:02d}.{cs:02d}"


def safe_filename(name, fallback="video", max_len=80) -> str:
    """把视频标题变成跨平台安全文件名：去掉路径分隔符、控制字符和 Windows 保留尾部。"""
    text = re.sub(r"[\\/:*?\"<>|\r\n\t]", "_", str(name or ""))
    text = re.sub(r"[\x00-\x1f]", "", text).strip().strip(".")
    text = re.sub(r"_+", "_", text)
    return (text[:max_len].rstrip(" ._") or fallback)


def human_size(n) -> str:
    """字节数转可读大小。"""
    try:
        n = float(n)
    except Exception:
        return ""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{int(n)} B"
        n /= 1024
    return ""


def srt_from_cues(cues: list[dict]) -> str:
    """把字幕 body 的 {from,to,content} 列表转成 SRT。"""
    blocks = []
    for i, cue in enumerate(cues, 1):
        content = str(cue.get("content") or "").replace("\r", "").strip()
        if not content:
            continue
        blocks.append(f"{len(blocks) + 1}\n{srt_time(cue.get('from'))} --> {srt_time(cue.get('to'))}\n{content}")
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def danmaku_to_ass(items: list[dict]) -> str:
    """弹幕列表转 ASS 字幕；颜色从 B 站十进制 RGB 转 ASS 的 BBGGRR。"""
    def color(v):
        try:
            v = int(v)
            return f"&H00{(v & 0xFF):02X}{(v >> 8 & 0xFF):02X}{(v >> 16 & 0xFF):02X}"
        except Exception:
            return "&H00FFFFFF"
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Danmaku,Microsoft YaHei,42,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,2,1,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for x in items:
        text = str(x.get("text") or "").replace("\n", " ").replace("{", "｛").replace("}", "｝")
        if not text:
            continue
        start = float(x.get("t") or 0)
        lines.append(f"Dialogue: 0,{ass_time(start)},{ass_time(start + 4)},Danmaku,,0,0,0,,{{\\c{color(x.get('color'))}}}{text}")
    return header + "\n".join(lines) + ("\n" if lines else "")


def video_quality_rank(v: dict) -> tuple:
    """选择清晰度：优先 height/id，其次码率；AVC 优先，兼容性更好。"""
    codec = str(v.get("codecs") or "")
    avc = 1 if codec.startswith("avc") else 0
    return (to_int(v.get("height")), to_int(v.get("id")), avc, to_int(v.get("bandwidth")))


def pick_dash(video: list[dict], audio: list[dict], want_height: int):
    """在 DASH 列表里选不超过目标高度的最高画质，以及码率最高的音频。"""
    candidates = [v for v in video if to_int(v.get("height")) <= want_height]
    if candidates:
        best_video = max(candidates, key=video_quality_rank)
    else:
        best_video = min(video, key=lambda v: (to_int(v.get("height")), to_int(v.get("id"))) if video else None) if video else None
    best_audio = max(audio, key=lambda x: to_int(x.get("bandwidth"))) if audio else None
    return best_video, best_audio


def clean_html(text) -> str:
    """去掉搜索接口标题里的 <em class="keyword"> 等标签，保留纯文本。"""
    if not isinstance(text, str):
        return text
    text = re.sub(r"<[^>]+>", "", text)
    return text.replace("&amp;", "&").replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">")


def to_int(v, default=0):
    try:
        return int(v)
    except Exception:
        return default


def compact(d: dict) -> dict:
    """丢弃值为 None / 空串 / 空容器的键，让输出更像"人写的"而不是一堆 null。"""
    out = {}
    for k, v in d.items():
        if v in (None, "", [], {}):
            continue
        out[k] = v
    return out


def bvid_or_aid(value: str):
    """把用户给的任意形式（BV 号 / av 号 / 视频链接 / b23 短链）解析成查询参数。

    返回 ("bvid", "BV...") 或 ("aid", 123)。b23.tv 短链会跟随重定向取真实链接。
    """
    raw = value.strip()
    m = re.search(r"BV[0-9A-Za-z]{10}", raw)
    if m:
        return "bvid", m.group(0)
    m = re.search(r"av(\d+)", raw, re.I)
    if m:
        return "aid", int(m.group(1))
    if raw.isdigit():
        return "aid", int(raw)
    if raw.startswith("http") or "b23.tv" in raw:
        # 短链/长链：手动跟随重定向，每一跳都过白名单，避免被短链带到外链/内网
        url = raw
        for _ in range(4):
            assert_safe_url(url)
            r = requests.get(url, headers={"User-Agent": DEFAULT_UA}, timeout=15, allow_redirects=False)
            if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("Location"):
                url = urllib.parse.urljoin(url, r.headers["Location"])
                continue
            m = re.search(r"BV[0-9A-Za-z]{10}", r.url)
            if m:
                return "bvid", m.group(0)
            break
        raise SystemExit(f"短链没有解析到 BV 号：{value}")
    raise SystemExit(f"无法识别视频标识：{value}")


def vid_param(value: str) -> dict:
    """生成 view 系列接口的 aid/bvid 参数对。"""
    k, v = bvid_or_aid(value)
    return {k: v}


# ---------------------------------------------------------------- 客户端（Cookie + WBI）

class BiliError(RuntimeError):
    def __init__(self, code, message, url=""):
        self.code = code
        self.message = message
        # URL 里可能带 csrf（bili_jct），任何输出前都要打码，别让凭证进日志/回答
        self.url = re.sub(r"(csrf=)[^&]+", r"\1***", url or "")
        super().__init__(f"code={code} message={message}")


class BiliClient:
    """一个带 Cookie、buvid3、WBI 签名缓存的 HTTP 会话。"""

    def __init__(self, cookie: str | None = None, ua: str = DEFAULT_UA,
                 referer: str = "https://www.bilibili.com/", timeout: int = 15,
                 delay: float = 0.2, cookie_file: str | None = None, verbose: bool = False,
                 no_cache: bool = False):
        self.no_cache = no_cache
        self.timeout = timeout
        self.delay = delay
        self.verbose = verbose
        self.s = requests.Session()
        self.s.headers.update({
            "User-Agent": ua,
            "Referer": referer,
            "Origin": "https://www.bilibili.com",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
        })
        self._mixin_key: str | None = None   # WBI mixin_key 缓存（全站统一，按天刷新）
        self._view_cache: dict[str, dict] = {}  # 视频详情缓存，避免同一 bvid 反复查
        self._load_cookie(cookie, cookie_file)
        self._ensure_buvid()

    # ---- Cookie 装载：优先级 显式参数 > 环境变量 > 文件（文件可以是 JSON 导出，也可以是 k=v 串）
    def apply_cookies(self, cookies: dict):
        """把 cookie 字典写进会话（统一挂到 .bilibili.com，主站/直播/搜索子域都能带上）。"""
        for k, v in (cookies or {}).items():
            self.s.cookies.set(k, v, domain=".bilibili.com", path="/")

    def _load_cookie(self, cookie: str | None, cookie_file: str | None):
        text = cookie or os.environ.get("BILI_COOKIE") or ""
        if not text and os.environ.get("BILI_SESSDATA"):
            text = "SESSDATA=" + os.environ["BILI_SESSDATA"]
        paths = [cookie_file] if cookie_file else []
        paths += [DEFAULT_COOKIE_PATH, os.path.expanduser("~/.bili_cookie")]
        for p in paths:
            if p and os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    text = text or f.read().strip()
                break
        if not text:
            return
        accounts = parse_accounts(text)
        if accounts:
            self.apply_cookies(accounts[0]["cookies"])
        if self.verbose:
            names = sorted(self.s.cookies.keys())
            sys.stderr.write(f"[cookie] loaded: {', '.join(names)}\n")

    # ---- buvid3：搜索、动态等接口要求 Cookie 里必须有 buvid3，没有就现场"领"一个
    def _ensure_buvid(self):
        if self.s.cookies.get("buvid3", domain=".bilibili.com"):
            return
        try:
            r = self.s.get(f"{API}/x/frontend/finger/spi", timeout=self.timeout)
            data = r.json().get("data") or {}
            if data.get("b_3"):
                self.s.cookies.set("buvid3", data["b_3"], domain=".bilibili.com", path="/")
                self.s.cookies.set("b_nut", str(int(time.time())), domain=".bilibili.com", path="/")
            if data.get("b_4"):
                self.s.cookies.set("buvid4", data["b_4"], domain=".bilibili.com", path="/")
        except Exception as e:
            if self.verbose:
                sys.stderr.write(f"[buvid] 获取失败（可忽略，部分接口仍可用）：{e}\n")

    # ---- WBI：先取 nav 里的 img_key/sub_key，再按重排表算 mixin_key
    def _fetch_mixin_key(self) -> str:
        r = self.s.get(f"{API}/x/web-interface/nav", timeout=self.timeout)
        data = (r.json() or {}).get("data") or {}
        wbi = data.get("wbi_img") or {}
        img = os.path.splitext(os.path.basename(wbi.get("img_url", "")))[0]
        sub = os.path.splitext(os.path.basename(wbi.get("sub_url", "")))[0]
        if not img or not sub:
            raise BiliError(-999, "nav 接口未返回 wbi_img，无法完成 WBI 签名")
        raw = img + sub
        mixin = "".join(raw[i] for i in MIXIN_KEY_ENC_TAB)[:32]
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(os.path.join(CACHE_DIR, "wbi.json"), "w", encoding="utf-8") as f:
            json.dump({"date": datetime.now(CST).strftime("%Y-%m-%d"), "mixin": mixin}, f)
        return mixin

    def mixin_key(self, force: bool = False) -> str:
        """优先读当天缓存；缓存不存在或跨天则重新拉取（口令每日更替）。"""
        if self.no_cache:
            self._mixin_key = self._fetch_mixin_key()
            return self._mixin_key
        if self._mixin_key and not force:
            return self._mixin_key
        path = os.path.join(CACHE_DIR, "wbi.json")
        today = datetime.now(CST).strftime("%Y-%m-%d")
        try:
            with open(path, encoding="utf-8") as f:
                cached = json.load(f)
            if not force and cached.get("date") == today and cached.get("mixin"):
                self._mixin_key = cached["mixin"]
                return self._mixin_key
        except Exception:
            pass
        self._mixin_key = self._fetch_mixin_key()
        return self._mixin_key

    def sign(self, params: dict) -> dict:
        """WBI 签名：加 wts → 键名升序 → 百分号编码(大写/空格%20/过滤 !'()*) → MD5(串+mixin_key)。"""
        p = {k: str(v) for k, v in params.items() if v is not None}
        p["wts"] = str(round(time.time()))
        # 文档提到个别字符会被风控，先统一过滤掉
        p = {k: re.sub(r"[!'()*]", "", v) for k, v in p.items()}
        ordered = {k: p[k] for k in sorted(p)}
        query = urllib.parse.urlencode(ordered, quote_via=urllib.parse.quote, safe="")
        p["w_rid"] = hashlib.md5((query + self.mixin_key()).encode()).hexdigest()
        return p

    # ---- 视频详情（带进程内缓存：playurl/subtitle/danmaku 都要 cid，避免同一 bvid 反复查）
    def view(self, value: str) -> dict:
        k, v = bvid_or_aid(value)
        cache_key = f"{k}:{v}"
        if self.no_cache:
            body = self.get_json(f"{API}/x/web-interface/wbi/view", {k: v}, wbi=True, raw_response=True)
            return body.get("data") or {}
        if cache_key not in self._view_cache:
            body = self.get_json(f"{API}/x/web-interface/wbi/view", {k: v}, wbi=True, raw_response=True)
            self._view_cache[cache_key] = body.get("data") or {}
        return self._view_cache[cache_key]

    # ---- 统一请求入口
    def get_json(self, url: str, params: dict | None = None, wbi: bool = False,
                 retry_wbi: bool = True, raw_response: bool = False):
        assert_safe_url(url)
        params = {k: v for k, v in (params or {}).items() if v is not None}
        if self.delay:
            time.sleep(self.delay)
        if wbi:
            params = self.sign(params)
        r = self.s.get(url, params=params, timeout=self.timeout, allow_redirects=False)
        if r.status_code in (301, 302, 303, 307, 308):
            raise BiliError(-400, "接口返回重定向，已拒绝跟随", r.headers.get("Location") or "")
        if self.verbose:
            sys.stderr.write(f"[GET] {r.url}\n")
        if r.status_code != 200:
            # 有些接口（如 preupload）出错时给非 200 + JSON 正文，正文里的 code 才是真原因
            try:
                eb = r.json()
                if isinstance(eb, dict) and eb.get("code"):
                    raise BiliError(eb.get("code"), eb.get("message") or eb.get("info") or f"HTTP {r.status_code}", r.url)
            except BiliError:
                raise
            except Exception:
                pass
            raise BiliError(r.status_code, f"HTTP {r.status_code}", r.url)
        try:
            body = r.json()
        except Exception:
            snippet = (r.text or "")[:200].replace("\n", " ")
            raise BiliError(-8888, f"返回非 JSON（可能被风控/需登录）：{snippet}", r.url)
        code = body.get("code", 0)
        if code != 0:
            # WBI 相关接口偶发 -352，通常是口令过期：强制刷新一次 mixin_key 后重试
            if wbi and retry_wbi and code in (-352, -403):
                self.mixin_key(force=True)
                params.pop("w_rid", None)
                params.pop("wts", None)
                return self.get_json(url, params, wbi=True, retry_wbi=False)
            raise BiliError(code, body.get("message") or body.get("msg") or "", r.url)
        return body if raw_response else body

    def get_text(self, url: str, params: dict | None = None) -> str:
        """取非 JSON 响应（弹幕 xml、字幕 json 等）。"""
        assert_safe_url(url)
        if self.delay:
            time.sleep(self.delay)
        r = self.s.get(url, params=params or {}, timeout=self.timeout, allow_redirects=False)
        if r.status_code in (301, 302, 303, 307, 308):
            raise BiliError(-400, "接口返回重定向，已拒绝跟随", r.headers.get("Location") or "")
        if r.status_code != 200:
            raise BiliError(r.status_code, f"HTTP {r.status_code}", r.url)
        # 弹幕 xml 是 deflate 压缩且响应头不带 charset，requests 会默认 ISO-8859-1 导致中文乱码，
        # 这里直接按 UTF-8 解码字节流，最稳。
        try:
            return r.content.decode("utf-8", errors="replace")
        except Exception:
            return r.text

    # ---- 写操作用：POST/PUT。member 域的接口必须带 member 的 Referer/Origin，否则容易被拦
    @property
    def csrf(self) -> str:
        """CSRF Token 就是 Cookie 里的 bili_jct，所有写接口都要带它。"""
        try:
            return self.s.cookies.get("bili_jct", domain=".bilibili.com") or ""
        except Exception:
            return ""

    def request(self, method: str, url: str, params=None, json_body=None, data=None,
                files=None, headers=None, referer=MEMBER + "/", raw=False,
                want_response=False, timeout=None):
        """通用请求入口：写接口（投稿/合集/删除）和上传链路都走这里。

        method         GET/POST/PUT/DELETE
        params         URL 查询参数
        json_body      以 JSON 发送的正文
        data           表单正文或原始字节流（分片上传用 bytes）
        files          多文件上传（上传封面用）
        raw=True       不解析 JSON，直接返回文本（upos 分片返回的是纯文本）
        want_response  返回 requests.Response，方便取响应头 ETag
        """
        assert_safe_url(url, download=True)
        if self.delay:
            time.sleep(self.delay)
        h = {"Referer": referer, "Origin": referer.rstrip("/")}
        if headers:
            h.update(headers)
        r = self.s.request(method, url, params=params, json=json_body, data=data,
                           files=files, headers=h, timeout=timeout or self.timeout,
                           stream=False, allow_redirects=False)
        if r.status_code in (301, 302, 303, 307, 308):
            raise BiliError(-400, "接口返回重定向，已拒绝跟随", r.headers.get("Location") or "")
        if self.verbose:
            sys.stderr.write(f"[{method}] {r.status_code} {r.url}\n")
        if want_response:
            return r
        if r.status_code not in (200, 206):
            try:
                eb = r.json()
                if isinstance(eb, dict) and eb.get("code"):
                    raise BiliError(eb.get("code"), eb.get("message") or eb.get("info") or f"HTTP {r.status_code}", r.url)
            except BiliError:
                raise
            except Exception:
                pass
            raise BiliError(r.status_code, f"HTTP {r.status_code}", r.url)
        text = r.content.decode("utf-8", errors="replace")
        if raw:
            return text
        try:
            body = r.json()
        except Exception:
            return text
        code = body.get("code", 0) if isinstance(body, dict) else 0
        if code != 0:
            raise BiliError(code, body.get("message") or body.get("msg") or "", r.url)
        return body


    def download_file(self, url: str, path: str, max_bytes: int | None = None,
                      referer: str = "https://www.bilibili.com/", resume: bool = False) -> int:
        """流式下载单个文件；resume=True 时用 Range 续传，成功后把 .part 改名为目标文件。"""
        assert_safe_url(url, download=True)
        os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
        part = path + ".part" if resume else path
        already = os.path.getsize(part) if resume and os.path.exists(part) else 0
        if self.delay:
            time.sleep(self.delay)
        headers = {"Referer": referer, "Accept": "*/*"}
        if already:
            headers["Range"] = f"bytes={already}-"
        r = None
        for _ in range(4):
            assert_safe_url(url, download=True)
            r = self.s.get(url, headers=headers, stream=True,
                           timeout=max(self.timeout, 30), allow_redirects=False)
            if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("Location"):
                url = urllib.parse.urljoin(url, r.headers["Location"])
                r.close()
                r = None
                continue
            break
        if r is None:
            raise BiliError(-400, "下载地址重定向过多，已拒绝", url)
        try:
            if r.status_code not in (200, 206):
                raise BiliError(r.status_code, f"下载失败 HTTP {r.status_code}", url)
            ctype = (r.headers.get("Content-Type") or "").lower()
            if "text/html" in ctype:
                raise BiliError(-8888, "下载地址返回 HTML，可能已过期或被风控", url)
            # 服务器忽略 Range 返回 200 时，不能追加，必须从头写
            mode = "ab" if already and r.status_code == 206 else "wb"
            total = already if mode == "ab" else 0
            with open(part, mode) as f:
                for chunk in r.iter_content(chunk_size=1024 * 1024):
                    if not chunk:
                        continue
                    total += len(chunk)
                    if max_bytes and total > max_bytes:
                        raise BiliError(-400, f"文件超过限制：>{human_size(max_bytes)}", url)
                    f.write(chunk)
            if total == 0:
                raise BiliError(-404, "下载到 0 字节文件", url)
            if resume and os.path.exists(part):
                os.replace(part, path)
            return total
        finally:
            r.close()


# ---------------------------------------------------------------- 归一化（把原始 JSON 变成好读的字段）

def norm_video(d: dict) -> dict:
    owner = d.get("owner") or {}
    stat = d.get("stat") or {}
    pages = []
    for p in (d.get("pages") or [])[:50]:
        pages.append(compact({
            "cid": p.get("cid"), "page": p.get("page"), "part": p.get("part"),
            "duration": p.get("duration"), "duration_str": dur_str(p.get("duration")),
        }))
    return compact({
        "bvid": d.get("bvid"), "aid": d.get("aid"),
        "title": d.get("title"), "desc": d.get("desc"),
        "cover": d.get("pic"),
        "duration": d.get("duration"), "duration_str": dur_str(d.get("duration")),
        "pub_time": d.get("pubdate"), "pub_time_str": ts_str(d.get("pubdate")),
        "tid": d.get("tid"), "tname": d.get("tname"),
        "owner": compact({"mid": owner.get("mid"), "name": owner.get("name"), "face": owner.get("face")}),
        "stat": compact({k: stat.get(k) for k in
                         ("view", "danmaku", "reply", "favorite", "coin", "share", "like", "now_rank", "his_rank")}),
        "pages_count": d.get("videos"),
        "pages": pages,
        "url": f"https://www.bilibili.com/video/{d.get('bvid')}" if d.get("bvid") else None,
        "subtitle": bool(((d.get("subtitle") or {}).get("list"))),
    })


def slim_item(x) -> dict:
    """搜索类结果混杂多种对象，只保留通用高频字段，避免输出几十个无意义键。"""
    if not isinstance(x, dict):
        return {}
    keep = {}
    for k in ("result_type", "type", "bvid", "aid", "title", "author", "uname", "mid", "name",
              "play", "video_review", "fans", "sign", "description", "arcurl", "pic", "cover",
              "upic", "pubdate", "senddate", "duration", "like", "danmaku", "ctime", "review",
              "official_verify", "level", "live_room", "is_live",
              # 番剧/影视、专栏、话题等对象的关键 id，少一个就没法接着查详情
              "season_id", "season_type_name", "media_id", "id", "index_title"):
        v = x.get(k)
        if v not in (None, "", [], {}):
            keep[k] = v
    for k in ("title", "description", "name"):
        if isinstance(keep.get(k), str):
            keep[k] = clean_html(keep[k])
    return keep


def norm_comment(r: dict) -> dict:
    member = r.get("member") or {}
    content = r.get("content") or {}
    return compact({
        "rpid": r.get("rpid"), "oid": r.get("oid"),
        "user": member.get("uname"), "mid": member.get("mid"),
        "level": (member.get("level_info") or {}).get("current_level"),
        "time": r.get("ctime"), "time_str": ts_str(r.get("ctime")),
        "like": r.get("like"), "reply_count": r.get("rcount"),
        "text": content.get("message"),
        "is_top": bool((r.get("reply_control") or {}).get("is_top")),
    })


# ---------------------------------------------------------------- 用户关系 / 历史 / 系列 的归一化

# 关系列表里的 attribute：0 未关注、2 已关注、6 互粉、128 拉黑。
# 1（悄悄关注）官方已下线，但老数据里仍可能出现，这里保留原文避免误判。
REL_ATTR_TEXT = {0: "未关注", 1: "悄悄关注（已下线）", 2: "已关注", 6: "互粉", 128: "已拉黑"}


def _self_mid(c: BiliClient) -> int:
    """不传 vmid 时从 Cookie 里取当前登录账号的 mid，省得用户自己查。"""
    try:
        mid = c.s.cookies.get("DedeUserID", domain=".bilibili.com")
    except Exception:
        mid = None
    if not mid:
        raise BiliError(-101, "需要 vmid，或先登录（Cookie 里要有 DedeUserID）")
    return int(mid)


def norm_relation_user(x: dict) -> dict:
    """把关注/粉丝列表的单个用户压成常用字段；原始字段用 --raw 看。"""
    official = x.get("official_verify") or {}
    vip = x.get("vip") or {}
    tags = x.get("tag")
    return compact({
        "mid": x.get("mid"), "name": x.get("uname"), "face": x.get("face"),
        "sign": x.get("sign"),
        "attribute": x.get("attribute"),
        "attribute_text": REL_ATTR_TEXT.get(x.get("attribute")),
        "mtime": x.get("mtime"), "mtime_str": ts_str(x.get("mtime")),
        "special": x.get("special"), "tag": tags,
        "official": official.get("desc"),
        "vip_status": vip.get("vipStatus"),
        "url": f"https://space.bilibili.com/{x.get('mid')}" if x.get("mid") else None,
    })


def _relation_page(c: BiliClient, url: str, params: dict, a) -> dict:
    """关注/粉丝列表共用：取一页、归一化、把原始 data 挂在 raw 上。"""
    body = c.get_json(url, params, raw_response=True)
    d = body.get("data") or {}
    items = [norm_relation_user(x) for x in (d.get("list") or [])]
    out = compact({"total": d.get("total"), "count": len(items), "items": items})
    if a.raw:
        out["raw"] = d
    return out


def norm_history_item(x: dict) -> dict:
    """历史记录条目：把 history 子对象里的业务 id/业务类型提到顶层，并补一个可点链接。"""
    h = x.get("history") or {}
    business = h.get("business") or x.get("business")
    cover = x.get("cover")
    if not cover and x.get("covers"):
        cover = (x.get("covers") or [None])[0]
    oid = h.get("oid") or x.get("kid")
    bvid = h.get("bvid")
    if bvid:
        url = f"https://www.bilibili.com/video/{bvid}"
    elif business == "live" and oid:
        url = f"https://live.bilibili.com/{oid}"
    elif business == "article" and oid:
        url = f"https://www.bilibili.com/read/cv{oid}"
    else:
        url = x.get("uri")
    # progress 可能是 -1（表示"没看完/无进度"），此时别硬转成时长
    progress = x.get("progress")
    progress_str = dur_str(progress) if isinstance(progress, int) and progress >= 0 else None
    return compact({
        "title": x.get("title"), "long_title": x.get("long_title"),
        "author": x.get("author_name"), "author_mid": x.get("author_mid"),
        "business": business, "oid": oid, "bvid": bvid, "kid": x.get("kid"),
        "cover": cover, "url": url,
        "view_at": x.get("view_at"), "view_at_str": ts_str(x.get("view_at")),
        "progress": progress, "progress_str": progress_str,
        "duration": x.get("duration"), "duration_str": dur_str(x.get("duration")),
        "badge": x.get("badge"), "is_fav": x.get("is_fav"),
        "show_title": x.get("show_title"), "total": x.get("total"),
        "live_status": x.get("live_status"),
    })


def norm_toview_item(x: dict) -> dict:
    """稍后再看条目。字段与收藏夹内容接近，但多 add_at / progress。"""
    owner = x.get("owner") or {}
    return compact({
        "bvid": x.get("bvid"), "aid": x.get("aid"), "cid": x.get("cid"),
        "title": x.get("title"), "cover": x.get("pic"),
        "upper": owner.get("name"), "upper_mid": owner.get("mid"),
        "duration": x.get("duration"), "duration_str": dur_str(x.get("duration")),
        "progress": x.get("progress"), "progress_str": dur_str(x.get("progress") or 0),
        "add_at": x.get("add_at"), "add_at_str": ts_str(x.get("add_at")),
        "url": f"https://www.bilibili.com/video/{x.get('bvid')}" if x.get("bvid") else None,
    })


def norm_fav_folder(x: dict, with_cover: bool = False) -> dict:
    """收藏夹元数据。attr 是位标志：bit0=私密，bit1=非默认收藏夹。

    “是否默认收藏夹”只对自己创建的收藏夹有意义；收藏别人的收藏夹时不要输出这个字段，
    否则会把别人的普通收藏夹误标成“默认”。
    """
    attr = to_int(x.get("attr"))
    upper = x.get("upper") or {}
    out = compact({
        "id": x.get("id"), "fid": x.get("fid"), "mid": x.get("mid"),
        "title": x.get("title"), "media_count": x.get("media_count"),
        "attr": attr,
        "private": bool(attr & 1),
        "upper": upper.get("name"),
    })
    if not with_cover:
        out["default"] = not bool(attr & 2)
    ctime = x.get("ctime")
    if ctime:
        out["ctime"] = ctime
        out["ctime_str"] = ts_str(ctime)
    if with_cover:
        out["cover"] = x.get("cover")
    return out


def norm_series_item(x: dict, mid: int) -> dict:
    """系列/合集条目：meta 里 season_id 表示合集，series_id 表示普通视频列表。"""
    meta = x.get("meta") or {}
    season_id = meta.get("season_id")
    series_id = meta.get("series_id")
    kind = "合集" if season_id else "系列"
    sid = season_id or series_id
    if season_id:
        url = f"https://space.bilibili.com/{mid}/channels/collection/{season_id}"
    elif series_id:
        url = f"https://space.bilibili.com/{mid}/channels/series/{series_id}"
    else:
        url = None
    recent = [compact({"bvid": z.get("bvid"), "title": z.get("title")})
              for z in (x.get("archives") or [])[:3]]
    return compact({
        "kind": kind, "id": sid,
        "season_id": season_id, "series_id": series_id,
        "name": meta.get("name"), "description": meta.get("description"),
        "cover": meta.get("cover"), "total": meta.get("total"),
        "ctime": meta.get("ptime"), "ctime_str": ts_str(meta.get("ptime")),
        "url": url, "recent": recent,
    })



# ---------------------------------------------------------------- 合集明细 / 章节 / 番剧 / 直播 / 音频 的归一化

BANGUMI_TYPES = {1: "番剧", 2: "电影", 3: "纪录片", 4: "国创", 5: "电视剧", 7: "综艺"}


def norm_collection_archive(x: dict) -> dict:
    """合集/视频列表里的单条稿件。stat 里有播放/弹幕，两套接口结构基本一致。"""
    stat = x.get("stat") or {}
    return compact({
        "bvid": x.get("bvid"), "aid": x.get("aid"), "title": x.get("title"),
        "cover": x.get("pic"), "duration": x.get("duration"), "duration_str": dur_str(x.get("duration")),
        "pub_time": x.get("pubdate"), "pub_time_str": ts_str(x.get("pubdate")),
        "view": stat.get("view"), "danmaku": stat.get("danmaku"),
        "desc": x.get("desc"),
        "interactive": bool(x.get("interactive_video")),
        "url": f"https://www.bilibili.com/video/{x.get('bvid')}" if x.get("bvid") else None,
    })


def norm_view_point(x: dict) -> dict:
    """播放器章节（看点）。from/to 是秒，补成人能读的时间。"""
    return compact({
        "from": x.get("from"), "to": x.get("to"),
        "from_str": dur_str(x.get("from")), "to_str": dur_str(x.get("to")),
        "content": x.get("content"),
        "img_x": x.get("img_x"), "img_y": x.get("img_y"),
    })


def norm_bangumi_index_item(x: dict) -> dict:
    """番剧索引条目：season_id 用于接着查详情，score/order 是展示用评分。"""
    sid = x.get("season_id")
    return compact({
        "season_id": sid, "media_id": x.get("media_id"),
        "title": x.get("title"), "cover": x.get("cover"),
        "index_show": x.get("index_show"), "is_finish": x.get("is_finish"),
        "score": x.get("score"), "order": x.get("order"),
        "season_type": x.get("season_type"),
        "type_name": BANGUMI_TYPES.get(x.get("season_type")),
        "badge": x.get("badge"),
        "url": x.get("link") or (f"https://www.bilibili.com/bangumi/play/ss{sid}" if sid else None),
    })


def norm_timeline_episode(x: dict) -> dict:
    """每日放送的单个剧集。episode_id 可直接喂给 bangumi --ep-id。"""
    eid = x.get("episode_id")
    return compact({
        "season_id": x.get("season_id"), "episode_id": eid,
        "title": x.get("title"), "pub_index": x.get("pub_index"),
        "pub_time": x.get("pub_time"), "pub_ts": x.get("pub_ts"),
        "cover": x.get("ep_cover") or x.get("cover"),
        "published": x.get("published"), "delay": bool(x.get("delay")),
        "delay_reason": x.get("delay_reason"),
        "url": f"https://www.bilibili.com/bangumi/play/ep{eid}" if eid else None,
    })


def norm_live_area(x: dict) -> dict:
    """直播父分区 + 子分区。子分区 id 可用于按分区找直播。"""
    children = [compact({"id": str(y.get("id")), "name": y.get("name"),
                         "parent_id": str(y.get("parent_id")), "pic": y.get("pic")})
                for y in (x.get("list") or [])]
    return compact({"id": x.get("id"), "name": x.get("name"),
                    "count": len(children), "children": children})


def norm_live_room(x: dict) -> dict:
    """直播推荐房间：只留找直播最有用的字段。"""
    rid = x.get("roomid")
    return compact({
        "room_id": rid, "title": x.get("title"),
        "uid": x.get("uid"), "uname": x.get("uname"), "face": x.get("face"),
        "area": x.get("area_v2_name"), "parent_area": x.get("area_v2_parent_name"),
        "online": x.get("online"), "cover": x.get("keyframe") or x.get("cover"),
        "url": f"https://live.bilibili.com/{rid}" if rid else None,
    })


def norm_audio_item(x: dict) -> dict:
    """用户投稿音频。id 是 auid，可直接喂给 audio 命令。"""
    aid = x.get("id")
    return compact({
        "sid": aid, "title": x.get("title"), "uname": x.get("uname"),
        "cover": x.get("cover"), "duration": x.get("duration"),
        "duration_str": dur_str(x.get("duration")),
        "pub_time": x.get("passtime"), "pub_time_str": ts_str(x.get("passtime")),
        "url": f"https://www.bilibili.com/audio/au{aid}" if aid else None,
    })


# ---------------------------------------------------------------- 子命令实现

def cmd_video(c: BiliClient, a) -> dict:
    d = c.view(a.id)
    out = norm_video(d)
    if a.raw:
        out["raw"] = d
    return out


def cmd_video_stats(c: BiliClient, a) -> dict:
    """批量查公开视频的实时统计（点赞/收藏/投币等），逐个走 view。"""
    ids = []
    for token in a.ids:
        for part in token.split(","):
            part = part.strip()
            if part and part not in ids:
                ids.append(part)
    items, errors = [], []
    for vid in ids:
        try:
            d = c.view(vid)
            v = norm_video(d)
            row = compact({"id": vid, "bvid": v.get("bvid"), "aid": v.get("aid"),
                           "title": v.get("title"), "owner": v.get("owner"),
                           "pub_time": v.get("pub_time"), "pub_time_str": v.get("pub_time_str"),
                           "stat": v.get("stat"), "url": v.get("url")})
            if a.raw:
                row["raw"] = d
            items.append(row)
        except (BiliError, SystemExit) as e:
            errors.append({"id": vid, "error": str(e)[:300]})
    return compact({"count": len(items), "failed": len(errors), "items": items, "errors": errors})


def _read_ids(path: str) -> list[str]:
    ids = []
    with open(os.path.expanduser(path), encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            for part in re.split(r"[,\s]+", line):
                part = part.strip()
                if part and part not in ids:
                    ids.append(part)
    return ids


def cmd_batch(c: BiliClient, a) -> dict:
    """从文本文件批量跑 video / user / stats，逐条记错误，结果可落 JSON/JSONL。"""
    ids = _read_ids(a.file)
    if a.limit:
        ids = ids[:a.limit]
    if not ids:
        raise BiliError(-400, f"{a.file} 里没有可用 id")
    items, errors = [], []
    if a.task == "stats":
        out = cmd_video_stats(c, argparse.Namespace(ids=ids, raw=a.raw))
        items, errors = out["items"], out["errors"]
    else:
        for vid in ids:
            try:
                if a.task == "video":
                    items.append(cmd_video(c, argparse.Namespace(id=vid, raw=a.raw)))
                else:
                    items.append(cmd_user(c, argparse.Namespace(mid=int(vid), raw=a.raw)))
            except (BiliError, ValueError, SystemExit) as e:
                errors.append({"id": vid, "error": str(e)[:300]})
    out = compact({"task": a.task, "count": len(items), "failed": len(errors),
                   "items": items, "errors": errors})
    if a.out:
        target = os.path.abspath(os.path.expanduser(a.out))
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            if a.jsonl or target.lower().endswith(".jsonl"):
                for row in items:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
            else:
                json.dump(items, f, ensure_ascii=False, indent=2)
        out["out"] = target
    return out


def cmd_pages(c: BiliClient, a) -> dict:
    body = c.get_json(f"{API}/x/player/pagelist", vid_param(a.id))
    pages = []
    for p in body.get("data") or []:
        pages.append(compact({"cid": p.get("cid"), "page": p.get("page"), "part": p.get("part"),
                              "duration": p.get("duration"), "duration_str": dur_str(p.get("duration"))}))
    return {"count": len(pages), "pages": pages}



def cmd_chapters(c: BiliClient, a) -> dict:
    """视频章节/看点（player/v2 的 view_points）。没给 cid 时自动取第 1P。"""
    params = vid_param(a.id)
    cid = a.cid
    if not cid:
        pages = c.view(a.id).get("pages") or []
        if not pages:
            raise BiliError(-404, "拿不到 cid：视频可能不存在")
        cid = pages[0].get("cid")
    params["cid"] = cid
    body = c.get_json(f"{API}/x/player/v2", params, raw_response=True)
    d = body.get("data") or {}
    points = [norm_view_point(x) for x in (d.get("view_points") or [])]
    out = compact({"bvid": d.get("bvid"), "aid": d.get("aid"), "cid": cid,
                   "count": len(points), "chapters": points})
    if not points:
        out["note"] = "该视频没有章节/看点（view_points 为空），不是接口报错"
    if a.raw:
        out["raw"] = d
    return out


def cmd_playurl(c: BiliClient, a) -> dict:
    params = vid_param(a.id)
    cid = a.cid
    if not cid:
        # 未指定分P时取第 1P 的 cid（playurl 的 cid 是必填项）
        pages = c.view(a.id).get("pages") or []
        if not pages:
            raise BiliError(-404, "拿不到 cid：视频可能不存在")
        cid = pages[0].get("cid")
    params.update({"cid": cid, "qn": a.qn, "fnver": 0, "fnval": a.fnval, "fourk": 1})
    body = c.get_json(f"{API}/x/player/wbi/playurl", params, wbi=True, raw_response=True)
    d = body.get("data") or {}
    out = compact({
        "quality": d.get("quality"), "format": d.get("format"),
        "accept_quality": d.get("accept_quality"), "accept_description": d.get("accept_description"),
        "duration": d.get("timelength"), "duration_str": dur_str((d.get("timelength") or 0) / 1000),
        "cid": cid,
    })
    dash = d.get("dash") or {}
    if dash:
        out["video"] = [compact({
            "id": v.get("id"), "codecs": v.get("codecs"), "width": v.get("width"),
            "height": v.get("height"), "bandwidth": v.get("bandwidth"),
            "url": v.get("baseUrl") or v.get("base_url"),
        }) for v in (dash.get("video") or [])[:6]]
        out["audio"] = [compact({
            "id": x.get("id"), "bandwidth": x.get("bandwidth"),
            "url": x.get("baseUrl") or x.get("base_url"),
        }) for x in (dash.get("audio") or [])[:3]]
    if d.get("durl"):
        out["mp4"] = [compact({"order": x.get("order"), "length": x.get("length"), "url": x.get("url")})
                      for x in d["durl"]]
    if a.raw:
        out["raw"] = d
    return out


def cmd_download(c: BiliClient, a) -> dict:
    """下载单个视频：DASH 音视频分流，ffmpeg 可用时自动合并；--list 只下用户显式列出的稿件。"""
    if getattr(a, "list_file", None):
        ids = _read_ids(a.list_file)
        limit = max(1, min(20, getattr(a, "list_limit", 20)))
        ids = ids[:limit]
        if not ids:
            raise BiliError(-400, f"{a.list_file} 里没有可用 BV/av")
        items, errors = [], []
        for vid in ids:
            ns = argparse.Namespace(**vars(a))
            ns.list_file = None
            ns.id = vid
            ns.name = None
            try:
                items.append(cmd_download(c, ns))
            except (BiliError, ValueError, SystemExit) as e:
                errors.append({"id": vid, "error": str(e)[:300]})
        return compact({"list": os.path.abspath(os.path.expanduser(a.list_file)), "count": len(items),
                        "failed": len(errors), "items": items, "errors": errors})
    if not getattr(a, "id", None):
        raise BiliError(-400, "需要视频 id，或用 --list 指定一个 BV/av 清单")
    view = c.view(a.id)
    pages = view.get("pages") or []
    if not pages:
        raise BiliError(-404, "拿不到分P信息")
    page_no = max(1, int(a.page or 1))
    page = next((p for p in pages if to_int(p.get("page")) == page_no), pages[0])
    cid = page.get("cid")
    title = view.get("title") or "video"
    bvid = view.get("bvid") or str(a.id)
    base = a.name or f"{title} [{bvid}] P{page_no}"
    base = safe_filename(base, fallback=f"{bvid}-P{page_no}")
    out_dir = os.path.abspath(os.path.expanduser(a.out or "downloads"))

    params = vid_param(a.id)
    params.update({"cid": cid, "qn": a.qn, "fnver": 0, "fnval": 4048, "fourk": 1})
    body = c.get_json(f"{API}/x/player/wbi/playurl", params, wbi=True, raw_response=True)
    d = body.get("data") or {}
    dash = d.get("dash") or {}
    want_height = {16: 360, 32: 480, 64: 720, 80: 1080, 116: 1080, 120: 2160}.get(a.qn, 1080)
    best_video, best_audio = pick_dash(dash.get("video") or [], dash.get("audio") or [], want_height) \
        if dash else (None, None)
    plan = compact({"bvid": bvid, "title": title, "page": page_no, "cid": cid,
                    "quality": d.get("quality"), "accept_quality": d.get("accept_quality"),
                    "video": {k: best_video.get(k) for k in ("id", "height", "width", "codecs", "bandwidth")} if best_video else None,
                    "audio": {k: best_audio.get(k) for k in ("id", "bandwidth")} if best_audio else None})
    retry = max(1, getattr(a, "retry", 2))
    if a.dry_run:
        plan["dry_run"] = True
        plan["out_dir"] = out_dir
        plan["note"] = "只预览选择结果，不下载；去掉 --dry-run 才会写文件"
        return plan

    max_bytes = int(a.max_mb * 1024 * 1024) if a.max_mb else None
    saved, errors = [], []
    if d.get("durl"):
        mp4_path = os.path.join(out_dir, base + ".mp4")
        if os.path.exists(mp4_path) and not a.overwrite and (not a.resume or not os.path.exists(mp4_path + ".part")):
            return compact({**plan, "files": [{"path": mp4_path, "skipped": True, "reason": "已存在"}]})
        urls = [x.get("url") for x in d["durl"] if x.get("url")]
        if not urls:
            raise BiliError(-404, "MP4 流没有可用 URL")
        if len(urls) == 1:
            size = _download_with_backups(c, d["durl"][0], mp4_path, max_bytes,
                                          retry=retry, resume=a.resume)
            saved.append({"path": mp4_path, "bytes": size, "size": human_size(size)})
        else:
            parts = []
            for i, item in enumerate(d["durl"], 1):
                part = os.path.join(out_dir, f"{base}.part{i}.mp4")
                size = _download_with_backups(c, item, part, max_bytes,
                                              retry=retry, resume=a.resume)
                parts.append(part)
                saved.append({"path": part, "bytes": size, "size": human_size(size)})
            if shutil.which("ffmpeg"):
                _merge_parts(parts, mp4_path)
                if not a.keep_parts:
                    for p in parts:
                        try: os.remove(p)
                        except OSError: pass
                saved.append({"path": mp4_path, "merged": True})
            else:
                errors.append("没有 ffmpeg，MP4 分片未合并")
    elif best_video:
        video_path = None
        audio_path = None
        if not a.audio_only:
            video_path = os.path.join(out_dir, base + ".video.mp4")
            size = _download_video(c, best_video, video_path, max_bytes,
                                   retry=retry, resume=a.resume)
            saved.append({"path": video_path, "bytes": size, "size": human_size(size)})
        if best_audio and not a.video_only:
            audio_path = os.path.join(out_dir, base + ".audio.m4a")
            size = _download_video(c, best_audio, audio_path, max_bytes,
                                   retry=retry, resume=a.resume)
            saved.append({"path": audio_path, "bytes": size, "size": human_size(size)})
        if video_path and audio_path and not a.audio_only and not a.video_only:
            merged = os.path.join(out_dir, base + ".mp4")
            if shutil.which("ffmpeg"):
                _merge_audio_video(video_path, audio_path, merged)
                saved.append({"path": merged, "merged": True})
                if not a.keep_parts:
                    for p in (video_path, audio_path):
                        try: os.remove(p)
                        except OSError: pass
            else:
                errors.append("没有 ffmpeg，音视频未合并；已保留分离文件")
    else:
        raise BiliError(-404, "没有找到可下载的视频流")

    if getattr(a, "cover", False) and view.get("pic"):
        cover_path = os.path.join(out_dir, base + ".jpg")
        if not os.path.exists(cover_path) or a.overwrite:
            try:
                cover_url = view["pic"]
                if cover_url.startswith("http://"):
                    cover_url = "https://" + cover_url[7:]
                _download_with_backups(c, {"url": cover_url}, cover_path, None, retry=retry)
                saved.append({"path": cover_path, "kind": "cover"})
            except BiliError as e:
                errors.append(f"封面下载失败：{e.message}")
    if getattr(a, "metadata", False):
        meta_path = os.path.join(out_dir, base + ".json")
        meta = compact({
            "bvid": bvid, "aid": view.get("aid"), "title": title, "desc": view.get("desc"),
            "owner": view.get("owner"), "stat": view.get("stat"), "pubdate": view.get("pubdate"),
            "pages": view.get("pages"), "download": plan, "files": saved,
        })
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
        saved.append({"path": meta_path, "kind": "metadata"})

    return compact({**plan, "out_dir": out_dir, "files": saved, "errors": errors,
                    "note": "仅用于下载自己拥有版权或已获授权的视频；不要转载或二次分发"})


def _download_with_backups(c: BiliClient, item: dict, path: str, max_bytes: int | None,
                           retry: int = 2, resume: bool = False) -> int:
    urls = [item.get("baseUrl") or item.get("base_url") or item.get("url")]
    backup = item.get("backupUrl") or item.get("backup_url") or []
    if isinstance(backup, str):
        backup = [backup]
    urls += list(backup)
    urls = [u for u in urls if u]
    last = None
    for attempt in range(max(1, retry)):
        for u in urls:
            try:
                return c.download_file(u, path, max_bytes=max_bytes, resume=resume)
            except BiliError as e:
                last = e
        if attempt + 1 < max(1, retry):
            time.sleep(0.5 * (attempt + 1))
    raise last or BiliError(-404, "没有可用下载地址", path)


def _download_video(c: BiliClient, item: dict, path: str, max_bytes: int | None,
                    retry: int = 2, resume: bool = False) -> int:
    if os.path.exists(path) and (not resume or not os.path.exists(path + ".part")):
        return os.path.getsize(path)
    return _download_with_backups(c, item, path, max_bytes, retry=retry, resume=resume)


def _merge_audio_video(video: str, audio: str, out: str):
    subprocess.run(["ffmpeg", "-y", "-i", video, "-i", audio, "-c", "copy", "-movflags", "+faststart", out],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _merge_parts(parts: list[str], out: str):
    list_file = out + ".concat.txt"
    with open(list_file, "w", encoding="utf-8") as f:
        for p in parts:
            f.write("file '" + p.replace("'", "'\\''") + "'\n")
    try:
        subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", list_file, "-c", "copy", out],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        try: os.remove(list_file)
        except OSError: pass


def _unique_path(base: str, suffix: str, n: int) -> str:
    if n == 1:
        return base
    root, ext = os.path.splitext(base)
    return f"{root}.{suffix}{ext}"


def cmd_subtitle(c: BiliClient, a) -> dict:
    """取字幕：先拿视频详情里的 subtitle.list，再下载对应语言的 JSON 并拼成纯文本。

    加 --save 可导出 SRT/TXT；--format 默认 srt，--save 的扩展名优先。
    """
    view = c.view(a.id)
    items = ((view.get("subtitle") or {}).get("list")) or []
    if not items:
        return {"found": False, "note": "该稿件没有字幕（需要 UP 主上传或 AI 字幕已生成）"}
    picked = [x for x in items if a.lang and a.lang in (x.get("lan") or "")] or items[:1]
    result, saved = [], []
    for idx, sub in enumerate(picked, 1):
        url = sub.get("subtitle_url") or ""
        if url.startswith("//"):
            url = "https:" + url
        raw = c.get_json(url)
        body = raw.get("body") or []
        text = "\n".join(x.get("content", "") for x in body)
        item = compact({"lan": sub.get("lan"), "lan_doc": sub.get("lan_doc"),
                        "url": url, "count": len(body), "text": text})
        if a.save:
            fmt = (a.save_format or os.path.splitext(a.save)[1].lstrip(".") or "srt").lower()
            target = _unique_path(a.save, sub.get("lan") or f"sub{idx}", len(picked))
            if fmt != "txt" and not target.lower().endswith(".srt"):
                target = os.path.splitext(target)[0] + ".srt"
            os.makedirs(os.path.dirname(os.path.abspath(target)) or ".", exist_ok=True)
            content = srt_from_cues(body) if fmt == "srt" else text + "\n"
            with open(target, "w", encoding="utf-8") as f:
                f.write(content)
            item["saved"] = os.path.abspath(target)
            saved.append(item["saved"])
        result.append(item)
    out = {"found": True, "subtitles": result}
    if saved:
        out["saved"] = saved
    return out


def cmd_transcript(c: BiliClient, a) -> dict:
    """把字幕、弹幕、热评合成一份带时间轴的 Markdown/JSON，方便后续总结和切片。"""
    view = c.view(a.id)
    pages = view.get("pages") or []
    if not pages:
        raise BiliError(-404, "拿不到分P信息")
    page_no = max(1, int(getattr(a, "page", 1) or 1))
    page = next((p for p in pages if to_int(p.get("page")) == page_no), pages[0])
    cid = page.get("cid")
    title = view.get("title") or "video"
    bvid = view.get("bvid") or str(a.id)

    subs, selected = [], None
    items = ((view.get("subtitle") or {}).get("list")) or []
    if items:
        selected = next((x for x in items if a.lang and a.lang in (x.get("lan") or "")), items[0])
        url = selected.get("subtitle_url") or ""
        if url.startswith("//"):
            url = "https:" + url
        if url:
            body = c.get_json(url)
            for seg in (body.get("body") or []):
                subs.append({"t": round(float(seg.get("from") or 0), 2), "to": round(float(seg.get("to") or 0), 2),
                             "text": seg.get("content") or ""})

    dm = cmd_danmaku(c, argparse.Namespace(id=a.id, cid=cid, limit=getattr(a, "limit", 300) or 300,
                                           save=None, save_format=None, raw=False))
    timeline = [{"t": x["t"], "kind": "subtitle", "text": x["text"]} for x in subs]
    timeline += [{"t": x["t"], "kind": "danmaku", "text": x["text"]} for x in (dm.get("danmaku") or [])]
    timeline.sort(key=lambda x: (x["t"], x["kind"]))

    comments = []
    if not getattr(a, "no_comments", False):
        cs = cmd_comments(c, argparse.Namespace(id=a.id, type=1, oid=None, pn=1, ps=20, sort=1,
                                               mode=None, hot=0, save=None, save_format=None,
                                               raw=False, all=False, max_pages=1, max_items=10))
        comments = cs.get("replies") or []

    lines = [f"# {title}", "", f"- BV：{bvid}", f"- 分P：P{page_no}", f"- 字幕：{len(subs)} 条",
             f"- 弹幕：{len(timeline) - len(subs)} 条", f"- 热评：{len(comments)} 条", "", "## 时间轴", ""]
    for x in timeline:
        lines.append(f"- [{dur_str(x['t'])}] **{x['kind']}**：{x['text']}")
    if comments:
        lines += ["", "## 热评", ""]
        for x in comments[:10]:
            lines.append(f"- {x.get('user') or '匿名'}（{x.get('like', 0)} 赞）：{x.get('text') or ''}")
    markdown = "\n".join(lines) + "\n"
    out = compact({"bvid": bvid, "title": title, "page": page_no, "cid": cid,
                   "subtitle_lang": selected.get("lan") if selected else None,
                   "subtitle_count": len(subs), "danmaku_count": dm.get("total"),
                   "comment_count": len(comments), "timeline": timeline, "comments": comments})
    if a.save:
        target = os.path.abspath(os.path.expanduser(a.save))
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(markdown)
        out["saved"] = target
    else:
        out["markdown"] = markdown
    return out


def cmd_tags(c: BiliClient, a) -> dict:
    body = c.get_json(f"{API}/x/web-interface/view/detail/tag", vid_param(a.id))
    tags = [compact({"tag_id": t.get("tag_id"), "name": t.get("tag_name"),
                     "count": (t.get("count") or {}).get("use") if isinstance(t.get("count"), dict) else t.get("count")})
            for t in (body.get("data") or [])]
    return {"count": len(tags), "tags": tags}


def cmd_related(c: BiliClient, a) -> dict:
    body = c.get_json(f"{API}/x/web-interface/archive/related", vid_param(a.id))
    items = [compact({"bvid": x.get("bvid"), "title": x.get("title"), "author": (x.get("owner") or {}).get("name"),
                      "view": (x.get("stat") or {}).get("view"), "duration": x.get("duration"),
                      "cover": x.get("pic"), "url": f"https://www.bilibili.com/video/{x.get('bvid')}"})
             for x in (body.get("data") or [])[:a.limit]]
    return {"count": len(items), "videos": items}


def cmd_online(c: BiliClient, a) -> dict:
    """同时在线人数：该接口必须带 cid（只给 bvid 会 -400），没传就自己从分P列表补上。"""
    params = vid_param(a.id)
    if not a.cid:
        pages = c.view(a.id).get("pages") or []
        if pages:
            a.cid = pages[0].get("cid")
    if not a.cid:
        raise BiliError(-404, "拿不到 cid，无法查询同时在线人数")
    params["cid"] = a.cid
    body = c.get_json(f"{API}/x/player/online/total", params)
    d = body.get("data") or {}
    return compact({"bvid": d.get("bvid"), "cid": a.cid, "total": d.get("total"), "count": d.get("count")})


def _resolve_aid(c: BiliClient, value: str) -> int:
    k, v = bvid_or_aid(value)
    if k == "aid":
        return v
    aid = c.view(value).get("aid")
    if not aid:
        raise BiliError(-404, f"找不到稿件：{value}")
    return aid


def cmd_comments(c: BiliClient, a) -> dict:
    """评论区：用懒加载接口 v2/reply/wbi/main（旧的 v2/reply 现在对未登录请求常常返回空）。

    分页靠 cursor.next 游标：第 1 页不带 next，之后把上一页的 cursor.next 作为 next 传回。
    mode 3=按热度，mode 2=按时间；--all 会从 --pn 开始连续翻页，并受 --max-pages/--max-items 限制。
    """
    oid = _resolve_aid(c, a.id) if a.type == 1 else a.oid
    if not oid:
        raise BiliError(-400, "非视频评论区需要用 --oid 指定目标 id")
    mode = a.mode or (2 if a.sort == 0 else 3)
    base = {"type": a.type, "oid": oid, "mode": mode, "plat": 1, "web_location": "1315875"}
    start = max(1, a.pn)
    max_pages = min(200, max(1, a.max_pages)) if getattr(a, "all", False) else 1
    max_items = min(5000, max(1, a.max_items)) if getattr(a, "all", False) else 10**9
    cursor_next, data, pages = None, {}, 0
    all_replies, seen = [], set()
    truncated = False
    while pages < max_pages:
        params = dict(base)
        if cursor_next:
            params["next"] = cursor_next
        body = c.get_json(f"{API}/x/v2/reply/wbi/main", params, wbi=True, raw_response=True)
        data = body.get("data") or {}
        cursor = data.get("cursor") or {}
        cursor_next = cursor.get("next")
        pages += 1
        for r in (data.get("replies") or []):
            item = norm_comment(r)
            key = item.get("rpid")
            if key in seen:
                continue
            seen.add(key)
            all_replies.append(item)
            if len(all_replies) >= max_items:
                truncated = True
                break
        if truncated or not getattr(a, "all", False):
            break
        if cursor.get("is_end") or not cursor_next:
            break
    if getattr(a, "all", False) and pages >= max_pages and cursor_next and not (cursor.get("is_end")):
        truncated = True
    cursor = data.get("cursor") or {}
    replies = all_replies if getattr(a, "all", False) else [norm_comment(r) for r in (data.get("replies") or [])]
    out = compact({
        "oid": oid, "type": a.type, "mode": mode, "page": start, "pages": pages,
        "total": cursor.get("all_count"),
        "has_more": not cursor.get("is_end"),
        "next": cursor_next if not cursor.get("is_end") else None,
        "count": len(replies),
        "truncated": truncated,
        "up_top": norm_comment(data["top"]) if (data.get("top") or {}).get("rpid") else None,
        "top_replies": [norm_comment(r) for r in (data.get("top_replies") or [])][:a.hot],
        "replies": replies,
    })
    if a.raw:
        out["raw"] = data
    if a.save:
        fmt = (a.save_format or os.path.splitext(a.save)[1].lstrip(".") or "csv").lower()
        target = a.save
        if fmt in ("csv", "jsonl") and not target.lower().endswith("." + fmt):
            target = os.path.splitext(target)[0] + "." + fmt
        os.makedirs(os.path.dirname(os.path.abspath(target)) or ".", exist_ok=True)
        if fmt == "jsonl":
            with open(target, "w", encoding="utf-8") as f:
                for x in replies:
                    f.write(json.dumps(x, ensure_ascii=False) + "\n")
        else:
            with open(target, "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["rpid", "oid", "user", "mid", "level", "time", "time_str", "like", "reply_count", "text"])
                for x in replies:
                    w.writerow([x.get("rpid"), x.get("oid"), csv_safe(x.get("user")), x.get("mid"),
                                x.get("level"), x.get("time"), x.get("time_str"), x.get("like"),
                                x.get("reply_count"), csv_safe(x.get("text"))])
        out["saved"] = os.path.abspath(target)
    return out



def cmd_replies(c: BiliClient, a) -> dict:
    """楼中楼：指定根评论 rpid，取它下面的回复。--all 会连续翻页并受上限保护。"""
    oid = _resolve_aid(c, a.id) if a.id else a.oid
    if not oid:
        raise BiliError(-400, "需要视频 id，或用 --oid 指定评论区目标 id")
    start = max(1, a.pn)
    max_pages = min(200, max(1, a.max_pages)) if getattr(a, "all", False) else 1
    max_items = min(5000, max(1, a.max_items)) if getattr(a, "all", False) else 10**9
    items, seen, pages, truncated = [], set(), 0, False
    root, d = {}, {}
    while pages < max_pages:
        body = c.get_json(f"{API}/x/v2/reply/reply",
                          {"type": a.type, "oid": oid, "root": a.root,
                           "pn": start + pages, "ps": a.ps}, raw_response=True)
        d = body.get("data") or {}
        root = d.get("root") or root
        page_items = [norm_comment(r) for r in (d.get("replies") or [])]
        pages += 1
        for item in page_items:
            key = item.get("rpid")
            if key in seen:
                continue
            seen.add(key)
            items.append(item)
            if len(items) >= max_items:
                truncated = True
                break
        if truncated or not getattr(a, "all", False) or not page_items:
            break
        page_info = d.get("page") or {}
        total_page = to_int(page_info.get("count") or page_info.get("size")) if isinstance(page_info, dict) else 0
        if total_page and start + pages > total_page:
            break
    out = compact({
        "oid": oid, "type": a.type, "root": a.root,
        "page": start, "pages": pages,
        "root_comment": norm_comment(root) if root.get("rpid") else None,
        "count": len(items), "replies": items, "truncated": truncated,
        "note": "接口单页最多返回 20 条回复",
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_search(c: BiliClient, a) -> dict:
    start = max(1, a.page)
    max_pages = min(200, max(1, a.max_pages)) if getattr(a, "all", False) else 1
    max_items = min(5000, max(1, a.max_items)) if getattr(a, "all", False) else 10**9
    items, seen, pages, truncated = [], set(), 0, False
    total = None
    while pages < max_pages:
        body = c.get_json(f"{API}/x/web-interface/wbi/search/type",
                          {"search_type": a.type, "keyword": a.keyword,
                           "page": start + pages, "order": a.order},
                          wbi=True, raw_response=True)
        d = body.get("data") or {}
        total = d.get("numResults", total)
        result = d.get("result")
        if isinstance(result, dict):  # 直播/主播搜索返回 obj
            page_items = [slim_item(x) for x in (result.get("live_room") or result.get("live_user") or [])]
        else:
            page_items = [slim_item(x) for x in (result or [])]
        pages += 1
        for item in page_items:
            key = item.get("bvid") or item.get("id") or item.get("mid") or item.get("arcurl") or json.dumps(item, sort_keys=True)
            if key in seen:
                continue
            seen.add(key)
            items.append(item)
            if len(items) >= max_items:
                truncated = True
                break
        if truncated or not getattr(a, "all", False) or not page_items:
            break
        if total and len(items) >= to_int(total):
            break
    if getattr(a, "all", False) and pages >= max_pages and (not total or len(items) < to_int(total)):
        truncated = bool(page_items)
    out = compact({"type": a.type, "keyword": a.keyword,
                   "page": start, "pages": pages, "pagesize": d.get("pagesize"),
                   "total": total, "count": len(items), "truncated": truncated,
                   "items": items})
    if a.raw:
        out["raw"] = d
    return out


def cmd_search_all(c: BiliClient, a) -> dict:
    body = c.get_json(f"{API}/x/web-interface/wbi/search/all/v2", {"keyword": a.keyword},
                      wbi=True, raw_response=True)
    d = body.get("data") or {}
    sections = []
    for sec in (d.get("result") or []):
        rt = sec.get("result_type")
        data = sec.get("data") or []
        if not isinstance(data, list):
            data = [data]
        sections.append({"type": rt, "count": len(data),
                         "items": [slim_item(x) for x in data[:a.limit]]})
    out = compact({"keyword": a.keyword, "total": d.get("numResults"),
                   "top_counts": d.get("top_tlist"), "sections": sections})
    if a.raw:
        out["raw"] = d
    return out


def cmd_hot_search(c: BiliClient, a) -> dict:
    body = c.get_json(f"{API}/x/web-interface/wbi/search/square",
                      {"limit": a.limit, "platform": "web"}, wbi=True, raw_response=True)
    d = body.get("data") or {}
    trend = (d.get("trending") or {}).get("list") or []
    items = [compact({"keyword": x.get("keyword"), "show_name": x.get("show_name"),
                      "icon": x.get("icon"), "heat": x.get("heat")}) for x in trend]
    return {"count": len(items), "trending": items}


def cmd_hot(c: BiliClient, a) -> dict:
    body = c.get_json(f"{API}/x/web-interface/popular", {"pn": a.pn, "ps": a.ps}, raw_response=True)
    d = body.get("data") or {}
    vids = [compact({"bvid": x.get("bvid"), "title": x.get("title"),
                     "author": (x.get("owner") or {}).get("name"), "mid": (x.get("owner") or {}).get("mid"),
                     "view": (x.get("stat") or {}).get("view"), "like": (x.get("stat") or {}).get("like"),
                     "danmaku": (x.get("stat") or {}).get("danmaku"),
                     "duration": x.get("duration"), "cover": x.get("pic"),
                     "pub_time_str": ts_str(x.get("pubdate")),
                     "url": f"https://www.bilibili.com/video/{x.get('bvid')}"})
            for x in (d.get("list") or [])]
    out = compact({"page": a.pn, "count": len(vids), "no_more": d.get("no_more"), "videos": vids})
    return out


def cmd_ranking(c: BiliClient, a) -> dict:
    body = c.get_json(f"{API}/x/web-interface/ranking/v2",
                      {"rid": a.rid, "type": a.type}, wbi=True, raw_response=True)
    # 注意：ranking/v2 的 data 是对象（含 list 字段），不是数组
    d = body.get("data") or {}
    vids = [compact({"bvid": x.get("bvid"), "title": x.get("title"),
                     "author": (x.get("owner") or {}).get("name"),
                     "view": (x.get("stat") or {}).get("view"), "like": (x.get("stat") or {}).get("like"),
                     "score": x.get("score"), "cover": x.get("pic"),
                     "url": f"https://www.bilibili.com/video/{x.get('bvid')}"})
            for x in (d.get("list") or [])]
    return compact({"rid": a.rid, "type": a.type, "note": d.get("note"), "count": len(vids), "videos": vids})


def cmd_user(c: BiliClient, a) -> dict:
    body = c.get_json(f"{API}/x/space/wbi/acc/info", {"mid": a.mid, "platform": "web"},
                      wbi=True, raw_response=True)
    d = body.get("data") or {}
    official = d.get("official") or {}
    vip = d.get("vip") or {}
    out = compact({
        "mid": d.get("mid"), "name": d.get("name"), "sex": d.get("sex"),
        "face": d.get("face"), "sign": d.get("sign"),
        "level": d.get("level"), "coins": d.get("coins"),
        "fans": d.get("fans"), "following": d.get("following"), "friend": d.get("friend"),
        "birthday": d.get("birthday"),
        "official": compact({"role": official.get("role"), "title": official.get("title"),
                             "desc": official.get("desc")}),
        "vip": compact({"status": vip.get("status"), "label": vip.get("label")}),
        "archive_count": (d.get("archive_count") if not isinstance(d.get("archive_count"), dict)
                          else d["archive_count"].get("video")),
        "url": f"https://space.bilibili.com/{d.get('mid')}" if d.get("mid") else None,
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_user_videos(c: BiliClient, a) -> dict:
    """用户投稿列表；--all 连续翻页。主接口被 -412 时自动降级到 series 接口。"""
    start = max(1, a.pn)
    max_pages = min(200, max(1, a.max_pages)) if getattr(a, "all", False) else 1
    max_items = min(5000, max(1, a.max_items)) if getattr(a, "all", False) else 10**9
    items, seen, pages, truncated = [], set(), 0, False
    source = "space/arc/search"
    fallback = False
    page_info = {}
    while pages < max_pages:
        pn = start + pages
        try:
            if fallback:
                raise BiliError(-412, "fallback")
            body = c.get_json(f"{API}/x/space/wbi/arc/search",
                              {"mid": a.mid, "pn": pn, "ps": a.ps, "order": a.order, "keyword": a.keyword},
                              wbi=True, raw_response=True)
            d = body.get("data") or {}
            lst = d.get("list") or {}
            page_items = [compact({"bvid": x.get("bvid"), "aid": x.get("aid"), "title": x.get("title"),
                                   "play": x.get("play"), "comment": x.get("comment"),
                                   "created": x.get("created"), "created_str": ts_str(x.get("created")),
                                   "length": x.get("length"), "cover": x.get("pic"),
                                   "description": x.get("description")})
                          for x in (lst.get("vlist") or [])]
            page_info = d.get("page") or {}
        except BiliError as e:
            if not fallback and e.code not in (412, -352, -403):
                raise
            if not fallback:
                fallback = True
                source = "series/recArchivesByKeywords（主接口被风控后自动降级）"
            orderby = "views" if a.order in ("click", "views") else "pubdate"
            body = c.get_json(f"{API}/x/series/recArchivesByKeywords",
                              {"mid": a.mid, "keywords": a.keyword or "", "ps": a.ps,
                               "pn": pn, "orderby": orderby}, raw_response=True)
            d = body.get("data") or {}
            page_items = [compact({"bvid": x.get("bvid"), "aid": x.get("aid"), "title": x.get("title"),
                                   "play": (x.get("stat") or {}).get("view"),
                                   "created": x.get("pubdate"), "created_str": ts_str(x.get("pubdate")),
                                   "length": dur_str(x.get("duration")), "cover": x.get("pic"),
                                   "description": x.get("desc")})
                          for x in (d.get("archives") or [])]
            page_info = d.get("page") or {}
        pages += 1
        for item in page_items:
            key = item.get("bvid") or item.get("aid") or json.dumps(item, sort_keys=True)
            if key in seen:
                continue
            seen.add(key)
            items.append(item)
            if len(items) >= max_items:
                truncated = True
                break
        if truncated or not getattr(a, "all", False) or not page_items:
            break
        total = to_int(page_info.get("count")) if isinstance(page_info, dict) else 0
        if total and len(items) >= total:
            break
    if getattr(a, "all", False) and pages >= max_pages and (not total or len(items) < total):
        truncated = bool(page_items)
    return compact({"source": source, "mid": a.mid,
                    "page": start, "pages": pages, "page_info": page_info,
                    "count": len(items), "truncated": truncated, "videos": items})


def cmd_user_audios(c: BiliClient, a) -> dict:
    """用户投稿的音频列表。接口不需要 Cookie，返回的 sid 可直接喂给 audio。"""
    body = c.get_json("https://api.bilibili.com/audio/music-service/web/song/upper",
                      {"mid": a.mid, "pn": a.pn, "ps": a.ps, "order": a.order},
                      raw_response=True)
    d = body.get("data") or {}
    items = [norm_audio_item(x) for x in (d.get("data") or [])]
    out = compact({
        "mid": a.mid, "page": d.get("curPage"), "pages": d.get("pageCount"),
        "ps": d.get("pageSize"), "total": d.get("totalSize"),
        "count": len(items), "items": items,
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_user_stat(c: BiliClient, a) -> dict:
    rel = c.get_json(f"{API}/x/relation/stat", {"vmid": a.mid}).get("data") or {}
    out = compact({"mid": rel.get("mid"), "follower": rel.get("follower"), "following": rel.get("following")})
    try:
        up = c.get_json(f"{API}/x/space/upstat", {"mid": a.mid}).get("data") or {}
        out["archive_view"] = (up.get("archive") or {}).get("view")
        out["likes"] = up.get("likes")
    except BiliError:
        pass
    return out


def cmd_following(c: BiliClient, a) -> dict:
    """关注列表。登录后可看自己的全部；看别人最多前 100 个（接口限制，不是 bug）。"""
    mid = a.vmid or _self_mid(c)
    params = {"vmid": mid, "pn": a.pn, "ps": a.ps,
              "order_type": "attention" if a.order == "attention" else None}
    out = _relation_page(c, f"{API}/x/relation/followings", params, a)
    out.update({"vmid": mid, "page": {"pn": a.pn, "ps": a.ps}, "order": a.order})
    return out


def cmd_followers(c: BiliClient, a) -> dict:
    """粉丝列表。接口最多只给前 1000 名，翻到后面返回空列表属正常。"""
    mid = a.vmid or _self_mid(c)
    out = _relation_page(c, f"{API}/x/relation/followers",
                         {"vmid": mid, "pn": a.pn, "ps": a.ps}, a)
    out.update({"vmid": mid, "page": {"pn": a.pn, "ps": a.ps}})
    return out


def cmd_history(c: BiliClient, a) -> dict:
    """观看历史（web 游标版）。max/business/view_at 是下一页的“指针”，原样回传即可。"""
    params = {"ps": a.ps, "type": None if a.type == "all" else a.type,
              "max": a.max_id, "business": a.business, "view_at": a.view_at}
    body = c.get_json(f"{API}/x/web-interface/history/cursor", params, raw_response=True)
    d = body.get("data") or {}
    cursor = d.get("cursor") or {}
    items = [norm_history_item(x) for x in (d.get("list") or [])]
    out = compact({
        "type": a.type, "ps": a.ps,
        "cursor": compact({"max": cursor.get("max"), "business": cursor.get("business"),
                           "view_at": cursor.get("view_at"), "ps": cursor.get("ps")}),
        "count": len(items), "items": items,
    })
    # 把游标整理成可直接复用的参数，方便 Agent 连续翻页
    if items and cursor:
        out["next"] = compact({"max": cursor.get("max"), "business": cursor.get("business"),
                               "view_at": cursor.get("view_at"), "ps": a.ps})
    if a.raw:
        out["raw"] = d
    return out


def cmd_toview(c: BiliClient, a) -> dict:
    """稍后再看列表（只读）。接口一次返回全部，文档上限 100 条。"""
    body = c.get_json(f"{API}/x/v2/history/toview", raw_response=True)
    d = body.get("data") or {}
    items = [norm_toview_item(x) for x in (d.get("list") or [])]
    total = len(items)
    if a.limit:
        items = items[:a.limit]
    return compact({"total": d.get("count", total), "returned": len(items), "items": items})


def cmd_fav_folders(c: BiliClient, a) -> dict:
    """收藏夹列表：created=自己创建的，collected=自己收藏的（别人的收藏夹）。"""
    mid = a.vmid or _self_mid(c)
    out = {"mid": mid}
    if a.type in ("created", "all"):
        d = c.get_json(f"{API}/x/v3/fav/folder/created/list-all",
                       {"up_mid": mid, "type": 0, "web_location": "333.1387"},
                       raw_response=True).get("data") or {}
        out["created"] = {"count": d.get("count", 0),
                          "folders": [norm_fav_folder(x) for x in (d.get("list") or [])]}
    if a.type in ("collected", "all"):
        body = c.get_json(f"{API}/x/v3/fav/folder/collected/list",
                          {"up_mid": mid, "pn": a.pn, "ps": a.ps, "platform": "web"},
                          raw_response=True)
        d = body.get("data") or {}
        out["collected"] = compact({
            "count": d.get("count", 0), "page": {"pn": a.pn, "ps": a.ps},
            "folders": [norm_fav_folder(x, with_cover=True) for x in (d.get("list") or [])],
        })
    if a.raw:
        out["raw"] = True  # 原始结构较大，这里只标记；需要时用 raw 子命令单独打
    return out


def cmd_series(c: BiliClient, a) -> dict:
    """用户的合集/视频列表（seasons_series_list）。合集看 season_id，系列看 series_id。"""
    mid = a.vmid or _self_mid(c)
    body = c.get_json(f"{API}/x/polymer/web-space/seasons_series_list",
                      {"mid": mid, "page_num": a.pn, "page_size": a.ps, "web_location": "333.999"},
                      wbi=True, raw_response=True)
    d = body.get("data") or {}
    il = d.get("items_lists") or {}
    page = il.get("page") or {}
    seasons = [norm_series_item(x, mid) for x in (il.get("seasons_list") or [])]
    series = [norm_series_item(x, mid) for x in (il.get("series_list") or [])]
    out = compact({"mid": mid, "page": page, "seasons": seasons, "series": series,
                   "count": len(seasons) + len(series)})
    if a.raw:
        out["raw"] = d
    return out



def cmd_collection_videos(c: BiliClient, a) -> dict:
    """合集/视频列表里的视频明细。

    合集用 seasons_archives_list（mid 可传 0，接口不校验）；普通视频列表（系列）
    必须给真实 mid，否则 -400。两个接口的字段结构接近，统一归一化。
    """
    if a.type == "series":
        if not a.mid:
            raise BiliError(-400, "查询视频列表（系列）需要 --mid（创建者的 mid）")
        params = {"mid": a.mid, "series_id": a.id, "pn": a.pn, "ps": a.ps}
        if a.sort:
            params["sort"] = a.sort
        body = c.get_json(f"{API}/x/series/archives", params, raw_response=True)
        d = body.get("data") or {}
        meta = compact({"series_id": a.id, "mid": a.mid})
        page = d.get("page") or {}
    else:
        params = {"mid": a.mid or 0, "season_id": a.id, "page_num": a.pn,
                  "page_size": a.ps, "web_location": "333.999"}
        if a.sort_reverse:
            params["sort_reverse"] = "true"
        body = c.get_json(f"{API}/x/polymer/web-space/seasons_archives_list",
                          params, raw_response=True)
        d = body.get("data") or {}
        meta = d.get("meta") or {}
        page = d.get("page") or {}
    archives = [norm_collection_archive(x) for x in (d.get("archives") or [])]
    out = compact({
        "kind": "系列" if a.type == "series" else "合集",
        "id": a.id, "meta": meta, "page": page,
        "count": len(archives), "archives": archives,
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_live(c: BiliClient, a) -> dict:
    info = c.get_json(f"{LIVE_API}/room/v1/Room/get_info", {"room_id": a.room_id}).get("data") or {}
    out = compact({
        "room_id": info.get("room_id"), "short_id": info.get("short_id"),
        "uid": info.get("uid"), "title": info.get("title"),
        "live_status": info.get("live_status"),
        "live_status_text": {0: "未开播", 1: "直播中", 2: "轮播中"}.get(info.get("live_status")),
        "online": info.get("online"), "attention": info.get("attention"),
        "area_name": info.get("area_name"), "parent_area_name": info.get("parent_area_name"),
        "description": info.get("description"),
        "keyframe": info.get("keyframe"), "user_cover": info.get("user_cover"),
        "live_time": info.get("live_time"),
        "url": f"https://live.bilibili.com/{info.get('room_id')}" if info.get("room_id") else None,
    })
    # 顺带补一次主播信息（昵称/头像/粉丝数），失败不影响主结果
    if info.get("uid"):
        try:
            anchor = c.get_json(f"{LIVE_API}/live_user/v1/Master/info", {"uid": info["uid"]}).get("data") or {}
            i = anchor.get("info") or {}
            out["anchor"] = compact({"uid": i.get("uid"), "name": i.get("uname"), "face": i.get("face"),
                                     "follower": anchor.get("follower")})
        except BiliError:
            pass
    return out



def cmd_live_areas(c: BiliClient, a) -> dict:
    """直播分区列表：父分区 → 子分区。加 --parent 只看某个父分区。"""
    body = c.get_json(f"{LIVE_API}/room/v1/Area/getList", raw_response=True)
    areas = [norm_live_area(x) for x in (body.get("data") or [])]
    if a.parent is not None:
        areas = [x for x in areas if to_int(x.get("id")) == a.parent]
    out = compact({"count": len(areas), "areas": areas})
    if a.raw:
        out["raw"] = body.get("data")
    return out


def cmd_live_recommend(c: BiliClient, a) -> dict:
    """直播首页推荐。只读，不需要登录；用于发现当前在播的房间。"""
    body = c.get_json(f"{LIVE_API}/xlive/web-interface/v1/webMain/getMoreRecList",
                      {"platform": a.platform, "web_location": "333.1007"}, raw_response=True)
    d = body.get("data") or {}
    rooms = [norm_live_room(x) for x in (d.get("recommend_room_list") or [])]
    if a.limit:
        rooms = rooms[:a.limit]
    out = compact({"count": len(rooms), "top_room_id": d.get("top_room_id"), "rooms": rooms})
    if a.raw:
        out["raw"] = d
    return out


def cmd_live_watch(c: BiliClient, a) -> dict:
    """轮询直播间状态并与上次快照对比，输出开播/下播/标题变化；适合定时任务。"""
    state_path = os.path.abspath(os.path.expanduser(a.state))
    old = {"rooms": {}}
    try:
        with open(state_path, encoding="utf-8") as f:
            old = json.load(f)
    except Exception:
        pass
    old_rooms = old.get("rooms") or {}
    had_state = bool(old_rooms)
    rooms, changes = [], []
    for rid in a.room_ids:
        try:
            info = cmd_live(c, argparse.Namespace(room_id=int(rid), raw=False))
        except (BiliError, ValueError) as e:
            rooms.append({"room_id": rid, "error": str(e)[:200]})
            continue
        key = str(info.get("room_id") or rid)
        prev = old_rooms.get(key) or {}
        now_status = info.get("live_status")
        prev_status = prev.get("live_status")
        if prev and prev_status != now_status:
            if prev_status != 1 and now_status == 1:
                changes.append({"room_id": key, "event": "live_started", "title": info.get("title"),
                                "url": info.get("url")})
            elif prev_status == 1 and now_status != 1:
                changes.append({"room_id": key, "event": "live_ended", "title": info.get("title")})
        if prev and prev.get("title") != info.get("title"):
            changes.append({"room_id": key, "event": "title_changed",
                            "from": prev.get("title"), "to": info.get("title")})
        rooms.append(info)
        old_rooms[key] = {"live_status": now_status, "title": info.get("title"),
                          "uid": info.get("uid"), "checked_at": int(time.time())}
    os.makedirs(os.path.dirname(state_path) or ".", exist_ok=True)
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump({"updated_at": int(time.time()), "rooms": old_rooms}, f, ensure_ascii=False, indent=2)
    try:
        os.chmod(state_path, 0o600)
    except OSError:
        pass
    return compact({"state": state_path, "first_run": not had_state, "count": len(rooms),
                    "changes": changes, "rooms": rooms})


def cmd_live_record(c: BiliClient, a) -> dict:
    """录制直播流到本地；必须显式 --yes，默认只录 60 秒，仅限有权录制的内容。"""
    duration = max(1, min(300, int(a.duration)))
    stream = cmd_live_playurl(c, argparse.Namespace(cid=a.room_id, platform=a.platform,
                                                   qn=a.qn, raw=False))
    urls = stream.get("urls") or []
    if not urls:
        raise BiliError(-404, "直播没有可用流地址（可能未开播）")
    url = assert_safe_url(urls[0].get("url"), download=True)
    out_dir = os.path.abspath(os.path.expanduser(a.out))
    name = safe_filename(f"live-{a.room_id}-{datetime.now(CST).strftime('%Y%m%d-%H%M%S')}.flv", "live.flv")
    target = os.path.join(out_dir, name)
    ffmpeg = shutil.which("ffmpeg")
    plan = compact({"room_id": a.room_id, "duration": duration, "out": target,
                    "stream": {"quality": stream.get("current_quality"), "format": a.platform}})
    if not a.yes:
        plan.update({"dry_run": True, "note": "录制会写文件；确认后加 --yes 才会调用 ffmpeg",
                     "ffmpeg": bool(ffmpeg)})
        return plan
    if not ffmpeg:
        raise BiliError(-404, "没有 ffmpeg，无法录制直播流")
    os.makedirs(out_dir, exist_ok=True)
    headers = f"Referer: https://live.bilibili.com/\r\nUser-Agent: {DEFAULT_UA}\r\n"
    cmd = [ffmpeg, "-y", "-headers", headers, "-i", url, "-c", "copy", "-t", str(duration), target]
    try:
        proc = subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                              timeout=duration + 30)
    except subprocess.TimeoutExpired:
        raise BiliError(-500, f"ffmpeg 超过 {duration + 30}s 未结束")
    except subprocess.CalledProcessError as e:
        tail = (e.stderr or b"").decode("utf-8", errors="replace")[-500:]
        raise BiliError(-500, f"ffmpeg 录制失败：{tail or e}")
    size = os.path.getsize(target) if os.path.exists(target) else 0
    plan.update({"ok": bool(size), "bytes": size, "size": human_size(size), "path": target})
    return plan


def cmd_bangumi(c: BiliClient, a) -> dict:
    params = {"season_id": a.season_id} if a.season_id else {"ep_id": a.ep_id}
    body = c.get_json(f"{API}/pgc/view/web/season", params, raw_response=True)
    d = body.get("result") or {}
    eps = [compact({"ep_id": e.get("id"), "aid": e.get("aid"), "bvid": e.get("bvid"),
                    "title": e.get("title"), "long_title": e.get("long_title"),
                    "cover": e.get("cover"), "duration": e.get("duration"),
                    "pub_time": e.get("pub_time"), "pub_index": e.get("pub_index")})
           for e in (d.get("episodes") or [])]
    out = compact({"season_id": d.get("season_id"), "title": d.get("title"),
                   "type_name": d.get("type_name"), "cover": d.get("cover"),
                   "evaluate": d.get("evaluate"), "total": d.get("total"),
                   "new_ep": (d.get("new_ep") or {}).get("desc"),
                   "stat": compact({"views": (d.get("stat") or {}).get("views"),
                                    "favorites": (d.get("stat") or {}).get("favorites"),
                                    "danmaku": (d.get("stat") or {}).get("danmakus")}),
                   "episodes": eps})
    if a.raw:
        out["raw"] = d
    return out



def cmd_bangumi_timeline(c: BiliClient, a) -> dict:
    """每日放送时间线。before/after 只能 0-7 天，types 支持逗号分隔多个类别。"""
    types = [x.strip() for x in str(a.types).split(",") if x.strip()]
    body = c.get_json(f"{API}/pgc/web/timeline",
                      {"types": ",".join(types), "before": a.before, "after": a.after},
                      raw_response=True)
    days = []
    for day in (body.get("result") or []):
        eps = [norm_timeline_episode(e) for e in (day.get("episodes") or [])]
        days.append(compact({"date": day.get("date"), "day_of_week": day.get("day_of_week"),
                             "is_today": day.get("is_today"), "count": len(eps),
                             "episodes": eps}))
    out = compact({"types": types, "type_names": [BANGUMI_TYPES.get(int(x)) for x in types if x.isdigit()],
                   "before": a.before, "after": a.after, "days": days,
                   "count": sum(x["count"] for x in days)})
    if a.raw:
        out["raw"] = body.get("result")
    return out


def cmd_bangumi_index(c: BiliClient, a) -> dict:
    """番剧/影视索引（按年份、地区、状态、季度等筛选）。"""
    params = {"season_type": a.season_type, "type": 1, "page": a.page, "pagesize": a.ps,
              "st": a.season_type}
    for key in ("season_version", "spoken_language_type", "area", "is_finish",
                "copyright", "season_status", "season_month", "year", "release_date",
                "style_id", "producer_id", "order", "sort"):
        val = getattr(a, key, None)
        if val is not None:
            params[key] = val
    body = c.get_json(f"{API}/pgc/season/index/result", params, raw_response=True)
    d = body.get("data") or {}
    items = [norm_bangumi_index_item(x) for x in (d.get("list") or [])]
    out = compact({
        "season_type": a.season_type, "type_name": BANGUMI_TYPES.get(a.season_type),
        "page": d.get("num"), "ps": d.get("size"), "total": d.get("total"),
        "has_next": bool(d.get("has_next")), "count": len(items), "items": items,
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_bangumi_section(c: BiliClient, a) -> dict:
    """番剧分节：正片、预告、花絮、访谈等分区及其剧集。"""
    data, body = _get_data(c, f"{API}/pgc/web/season/section", {"season_id": a.season_id})
    d = data or {}
    main = d.get("main_section") or {}
    rows = []
    for ep in (main.get("episodes") or []):
        rows.append(compact({
            "ep_id": ep.get("id"), "aid": ep.get("aid"), "cid": ep.get("cid"),
            "title": ep.get("title") or ep.get("long_title"),
            "index": ep.get("index"), "cover": ep.get("cover"),
            "duration": ep.get("duration"), "pub_time": ep.get("pub_time"),
            "url": f"https://www.bilibili.com/bangumi/play/ep{ep.get('id')}" if ep.get("id") else None,
        }))
    sections = []
    for sec in (d.get("section") or []):
        eps = [compact({"ep_id": x.get("id"), "title": x.get("title") or x.get("long_title"),
                        "cid": x.get("cid")}) for x in (sec.get("episodes") or [])]
        sections.append(compact({"id": sec.get("id"), "title": sec.get("title"),
                                 "count": len(eps), "episodes": eps}))
    out = compact({"season_id": a.season_id, "main_count": len(rows), "main": rows,
                   "sections": sections})
    if a.raw:
        out["raw"] = d
    return out


def cmd_dynamic(c: BiliClient, a) -> dict:
    """用户空间动态。未登录时接口带 dm_img 系列风控，容易失败，故失败信息要讲清楚。"""
    params = {"host_mid": a.mid, "offset": a.offset,
              "timezone_offset": -480, "platform": "web",
              "features": "itemOpusStyle,listOnlyfans,opusBigCover,onlyfansVote"}
    body = c.get_json(f"{API}/x/polymer/web-dynamic/v1/feed/space", params, wbi=True, raw_response=True)
    d = body.get("data") or {}
    items = []
    for it in (d.get("items") or []):
        m = it.get("modules") or {}
        author = m.get("module_author") or {}
        dyn = m.get("module_dynamic") or {}
        desc = dyn.get("desc") or {}
        major = dyn.get("major") or {}
        items.append(compact({
            "id": it.get("id_str"), "type": it.get("type"),
            "author": author.get("name"), "author_mid": author.get("mid"),
            "pub_time": author.get("pub_ts"), "pub_time_str": ts_str(author.get("pub_ts")),
            "text": desc.get("text"),
            "major_type": major.get("type"),
            "url": f"https://t.bilibili.com/{it.get('id_str')}" if it.get("id_str") else None,
        }))
    out = compact({"mid": a.mid, "count": len(items), "offset": d.get("offset"), "items": items})
    if a.raw:
        out["raw"] = d
    return out


def cmd_fav(c: BiliClient, a) -> dict:
    start = max(1, a.pn)
    max_pages = min(200, max(1, a.max_pages)) if getattr(a, "all", False) else 1
    max_items = min(5000, max(1, a.max_items)) if getattr(a, "all", False) else 10**9
    items, pages, truncated = [], 0, False
    title, media_count, has_more, info = None, None, None, {}
    while pages < max_pages:
        body = c.get_json(f"{API}/x/v3/fav/resource/list",
                          {"media_id": a.media_id, "pn": start + pages, "ps": a.ps, "platform": "web"},
                          raw_response=True)
        d = body.get("data") or {}
        info = d.get("info") or info
        title = info.get("title") or title
        media_count = info.get("media_count", media_count)
        has_more = bool(d.get("has_more"))
        page_items = [compact({"bvid": x.get("bvid"), "title": x.get("title"), "cover": x.get("cover"),
                               "duration": x.get("duration"),
                               "upper": (x.get("upper") or {}).get("name"),
                               "play": (x.get("cnt_info") or {}).get("play"),
                               "fav_time": x.get("fav_time"), "fav_time_str": ts_str(x.get("fav_time")),
                               "url": f"https://www.bilibili.com/video/{x.get('bvid')}"})
                      for x in (d.get("medias") or [])]
        pages += 1
        items.extend(page_items)
        if len(items) >= max_items:
            items = items[:max_items]
            truncated = True
            break
        if not getattr(a, "all", False) or not has_more or not page_items:
            break
    if getattr(a, "all", False) and pages >= max_pages and has_more:
        truncated = True
    return compact({"media_id": a.media_id, "title": title,
                    "media_count": media_count, "has_more": has_more,
                    "page": start, "pages": pages, "count": len(items),
                    "truncated": truncated, "items": items})


def cmd_fav_info(c: BiliClient, a) -> dict:
    """收藏夹元数据：标题、简介、创建者、内容数、是否私密。"""
    data, body = _get_data(c, f"{API}/x/v3/fav/folder/info", {"media_id": a.media_id})
    d = data or {}
    upper = d.get("upper") or {}
    out = compact({
        "media_id": d.get("id") or a.media_id, "fid": d.get("fid"),
        "title": d.get("title"), "cover": d.get("cover"),
        "media_count": d.get("media_count"), "intro": d.get("intro"),
        "owner": upper.get("name"), "owner_mid": upper.get("mid"),
        "private": bool((d.get("attr") or 0) & 1),
        "url": f"https://space.bilibili.com/{upper.get('mid')}/favlist?fid={d.get('fid')}"
               if upper.get("mid") and d.get("fid") else None,
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_fav_ids(c: BiliClient, a) -> dict:
    """收藏夹内全部对象的 id（只给 id，不拉详情，适合批量核对）。"""
    data, body = _get_data(c, f"{API}/x/v3/fav/resource/ids", {"media_id": a.media_id})
    rows = data or []
    items = [compact({"id": x.get("id"), "type": x.get("type"), "bvid": x.get("bvid")})
             for x in rows]
    out = {"media_id": a.media_id, "count": len(items), "ids": items}
    if a.raw:
        out["raw"] = rows
    return out


def cmd_article(c: BiliClient, a) -> dict:
    body = c.get_json(f"{API}/x/article/view", {"id": a.id}, wbi=True, raw_response=True)
    d = body.get("data") or {}
    stats = d.get("stats") or {}
    out = compact({"id": d.get("id"), "title": d.get("title"), "summary": d.get("summary"),
                   "banner": d.get("banner_url"),
                   "author": (d.get("author") or {}).get("name"),
                   "mid": (d.get("author") or {}).get("mid"),
                   "publish_time": d.get("publish_time"), "publish_time_str": ts_str(d.get("publish_time")),
                   "stats": compact({"view": stats.get("view"), "like": stats.get("like"),
                                     "coin": stats.get("coin"), "favorite": stats.get("favorite"),
                                     "reply": stats.get("reply")}),
                   "url": f"https://www.bilibili.com/read/cv{d.get('id')}"})
    if a.content:
        html = d.get("content") or ""
        text = re.sub(r"<br\s*/?>", "\n", html)
        text = re.sub(r"</p>", "\n\n", text)
        out["content_text"] = clean_html(text).strip()
    if a.raw:
        out["raw"] = d
    return out


def cmd_audio(c: BiliClient, a) -> dict:
    body = c.get_json("https://www.bilibili.com/audio/music-service-c/web/song/info",
                      {"sid": a.sid}, raw_response=True)
    d = body.get("data") or {}
    return compact({"sid": d.get("sid"), "title": d.get("title"), "author": d.get("author"),
                    "uname": d.get("uname"), "cover": d.get("cover"),
                    "duration": d.get("duration"), "duration_str": dur_str(d.get("duration")),
                    "stat": compact({"play": d.get("statistic", {}).get("play") if isinstance(d.get("statistic"), dict) else None})})


def cmd_danmaku(c: BiliClient, a) -> dict:
    """弹幕：接口返回 deflate 压缩的 XML，用正则抽 <d p="...">文本</d>，按出现时间排序。"""
    cid = a.cid
    if not cid:
        pages = c.view(a.id).get("pages") or []
        if not pages:
            raise BiliError(-404, "拿不到 cid：视频可能不存在")
        cid = pages[0].get("cid")
    xml_text = c.get_text(f"{API}/x/v1/dm/list.so", {"oid": cid})
    items = []
    for m in re.finditer(r'<d p="([^"]+)">([^<]*)</d>', xml_text):
        p, text = m.group(1), m.group(2)
        parts = p.split(",")
        try:
            t = float(parts[0]); mode = int(parts[1]); size = int(parts[2]); color = int(parts[3])
            send_ts = int(parts[4])
        except Exception:
            continue
        items.append({"t": round(t, 1), "mode": mode, "size": size, "color": color,
                      "send_time": send_ts, "text": text})
    items.sort(key=lambda x: x["t"])
    total = len(items)
    if a.limit:
        items = items[:a.limit]
    out = {"cid": cid, "total": total, "returned": len(items), "danmaku": items}
    if a.save:
        fmt = (a.save_format or os.path.splitext(a.save)[1].lstrip(".") or "ass").lower()
        target = a.save
        if fmt in ("ass", "txt", "csv") and not target.lower().endswith("." + fmt):
            target = os.path.splitext(target)[0] + "." + fmt
        os.makedirs(os.path.dirname(os.path.abspath(target)) or ".", exist_ok=True)
        if fmt == "ass":
            content = danmaku_to_ass(items)
        elif fmt == "csv":
            with open(target, "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["time", "mode", "size", "color", "send_time", "text"])
                for x in items:
                    w.writerow([x.get("t"), x.get("mode"), x.get("size"), x.get("color"),
                                x.get("send_time"), csv_safe(x.get("text"))])
            content = None
        else:
            content = "".join(f"[{dur_str(x.get('t'))}] {x.get('text')}\n" for x in items)
        if content is not None:
            with open(target, "w", encoding="utf-8") as f:
                f.write(content)
        out["saved"] = os.path.abspath(target)
    return out


# ---------------------------------------------------------------- 创作中心（member.bilibili.com）

def _need_csrf(c: BiliClient) -> str:
    """创作中心接口全部要求登录态，写操作还要 bili_jct 做 csrf 校验。"""
    try:
        sess = c.s.cookies.get("SESSDATA", domain=".bilibili.com")
    except Exception:
        sess = None
    if not sess:
        raise BiliError(-101, "创作中心接口需要登录：先 login-import 导入账号文件，或 login-qr 扫码")
    csrf = c.csrf
    if not csrf:
        raise BiliError(-111, "Cookie 里缺 bili_jct（csrf），写操作做不了；请重新导入完整账号文件")
    return csrf


_SECRET_KEYS = ("csrf", "csrf_token", "access_key", "accesskey", "sessdata", "bili_jct",
                "token", "dev_id")


def _mask_csrf(d):
    """dry-run 打印时把 csrf / token 一类凭证打码：它们不该出现在日志或回答里。"""
    if isinstance(d, dict):
        return {k: ("***(已自动带上)" if str(k).lower() in _SECRET_KEYS else _mask_csrf(v))
                for k, v in d.items()}
    if isinstance(d, list):
        return [_mask_csrf(x) for x in d]
    return d


def _write(c: BiliClient, a, method, url, params=None, body=None, form=None, note=""):
    """写操作统一出口：默认只做 dry-run（打印将要发送的请求），加 --yes 才真的提交。"""
    plan = compact({"method": method, "url": url, "params": _mask_csrf(params),
                    "json": _mask_csrf(body), "form": _mask_csrf(form), "note": note})
    if not getattr(a, "yes", False):
        plan["dry_run"] = True
        plan["hint"] = "参数确认无误后加 --yes 才会真正发送；写操作不可撤销"
        return plan
    if body is not None:
        resp = c.request(method, url, params=params, json_body=body)
    elif form is not None:
        resp = c.request(method, url, params=params, data=form,
                         headers={"Content-Type": "application/x-www-form-urlencoded"})
    else:
        resp = c.request(method, url, params=params)
    out = {"ok": True, "method": method, "url": url}
    if isinstance(resp, dict):
        out["data"] = resp.get("data")
    return out


def cmd_creator_stat(c: BiliClient, a) -> dict:
    """创作中心首页：累计与最近一天增量（播放/粉丝/点赞/收藏/投币/评论/弹幕/分享/充电）。"""
    _need_csrf(c)
    raw = c.get_json(f"{MEMBER}/x/web/index/stat", raw_response=True).get("data")
    if not raw:
        # 实测新号（Lv0、无稿件）该接口返回 data:null，不是报错
        return {"ok": True, "empty": True, "note": "该账号创作中心暂无数据（接口返回 data:null，通常是新号/未投稿）"}
    d = raw or {}
    totals = {"play": d.get("total_click"), "fans": d.get("total_fans"), "like": d.get("total_like"),
              "favorite": d.get("total_fav"), "coin": d.get("total_coin"), "reply": d.get("total_reply"),
              "danmaku": d.get("total_dm"), "share": d.get("total_share"), "charge": d.get("total_elec")}
    delta = {"play": d.get("incr_click"), "fans": d.get("incr_fans"), "like": d.get("inc_like"),
             "favorite": d.get("inc_fav"), "coin": d.get("inc_coin"), "reply": d.get("incr_reply"),
             "danmaku": d.get("incr_dm"), "share": d.get("inc_share"), "charge": d.get("inc_elec")}
    return compact({"totals": compact(totals), "delta_1d": compact(delta)})


def _trend_list(data) -> list:
    """把 {date_key, total_inc} 列表转成可读日期（接口第 0 项是 1 天前）。"""
    items = []
    for row in data or []:
        if isinstance(row, dict):
            items.append({"date": ts_str(row.get("date_key")), "inc": row.get("total_inc")})
    return items


def cmd_creator_trend(c: BiliClient, a) -> dict:
    """近 30 天视频数据增量趋势：type 1 播放 2 弹幕 3 评论 4 分享 5 投币 6 收藏 7 充电 8 点赞。"""
    _need_csrf(c)
    if a.type not in TREND_TYPES:
        raise BiliError(-400, f"type 只能是 1-8（{TREND_TYPES}）")
    d = c.get_json(f"{MEMBER}/x/web/data/pandect", {"type": a.type}, raw_response=True).get("data")
    items = _trend_list(d)
    total = sum(x["inc"] or 0 for x in items)
    return compact({"type": a.type, "type_name": TREND_TYPES[a.type], "days": len(items),
                    "sum_30d": total, "trend": items})


def cmd_creator_article_trend(c: BiliClient, a) -> dict:
    """近 30 天专栏增量趋势（文章播放/点赞等，同样走 type 码）。"""
    _need_csrf(c)
    d = c.get_json(f"{MEMBER}/x/web/data/article/thirty", {"type": a.type}, raw_response=True).get("data")
    items = _trend_list(d)
    return compact({"type": a.type, "type_name": TREND_TYPES.get(a.type), "days": len(items),
                    "sum_30d": sum(x["inc"] or 0 for x in items), "trend": items})


def cmd_creator_article_stat(c: BiliClient, a) -> dict:
    """专栏整体状态数据。"""
    _need_csrf(c)
    return compact(c.get_json(f"{MEMBER}/x/web/data/article", raw_response=True).get("data") or {})


def cmd_creator_compare(c: BiliClient, a) -> dict:
    """单稿数据对比（看某条稿件一段时间内的表现），t 为时间戳、size 默认 5。"""
    _need_csrf(c)
    params = dict(vid_param(a.id))
    if a.t:
        params["t"] = a.t
    if a.size:
        params["size"] = a.size
    d = c.get_json(f"{MEMBER}/x/web/data/archive_diagnose/compare", params, raw_response=True).get("data") or {}
    rows = []
    for it in d.get("list") or []:
        st = it.get("stat") or {}
        rows.append(compact({"aid": it.get("aid"), "bvid": it.get("bvid"), "title": it.get("title"),
                             "pubtime": ts_str(it.get("pubtime")), "duration": it.get("duration"),
                             "play": st.get("play"), "like": st.get("like"), "comment": st.get("comment"),
                             "fav": st.get("fav"), "coin": st.get("coin"), "share": st.get("share"),
                             "full_play_ratio": st.get("full_play_ratio"),
                             "tm_rate": st.get("tm_rate"), "interact_rate": st.get("interact_rate")}))
    return compact({"id": a.id, "count": len(rows), "archives": rows,
                    "note": None if rows else "该账号下没有这条稿件（或数据尚未生成），对比需要是自己的稿件"})


def cmd_creator_playsource(c: BiliClient, a) -> dict:
    """播放来源占比：推荐流/搜索/动态/相关推荐/个人主页等各占多少。"""
    _need_csrf(c)
    d = c.get_json(f"{MEMBER}/x/web/data/playsource", raw_response=True).get("data")
    if not d:
        return {"sources": None,
                "note": "该接口当前返回空（data=null）。实测无 type 或带 type 均为空，疑未开放或该账号无来源明细"}
    return compact({"sources": d})


def _top_provinces(d: dict, n: int = 10) -> list:
    """按人数取前 n 个省份，其余合并为“其他”。"""
    if not isinstance(d, dict):
        return []
    items = sorted(((k, v) for k, v in d.items() if isinstance(v, (int, float))), key=lambda x: -x[1])
    out = [{"area": k, "count": v} for k, v in items[:n]]
    rest = sum(v for _, v in items[n:])
    if rest:
        out.append({"area": "其他", "count": rest})
    return out


def cmd_creator_dist(c: BiliClient, a) -> dict:
    """播放分布：粉丝 vs 路人，以及观众地域/性别/年龄/平台分布（原 viewer_area/viewer_base）。"""
    _need_csrf(c)
    d = c.get_json(f"{MEMBER}/x/web/data/base", raw_response=True).get("data") or {}
    area = d.get("viewer_area") or {}
    base = d.get("viewer_base") or {}
    return compact({"update": d.get("period") or {},
                    "viewer_area_top": {"fan": _top_provinces(area.get("fan")),
                                        "not_fan": _top_provinces(area.get("not_fan"))},
                    "viewer_base": compact({"fan": base.get("fan"), "not_fan": base.get("not_fan")}),
                    "note": "viewer_base 的 age_one~four 为四个年龄段，plat_* 为播放端分布"})


def cmd_creator_survey(c: BiliClient, a) -> dict:
    """稿件操作来源占比（点赞/投币/收藏/分享/评论分别来自哪些入口）。"""
    _need_csrf(c)
    if a.type not in TREND_TYPES:
        raise BiliError(-400, f"type 只能是 1-8（{TREND_TYPES}）")
    d = c.get_json(f"{MEMBER}/x/web/data/survey", {"type": a.type}, raw_response=True).get("data") or {}
    return compact({"type": a.type, "type_name": TREND_TYPES[a.type], "survey": d})


# ---------------------------------------------------------------- 创作中心：稿件诊断（按 2026-12-05 实测接口收录）

def _member_get(c: BiliClient, path: str, params: dict | None = None):
    """member 域只读 GET：临时把 Referer/Origin 切到 member 域。

    实测用主站 Referer 调 member 接口会偶发 -352 或空 data，所以这里显式切一次再复原，
    不影响同一个 client 后续调主站接口。
    """
    url = path if path.startswith("http") else f"{MEMBER}/{path.lstrip('/')}"
    headers = getattr(getattr(c, "s", None), "headers", None)
    if headers is None:                      # 离线测试里的假客户端没有真 session
        return c.get_json(url, params, raw_response=True)
    old_ref, old_org = headers.get("Referer"), headers.get("Origin")
    headers["Referer"], headers["Origin"] = MEMBER + "/", MEMBER
    try:
        return c.get_json(url, params, raw_response=True)
    finally:
        if old_ref is None:
            headers.pop("Referer", None)
        else:
            headers["Referer"] = old_ref
        if old_org is None:
            headers.pop("Origin", None)
        else:
            headers["Origin"] = old_org


def _member_data(c: BiliClient, path: str, params: dict | None = None) -> dict:
    return (_member_get(c, path, params) or {}).get("data") or {}


def _pct(v):
    """创作中心的比例字段是万分位（1410 = 14.1%），统一转成百分比两位小数。"""
    try:
        return round(float(v) / 100, 2)
    except (TypeError, ValueError):
        return None


def _quit_series(rows) -> list:
    """把 [{duration_key,num}] 的留存点转成「第几秒 + 可读时间 + 接口原值」。

    注意：实测 num 随片长递减（84s 稿件 10s→7751、84s→6），更像「该时点仍在看的人数」
    而不是「退出人数」；同分区基准超出片长后还会出现负值。所以这里不做语义改名，
    统一叫 value，提示调用方按曲线看趋势、别当绝对值统计。
    """
    out = []
    for it in rows or []:
        if not isinstance(it, dict):
            continue
        sec = it.get("duration_key")
        out.append(compact({"sec": sec, "time": dur_str(sec), "value": it.get("num")}))
    return out


def _cid_of(c: BiliClient, value: str, page: int = 1) -> int:
    """bvid/avid → 指定分P 的 cid；analyze/graph 只认 cid，给 bvid 会直接报错。"""
    aid = _resolve_aid(c, value)
    d = _member_data(c, "x/web/archive/videos", {"aid": aid})
    vids = d.get("videos") or []
    if not vids:
        raise BiliError(-404, f"取不到分P列表：{value}")
    for v in vids:
        if to_int(v.get("page")) == page:
            return to_int(v.get("cid"))
    return to_int(vids[0].get("cid"))


def cmd_creator_retention(c: BiliClient, a) -> dict:
    """逐点留存：观众在第几秒退出、同分区基准、完播率与平均观看进度。"""
    _need_csrf(c)
    cid = a.cid or (_cid_of(c, a.target, a.page) if a.target else 0)
    if not cid:
        raise BiliError(-400, "需要 --cid，或给 bvid/avid 让脚本自动取对应分P 的 cid")
    d = _member_data(c, "x/web/data/v2/archive/analyze/graph", {"cid": cid})
    if not d:
        return {"cid": cid, "empty": True,
                "note": "该稿件暂无留存数据：新稿通常要等 1-2 天，或该分区未开放此分析"}
    info = d.get("quit_info") or {}
    return compact({
        "cid": cid,
        "quit_info": compact({
            "avg_play_progress": info.get("avg_play_progress"),
            "duration": info.get("duration"),
            "duration_str": dur_str(info.get("duration")),
            "full_play_ratio": info.get("full_play_ratio"),
            "full_play_ratio_pct": _pct(info.get("full_play_ratio")),
            "full_play_ratio_avg": info.get("full_play_ratio_avg"),
            "full_play_ratio_avg_pct": _pct(info.get("full_play_ratio_avg")),
            "full_play_ratio_medium": info.get("full_play_ratio_medium"),
            "pass_peer": info.get("pass_peer"),
            "pass_star": info.get("pass_star"),
        }),
        "viewer_quit": _quit_series(d.get("viewer_quit")),
        "peer_viewer_quit": _quit_series(d.get("peer_viewer_quit")),
        "danmaku": compact({"dm": d.get("dm"), "peer_dm": d.get("peer_dm")}),
        "duration_info": compact(d.get("duration_info") or {}),
        "note": ("viewer_quit/peer_viewer_quit 的 value 是接口原值：实测随片长递减、更像剩余观看人数，"
                 "同区基准超出原片长会出现负值，只看曲线形状不要当绝对人数；full_play_ratio 已换算成百分比"),
    })


def cmd_creator_play_analyze(c: BiliClient, a) -> dict:
    """播放分析四块：封标点击率 / 3 秒跳出 / 互动率 / 播转粉，含同分区中位数与观众标签。"""
    _need_csrf(c)
    k, v = bvid_or_aid(a.target)
    bvid = v if k == "bvid" else c.view(f"av{v}").get("bvid")
    d = _member_data(c, "x/web/data/archive_diagnose/play_analyze", {"bvid": bvid})
    if not d:
        return {"bvid": bvid, "empty": True,
                "note": "该稿件暂无播放分析数据（发布不足 1-2 天或分区未开放）"}
    return compact({
        "bvid": bvid,
        "viewer_assistant": compact(d.get("viewer_assistant") or {}),
        "audience": compact(d.get("arc_audience") or {}),
        "guest_interact": compact(d.get("guest_interact") or {}),
        "improve_idea": compact(d.get("improve_idea") or {}),
        "note": "各 *_rate 为接口原值（口径不统一，可能万分位也可能 0-1），只做同账号横向比较",
    })


def cmd_creator_archive_index(c: BiliClient, a) -> dict:
    """全稿完播率一览：比 creator-archives 多 full_play_ratio 与实时 real_stat（ps 上限 20）。"""
    _need_csrf(c)
    ps = min(max(to_int(a.ps, 20), 1), 20)
    note = None if ps == a.ps else f"archive/index 的 ps 上限是 20，已从 {a.ps} 收窄到 20"
    pn, rows, pager, pages = a.pn, [], {}, 0
    while True:
        d = _member_data(c, "x/web/data/archive/index",
                         {"pn": pn, "ps": ps, "scene": "archive_compare", "order": a.order})
        pager = d.get("pager") or pager
        pages += 1
        for it in d.get("list") or []:
            st = it.get("stat") or {}
            real = it.get("real_stat") or {}
            rows.append(compact({
                "bvid": it.get("bvid"), "title": it.get("title"),
                "duration": it.get("duration"), "duration_str": dur_str(it.get("duration")),
                "play": st.get("play"), "like": st.get("like") or st.get("likes"),
                "fans": st.get("fans"), "coin": st.get("coin"),
                "favorite": st.get("fav"), "reply": st.get("reply"), "danmaku": st.get("dm"),
                "full_play_ratio": st.get("full_play_ratio"),
                "full_play_ratio_pct": _pct(st.get("full_play_ratio")),
                "real_play": real.get("play"), "real_like": real.get("like"),
            }))
        total = to_int(pager.get("total"))
        batch = d.get("list") or []
        if not a.all or not batch or len(rows) >= a.max_items or pages >= a.max_pages:
            break
        if total and len(rows) >= total:
            break
        pn += 1
    return compact({
        "page": compact({"pn": a.pn, "ps": ps, "total": pager.get("total", len(rows))}),
        "pages_fetched": pages, "count": len(rows), "archives": rows,
        "note": note or "stat 结算到前一日、real_stat 是实时数据；日更表要选对口径",
    })


def cmd_creator_trans_fans(c: BiliClient, a) -> dict:
    """转粉分析：这支稿带来多少新粉、播转粉率、是否达到分区良好线。"""
    _need_csrf(c)
    k, v = bvid_or_aid(a.target)
    bvid = v if k == "bvid" else c.view(f"av{v}").get("bvid")
    d = _member_data(c, "x/web/data/archive_diagnose/trans_fans_analyze", {"bvid": bvid})
    if not d:
        return {"bvid": bvid, "empty": True, "note": "该稿件暂无转粉数据（新稿需等一天结算）"}
    block = d.get("play_trans_fan") or {}
    return compact({"bvid": bvid, "play_trans_fan": compact(block),
                    "note": "total_play_trans_fan_rate 是播转粉率，is_well 表示是否达到分区良好线"})


def cmd_creator_source(c: BiliClient, a) -> dict:
    """流量来源占比：播放来自哪些端、观众里粉丝与路人各占多少（替代恒为空的 creator-playsource）。"""
    _need_csrf(c)
    d = _member_data(c, "x/web/data/v2/overview/source", {"period": a.period})
    if not d:
        return {"period": a.period, "empty": True, "note": "该账号暂无来源明细（新号或数据未生成）"}

    def top(dct, n: int = 8) -> list:
        if not isinstance(dct, dict):
            return []
        items = sorted(((k, v) for k, v in dct.items() if isinstance(v, (int, float))),
                       key=lambda x: -x[1])
        return [{"channel": k, "value": v} for k, v in items[:n]]

    return compact({
        "period": a.period,
        "play_proportion": d.get("play_proportion") or {},
        "play_top": top(d.get("play_proportion")),
        "audience_proportion": d.get("audience_proportion") or {},
        "audience_top": top(d.get("audience_proportion")),
        "note": "占比是接口原值（不同账号可能是万分位或百分比），只做横向比较，不要直接当百分数读",
    })


def cmd_creator_fans_portrayal(c: BiliClient, a) -> dict:
    """粉丝画像：年龄四段 / 性别 / 24 小时活跃分布 + 涨粉来源渠道。"""
    _need_csrf(c)
    p = _member_data(c, "x/web/data/v2/fans/stat/portrayal", {"period": a.period})
    s = _member_data(c, "x/web/data/v2/fans/stat/source", {"period": a.period})
    act = p.get("fans_activity") or []
    return compact({
        "period": a.period,
        "age": compact(p.get("fans_age") or {}),
        "gender": compact(p.get("fans_gender") or {}),
        "activity_24h": [{"hour": i,
                          "total_inc": (v.get("total_inc") if isinstance(v, dict) else v)}
                         for i, v in enumerate(act)],
        "source": compact(s or {}),
        "note": "fans_age 的 age_one~four 是四个年龄段；activity_24h 按 0-23 点排列，可用来定发布时间",
    })


def cmd_creator_reply_all(c: BiliClient, a) -> dict:
    """UP 主稿件评论全量列表：一次拉完一支稿的评论，比逐页调 x/v2/reply 省请求。"""
    _need_csrf(c)
    aid = a.oid or (_resolve_aid(c, a.target) if a.target else 0)
    if not aid:
        raise BiliError(-400, "需要 bvid/avid，或用 --oid 直接给 aid")
    pn, rows, page, pages = a.pn, [], {}, 0
    seen = set()
    while True:
        d = _get_data(c, f"{API}/x/v2/reply/up/fulllist",
                      {"order": a.order, "pn": pn, "ps": a.ps, "type": 1, "oid": aid})[0] or {}
        page = d.get("page") or page
        pages += 1
        for r in d.get("list") or []:
            if r.get("rpid") in seen:
                continue
            seen.add(r.get("rpid"))
            rows.append(compact({"rpid": r.get("rpid"), "oid": r.get("oid"),
                                 "root": r.get("root"), "parent": r.get("parent"),
                                 "dialog": r.get("dialog"), "count": r.get("count"),
                                 "rcount": r.get("rcount"), "state": r.get("state"),
                                 "fansgrade": r.get("fansgrade")}))
        total = to_int(page.get("total"))
        batch = d.get("list") or []
        if not a.all or not batch or len(rows) >= a.max_items or pages >= a.max_pages:
            break
        if total and len(rows) >= total:
            break
        pn += 1
    return compact({"oid": aid, "page": compact({"pn": a.pn, "ps": a.ps,
                                                "total": page.get("total", len(rows))}),
                    "pages_fetched": pages, "count": len(rows), "replies": rows,
                    "note": "fansgrade 非 0 表示铁粉等级；评论正文需用 comments 命令按 rpid 取"})


def cmd_creator_dm_recent(c: BiliClient, a) -> dict:
    """近期弹幕：带「视频内第几秒」，可直接定位观众在哪个点发弹幕。"""
    _need_csrf(c)
    pn, rows, page, pages = a.pn, [], {}, 0
    seen = set()
    while True:
        d = _get_data(c, f"{API}/x/v2/dm/recent", {"pn": pn, "ps": a.ps})[0] or {}
        page = d.get("page") or page
        pages += 1
        for r in d.get("result") or []:
            key = r.get("id_str") or r.get("id")
            if key in seen:
                continue
            seen.add(key)
            prog = r.get("progress")
            rows.append(compact({"id": key, "aid": r.get("aid"), "bvid": r.get("bvid"),
                                 "oid": r.get("oid"), "progress": prog,
                                 "progress_str": dur_str(prog), "mode": r.get("mode"),
                                 "state": r.get("state")}))
        total = to_int(page.get("total"))
        batch = d.get("result") or []
        if not a.all or not batch or len(rows) >= a.max_items or pages >= a.max_pages:
            break
        if total and len(rows) >= total:
            break
        pn += 1
    return compact({"page": compact({"pn": a.pn, "ps": a.ps, "total": page.get("total", len(rows))}),
                    "pages_fetched": pages, "count": len(rows), "danmaku": rows,
                    "note": "弹幕正文在弹幕管理页才给，这里只有元信息；正文用 danmaku --cid 拉全量"})


def cmd_creator_earnings(c: BiliClient, a) -> dict:
    """收益总览：收益首页 / 结算预估 / 提现记录 / 权益 / 激励计划资格。

    任一接口未开通只记错误码，不中断整条命令——新号全 0 是正常现象，不是接口故障。
    """
    _need_csrf(c)
    errors = []

    def fetch(label: str, path: str, params: dict | None = None):
        url = path if path.startswith("http") else f"{API}/{path.lstrip('/')}"
        try:
            return _get_data(c, url, params)[0]
        except BiliError as e:
            errors.append({"section": label, "code": e.code, "message": e.message})
            return None

    income = fetch("income", "x/earnings/up/index/income", {"period": a.period})
    judge = fetch("judge_front", "x/earnings/up/index/income/judge_front")
    withdraw = fetch("withdraw", "x/earnings/up/index/income/withdraw")
    equity = fetch("equity", "x/earnings/up/index/equity/info")
    growup = fetch("growup_status", "studio/growup/web/up/status", {"s_locale": "zh_CN"})
    conf = fetch("show_conf", "x/earnings/show_conf") if a.with_conf else None
    out = compact({
        "period": a.period,
        "income": compact(income or {}),
        "judge_front": compact(judge or {}),
        "withdraw": compact(withdraw or {}),
        "equity": compact(equity or {}),
        "growup": compact(growup or {}),
        "config": compact(conf or {}),
        "errors": errors,
    })
    out["note"] = "收益全 0 通常是未结算/未开通，不是接口故障；growup 的 may_apply=False 同理"
    return out


def cmd_creator_tag_recommend(c: BiliClient, a) -> dict:
    """按分区推荐标签（投稿时可直接挂，比手打更贴分区）。"""
    _need_csrf(c)
    raw = _member_data(c, "x/vupre/web/tag/recommend", {"typeid": a.tid})
    # 实测该接口 data 直接是数组（不是 {list: [...]}），两种形态都兼容
    tags = (raw.get("list") if isinstance(raw, dict) else raw) or []
    return compact({"typeid": a.tid, "count": len(tags),
                    "tags": [compact({"tag": t.get("tag"), "checked": t.get("checked")})
                             for t in tags]})


# ---------------------------------------------------------------- 创作中心：其余实测只读接口（2026-12-05 全量收录）

# 灰度开关表：同一份代码在不同账号上界面不一样时，先查这里再怀疑接口
GREY_SCOPES = {
    "data": "x/web/data/v2/grey",
    "account": "x/web/data/account_diagnose/grey",
    "archive": "x/web/data/archive_diagnose/grey",
    "white": "x/vupre/web/archive/white",
    "new": "x/web/index/v2/gray",
    "web": "x/web/white",
}

# 首页与运营位。做成一个命令 + 白名单，避免把十几个低价值路径塞成十几个子命令
CREATOR_HOME = {
    "full": "x/web/index/full",
    "newcomer": "x/web/index/newcomer",
    "tool": "x/web/index/tool",
    "scrolls": "x/web/index/scrolls",
    "notify": "x/web/index/notify",
    "pagetip": "x/web/pagetip/list",
    "feedback": "x/web/feedback/newtags",
    "openscreen": "x/web/openscreen/list",
    "activity": "x/web/activity/index",
    "assistant": "askb/api/session/home_cards",
    "ai-report": "askb/api/report/creative",
    "c-public": "c/data/public/pre",
    "coupon": "c/coupon/web/flow/coupon/tips",
}

# 粉丝勋章四件套：无勋章账号统一回 510002 / null，属权限不属故障
MEDAL_PATHS = {
    "fans": "x/web/medal/fans",
    "rank": "x/web/medal/rank",
    "recent": "x/web/medal/recent",
    "status": "x/web/medal/status",
}


def _maybe_trend(rows):
    """曲线字段若是 [{date_key,total_inc}] 就换成可读日期，否则原样返回。"""
    if isinstance(rows, list) and rows and isinstance(rows[0], dict) and "date_key" in rows[0]:
        return _trend_list(rows)
    return rows


def _creator_ok(c: BiliClient, path: str, params: dict | None = None) -> dict:
    """读 member 域接口；空数据统一成 empty 标记（新号大量接口返回 data:null）。"""
    d = _member_data(c, path, params)
    if not d:
        return {"empty": True, "note": "接口返回 data:null：新号/未开通/该账号无数据，不是故障"}
    return d


def cmd_creator_overview_num(c: BiliClient, a) -> dict:
    """数据中心核心数字卡片：play/fan/like/fav/coin/reply/dm/share 及各自 *_last。"""
    _need_csrf(c)
    d = _member_data(c, "x/web/data/v2/overview/stat/num", {"period": a.period, "tab": a.tab})
    return compact({"period": a.period, "tab": a.tab, "numbers": d,
                    "note": None if d else "该 tab 暂无数据"})


def cmd_creator_overview_graph(c: BiliClient, a) -> dict:
    """账号级曲线：tendency / data_tendency / tendency_rank（type 必传，缺了报 20980）。"""
    _need_csrf(c)
    d = _member_data(c, "x/web/data/v2/overview/stat/graph", {"period": a.period, "type": a.type})
    return compact({"period": a.period, "type": a.type,
                    "tendency": _maybe_trend(d.get("tendency")),
                    "data_tendency": d.get("data_tendency"),
                    "rank": d.get("tendency_rank"),
                    "note": None if d else "该账号暂无曲线数据"})


def cmd_creator_index_stat(c: BiliClient, a) -> dict:
    """累计总数（比 index/stat 更全）：total_click/total_dm/total_reply/total_fans/total_fav/total_like…"""
    _need_csrf(c)
    return compact({"totals": _creator_ok(c, "x/web/data/index/stat")})


def cmd_creator_elec_graph(c: BiliClient, a) -> dict:
    """收益 30 天曲线：[{date_key,total_inc}]（v3 版，typ=0 为默认口径）。"""
    _need_csrf(c)
    d = _member_data(c, "x/web/data/v3/overview/elec/graph", {"period": a.period, "typ": a.typ})
    rows = _trend_list(d.get("list") if isinstance(d, dict) else d)
    return compact({"period": a.period, "typ": a.typ, "days": len(rows), "trend": rows,
                    "note": None if rows else "该账号暂无收益曲线（未开通收益）"})


def cmd_creator_elec_num(c: BiliClient, a) -> dict:
    """收益数字：all_total / month_total / custom_total / month_switch。"""
    _need_csrf(c)
    return compact({"period": a.period,
                    "elec": _creator_ok(c, "x/web/data/v3/overview/elec/num", {"period": a.period})})


def cmd_creator_overview_compare(c: BiliClient, a) -> dict:
    """账号 vs 同类创作者中位数：fans/avs/play/like/new_fans/replydm 及 *_mid。"""
    _need_csrf(c)
    return compact({"period": a.period, "type": a.type,
                    "compare": _creator_ok(c, "x/web/data/v2/overview/compare",
                                           {"period": a.period, "type": a.type})})


def cmd_creator_grey(c: BiliClient, a) -> dict:
    """灰度开关表：某功能「别人有我为什么没有」先查这里；--scope all 一次拉全。"""
    _need_csrf(c)
    names = list(GREY_SCOPES) if a.scope == "all" else [a.scope]
    out = {n: _member_data(c, GREY_SCOPES[n]) for n in names}
    ok = {k: v for k, v in out.items() if v}
    return compact({"scopes": ok,
                    "note": None if ok else "所有灰度接口都返回空（通常意味着该功能对当前账号未开放）"})


def cmd_creator_data_archive(c: BiliClient, a) -> dict:
    """单稿数据面板（aid 维度）：stat 互动数、group 粉丝/路人拆分、play 时长与完播、area 分区。"""
    _need_csrf(c)
    d = _member_data(c, "x/web/data/archive", {"aid": a.aid})
    if not d:
        return {"aid": a.aid, "empty": True, "note": "该稿件暂无数据面板（新稿或不属于本账号）"}
    play = d.get("play") or {}
    return compact({"aid": a.aid, "stat": compact(d.get("stat") or {}),
                    "group": compact(d.get("group") or {}),
                    "play": compact({"avg_duration": play.get("avg_duration"),
                                     "avg_duration_str": dur_str(play.get("avg_duration")),
                                     "duration": play.get("duration"),
                                     "rate": play.get("rate")}),
                    "area": d.get("area")})


def cmd_creator_archive_limit(c: BiliClient, a) -> dict:
    """稿件流量限制状态：limit_state / limit_reason / limit_url（被限流时页面那条提示）。"""
    _need_csrf(c)
    k, v = bvid_or_aid(a.target)
    bvid = v if k == "bvid" else c.view(f"av{v}").get("bvid")
    d = _member_data(c, "x/web/data/archive_diagnose/limit", {"bvid": bvid})
    return compact({"bvid": bvid, "limit_state": d.get("limit_state"),
                    "limit_reason": d.get("limit_reason"), "limit_url": d.get("limit_url"),
                    "note": None if d else "该稿件没有限流记录（或接口未返回）"})


def cmd_creator_archive_view(c: BiliClient, a) -> dict:
    """v3 稿件视图：基础信息 + state / limit_state / limit_reason / pubtime / ctime。"""
    _need_csrf(c)
    if a.bvid:
        params = {"bvid": a.bvid}
    elif a.aid:
        params = {"aid": a.aid}
    else:
        raise BiliError(-400, "需要 --bvid 或 --aid")
    d = _member_data(c, "x/web/data/v3/archive/view", params)
    if not d:
        return {"empty": True, "note": "取不到稿件视图（aid/bvid 不属于本账号或已删除）"}
    return compact({"bvid": d.get("bvid") or a.bvid, "aid": d.get("aid") or a.aid,
                    "title": d.get("title"), "state": d.get("state"),
                    "limit_state": d.get("limit_state"), "limit_reason": d.get("limit_reason"),
                    "pubtime": ts_str(d.get("pubtime")), "ctime": ts_str(d.get("ctime")),
                    "keys": sorted(d.keys())[:40]})


def cmd_creator_stat_latest(c: BiliClient, a) -> dict:
    """稿件结算数据最新快照（多数账号返回 data:null，等结算后才有）。"""
    _need_csrf(c)
    return compact({"latest": _creator_ok(c, "x/web/data/archive/stat/query/latest")})


def cmd_creator_fans_num(c: BiliClient, a) -> dict:
    """粉丝数字卡：follow / follow_last / unfollow / all_fans / all_fans_acc。"""
    _need_csrf(c)
    return compact({"period": a.period,
                    "fans": _creator_ok(c, "x/web/data/v2/fans/stat/num", {"period": a.period})})


def cmd_creator_fans_graph(c: BiliClient, a) -> dict:
    """粉丝曲线（type 必传，实测 all_fans；new_fans 报 5000003）。"""
    _need_csrf(c)
    d = _member_data(c, "x/web/data/v2/fans/stat/graph", {"period": a.period, "type": a.type})
    return compact({"period": a.period, "type": a.type,
                    "tendency": _maybe_trend(d.get("tendency")),
                    "data_tendency": d.get("data_tendency"),
                    "note": None if d else "该账号暂无粉丝曲线"})


def cmd_creator_fans_summary(c: BiliClient, a) -> dict:
    """粉丝概况 + 三个榜单：summary{active,da,dm,co,elec}、rank_list{dynamic_act,video_act,video_play}。"""
    _need_csrf(c)
    d = _member_data(c, "x/web/data/fan")
    if not d:
        return {"empty": True, "note": "该账号暂无粉丝概况（新号）"}
    return compact({"summary": compact(d.get("summary") or {}),
                    "rank_list": compact(d.get("rank_list") or {})})


def cmd_creator_active_trend(c: BiliClient, a) -> dict:
    """粉丝 / 非粉丝的活跃时段，用来定发布时间。"""
    _need_csrf(c)
    d = _member_data(c, "x/web/data/trend")
    return compact({"fan": d.get("fan"), "not_fan": d.get("not_fan"),
                    "note": None if d else "该账号暂无活跃时段数据"})


def cmd_creator_medal(c: BiliClient, a) -> dict:
    """粉丝勋章：fans 粉丝榜 / rank 排行 / recent 近期涨粉 / status 资格。

    无勋章账号会统一回 510002 或 data:null，这是权限不是接口故障，别重试。
    """
    _need_csrf(c)
    try:
        d = _member_data(c, MEDAL_PATHS[a.what], {"pn": a.pn, "ps": a.ps})
        return compact({"what": a.what, "data": d, "note": None if d else "该账号无勋章数据"})
    except BiliError as e:
        return compact({"what": a.what, "code": e.code, "message": e.message,
                        "note": "510002 = up 主没有勋章资格（权限问题），不是接口坏"})


def cmd_creator_manage_summary(c: BiliClient, a) -> dict:
    """稿件列表页统计壳：class{pubed,not_pubed,is_pubing}、apply_count、type[]。"""
    _need_csrf(c)
    d = _member_data(c, "x/web/archives", {"pn": a.pn, "ps": a.ps, "status": a.status})
    return compact({"class": compact(d.get("class") or {}),
                    "apply_count": compact(d.get("apply_count") or {}),
                    "types": d.get("type"),
                    "note": None if d else "该账号暂无稿件统计"})


def cmd_creator_archive_filters(c: BiliClient, a) -> dict:
    """稿件列表筛选项：sort_fields[] 与 play_type。"""
    _need_csrf(c)
    d = _member_data(c, "x/web/archive/list/pre")
    return compact({"sort_fields": d.get("sort_fields"), "play_type": d.get("play_type"),
                    "note": None if d else "接口返回空"})


def cmd_creator_drafts(c: BiliClient, a) -> dict:
    """草稿箱：id / cid / title / cover / mtime / duration（正文默认只给长度）。"""
    _need_csrf(c)
    pn, rows, pages = a.pn, [], 0
    while True:
        d = _member_data(c, "x/vupre/web/draft/list", {"pn": pn, "ps": a.ps})
        pages += 1
        # 实测该接口的 data 有时是 list、有时是 {"list": [...]}，两种都认
        batch = (d.get("list") if isinstance(d, dict) else d) or []
        for it in batch:
            rows.append(compact({"id": it.get("id"), "mid": it.get("mid"), "cid": it.get("cid"),
                                 "title": it.get("title"), "cover": it.get("cover"),
                                 "duration": it.get("duration"),
                                 "duration_str": dur_str(it.get("duration")),
                                 "mtime": ts_str(it.get("mtime")),
                                 "body_len": len(it.get("body") or "")}))
        if (not a.all or not batch or len(batch) < a.ps
                or pages >= a.max_pages or len(rows) >= a.max_items):
            break
        pn += 1
    return compact({"page": compact({"pn": a.pn, "ps": a.ps}), "pages_fetched": pages,
                    "count": len(rows), "drafts": rows,
                    "note": "body 是草稿正文，这里只给长度；要全文用 raw 直连接口"})


def cmd_creator_appeals(c: BiliClient, a) -> dict:
    """申诉列表（无申诉时返回 data:null）。"""
    _need_csrf(c)
    return compact({"appeals": _creator_ok(c, "x/web/appeal/v2/list", {"pn": a.pn, "ps": a.ps})})


def cmd_creator_subtitle_videos(c: BiliClient, a) -> dict:
    """字幕管理用：某稿件下可挂字幕的分P 列表。"""
    _need_csrf(c)
    aid = a.aid or getattr(a, "aid_opt", None)
    if not aid:
        raise BiliError(-400, "creator-subtitle-videos 需要 aid：位置参数或 --aid 二选一")
    d = _member_data(c, "x/web/archive/audio/simple", {"aid": aid})
    first = (d.get("simple_arc_videos") or [{}])[0] or {}
    vids = first.get("videos") or []
    return compact({"aid": aid, "count": len(vids),
                    "videos": [compact({"cid": v.get("cid"), "index": v.get("index"),
                                        "title": v.get("title")}) for v in vids],
                    "page": compact(d.get("page") or {}),
                    "note": None if vids else "该稿件没有可分P 或字幕数据"})


def cmd_creator_adorders(c: BiliClient, a) -> dict:
    """商单列表：satisfy_status、official_declare。"""
    _need_csrf(c)
    d = _member_data(c, "x/vupre/web/archive/adorder/list", {"pn": a.pn, "ps": a.ps})
    def pick(v):
        # 实测这两个字段可能是 int 状态码而不是对象，别直接丢给 compact
        return compact(v) if isinstance(v, dict) else v

    return compact({"list": d.get("list"),
                    "satisfy_status": pick(d.get("satisfy_status")),
                    "official_declare": pick(d.get("official_declare")),
                    "note": None if d else "该账号没有商单"})


def cmd_creator_dm_manage(c: BiliClient, a) -> dict:
    """弹幕管理页数据源（member 域镜像）：带正文 msg 与正常/智能/特殊分类计数。"""
    _need_csrf(c)
    pn, rows, pages, total = a.pn, [], 0, 0
    last = {}
    while True:
        d = _member_data(c, "x/web/danmu/recent", {"pn": pn, "ps": a.ps})
        last = d or last
        pages += 1
        batch = d.get("list") or []
        for it in batch:
            rows.append(compact({"id": it.get("id_str") or it.get("id"), "aid": it.get("aid"),
                                 "bvid": it.get("bvid"), "type": it.get("type"),
                                 "oid": it.get("oid"), "msg": it.get("msg")}))
        total = to_int(d.get("total_items")) or total
        if (not a.all or not batch or len(batch) < a.ps
                or pages >= a.max_pages or len(rows) >= a.max_items):
            break
        if total and len(rows) >= total:
            break
        pn += 1
    return compact({"page": compact({"pn": a.pn, "ps": a.ps, "total": total or len(rows)}),
                    "pages_fetched": pages, "count": len(rows), "danmaku": rows,
                    "normal_count": last.get("normal_count"),
                    "sub_count": last.get("sub_count"),
                    "spec_count": last.get("spec_count")})


def cmd_creator_elec_wallet(c: BiliClient, a) -> dict:
    """充电钱包：wallet{balance}、bpay_account、brokerage_audit。"""
    _need_csrf(c)
    d = _member_data(c, "x/web/elec/balance")
    return compact({"wallet": compact(d.get("wallet") or {}),
                    "bpay_account": compact(d.get("bpay_account") or {}),
                    "brokerage_audit": compact(d.get("brokerage_audit") or {}),
                    "note": None if d else "该账号暂无充电钱包"})


def cmd_creator_elec_plan(c: BiliClient, a) -> dict:
    """充电计划状态：mid / state / reason。"""
    _need_csrf(c)
    d = _member_data(c, "x/web/elec/user")
    return compact({"mid": d.get("mid"), "state": d.get("state"), "reason": d.get("reason"),
                    "note": None if d else "该账号未开通充电计划"})


def cmd_creator_elec_income_center(c: BiliClient, a) -> dict:
    """收益中心入口数据（未开通时 data:null）。"""
    _need_csrf(c)
    return compact({"income_center": _creator_ok(c, "x/web/elec/income_center")})


def cmd_creator_earnings_activity(c: BiliClient, a) -> dict:
    """收益页活动投放位。"""
    _need_csrf(c)
    return compact({"activity": _creator_ok(c, f"{API}/x/earnings/up/index/activity")})


def cmd_creator_growup_banner(c: BiliClient, a) -> dict:
    """激励计划 banner（配合 creator-earnings 的 growup 资格一起看）。"""
    _need_csrf(c)
    return compact({"banner": _creator_ok(c, f"{API}/studio/growup/web/banner/list")})


def cmd_creator_watermark(c: BiliClient, a) -> dict:
    """水印设置：state / type / position（只读，要改走 creator-post）。"""
    _need_csrf(c)
    d = _member_data(c, "x/web/watermark")
    return compact({"state": d.get("state"), "type": d.get("type"),
                    "position": d.get("position"),
                    "note": None if d else "接口返回空"})


def cmd_creator_switch(c: BiliClient, a) -> dict:
    """账号开关集合 + 头像 face（键很多，默认只给键名与布尔/数字类开关）。"""
    _need_csrf(c)
    d = _member_data(c, "x/web/switch")
    if not d:
        return {"empty": True, "note": "接口返回空"}
    return compact({"face": d.get("face"), "keys": sorted(d.keys())[:60],
                    "switches": {k: v for k, v in d.items()
                                 if isinstance(v, (bool, int)) and k != "face"}})


def cmd_creator_set_info(c: BiliClient, a) -> dict:
    """设置项：auto_reply / auto_subtitle / download / mcn。"""
    _need_csrf(c)
    d = _member_data(c, "x/h5/set/info")
    return compact({"auto_reply": d.get("auto_reply"), "auto_subtitle": d.get("auto_subtitle"),
                    "download": d.get("download"), "mcn": d.get("mcn"),
                    "note": None if d else "接口返回空"})


def cmd_creator_protection(c: BiliClient, a) -> dict:
    """创作保护：hot/state（是否开启）与 audit（审核状态/解冻/加入人数）一次查完。"""
    _need_csrf(c)
    state = _member_data(c, "x2/creative/web/creation/protection/hot/state")
    audit = _member_data(c, "x2/creative/web/creation/protection/audit")
    return compact({"state": state.get("state"),
                    "audit_state": audit.get("audit_state"), "unfreeze": audit.get("unfreeze"),
                    "join_num": audit.get("join_num"),
                    "note": None if (state or audit) else "接口返回空（可能未开通创作保护）"})


def cmd_creator_season_used(c: BiliClient, a) -> dict:
    """已被占用的合集位（多数账号 data:null）。"""
    _need_csrf(c)
    return compact({"used": _creator_ok(c, "x2/creative/web/season/used")})


def cmd_creator_home(c: BiliClient, a) -> dict:
    """创作中心首页/运营位杂项（白名单直连，避免十几个低价值子命令）。"""
    _need_csrf(c)
    params = {}
    for kv in getattr(a, "param", None) or []:
        k, _, v = kv.partition("=")
        if k:
            params[k] = v
    d = _member_data(c, CREATOR_HOME[a.what], params or None)
    if not d:
        return {"what": a.what, "empty": True,
                "note": "该运营位当前为空（运营没投内容或该账号不命中灰度）"}
    return compact({"what": a.what, "data": d})


DEFAULT_DAILY_STORE = os.path.join(os.path.expanduser("~"), ".bilibili-skill", "creator_daily.jsonl")


def _daily_date(key: str) -> str:
    """把 survey 的 YYYYMMDD 键转成 YYYY-MM-DD。"""
    key = str(key)
    return f"{key[:4]}-{key[4:6]}-{key[6:]}" if len(key) == 8 and key.isdigit() else key


def _load_daily_store(path: str) -> list:
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict) and row.get("date") and row.get("bvid"):
                rows.append(row)
    return rows


def _daily_key(row: dict) -> tuple:
    return (row.get("date"), row.get("type"), row.get("bvid"))


def cmd_creator_daily(c: BiliClient, a) -> dict:
    """单稿每日增量快照：survey 只给昨天，历史靠本地 JSONL 逐日累积。"""
    _need_csrf(c)
    if a.type not in TREND_TYPES:
        raise BiliError(-400, f"type 只能是 1-8（{TREND_TYPES}）")
    d = c.get_json(f"{MEMBER}/x/web/data/survey", {"type": a.type}, raw_response=True).get("data") or {}
    fetched = []
    for date_key, payload in d.items():
        for it in (payload or {}).get("arc_inc") or []:
            if not it.get("bvid"):
                continue
            fetched.append({
                "date": _daily_date(date_key),
                "type": a.type,
                "bvid": it.get("bvid"),
                "aid": it.get("aid"),
                "title": it.get("title"),
                "incr": it.get("incr") or 0,
            })

    store = os.path.abspath(os.path.expanduser(a.store))
    history = _load_daily_store(store)
    existing = {_daily_key(r) for r in history}
    new_rows = [r for r in fetched if _daily_key(r) not in existing]
    if not a.no_store and new_rows:
        os.makedirs(os.path.dirname(store) or ".", exist_ok=True)
        with open(store, "a", encoding="utf-8") as f:
            for row in new_rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    merged = history + new_rows

    if a.target:
        try:
            k, v = bvid_or_aid(a.target)
        except SystemExit as e:
            raise BiliError(-400, str(e))
        points = [r for r in merged if r.get("type") == a.type and
                  ((k == "bvid" and r.get("bvid") == v) or
                   (k == "aid" and str(r.get("aid")) == str(v)))]
        points.sort(key=lambda r: r.get("date") or "")
        points = points[-max(1, a.days):]
        return compact({"type": a.type, "type_name": TREND_TYPES[a.type], "target": a.target,
                        "count": len(points), "total_inc": sum(r.get("incr") or 0 for r in points),
                        "points": points, "store": store,
                        "store_records": len(merged),
                        "note": "incr 是当日新增，不是累计总播放；历史只能从首次运行后逐日累积，接口不提供过去几十天的单稿序列"})

    if not d:
        return {"type": a.type, "type_name": TREND_TYPES[a.type], "date": None,
                "total_inc": 0, "videos": [], "store": store, "store_records": len(merged),
                "note": "survey 返回空：账号没有稿件或还没有昨日数据"}
    latest = max(d.keys())
    payload = d.get(latest) or {}
    videos = sorted((it for it in (payload.get("arc_inc") or []) if it.get("bvid")),
                    key=lambda it: -(it.get("incr") or 0))[:a.limit]
    return compact({"type": a.type, "type_name": TREND_TYPES[a.type], "date": _daily_date(latest),
                    "total_inc": payload.get("total_inc"), "videos": videos[:a.limit],
                    "store": store, "store_records": len(merged),
                    "note": f"最新快照共 {len(payload.get('arc_inc') or [])} 条稿件；加 bvid 参数可看该稿件的累积曲线"})


def _load_daily_rows(path: str, days: int, type_filter: int | None) -> list[dict]:
    rows = _load_daily_store(os.path.abspath(os.path.expanduser(path)))
    if type_filter:
        rows = [r for r in rows if r.get("type") == type_filter]
    if not rows:
        return []
    latest = max(str(r.get("date") or "") for r in rows)
    if days and latest:
        try:
            cutoff = (datetime.strptime(latest, "%Y-%m-%d") - timedelta(days=max(1, days) - 1)).strftime("%Y-%m-%d")
            rows = [r for r in rows if str(r.get("date") or "") >= cutoff]
        except ValueError:
            pass
    return rows


def _report_html(title, dates, types, totals, daily, top, name, compare=None) -> str:
    """生成离线的创作者报告 HTML：内联 CSS + 纯 div 条形图，不依赖 CDN/JS。"""
    esc = html.escape
    colors = ["#00a1d6", "#fb7299", "#ffb347", "#7bc96f", "#9b8cff", "#ff7f50", "#36cfc9", "#bfbfbf"]
    max_day = max((sum(v.values()) for v in daily.values()), default=1) or 1
    bars = []
    for d in dates:
        total = sum(daily.get(d, {}).values())
        pct = max(1, int(total / max_day * 100)) if total else 1
        bars.append(f'<div class="bar"><b>{esc(d)}</b><span style="width:{pct}%"></span><i>{total:,}</i></div>')
    metric_rows = "".join(
        f"<tr><td>{esc(name(t))}</td><td>{totals.get(t, 0):,}</td></tr>" for t in types)
    top_rows = "".join(
        f"<tr><td>{esc(str(x.get('bvid') or ''))}</td><td>{esc(str(x.get('title') or ''))}</td>"
        f"<td>{esc(name(x.get('type')))}</td><td>{x.get('incr', 0):,}</td></tr>" for x in top)
    compare_html = ""
    if compare:
        rows = []
        for t in sorted(set(totals) | set(compare.get("totals", {}))):
            cur = totals.get(t, 0); prev = compare.get("totals", {}).get(t, 0)
            delta = cur - prev
            pct = f"{delta / prev * 100:+.1f}%" if prev else "—"
            rows.append(f"<tr><td>{esc(name(t))}</td><td>{cur:,}</td><td>{prev:,}</td>"
                        f"<td class=\"{ 'up' if delta >= 0 else 'down' }\">{delta:+,}</td><td>{pct}</td></tr>")
        compare_html = ('<h2>环比</h2><table><thead><tr><th>指标</th><th>本期</th><th>上期</th>'
                        '<th>变化</th><th>幅度</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>")
    legend = "".join(f'<span><i style="background:{colors[i%len(colors)]}"></i>{esc(name(t))}</span>'
                     for i, t in enumerate(types))
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>{esc(title)}</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;margin:0;background:#f6f7f9;color:#222}}
main{{max-width:980px;margin:0 auto;padding:32px 18px}}
h1{{font-size:26px;margin:0 0 8px}} h2{{font-size:18px;margin:28px 0 10px}}
.card{{background:#fff;border-radius:14px;padding:18px;margin:14px 0;box-shadow:0 1px 3px #0001}}
.meta{{color:#666;font-size:13px}} .total{{font-size:32px;font-weight:700;color:#00a1d6}}
.bar{{display:grid;grid-template-columns:100px 1fr 72px;gap:8px;align-items:center;margin:8px 0;font-size:13px}}
.bar span{{display:block;height:14px;background:#00a1d6;border-radius:7px;min-width:4px}}
.bar i{{text-align:right;color:#666;font-style:normal}}
table{{width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden}}
th,td{{padding:9px 12px;border-bottom:1px solid #eee;text-align:left;font-size:13px}}
th{{background:#fafafa;color:#666}} .up{{color:#0a8f4b}} .down{{color:#d4380d}}
.legend span{{margin-right:16px;font-size:12px;color:#666}} .legend i{{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:5px}}
</style></head><body><main>
<h1>{esc(title)}</h1><p class="meta">范围 {esc(dates[0])} 至 {esc(dates[-1])}，共 {len(dates)} 天</p>
<div class="card"><div class="total">{sum(totals.values()):,}</div><div class="meta">总增量</div></div>
<h2>每日增量</h2><div class="card">{''.join(bars)}</div>
<h2>指标汇总</h2><table><thead><tr><th>指标</th><th>增量</th></tr></thead><tbody>{metric_rows}</tbody></table>
{compare_html}
<h2>单稿 Top</h2><table><thead><tr><th>BV</th><th>标题</th><th>指标</th><th>增量</th></tr></thead><tbody>{top_rows}</tbody></table>
<p class="meta">{legend}<br>由 bilibili-skill 本地生成，不额外请求接口。</p>
</main></body></html>"""


def cmd_creator_report(c: BiliClient, a) -> dict:
    """把 creator-daily 的 JSONL 汇总成 Markdown/HTML 周报或月报，可按上一周期做环比。"""
    type_filter = None if a.type == 0 else a.type
    rows = _load_daily_rows(a.store, a.days, type_filter)
    if not rows:
        return {"found": False, "store": os.path.abspath(os.path.expanduser(a.store)),
                "note": "没有历史记录；先跑 creator-daily 逐日累积"}
    dates = sorted({str(r.get("date")) for r in rows})
    types = sorted({to_int(r.get("type")) for r in rows if to_int(r.get("type"))})
    totals = {t: sum(to_int(r.get("incr")) for r in rows if to_int(r.get("type")) == t) for t in types}
    daily = {}
    for r in rows:
        d = str(r.get("date")); t = to_int(r.get("type")); v = to_int(r.get("incr"))
        daily.setdefault(d, {}).setdefault(t, 0)
        daily[d][t] += v
    per_video = {}
    for r in rows:
        key = (to_int(r.get("type")), str(r.get("bvid")))
        if key not in per_video:
            per_video[key] = {"bvid": r.get("bvid"), "title": r.get("title"), "type": key[0], "incr": 0}
        per_video[key]["incr"] += to_int(r.get("incr"))
    top = sorted(per_video.values(), key=lambda x: -x["incr"])[:max(1, a.limit)]
    name = lambda t: TREND_TYPES.get(t, str(t))

    compare = None
    if getattr(a, "compare", False):
        all_rows = _load_daily_rows(a.store, 0, type_filter)
        all_dates = sorted({str(r.get("date")) for r in all_rows})
        try:
            latest = datetime.strptime(all_dates[-1], "%Y-%m-%d")
            days = max(1, a.days)
            cur_start = (latest - timedelta(days=days - 1)).strftime("%Y-%m-%d")
            prev_end = (datetime.strptime(cur_start, "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m-%d")
            prev_start = (datetime.strptime(prev_end, "%Y-%m-%d") - timedelta(days=days - 1)).strftime("%Y-%m-%d")
            prev_rows = [r for r in all_rows if prev_start <= str(r.get("date")) <= prev_end]
            prev_types = sorted({to_int(r.get("type")) for r in prev_rows if to_int(r.get("type"))})
            prev_totals = {t: sum(to_int(r.get("incr")) for r in prev_rows if to_int(r.get("type")) == t) for t in prev_types}
            compare = {"start": prev_start, "end": prev_end, "totals": prev_totals,
                       "days": len({str(r.get("date")) for r in prev_rows})}
        except (ValueError, IndexError):
            compare = None
    lines = ["# B站创作数据报告", "",
             f"- 范围：{dates[0]} 至 {dates[-1]}（{len(dates)} 天）",
             f"- 记录数：{len(rows)}", "", "## 总增量", "",
             "| 指标 | 增量 |", "|---|---:|"]
    lines += [f"| {name(t)} | {totals[t]:,} |" for t in types]
    if compare:
        lines += ["", f"## 环比（{compare['start']} 至 {compare['end']}）", "",
                  "| 指标 | 本期 | 上期 | 变化 | 幅度 |", "|---|---:|---:|---:|---:|"]
        for t in sorted(set(types) | set(compare["totals"])):
            cur, prev = totals.get(t, 0), compare["totals"].get(t, 0)
            delta = cur - prev
            pct = f"{delta / prev * 100:+.1f}%" if prev else "—"
            lines.append(f"| {name(t)} | {cur:,} | {prev:,} | {delta:+,} | {pct} |")
    lines += ["", "## 每日增量", "", "| 日期 | " + " | ".join(name(t) for t in types) + " |",
              "|---|" + "|".join("---:" for _ in types) + "|"]
    for d in dates:
        lines.append(f"| {d} | " + " | ".join(str(daily.get(d, {}).get(t, 0)) for t in types) + " |")
    lines += ["", "## 单稿 Top", "", "| BV | 标题 | 指标 | 增量 |", "|---|---|---|---:|"]
    lines += [f"| {x['bvid']} | {x['title'] or ''} | {name(x['type'])} | {x['incr']:,} |" for x in top]
    markdown = "\n".join(lines) + "\n"
    html_out = _report_html("B站创作数据报告", dates, types, totals, daily, top, name, compare) \
        if (getattr(a, "html", False) or (a.out and a.out.lower().endswith((".html", ".htm")))) else None
    out = compact({"found": True, "store": os.path.abspath(os.path.expanduser(a.store)),
                   "dates": dates, "types": types, "totals": totals, "top": top,
                   "compare": compare, "format": "html" if html_out else "markdown"})
    if a.out:
        target = os.path.abspath(os.path.expanduser(a.out))
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(html_out if html_out else markdown)
        out["out"] = target
    elif html_out:
        out["html"] = html_out
    else:
        out["markdown"] = markdown
    return out


def cmd_creator_rating(c: BiliClient, a) -> dict:
    """电磁力：等级/分数/信用分。每周日下午刷新。"""
    _need_csrf(c)
    d = c.get_json(f"{STUDIO}/v3/rating/info", raw_response=True).get("data") or {}
    return compact({"mid": d.get("mid"), "level": d.get("level"), "score": d.get("score"),
                    "credit": d.get("credit"), "update": ts_str(d.get("update_date")),
                    "note": "若全为 0，通常表示该账号未开通电磁力"})


def cmd_creator_rating_history(c: BiliClient, a) -> dict:
    """电磁力近 8 周历史：type 1 创作力 2 影响力 3 信用分。"""
    _need_csrf(c)
    if a.type not in RATING_TYPES:
        raise BiliError(-400, f"type 只能是 1/2/3（{RATING_TYPES}）")
    try:
        d = c.get_json(f"{STUDIO}/rating/history", {"type": a.type}, raw_response=True).get("data") or {}
    except BiliError as e:
        # 实测 2026-11 该接口路径已 404（两条备选路径也 404），上游文档未跟进，先如实返回
        if str(e.code) == "404" or e.code == 404:
            return {"ok": False, "type": a.type, "type_name": RATING_TYPES[a.type], "code": 404,
                    "note": "电磁力历史接口已下线（/studio/up-rating/rating/history 返回 404），当前只能用 creator-rating 看当期分数"}
        raise
    dates = d.get("date") or []
    scores = d.get("score") or []
    return compact({"type": a.type, "type_name": RATING_TYPES[a.type],
                    "history": [{"date": x, "score": scores[i] if i < len(scores) else None}
                                for i, x in enumerate(dates)]})


def cmd_creator_archives(c: BiliClient, a) -> dict:
    """创作中心的稿件列表（含审核状态、分区）。官方注明该接口字段大多为空，看稿件详情用 video。"""
    _need_csrf(c)
    pn, rows, page, pages_fetched = a.pn, [], {}, 0
    seen = set()
    while True:
        raw = c.get_json(f"{MEMBER}/x2/creative/web/archives/sp", {"pn": pn, "ps": a.ps},
                         raw_response=True).get("data") or {}
        page = raw.get("page") or page
        pages_fetched += 1
        for it in raw.get("arc_audits") or []:
            arc = it.get("Archive") or {}
            if arc.get("aid") in seen:
                continue
            seen.add(arc.get("aid"))
            st = it.get("stat") or {}
            row = compact({"aid": arc.get("aid"), "bvid": arc.get("bvid"), "title": arc.get("title"),
                           "state": arc.get("state"), "state_desc": arc.get("state_desc"),
                           "duration": arc.get("duration"), "typename": it.get("typename"),
                           "play": st.get("view"), "like": st.get("like"), "coin": st.get("coin"),
                           "favorite": st.get("favorite"), "share": st.get("share"),
                           "danmaku": st.get("danmaku"), "reply": st.get("reply"),
                           "dislike": st.get("dislike")})
            if arc.get("ptime"):
                row["ptime"] = ts_str(arc.get("ptime"))
            rows.append(row)
        total = page.get("count") or 0
        if not a.all or not raw.get("arc_audits") or len(rows) >= total:
            break
        if pages_fetched >= 100:
            break
        pn += 1
    return compact({"page": compact({"pn": a.pn, "ps": a.ps, "count": page.get("count", len(rows))}),
                    "pages_fetched": pages_fetched, "count": len(rows), "archives": rows,
                    "note": "该接口官方注明多数字段为空（ptime/ctime 常为 0），发布时间请用 video 命令或 creator-archive 查"})


def cmd_creator_archive(c: BiliClient, a) -> dict:
    """单个稿件的视频基础信息（创作中心视角，含转码/审核状态）。"""
    _need_csrf(c)
    d = c.get_json(f"{MEMBER}/x/web/archive/videos", {"aid": a.aid}, raw_response=True).get("data") or {}
    return compact({"aid": a.aid, "data": d})


def cmd_creator_seasons(c: BiliClient, a) -> dict:
    """合集列表（含小节、小节里的视频 id）。注意：pn/ps 必传，缺了接口直接 -400。"""
    _need_csrf(c)
    params = {"pn": a.pn, "ps": a.ps}
    d = c.get_json(f"{MEMBER}/x2/creative/web/seasons", params, raw_response=True).get("data") or {}
    rows = []
    for s in d.get("seasons") or []:
        sea = s.get("season") or {}
        stat = s.get("seasonStat") or {}
        sections = []
        for sec in (s.get("sections") or {}).get("sections") or []:
            sections.append(compact({"section_id": sec.get("id"), "title": sec.get("title"),
                                     "episodes": sec.get("epCount")}))
        eps = []
        for e in s.get("part_episodes") or []:
            eps.append(compact({"id": e.get("id"), "bvid": e.get("bvid"), "title": e.get("title"),
                                "section_id": e.get("sectionId"), "order": e.get("order")}))
        rows.append(compact({"season_id": sea.get("id"), "title": sea.get("title"), "desc": sea.get("desc"),
                             "cover": sea.get("cover"), "view": stat.get("view"), "ep_num": stat.get("vt"),
                             "sections": sections, "loose_episodes": eps}))
    return compact({"total": d.get("total"), "count": len(rows), "seasons": rows})


def cmd_creator_section(c: BiliClient, a) -> dict:
    """某个小节下的视频明细。注意：参数 id 是小节 ID（不是合集 ID），section 字段恒空。"""
    _need_csrf(c)
    sec_id = getattr(a, "section_id", None) or a.season_id
    d = c.get_json(f"{MEMBER}/x2/creative/web/season/section", {"id": sec_id},
                   raw_response=True).get("data") or {}
    sec = d.get("section") or {}
    eps = []
    for e in d.get("episodes") or []:
        eps.append(compact({"id": e.get("id"), "aid": e.get("aid"), "bvid": e.get("bvid"),
                            "title": e.get("title"), "video_title": e.get("videoTitle"),
                            "order": e.get("order"), "state": e.get("archiveState"),
                            "aid_owner": e.get("aid_owner")}))
    return compact({"section_id": sec_id, "section_title": sec.get("title"),
                    "count": len(eps), "episodes": eps,
                    "note": "接口参数 id 实际是小节 ID（文档写“合集 ID”会误导）；section 字段为空，只能读 episodes"})


def cmd_creator_season_aid(c: BiliClient, a) -> dict:
    """用 aid（或 bvid）反查它属于哪个合集/小节。"""
    _need_csrf(c)
    aid = a.aid
    if isinstance(aid, str) and not aid.isdigit():
        aid = c.view(aid).get("aid")
    d = c.get_json(f"{MEMBER}/x2/creative/web/season/aid", {"id": aid}, raw_response=True).get("data") or {}
    return compact({"aid": aid, "season_id": d.get("id"), "title": d.get("title"),
                    "cover": d.get("cover"), "desc": d.get("desc")})


def cmd_creator_templates(c: BiliClient, a) -> dict:
    """上传模板列表（投稿时可复用上一次的分区/标签/简介）。"""
    _need_csrf(c)
    d = c.get_json(f"{MEMBER}/x/vupre/web/tpls", raw_response=True).get("data")
    if not d:
        return {"templates": None, "note": "该账号暂无上传模板（data 为空数组）"}
    return compact({"templates": d})


def cmd_creator_topics(c: BiliClient, a) -> dict:
    """话题搜索（投稿时挂话题用）。"""
    _need_csrf(c)
    d = c.get_json(f"{MEMBER}/x/vupre/web/topic/search", {"keywords": a.kw, "page_size": a.size},
                   raw_response=True).get("data")
    return compact({"keyword": a.kw, "topics": d})


def cmd_creator_topic_types(c: BiliClient, a) -> dict:
    """查询可挂的话题分类。实测该接口恒返回 20003 数据服务异常，封装但标注不可用。"""
    _need_csrf(c)
    try:
        d = c.get_json(f"{MEMBER}/x/vupre/web/topic/type", {"pn": 1, "ps": 30, "type_id": a.type_id},
                       raw_response=True).get("data")
        return compact({"topic_types": d})
    except BiliError as e:
        if e.code in (20003, "20003"):
            return {"topic_types": None, "ok": False, "code": 20003,
                    "note": "该接口服务端恒报“数据服务异常”（20003），上游文档仍在，但当前不可用"}
        raise


def cmd_creator_tag_check(c: BiliClient, a) -> dict:
    """标签可用性检查（投稿前看标签是否被禁/是否存在）。"""
    _need_csrf(c)
    d = c.get_json(f"{MEMBER}/x/vupre/web/topic/tag/check", {"tag": a.tag},
                   raw_response=True).get("data")
    return compact({"tag": a.tag, "result": d})


def cmd_creator_desc_format(c: BiliClient, a) -> dict:
    """简介格式化信息（含简介长度上限、@ 相关规则），投稿前查一次。"""
    _need_csrf(c)
    d = c.get_json(f"{MEMBER}/x/vupre/web/archive/desc/format",
                   {"typeid": a.tid, "copyright": a.copyright}, raw_response=True).get("data")
    if isinstance(d, dict) and isinstance(d.get("components"), str):
        try:  # components 是 JSON 字符串，解出来更好读
            d["components"] = json.loads(d["components"])
        except Exception:
            pass
    return compact({"tid": a.tid, "copyright": a.copyright, "desc_info": d})


def cmd_creator_tids(c: BiliClient, a) -> dict:
    """新版分区 ID 列表（投稿 payload 里的 human_type2 用它）。"""
    _need_csrf(c)
    d = c.get_json(f"{MEMBER}/x/vupre/web/archive/human/type2/list", raw_response=True).get("data")
    return compact({"tids": d})


# ---- 以下为写操作：默认 dry-run，必须显式加 --yes 才会真的发送

def cmd_creator_season_create(c: BiliClient, a) -> dict:
    """创建合集（POST season/add，表单）。"""
    csrf = _need_csrf(c)
    form = compact({"title": a.title, "desc": a.desc, "cover": a.cover, "csrf": csrf})
    return _write(c, a, "POST", f"{MEMBER}/x2/creative/web/season/add", form=form,
                  note="合集创建不可撤销，标题/封面确认好再提交")


def cmd_creator_season_edit(c: BiliClient, a) -> dict:
    """编辑合集信息（POST season/edit，正文是 {season:{...}, sorts:[]}）。"""
    csrf = _need_csrf(c)
    season = compact({"id": a.season_id, "title": a.title, "desc": a.desc, "cover": a.cover})
    body = {"season": season, "sorts": []}
    return _write(c, a, "POST", f"{MEMBER}/x2/creative/web/season/edit", params={"csrf": csrf}, body=body)


def cmd_creator_season_del(c: BiliClient, a) -> dict:
    """删除合集（不可恢复）。"""
    csrf = _need_csrf(c)
    return _write(c, a, "POST", f"{MEMBER}/x2/creative/web/season/del",
                  form={"id": a.season_id, "csrf": csrf}, note="删合集不可恢复，里面的稿件会散出来")


def _season_of_section(c: BiliClient, section_id: int, season_id=None) -> int:
    """小节改名要带 seasonId：没给就翻合集列表找（最多翻 3 页）。"""
    if season_id:
        return season_id
    for pn in (1, 2, 3):
        d = c.get_json(f"{MEMBER}/x2/creative/web/seasons", {"pn": pn, "ps": 50},
                       raw_response=True).get("data") or {}
        for s in d.get("seasons") or []:
            sea = s.get("season") or {}
            for sec in (s.get("sections") or {}).get("sections") or []:
                if sec.get("id") == section_id:
                    return sea.get("id")
    return None


def cmd_creator_section_edit(c: BiliClient, a) -> dict:
    """编辑合集小节（POST season/section/edit，正文是 {section:{id,seasonId,title,type:1}, sorts:[]}）。"""
    csrf = _need_csrf(c)
    season_id = _season_of_section(c, a.section_id, getattr(a, "season_id", None))
    if not season_id:
        raise BiliError(-400, f"找不到 section {a.section_id} 所属的合集，请用 --season-id 指定")
    body = {"section": {"id": a.section_id, "seasonId": season_id, "title": a.title, "type": 1},
            "sorts": []}
    return _write(c, a, "POST", f"{MEMBER}/x2/creative/web/season/section/edit",
                  params={"csrf": csrf}, body=body)


def cmd_creator_episodes_add(c: BiliClient, a) -> dict:
    """把一个稿件加进指定小节（正文 {sectionId, episodes:[{title,aid,cid,charging_pay}]}）。"""
    csrf = _need_csrf(c)
    k, v = bvid_or_aid(a.aid)
    if k == "aid":
        aid = v
        info = c.view(a.aid)
    else:
        info = c.view(a.aid)
        aid = info.get("aid")
    cid = getattr(a, "cid", None) or ((info.get("pages") or [{}])[0].get("cid"))
    if not cid:
        raise BiliError(-404, "拿不到 cid，无法把稿件加进小节")
    body = {"sectionId": a.section_id,
            "episodes": [{"title": a.title, "aid": aid, "cid": cid, "charging_pay": 0}]}
    return _write(c, a, "POST", f"{MEMBER}/x2/creative/web/season/section/episodes/add",
                  params={"csrf": csrf}, body=body)


def cmd_creator_season_switch(c: BiliClient, a) -> dict:
    """把稿件挂到合集/小节，或不给 season_id 表示从合集移除。"""
    csrf = _need_csrf(c)
    k, v = bvid_or_aid(a.aid)
    if k == "aid":
        aid = v
    else:
        # 刚过审的稿件在公开 view 上可能还取不到 aid，优先走创作中心自己的稿件信息
        d = _member_data(c, "x/web/archive/videos", {"bvid": v})
        aid = (d.get("archive") or {}).get("aid") or c.view(a.aid).get("aid")
        if not aid:
            raise BiliError(-404, f"找不到稿件：{a.aid}")
    # season_id / section_id 传 null 才是"移除"，所以这里不能走 compact（会丢掉 None）
    body = {"aid": aid, "season_id": a.season_id, "section_id": a.section_id, "title": a.title}
    note = ("season_id 传空表示把它从合集里移除" if a.season_id is None
            else "挂到指定合集/小节；刚过审稿件若回 -404，改用 creator-episodes-add")
    return _write(c, a, "POST", f"{MEMBER}/x2/creative/web/season/switch",
                  params={"csrf": csrf}, body=body, note=note)


def cmd_creator_del_dynamic(c: BiliClient, a) -> dict:
    """删除自己的一条动态（不可恢复）。"""
    csrf = _need_csrf(c)
    return _write(c, a, "POST", "https://api.bilibili.com/x/dynamic/feed/operate/remove",
                  params={"csrf": csrf}, body={"dyn_id_str": str(a.dyn_id)},
                  note="删除动态不可恢复")


def cmd_creator_del_article(c: BiliClient, a) -> dict:
    """删除自己的一篇专栏（不可恢复）。"""
    csrf = _need_csrf(c)
    return _write(c, a, "POST", f"{MEMBER}/x/web/article/delete",
                  form={"aid": a.cvid, "csrf": csrf}, note="删除专栏不可恢复")


EDIT_MIN_INTERVAL = 10.0  # 同一稿件连续 edit 实测第 2 次起就回 21540 请求过于频繁
FILENAME_TIP = ("必须填上传 key：结束上传响应里的 key 去掉目录和 .mp4，形如 "
                "n261214tx5u0mfy7g5v0d19kja7o3unc；原文件名/带 .mp4/upos:// 一律回 21015")


def _edit_wait(aid, interval: float = EDIT_MIN_INTERVAL) -> float:
    """同一 aid 的 edit 之间至少隔 interval 秒，避免 21540。时间戳落缓存目录，跨进程有效。"""
    if not aid:
        return 0.0
    path = os.path.join(CACHE_DIR, f"edit-last-{int(aid)}.ts")
    try:
        with open(path, encoding="utf-8") as f:
            last = float((f.read() or "0").strip())
    except (OSError, ValueError):
        last = 0.0
    wait = interval - (time.time() - last)
    if wait > 0:
        time.sleep(min(wait, interval))
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"{time.time():.3f}")
    except OSError:
        pass  # 缓存目录不可写不影响主流程
    return max(wait, 0.0)


def _edit_payload(aid, cid, title, filename, cover, tid, tag, desc="", copyright=1) -> dict:
    """拼 x/vu/web/edit 正文：换封面只需改 cover，其余字段照抄原稿，缺字段会被整份覆盖。"""
    return {
        "aid": int(aid), "videos": [{"filename": filename, "title": title, "desc": "",
                                     "cid": int(cid)}],
        "cover": cover, "cover43": "", "title": title, "copyright": copyright,
        "tid": int(tid), "tag": tag, "desc_format_id": 9999, "desc": desc or "",
        "recreate": -1, "dynamic": "", "interactive": 0, "act_reserve_create": 0,
        "no_disturbance": 0, "no_reprint": 1, "subtitle": {"open": 0, "lan": ""},
        "dolby": 0, "lossless_music": 0, "up_selection_reply": False,
        "up_close_reply": False, "up_close_danmu": False, "web_os": 3,
    }


def _validate_edit_body(body: dict) -> None:
    """就地校验 edit 正文：filename 缺失/形态不对时立刻报清楚，别等裸 21015。"""
    vids = body.get("videos")
    if not isinstance(vids, list) or not vids:
        raise BiliError(-400, "编辑正文缺 videos[]：只改封面也要带 videos[]（filename/cid/title），否则必回 21015")
    for i, v in enumerate(vids, 1):
        if not isinstance(v, dict):
            raise BiliError(-400, f"videos[{i}] 必须是对象")
        fn = str(v.get("filename") or "").strip()
        if not fn:
            raise BiliError(-400, f"videos[{i}].filename 为空：{FILENAME_TIP}")
        if fn.startswith("upos://") or "/" in fn or fn.lower().endswith(".mp4"):
            raise BiliError(-400, f"videos[{i}].filename 形态不对：{FILENAME_TIP}（当前={fn}）")


def cmd_creator_cover(c: BiliClient, a) -> dict:
    """上传封面，返回可填进投稿 payload 的 cover URL；带 --apply <aid|bvid> 时顺手写回已发布稿件。"""
    csrf = _need_csrf(c)
    if not os.path.exists(a.image):
        raise BiliError(-404, f"图片不存在：{a.image}")
    if getattr(a, "apply", None):
        # 缺参数先报，别等图传完了才发现写不回去（cover/up 是写操作，传了就是垃圾文件）
        missing = [name for name, val in (("--filename", getattr(a, "filename", None)),
                                          ("--tid", getattr(a, "tid", None)),
                                          ("--tag", getattr(a, "tag", None))) if not val]
        if missing:
            raise BiliError(-400, "带 --apply 时还缺：" + "、".join(missing) +
                            "。filename 是原投稿的上传 key（creator-upload --no-submit 会回显 upload_key），"
                            "tid/tag 必须照抄原稿，否则这次 edit 会覆盖掉原标题/分区/标签")
        if not a.yes:
            return {"dry_run": True, "step1": {"method": "POST", "url": f"{MEMBER}/x/vu/web/cover/up",
                                               "form": {"csrf": "***(已自动带上)", "cover": "***(base64 图片)"}},
                    "step2": {"method": "POST", "url": f"{MEMBER}/x/vu/web/edit",
                              "json": {"aid": "(按 --apply 反查)", "videos[].filename": getattr(a, "filename", None),
                                       "cover": "***(上一步返回的 URL)", "title": "(自动取现稿)",
                                       "tid": getattr(a, "tid", None), "tag": getattr(a, "tag", None)},
                              "note": "封面不会立刻生效，公开页约 1–2 分钟后才换图，别重复提交"},
                    "hint": "确认后加 --yes：先传封面再写回稿件"}
    if not a.yes:
        return {"dry_run": True, "method": "POST", "url": f"{MEMBER}/x/vu/web/cover/up",
                "form": {"csrf": "***(已自动带上)", "cover": "***(base64 图片)"},
                "hint": "确认后加 --yes 上传"}
    with open(a.image, "rb") as f:
        data = f.read()
    ext = os.path.splitext(a.image)[1].lower()
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".webp": "image/webp", ".gif": "image/gif"}.get(ext, "image/jpeg")
    # 实测必须带 data URI 前缀；纯 base64 会 -400（2026-11 验证）
    cover_val = f"data:{mime};base64," + base64.b64encode(data).decode()
    ts = str(int(time.time() * 1000))
    r = c.request("POST", f"{MEMBER}/x/vu/web/cover/up", params={"ts": ts},
                  data={"csrf": csrf, "cover": cover_val},
                  headers={"Content-Type": "application/x-www-form-urlencoded"})
    d = r.get("data") or {}
    cover_url = d.get("url")
    if not getattr(a, "apply", None):
        return compact({"ok": True, "cover": cover_url})
    if not cover_url:
        raise BiliError(-500, f"封面上传没返回 url，无法写回稿件：{r}")
    # --apply：先按 bvid/aid 拿到现稿的 aid/cid/title，再拼 edit 正文
    k, v = bvid_or_aid(str(a.apply))
    cur = _member_data(c, "x/web/archive/videos", {"bvid": v} if k == "bvid" else {"aid": v})
    arc = cur.get("archive") or {}
    vids = cur.get("videos") or []
    if not arc.get("aid") or not vids:
        raise BiliError(-404, f"取不到稿件信息：{a.apply}（换封面只对已过审稿件有效）")
    cid = getattr(a, "cid", None) or vids[0].get("cid")
    body = _edit_payload(aid=arc["aid"], cid=cid, title=getattr(a, "title", None) or arc.get("title") or "",
                         filename=a.filename, cover=cover_url, tid=a.tid, tag=a.tag,
                         desc=getattr(a, "desc", "") or "",
                         copyright=getattr(a, "copyright", 1) or 1)
    _validate_edit_body(body)
    body["csrf"] = csrf
    _edit_wait(arc["aid"])
    out = _write(c, a, "POST", f"{MEMBER}/x/vu/web/edit",
                 params={"csrf": csrf, "ts": int(time.time() * 1000)}, body=body,
                 note="换封面会整份覆盖稿件信息，title/tid/tag/desc 均按原稿重写")
    if isinstance(out, dict):
        out["cover_url"] = cover_url
        out["aid"] = arc["aid"]
        out["note"] = "封面已提交；公开页 cover 约 1–2 分钟后才换成新图，期间不要重复提交（会回 21540）"
    return out


def cmd_creator_post(c: BiliClient, a) -> dict:
    """任意创作中心写接口的透传口（文档里 38 个接口里没单独封装的都走这里）。"""
    csrf = _need_csrf(c)
    params = {}
    for kv in a.param or []:
        if "=" not in kv:
            raise SystemExit(f"--param 需要 k=v：{kv}")
        k, v = kv.split("=", 1)
        params[k] = v
    params["csrf"] = csrf
    body = None
    if a.json:
        # 正文既可以直接给 JSON 字符串，也可以 @文件路径（长 payload 建议走文件）
        if a.json.startswith("@"):
            with open(a.json[1:], encoding="utf-8") as f:
                body = json.load(f)
        else:
            body = json.loads(a.json)
    form = None
    if a.form:
        form = {}
        for kv in a.form:
            k, v = kv.split("=", 1)
            form[k] = v
        form["csrf"] = csrf
    return _write(c, a, a.method.upper(), a.url, params=params, body=body, form=form)


def cmd_creator_submit(c: BiliClient, a) -> dict:
    """按官方 JSON 直接投递稿件（add/v3），正文从文件读，适合分P/复杂字段。"""
    csrf = _need_csrf(c)
    if not os.path.exists(a.json_file):
        raise BiliError(-404, f"文件不存在：{a.json_file}")
    with open(a.json_file, encoding="utf-8") as f:
        body = json.load(f)
    body.setdefault("csrf", csrf)
    return _write(c, a, "POST", f"{MEMBER}/x/vu/web/add/v3",
                  params={"ts": int(time.time() * 1000), "csrf": csrf}, body=body,
                  note="投稿会占用一个稿件位，标题/分区/标签务必确认")


def cmd_creator_edit(c: BiliClient, a) -> dict:
    """编辑已有稿件（x/vu/web/edit），正文从文件读，字段必须与原稿一致否则会被打回。"""
    csrf = _need_csrf(c)
    if not os.path.exists(a.json_file):
        raise BiliError(-404, f"文件不存在：{a.json_file}")
    with open(a.json_file, encoding="utf-8") as f:
        body = json.load(f)
    _validate_edit_body(body)
    body.setdefault("csrf", csrf)
    if a.yes:
        _edit_wait(body.get("aid"))  # 同一稿件连打会回 21540，先等满 10s
    return _write(c, a, "POST", f"{MEMBER}/x/vu/web/edit",
                  params={"csrf": csrf, "ts": int(time.time() * 1000)}, body=body,
                  note="改稿会覆盖原稿信息；同一稿件 edit 之间至少隔 10 秒，否则 21540")


def cmd_creator_upload(c: BiliClient, a) -> dict:
    """完整投稿链路：可选传封面 → 预上传 → 上传元数据 → 分片 PUT → 结束上传 → add/v3 投递。

    2026-12-14 已用真实账号完整投递成功一次（单 P、720×1568、13.9MB），关键差异见 references/creator.md：
    分片可能没有 ETag 响应头（退化为 MD5）、结束上传只认 POST、`videos[].filename` 必须是上传 key 去掉 `.mp4`。
    加 --no-submit 只上传文件、不投递，可用来验证前 4 步并拿到 upload_key。
    """
    csrf = _need_csrf(c)
    if not os.path.exists(a.file):
        raise BiliError(-404, f"文件不存在：{a.file}")
    size = os.path.getsize(a.file)
    name = os.path.basename(a.file)
    if not a.yes:
        return {"dry_run": True, "file": name, "size": size,
                "url_chain": [f"{MEMBER}/preupload", "upos 元数据/分片/结束", f"{MEMBER}/x/vu/web/add/v3"],
                "hint": "确认后加 --yes；不想直接投稿就再加 --no-submit"}
    cover = a.cover_url
    if a.cover:
        cover_url = cmd_creator_cover(c, type("A", (), {**vars(a), "image": a.cover, "yes": True}))
        cover = cover_url.get("cover") or cover
    # 1) 预上传：拿到 endpoint / upos_uri / auth / biz_id / chunk_size
    #    buvid 必须带上（buvid3），真实网页端也会带，否则部分账号会被判异常
    try:
        buvid3 = c.s.cookies.get("buvid3", domain=".bilibili.com") or ""
    except Exception:
        buvid3 = ""
    pre_params = {"name": name, "r": "upos", "profile": "ugcfx/bup",
                  "size": size, "ssl": 0, "version": "2.14.0.0",
                  "build": "2140000", "webVersion": "2.13.0"}
    if buvid3:
        pre_params["buvid"] = buvid3
    pre = c.get_json(f"{MEMBER}/preupload", pre_params, raw_response=True)
    auth, endpoint = pre.get("auth"), pre.get("endpoint")
    upos_uri, biz_id, chunk_size = pre.get("upos_uri"), pre.get("biz_id"), int(pre.get("chunk_size") or 0)
    if not (auth and endpoint and upos_uri and biz_id and chunk_size):
        raise BiliError(-500, f"预上传返回不完整：{pre}")
    if getattr(a, "probe", False):
        # 只验证第一段：preupload 是否给全 endpoint/upos_uri/auth/chunk_size，不传任何字节
        return compact({"ok": True, "probe": True, "endpoint": endpoint, "upos_uri": upos_uri,
                        "biz_id": biz_id, "chunk_size": chunk_size, "size": size,
                        "note": "已拿到预上传参数，未上传任何分片"})
    base = "https:" + endpoint + "/" + str(upos_uri).replace("upos://", "")
    upos_h = {"X-Upos-Auth": auth}
    # 2) 上传元数据，拿 upload_id
    meta = c.request("POST", base, params={"uploads": "", "output": "json", "profile": "ugcfx/bup",
                                           "filesize": size, "partsize": chunk_size, "biz_id": biz_id},
                     headers=upos_h)
    upload_id = meta.get("upload_id")
    if not upload_id:
        raise BiliError(-500, f"上传元数据失败：{meta}")
    # 3) 分片 PUT：partNumber 从 1 开始、chunk 从 0 开始，eTag 从响应头取
    total_chunks = (size + chunk_size - 1) // chunk_size
    parts, sent = [], 0
    with open(a.file, "rb") as f:
        for i in range(total_chunks):
            blob = f.read(chunk_size)
            r = c.request("PUT", base, params={"partNumber": i + 1, "uploadId": upload_id,
                                               "chunk": i, "chunks": total_chunks,
                                               "size": len(blob), "start": sent,
                                               "end": sent + len(blob), "total": size},
                          data=blob, headers={**upos_h, "Content-Type": "application/octet-stream"},
                          raw=True, want_response=True)
            etag = (r.headers.get("ETag") or "").strip('"')
            if not etag:
                # 新版 upos 网关只回 MULTIPART_PUT_SUCCESS 正文、不带 ETag 响应头，
                # 此时退化为分片 MD5（服务端在结束上传时不校验该字段内容）
                etag = hashlib.md5(blob).hexdigest()
            parts.append({"partNumber": i + 1, "eTag": etag})
            sent += len(blob)
            if c.verbose:
                sys.stderr.write(f"[upload] {i + 1}/{total_chunks} {sent}/{size}\n")
    # 4) 结束上传：新版 upos 网关只认 POST（PUT 一律回 InvalidArgument）
    fin = c.request("POST", base, params={"output": "json", "name": name, "profile": "ugcfx/bup",
                                          "uploadId": upload_id, "biz_id": biz_id},
                    json_body={"parts": parts}, headers=upos_h)
    if fin.get("OK") != 1:
        raise BiliError(-500, f"结束上传失败：{fin}")
    # 结束上传返回的 key 形如 /ugcfx/bup/n2612...mp4，投递要的 filename 是「去掉目录和 .mp4」的纯 key
    upload_key = (fin.get("key") or "").lstrip("/").rsplit(".", 1)[0] or os.path.splitext(name)[0]
    if a.no_submit:
        return compact({"ok": True, "uploaded": True, "biz_id": biz_id, "size": size,
                        "upload_key": upload_key, "cover": cover,
                        "note": "已上传但未投递（--no-submit）；upload_key 记下来，改稿/换封面时要当 videos[].filename"})
    # 5) 投递稿件：filename 必须是「上传 key 去掉 .mp4」，其余写法（原文件名/带扩展名/upos://）一律 21015
    payload = compact({
        "videos": [{"filename": upload_key, "title": a.title, "desc": "",
                    "cid": int(biz_id)}],
        "cover": cover, "cover43": "", "title": a.title, "copyright": a.copyright,
        "tid": a.tid, "tag": a.tag, "desc_format_id": 9999, "desc": a.desc or "",
        "recreate": -1, "dynamic": a.dynamic or "", "interactive": 0, "act_reserve_create": 0,
        "no_disturbance": 1 if a.push_dynamic else 0, "no_reprint": 1,
        "subtitle": {"open": 0, "lan": ""}, "dolby": 0, "lossless_music": 0,
        "up_selection_reply": False, "up_close_reply": False, "up_close_danmu": False,
        "web_os": 3, "csrf": csrf,
    })
    body = c.request("POST", f"{MEMBER}/x/vu/web/add/v3",
                     params={"ts": int(time.time() * 1000), "csrf": csrf}, json_body=payload)
    return compact({"ok": True, "uploaded": True, "biz_id": biz_id,
                    "aid": (body.get("data") or {}).get("aid"),
                    "bvid": (body.get("data") or {}).get("bvid"),
                    "cover": cover})


# ---------------------------------------------------------------- 登录态（导入 / 扫码）

def _nav_info(c: BiliClient) -> dict:
    """读 nav 接口拿当前登录态；没登录时接口会返回 -101，这里吞掉异常只报状态。"""
    try:
        d = c.get_json(f"{API}/x/web-interface/nav", raw_response=True).get("data") or {}
    except BiliError as e:
        if e.code != -101:
            raise
        return {"is_login": False}
    vip = d.get("vipStatus") or d.get("vipType")
    return compact({
        "is_login": bool(d.get("isLogin")),
        "mid": d.get("mid"), "uname": d.get("uname"),
        "level": (d.get("level_info") or {}).get("current_level"),
        "vip": bool(vip),
    })


def _render_qr(data: str, path: str) -> str | None:
    """把登录链接画成二维码 PNG。优先 segno（纯 Python，无依赖），退回 qrcode+PIL。"""
    try:
        import segno
        segno.make(data, error="m").save(path, scale=8, border=3)
        return "segno"
    except Exception:
        pass
    try:
        import qrcode
        qrcode.make(data).save(path)
        return "qrcode"
    except Exception:
        return None


def _poll_qr(c: BiliClient, key: str, timeout: int) -> dict:
    """轮询扫码结果：0=成功 86101=未扫码 86090=已扫码待确认 86038=已过期。"""
    deadline = time.time() + max(30, timeout)
    last_code = None
    while time.time() < deadline:
        try:
            body = c.get_json(QR_POLL, {"qrcode_key": key}, raw_response=True)
        except BiliError as e:
            return {"status": "error", "code": e.code, "message": e.message}
        d = body.get("data") or {}
        code = d.get("code")
        if code == 0:
            # 扫码成功后 Set-Cookie 已经进会话，挑 bilibili 域的写盘
            ck = {x.name: x.value for x in c.s.cookies if "bilibili" in (x.domain or "")}
            if not ck.get("SESSDATA"):
                return {"status": "error", "message": "扫码成功但没拿到 SESSDATA，可稍后重试 login-qr"}
            target = save_cookies(ck, DEFAULT_COOKIE_PATH)
            return compact({"status": "success", "saved_to": target, "cookie_names": sorted(ck),
                            **_nav_info(c)})
        if code == 86038:
            return {"status": "expired", "hint": "二维码已过期，重新执行 login-qr 生成新的"}
        last_code = code
        time.sleep(2)
    return compact({"status": "timeout", "last_code": last_code,
                    "hint": "仍未确认；确认后再用 --poll <qrcode_key> 查结果"})


def cmd_login_import(c: BiliClient, a) -> dict:
    """导入账号文件：PiliPlus 导出 JSON、浏览器 cookie JSON、cookies.txt、k=v 串都能吃。"""
    path = a.path
    if not os.path.exists(path):
        raise BiliError(-404, f"文件不存在：{path}")
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    accounts = parse_accounts(raw)
    if not accounts:
        raise BiliError(-400, "没解析出 cookie：请确认是 PiliPlus/浏览器导出的登录态文件")
    chosen = accounts[0]
    if a.mid:
        hit = [x for x in accounts if str(x["mid"]) == str(a.mid)]
        if not hit:
            raise BiliError(-400, f"文件里没有 mid={a.mid} 的账号；可选：{[x['mid'] for x in accounts]}")
        chosen = hit[0]
    ck = chosen["cookies"]
    if not ck.get("SESSDATA"):
        raise BiliError(-400, "缺少 SESSDATA，这不是有效的登录态")
    target = save_cookies(ck, a.cookie_file or DEFAULT_COOKIE_PATH)
    profile_target = None
    if getattr(a, "profile", None):
        profile_target = save_cookies(ck, _profile_path(a.profile))
    # 落盘后立刻用这份 cookie 验证一次，避免"看起来导入成功其实已过期"
    c.s.cookies.clear()
    c.apply_cookies(ck)
    if not ck.get("buvid3"):
        c._ensure_buvid()
    return compact({
        "saved_to": target,
        "profile_saved_to": profile_target,
        "accounts_in_file": len(accounts),
        "selected_mid": chosen["mid"],
        "cookie_names": sorted(ck),
        **_nav_info(c),
    })


def cmd_login_status(c: BiliClient, a) -> dict:
    path = a.cookie_file or DEFAULT_COOKIE_PATH
    return compact({**_nav_info(c), "cookie_file": path,
                    "cookie_file_exists": os.path.exists(path),
                    "cookie_count": len({x.name for x in c.s.cookies})})


def cmd_login_clear(c: BiliClient, a) -> dict:
    path = a.cookie_file or DEFAULT_COOKIE_PATH
    removed = False
    if os.path.exists(path):
        os.remove(path)
        removed = True
    return {"removed": removed, "path": path}


def _profile_path(name: str) -> str:
    """账号别名只允许字母数字._-，避免路径穿越；统一存到 ~/.bilibili-skill/accounts。"""
    clean = re.sub(r"[^0-9A-Za-z._-]+", "-", (name or "").strip()).strip(".-")
    if not clean:
        raise BiliError(-400, "账号别名不能为空，只能使用字母/数字/._-")
    return os.path.join(ACCOUNT_DIR, clean + ".txt")


def _profile_files() -> list[dict]:
    rows = []
    if not os.path.isdir(ACCOUNT_DIR):
        return rows
    for name in sorted(os.listdir(ACCOUNT_DIR)):
        path = os.path.join(ACCOUNT_DIR, name)
        if not os.path.isfile(path) or not name.endswith(".txt"):
            continue
        try:
            with open(path, encoding="utf-8") as f:
                accounts = parse_accounts(f.read())
            ck = accounts[0]["cookies"] if accounts else {}
            rows.append({"name": name[:-4], "path": path, "mid": accounts[0].get("mid") if accounts else None,
                         "cookie_names": sorted(ck), "has_sessdata": bool(ck.get("SESSDATA")),
                         "mtime": int(os.path.getmtime(path))})
        except Exception:
            rows.append({"name": name[:-4], "path": path, "error": "无法解析"})
    return rows


def cmd_login_list(c: BiliClient, a) -> dict:
    """列出本地账号档案，不打印任何 Cookie 值。"""
    rows = _profile_files()
    default = os.path.abspath(DEFAULT_COOKIE_PATH)
    return {"account_dir": ACCOUNT_DIR, "count": len(rows),
            "accounts": [{**x, "is_default": os.path.abspath(x["path"]) == default} for x in rows]}


def cmd_login_use(c: BiliClient, a) -> dict:
    """把某个账号档案切到默认登录态；不加 --yes 只返回将要做的事。"""
    path = _profile_path(a.name)
    if not os.path.exists(path):
        raise BiliError(-404, f"账号档案不存在：{a.name}")
    with open(path, encoding="utf-8") as f:
        accounts = parse_accounts(f.read())
    if not accounts or not accounts[0]["cookies"].get("SESSDATA"):
        raise BiliError(-400, f"账号档案没有有效 SESSDATA：{a.name}")
    target = a.cookie_file or DEFAULT_COOKIE_PATH
    plan = compact({"name": a.name, "source": path, "target": target,
                    "mid": accounts[0].get("mid"), "cookie_names": sorted(accounts[0]["cookies"])})
    if not a.yes:
        plan.update({"dry_run": True, "note": "加 --yes 才会覆盖目标登录态文件"})
        return plan
    save_cookies(accounts[0]["cookies"], target)
    plan.update({"switched": True})
    return plan


def cmd_login_remove(c: BiliClient, a) -> dict:
    """删除一个账号档案；必须 --yes。"""
    path = _profile_path(a.name)
    if not os.path.exists(path):
        raise BiliError(-404, f"账号档案不存在：{a.name}")
    if not a.yes:
        return {"name": a.name, "path": path, "dry_run": True, "note": "加 --yes 才会删除档案"}
    os.remove(path)
    return {"name": a.name, "path": path, "removed": True}


def cmd_login_qr(c: BiliClient, a) -> dict:
    """扫码登录。两种用法：1) 不带 --poll 生成二维码；2) 带 --poll <key> 轮询扫码结果。"""
    if a.poll:
        return _poll_qr(c, a.poll, a.poll_timeout)
    body = c.get_json(QR_GENERATE, raw_response=True)
    d = body.get("data") or {}
    url, key = d.get("url"), d.get("qrcode_key")
    if not url or not key:
        raise BiliError(-500, "二维码生成失败（接口未返回 url/qrcode_key）")
    png = a.png or os.path.join(CACHE_DIR, "bili_login_qr.png")
    os.makedirs(os.path.dirname(os.path.abspath(png)), exist_ok=True)
    renderer = _render_qr(url, png)
    out = compact({
        "qrcode_key": key,
        "login_url": url,
        "qr_png": png if renderer else None,
        "renderer": renderer,
        "hint": "手机 B 站 App 扫码并确认；随后用 --poll <qrcode_key> 取结果"
                + ("" if renderer else "；未装 segno/qrcode，二维码图片生成失败，可先 pip install segno"),
    })
    if a.wait:
        out["login"] = _poll_qr(c, key, a.poll_timeout)
    return out


# ---------------------------------------------------------------- 第四批：剩余公开 GET 接口
# 这批命令的共同点是“只发 GET、不写数据、不产生费用”。字段尽量保留原样，
# 只把列表类结果裁到高频字段，避免一次输出几十 KB 的原始 JSON。

def _get_data(c: BiliClient, url: str, params: dict | None = None, wbi: bool = False):
    """取 data / result 字段；同时返回原始 body，方便 --raw 时原样附带。"""
    body = c.get_json(url, params, wbi=wbi, raw_response=True)
    data = body.get("data")
    if data is None:
        data = body.get("result")
    return data, body


def _list_out(items, fn, label="items", limit=None) -> dict:
    rows = [fn(x) for x in (items or [])]
    if limit:
        rows = rows[:limit]
    return {"count": len(rows), label: rows}


def norm_article_item(x: dict) -> dict:
    """专栏/文集条目：标题、作者、阅读/点赞/收藏、发布时间、链接。"""
    author = x.get("author") or {}
    stats = x.get("stats") or {}
    cvid = x.get("id") or x.get("cvid")
    return compact({
        "cvid": cvid, "title": clean_html(x.get("title")),
        "summary": clean_html(x.get("summary")),
        "cover": x.get("banner_url") or x.get("image_url"),
        "mid": author.get("mid") or x.get("mid"),
        "author": author.get("name") or x.get("author_name"),
        "view": stats.get("view") or x.get("view"),
        "like": stats.get("like") or x.get("like"),
        "favorite": stats.get("favorite") or x.get("favorite"),
        "pub_time": x.get("publish_time") or x.get("ctime"),
        "pub_time_str": ts_str(x.get("publish_time") or x.get("ctime")),
        "url": f"https://www.bilibili.com/read/cv{cvid}" if cvid else None,
    })


def norm_live_status_item(x: dict) -> dict:
    """直播间状态：房间号、主播、标题、分区、在线人数、开播状态。"""
    status = x.get("live_status")
    return compact({
        "room_id": x.get("room_id"), "short_id": x.get("short_id"),
        "uid": x.get("uid"), "title": x.get("title"),
        "area": x.get("area_name"), "area_id": x.get("area_v2_id") or x.get("area"),
        "parent_area": x.get("area_v2_parent_name"),
        "online": x.get("online"), "live_status": status,
        "live_status_text": {0: "未开播", 1: "直播中", 2: "轮播中"}.get(status),
        "live_time": x.get("live_time"), "live_time_str": ts_str(x.get("live_time")) if x.get("live_time") else None,
        "url": f"https://live.bilibili.com/{x.get('room_id')}" if x.get("room_id") else None,
    })


def cmd_video_detail(c: BiliClient, a) -> dict:
    """视频超详情：视频本体 + UP 名片 + TAG + 热评 + 相关推荐，一次拿全。"""
    data, body = _get_data(c, f"{API}/x/web-interface/view/detail",
                           {**vid_param(a.id), "need_elec": 1})
    view = data.get("View") or {}
    out = norm_video(view)
    card = (data.get("Card") or {}).get("card") or {}
    if card:
        out["up"] = compact({
            "mid": card.get("mid"), "name": card.get("name"), "face": card.get("face"),
            "sign": card.get("sign"), "fans": card.get("fans"),
            "level": (card.get("level_info") or {}).get("current_level"),
        })
    tags = [compact({"tag_id": t.get("tag_id"), "name": t.get("tag_name")})
            for t in (data.get("Tags") or [])]
    replies = ((data.get("Reply") or {}).get("replies")) or []
    out["tags"] = tags
    out["hot_replies"] = [norm_comment(r) for r in replies[:5]]
    out["related"] = [slim_item(x) for x in (data.get("Related") or [])[:10]]
    if a.raw:
        out["raw"] = data
    return out


def cmd_video_desc(c: BiliClient, a) -> dict:
    data, body = _get_data(c, f"{API}/x/web-interface/archive/desc", vid_param(a.id))
    desc = data.get("desc") if isinstance(data, dict) else data
    out = {"desc": desc or ""}
    if a.raw:
        out["raw"] = body.get("data")
    return out


def cmd_video_shot(c: BiliClient, a) -> dict:
    params = vid_param(a.id)
    cid = a.cid
    if not cid:
        pages = c.view(a.id).get("pages") or []
        if not pages:
            raise BiliError(-404, "拿不到 cid：视频可能不存在")
        cid = pages[0].get("cid")
    params.update({"cid": cid, "index": a.index})
    data, body = _get_data(c, f"{API}/x/player/videoshot", params)
    d = data or {}
    images = d.get("image") or []
    out = compact({
        "cid": cid, "count": len(images), "images": images,
        "pvdata": d.get("pvdata"), "index": d.get("index"),
        "grid": [d.get("img_x_len"), d.get("img_y_len"), d.get("img_x_size"), d.get("img_y_size")],
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_recommend_feed(c: BiliClient, a) -> dict:
    """首页推荐流；WBI 接口，未登录也能拿到通用推荐。"""
    data, body = _get_data(c, f"{API}/x/web-interface/wbi/index/top/feed/rcmd",
                           {"ps": a.ps, "fresh_idx": a.fresh_idx, "fresh_type": 4,
                            "web_location": 1430650}, wbi=True)
    d = data or {}
    items = []
    for x in (d.get("item") or [])[:a.ps]:
        owner = x.get("owner") or {}
        stat = x.get("stat") or {}
        items.append(compact({
            "bvid": x.get("bvid"), "aid": x.get("id"), "goto": x.get("goto"),
            "title": clean_html(x.get("title")), "cover": x.get("pic"),
            "up": owner.get("name"), "mid": owner.get("mid"),
            "duration": x.get("duration") or x.get("duraion"),
            "view": stat.get("view"), "like": stat.get("like"),
            "pub_time": x.get("pubdate"), "pub_time_str": ts_str(x.get("pubdate")),
            "url": f"https://www.bilibili.com/video/{x.get('bvid')}" if x.get("bvid") else None,
        }))
    out = {"count": len(items), "items": items}
    if a.raw:
        out["raw"] = d
    return out


def cmd_rec_archives(c: BiliClient, a) -> dict:
    """按关键词在某个 UP 的稿件里找视频，低风控，适合替代容易 412 的投稿列表。"""
    data, body = _get_data(c, f"{API}/x/series/recArchivesByKeywords",
                           {"mid": a.mid, "keywords": a.keywords or "", "pn": a.pn,
                            "ps": a.ps, "orderby": a.order})
    d = data or {}
    items = [slim_item(x) for x in (d.get("archives") or [])]
    out = compact({"mid": a.mid, "page": d.get("page"), "count": len(items), "archives": items})
    if a.raw:
        out["raw"] = d
    return out


def cmd_comment_count(c: BiliClient, a) -> dict:
    oid = _resolve_aid(c, a.id) if a.id else a.oid
    if not oid:
        raise BiliError(-400, "需要视频 id，或用 --oid 指定评论区目标 id")
    data, body = _get_data(c, f"{API}/x/v2/reply/count", {"type": a.type, "oid": oid})
    out = {"oid": oid, "type": a.type, "count": (data or {}).get("count")}
    if a.raw:
        out["raw"] = data
    return out


def cmd_search_suggest(c: BiliClient, a) -> dict:
    body = c.get_json("https://s.search.bilibili.com/main/suggest",
                      {"term": a.keyword, "main_ver": "v1", "suggest_type": "accurate"},
                      raw_response=True)
    tags = (((body.get("result") or {}).get("tag")) or [])
    items = [compact({"value": clean_html(x.get("value")), "name": clean_html(x.get("name"))})
             for x in tags[:a.limit]]
    return {"keyword": a.keyword, "count": len(items), "suggestions": items}


def cmd_search_default(c: BiliClient, a) -> dict:
    data, body = _get_data(c, f"{API}/x/web-interface/wbi/search/default", {}, wbi=True)
    d = data or {}
    out = compact({
        "show_name": d.get("show_name"), "goto_type": d.get("goto_type"),
        "goto_value": d.get("goto_value"), "url": d.get("url"),
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_weekly_list(c: BiliClient, a) -> dict:
    data, body = _get_data(c, f"{API}/x/web-interface/popular/series/list")
    rows = (data or {}).get("list") if isinstance(data, dict) else data
    rows = rows or []
    items = [compact({"number": x.get("number"), "subject": x.get("subject"),
                      "name": x.get("name"), "status": x.get("status")}) for x in rows]
    if a.limit:
        items = items[:a.limit]
    out = {"count": len(items), "list": items}
    if a.raw:
        out["raw"] = data
    return out


def cmd_weekly_one(c: BiliClient, a) -> dict:
    data, body = _get_data(c, f"{API}/x/web-interface/popular/series/one", {"number": a.number})
    d = data or {}
    cfg = d.get("config") or {}
    items = [slim_item(x) for x in (d.get("list") or [])]
    if a.limit:
        items = items[:a.limit]
    out = compact({
        "number": cfg.get("number") or a.number, "subject": cfg.get("subject"),
        "start_time": cfg.get("stime"), "start_time_str": ts_str(cfg.get("stime")),
        "end_time": cfg.get("etime"), "end_time_str": ts_str(cfg.get("etime")),
        "count": len(items), "list": items,
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_precious(c: BiliClient, a) -> dict:
    data, body = _get_data(c, f"{API}/x/web-interface/popular/precious")
    d = data or {}
    items = [norm_video(x) for x in (d.get("list") or [])]
    if a.limit:
        items = items[:a.limit]
    out = compact({"title": d.get("title"), "explain": d.get("explain"),
                   "media_id": d.get("media_id"), "count": len(items), "list": items})
    if a.raw:
        out["raw"] = d
    return out


def cmd_user_card(c: BiliClient, a) -> dict:
    data, body = _get_data(c, f"{API}/x/web-interface/card",
                           {"mid": a.mid, "photo": "true" if a.photo else "false"})
    d = data or {}
    card = d.get("card") or {}
    out = compact({
        "mid": card.get("mid") or a.mid, "name": card.get("name"),
        "face": card.get("face"), "sign": card.get("sign"), "sex": card.get("sex"),
        "level": (card.get("level_info") or {}).get("current_level"),
        "fans": d.get("follower") or card.get("fans"),
        "following": d.get("following"), "archive_count": d.get("archive_count"),
        "like": d.get("like_num"), "official": (card.get("Official") or {}).get("title"),
        "url": f"https://space.bilibili.com/{a.mid}",
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_user_articles(c: BiliClient, a) -> dict:
    data, body = _get_data(c, f"{API}/x/space/wbi/article",
                           {"mid": a.mid, "pn": a.pn, "ps": a.ps, "sort": a.sort}, wbi=True)
    d = data or {}
    items = [norm_article_item(x) for x in (d.get("articles") or [])]
    out = compact({"mid": a.mid, "total": d.get("count"), "count": len(items), "articles": items})
    if a.raw:
        out["raw"] = d
    return out


def cmd_live_init(c: BiliClient, a) -> dict:
    data, body = _get_data(c, f"{LIVE_API}/room/v1/Room/room_init", {"id": a.room_id})
    d = data or {}
    out = compact({
        "room_id": d.get("room_id"), "short_id": d.get("short_id"), "uid": d.get("uid"),
        "live_status": d.get("live_status"), "live_time": d.get("live_time"),
        "live_time_str": ts_str(d.get("live_time")) if d.get("live_time") else None,
        "encrypted": d.get("encrypted"), "is_sp": d.get("is_sp"),
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_live_master(c: BiliClient, a) -> dict:
    data, body = _get_data(c, f"{LIVE_API}/live_user/v1/Master/info", {"uid": a.uid})
    d = data or {}
    info = d.get("info") or {}
    out = compact({
        "uid": info.get("uid") or a.uid, "name": info.get("uname"), "face": info.get("face"),
        "gender": info.get("gender"), "fans": d.get("follower_num"),
        "room_id": d.get("room_id"), "medal": d.get("medal_name"),
        "level": ((d.get("exp") or {}).get("master_level") or {}).get("level"),
        "official": (info.get("official_verify") or {}).get("desc"),
        "url": f"https://space.bilibili.com/{a.uid}",
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_live_status(c: BiliClient, a) -> dict:
    uids = [x.strip() for x in a.uids.split(",") if x.strip()]
    if not uids:
        raise BiliError(-400, "uids 不能为空，多个 mid 用逗号分隔")
    data, body = _get_data(c, f"{LIVE_API}/room/v1/Room/get_status_info_by_uids",
                           {"uids[]": uids})
    d = data or {}
    rooms = [norm_live_status_item(d.get(uid) or {}) for uid in uids]
    rooms = [x for x in rooms if x]
    out = {"count": len(rooms), "rooms": rooms}
    if a.raw:
        out["raw"] = d
    return out


def cmd_live_playurl(c: BiliClient, a) -> dict:
    data, body = _get_data(c, f"{LIVE_API}/room/v1/Room/playUrl",
                           {"cid": a.cid, "platform": a.platform, "qn": a.qn})
    d = data or {}
    urls = [compact({"order": x.get("order"), "url": x.get("url"), "length": x.get("length")})
            for x in (d.get("durl") or [])]
    out = compact({
        "cid": a.cid, "current_quality": d.get("current_quality"),
        "accept_quality": d.get("accept_quality"),
        "quality_description": d.get("quality_description"),
        "count": len(urls), "urls": urls,
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_live_danmaku_history(c: BiliClient, a) -> dict:
    data, body = _get_data(c, f"{LIVE_API}/xlive/web-room/v1/dM/gethistory", {"roomid": a.room_id})
    d = data or {}
    rows = []
    for kind in ("admin", "room"):
        for x in (d.get(kind) or []):
            rows.append(compact({
                "text": x.get("text"), "uid": x.get("uid"), "user": x.get("nickname"),
                "time": x.get("timeline"), "is_admin": bool(x.get("isadmin")),
            }))
    out = {"room_id": a.room_id, "count": len(rows), "danmaku": rows[:a.limit] if a.limit else rows}
    if a.raw:
        out["raw"] = d
    return out


# ---------------------------------------------------------------- PiliPlus 收录的补充接口（2026-12-31）
# 端点来源：github.com/bggRGjQaUbCoE/PiliPlus 的 lib/http/*.dart（只取其中的 B 站接口常量），
# 逐个在仓库原有 477 条目录之外做了去重；这里只封装「web 端 + Cookie 就能跑」的读接口。


def cmd_video_status(c: BiliClient, a) -> dict:
    """当前账号对这支视频的赞/币/藏/关注状态（archive/relation，需登录）。"""
    k, v = bvid_or_aid(a.id)
    data, body = _get_data(c, f"{API}/x/web-interface/archive/relation", {k: v})
    d = data or {}
    out = compact({
        "id": a.id,
        "liked": bool(d.get("like")),
        "disliked": bool(d.get("dislike")),
        "coins": to_int(d.get("coin")),
        "favorited": bool(d.get("favorite")),
        "following_uploader": bool(d.get("attention")),
        "faved_season": bool(d.get("season_fav")),
    })
    if a.raw:
        out["raw"] = d
    return out


def _ep_cid(c: BiliClient, ep_id: int) -> int:
    """只给 ep_id 时，用番剧详情反查这一集的 cid。"""
    body = c.get_json(f"{API}/pgc/view/web/season", {"ep_id": ep_id}, raw_response=True)
    season = body.get("data") or body.get("result") or {}
    for ep in (season.get("episodes") or []):
        if to_int(ep.get("id") or ep.get("ep_id")) == to_int(ep_id):
            return to_int(ep.get("cid"))
    raise BiliError(-404, "拿不到 cid：ep_id 可能不对，或这一集已下架")


def cmd_pgc_playurl(c: BiliClient, a) -> dict:
    """番剧/影视播放地址（pgc/player/web/v2/playurl）；带登录态才有会员清晰度。"""
    cid = a.cid or _ep_cid(c, a.ep_id)
    # 注意：这个接口不认 scene=normal（会回 -400 请求错误），别照抄网页参数
    params = {"ep_id": a.ep_id, "cid": cid, "qn": a.qn, "fnval": a.fnval,
              "fnver": 0, "fourk": 1, "from_client": "BROWSER"}
    if a.season_id:
        params["season_id"] = a.season_id
    body = c.get_json(f"{API}/pgc/player/web/v2/playurl", params, wbi=True, raw_response=True)
    result = body.get("result") or body.get("data") or {}
    d = result.get("video_info") or result
    out = compact({
        "ep_id": a.ep_id, "cid": cid,
        "quality": d.get("quality"), "format": d.get("format"),
        "accept_quality": d.get("accept_quality"), "accept_description": d.get("accept_description"),
        "is_preview": d.get("is_preview"),
        "duration": d.get("timelength"),
        "duration_str": dur_str(to_int(d.get("timelength")) / 1000) if d.get("timelength") else None,
    })
    dash = d.get("dash") or {}
    if dash:
        out["video"] = [compact({
            "id": x.get("id"), "codecs": x.get("codecs"), "width": x.get("width"),
            "height": x.get("height"), "bandwidth": x.get("bandwidth"),
            "url": x.get("baseUrl") or x.get("base_url"),
        }) for x in (dash.get("video") or [])[:6]]
        out["audio"] = [compact({
            "id": x.get("id"), "bandwidth": x.get("bandwidth"),
            "url": x.get("baseUrl") or x.get("base_url"),
        }) for x in (dash.get("audio") or [])[:3]]
    if d.get("durl"):
        out["mp4"] = [compact({"order": x.get("order"), "length": x.get("length"), "url": x.get("url")})
                      for x in d["durl"]]
    prog = result.get("watch_progress") or {}
    if prog:
        out["progress"] = compact({
            "last_ep_id": prog.get("last_ep_id"),
            "last_time": prog.get("last_play_time") or prog.get("current_progress"),
        })
    if a.raw:
        out["raw"] = d
    return out


def cmd_tv_playurl(c: BiliClient, a) -> dict:
    """TV/客户端播放地址（x/tv/playurl），走 appkey 签名；object_id 是 aid 或 epid。"""
    params = {
        "actionKey": "appkey", "cid": a.cid, "fourk": 1, "is_proj": 1,
        "object_id": a.object_id, "mobi_app": "android", "platform": "android",
        "playurl_type": a.playurl_type, "protocol": 0, "qn": a.qn,
    }
    if a.access_key:
        params["access_key"] = a.access_key
        params["mobile_access_key"] = a.access_key
    body = c.get_json(f"{API}/x/tv/playurl", _pp_app_sign(params))
    res = body.get("result")
    if res is None:
        res = body.get("data") or {}
    out = compact({
        "object_id": a.object_id, "cid": a.cid, "type": "pgc" if a.playurl_type == 2 else "ugc",
        "quality": res.get("quality"), "format": res.get("format"),
        "accept_quality": res.get("accept_quality"), "accept_format": res.get("accept_format"),
        "duration": res.get("timelength"),
    })
    if res.get("durl"):
        out["mp4"] = [compact({"order": x.get("order"), "length": x.get("length"), "url": x.get("url")})
                      for x in res["durl"]]
    if a.raw:
        out["raw"] = res
    return out


def cmd_pgc_status(c: BiliClient, a) -> dict:
    """我对某部番剧的追番状态与看到第几集（pgc/view/web/season/user/status）。"""
    data, body = _get_data(c, f"{API}/pgc/view/web/season/user/status", {"season_id": a.season_id})
    d = data or {}
    prog = d.get("progress") or {}
    fs = to_int(d.get("follow_status"))
    out = compact({
        "season_id": a.season_id,
        "login": bool(d.get("login")),
        "follow_status": d.get("follow_status"),
        "follow_status_text": {0: "未追", 1: "想看", 2: "在看", 3: "看过"}.get(fs),
        "last_ep_id": prog.get("last_ep_id"),
        "last_ep_index": prog.get("last_ep_index"),
        "last_time": prog.get("last_time"),
        "vip": bool((d.get("vip_info") or {}).get("status")),
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_pgc_index_options(c: BiliClient, a) -> dict:
    """番剧索引的筛选项（pgc/season/index/condition）：地区/年份/风格等可用取值。"""
    params = {"season_type": a.season_type, "type": a.type}
    if a.index_type is not None:
        params["index_type"] = a.index_type
    data, body = _get_data(c, f"{API}/pgc/season/index/condition", params)
    d = data or {}
    rows = []
    for f in (d.get("filter") or []):
        vals = [f"{v.get('name')}({v.get('keyword')})" for v in (f.get("values") or [])]
        rows.append(compact({"field": f.get("field"), "name": f.get("name"),
                             "count": len(vals), "values": vals[:40]}))
    out = {"season_type": a.season_type, "count": len(rows), "filters": rows}
    if a.raw:
        out["raw"] = d
    return out


def cmd_pgc_reviews(c: BiliClient, a) -> dict:
    """番剧长评/短评列表（pgc/review/long|short/list）。"""
    kind = "long" if a.type == "long" else "short"
    params = {"media_id": a.media_id, "ps": a.ps, "sort": a.sort}
    if a.cursor:
        params["cursor"] = a.cursor
    data, body = _get_data(c, f"{API}/pgc/review/{kind}/list", params)
    d = data or {}
    rows = []
    for x in (d.get("list") or []):
        au = x.get("author") or {}
        rows.append(compact({
            "review_id": x.get("review_id") or x.get("article_id"),
            "user": au.get("uname"), "mid": au.get("mid"), "level": au.get("level"),
            "score": x.get("score"),
            "content": (clean_html(x.get("content")) or "")[:200],
            "likes": (x.get("stat") or {}).get("likes"),
            "time": x.get("ctime"), "time_str": ts_str(x.get("ctime")),
            "progress": x.get("progress"),
        }))
    out = compact({
        "media_id": a.media_id, "type": kind, "total": d.get("count"),
        "count": len(rows[:a.limit]) if a.limit else len(rows),
        "reviews": rows[:a.limit] if a.limit else rows,
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_search_trending(c: BiliClient, a) -> dict:
    """热搜榜（v2/search/trending/ranking）。"""
    data, body = _get_data(c, f"{API}/x/v2/search/trending/ranking", {"limit": a.limit})
    d = data or {}
    rows = [compact({
        "position": x.get("position"), "keyword": x.get("keyword"),
        "show_name": x.get("show_name"), "icon": x.get("icon"),
        "hot_id": x.get("hot_id"),
    }) for x in (d.get("list") or [])]
    out = {"count": len(rows), "items": rows}
    if a.raw:
        out["raw"] = d
    return out


def cmd_history_search(c: BiliClient, a) -> dict:
    """在自己的观看历史里按关键词搜（web-interface/history/search，需登录）。"""
    params = {"business": a.business, "pn": a.pn}
    if a.keyword:
        params["keyword"] = a.keyword
    data, body = _get_data(c, f"{API}/x/web-interface/history/search", params)
    d = data or {}
    rows = []
    for x in (d.get("list") or []):
        h = x.get("history") or {}
        rows.append(compact({
            "title": x.get("title"), "bvid": h.get("bvid") or x.get("bvid"),
            "author": x.get("author_name"), "mid": x.get("author_mid"),
            "business": h.get("business"), "page": h.get("page"),
            "progress": x.get("progress"), "duration": x.get("duration"),
            "view_at": x.get("view_at"), "url": x.get("uri") or None,
        }))
    out = compact({
        "keyword": a.keyword, "page": (d.get("page") or {}).get("pn"),
        "total": (d.get("page") or {}).get("total"), "has_more": d.get("has_more"),
        "count": len(rows[:a.limit]) if a.limit else len(rows),
        "items": rows[:a.limit] if a.limit else rows,
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_live_playurl_v2(c: BiliClient, a) -> dict:
    """直播间多协议流地址（xlive/web-room/v2/index/getRoomPlayInfo，WBI）。"""
    params = {"room_id": a.room_id, "protocol": a.protocol, "format": a.stream_format, "codec": a.codec,
              "qn": a.qn, "platform": "web", "ptype": 8, "dolby": 5, "panorama": 1,
              "web_location": 444.8}
    if a.audio_only:
        params["only_audio"] = 1
    data, body = _get_data(c, f"{LIVE_API}/xlive/web-room/v2/index/getRoomPlayInfo", params, wbi=True)
    d = data or {}
    pl = ((d.get("playurl_info") or {}).get("playurl") or {})
    streams = []
    for s in (pl.get("stream") or []):
        for f in (s.get("format") or []):
            for cd in (f.get("codec") or []):
                base = cd.get("base_url") or ""
                for ui in (cd.get("url_info") or [])[:a.hosts]:
                    host = (ui.get("host") or "").rstrip("/")
                    streams.append(compact({
                        "protocol": s.get("protocol_name"), "format": f.get("format_name"),
                        "codec": cd.get("codec_name"), "qn": cd.get("current_qn"),
                        "accept_qn": cd.get("accept_qn"), "host": host,
                        "url": f"{host}{base}{ui.get('extra') or ''}",
                    }))
    out = compact({
        "room_id": d.get("room_id") or a.room_id,
        "short_id": d.get("short_id"), "uid": d.get("uid"),
        "live_status": d.get("live_status"),
        "live_status_text": {0: "未开播", 1: "直播中", 2: "轮播中"}.get(to_int(d.get("live_status"))),
        "qn_desc": [compact({"qn": x.get("qn"), "desc": x.get("desc")})
                    for x in (pl.get("g_qn_desc") or [])],
        "count": len(streams),
        "streams": streams[:a.limit] if a.limit else streams,
    })
    if a.raw:
        out["raw"] = d.get("playurl_info") or d
    return out


def cmd_live_danmu_info(c: BiliClient, a) -> dict:
    """直播间弹幕服务器与鉴权 token（xlive/web-room/v1/index/getDanmuInfo，WBI）。"""
    data, body = _get_data(c, f"{LIVE_API}/xlive/web-room/v1/index/getDanmuInfo",
                           {"id": a.room_id, "web_location": 444.8}, wbi=True)
    d = data or {}
    token = d.get("token") or ""
    out = compact({
        "room_id": a.room_id,
        "business_id": d.get("business_id"),
        "max_delay": d.get("max_delay"),
        "token_len": len(token),
        "hosts": [compact({"host": h.get("host"), "ws_port": h.get("ws_port"),
                           "wss_port": h.get("wss_port"), "port": h.get("port")})
                  for h in (d.get("host_list") or [])],
    })
    # token 是按登录态签发的短期凭证，默认不打印，需要自建弹幕客户端时再显式打开
    if getattr(a, "show_token", False):
        out["token"] = token
    else:
        out["token_note"] = "token 默认不输出；需要时加 --show-token"
    return out


def cmd_live_following(c: BiliClient, a) -> dict:
    """我关注的直播间（xlive/web-ucenter/user/following，需登录）。"""
    data, body = _get_data(c, f"{LIVE_API}/xlive/web-ucenter/user/following",
                           {"page": a.page, "page_size": a.page_size,
                            "ignoreRecord": 1, "hit_ab": "true"})
    d = data or {}
    rows = [compact({
        "room_id": x.get("roomid"), "uid": x.get("uid"), "uname": x.get("uname"),
        "title": x.get("title"), "area": x.get("area_name_v2") or x.get("area_name"),
        "live_status": x.get("live_status"),
        "url": f"https://live.bilibili.com/{x.get('roomid')}" if x.get("roomid") else None,
    }) for x in (d.get("list") or [])]
    out = compact({"page": a.page, "page_size": d.get("pageSize"),
                   "total_page": d.get("totalPage"), "count": len(rows), "rooms": rows})
    if a.raw:
        out["raw"] = d
    return out


def cmd_live_medals(c: BiliClient, a) -> dict:
    """粉丝勋章墙（xlive/web-ucenter/user/MedalWall），默认查当前登录账号。"""
    mid = a.mid or _self_mid(c)
    data, body = _get_data(c, f"{LIVE_API}/xlive/web-ucenter/user/MedalWall", {"target_id": mid})
    d = data or {}
    rows = []
    for x in (d.get("list") or []):
        um = x.get("uinfo_medal") or {}
        rows.append(compact({
            "target_name": x.get("target_name"), "ruid": um.get("ruid") or x.get("target_id"),
            "medal": um.get("name"), "level": um.get("level"),
            "wearing": bool((x.get("medal_info") or {}).get("wearing_status")),
            "live_status": x.get("live_status"),
            "link": x.get("link"),
        }))
    out = compact({"mid": mid, "total": d.get("count"), "count": len(rows),
                   "medals": rows[:a.limit] if a.limit else rows})
    if a.raw:
        out["raw"] = d
    return out


def _room_owner(c: BiliClient, room_id: int) -> int:
    """直播间号 → 主播 uid（贡献榜/舰队列表都要 ruid）。"""
    info = c.get_json(f"{LIVE_API}/room/v1/Room/get_info", {"room_id": room_id}).get("data") or {}
    uid = to_int(info.get("uid"))
    if not uid:
        raise BiliError(-404, f"拿不到直播间 {room_id} 的主播 uid，请用 --ruid 指定")
    return uid


_RANK_TYPE = {"online": "contribution_rank", "today": "today_rank",
              "week": "current_week_rank", "month": "current_month_rank"}


def cmd_live_rank(c: BiliClient, a) -> dict:
    """直播间贡献榜（xlive/general-interface/v1/rank/queryContributionRank，WBI）。"""
    ruid = a.ruid or _room_owner(c, a.room_id)
    params = {"ruid": ruid, "room_id": a.room_id, "page": a.page, "page_size": a.page_size,
              "type": a.type, "switch": _RANK_TYPE.get(a.type, "contribution_rank"),
              "platform": "web", "web_location": 444.8}
    data, body = _get_data(c, f"{LIVE_API}/xlive/general-interface/v1/rank/queryContributionRank",
                           params, wbi=True)
    d = data or {}
    rows = [compact({
        "rank": x.get("rank"), "uid": x.get("uid"), "name": x.get("name"),
        "score": x.get("score"), "guard_level": (x.get("medal_info") or {}).get("guard_level"),
        "medal": (x.get("medal_info") or {}).get("medal_name"),
        "medal_level": (x.get("medal_info") or {}).get("level"),
    }) for x in (d.get("item") or [])]
    own = d.get("own_info") or {}
    out = compact({
        "room_id": a.room_id, "ruid": ruid, "type": a.type, "total": d.get("count"),
        "count": len(rows), "rank": rows,
        "me": compact({"rank": own.get("rank"), "rank_text": own.get("rank_text"),
                       "score": own.get("score")}) if own else None,
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_live_guards(c: BiliClient, a) -> dict:
    """直播间舰长/提督/总督列表（xlive/app-ucenter/v1/guard/MainGuardCardAll）。"""
    ruid = a.ruid or _room_owner(c, a.room_id)
    data, body = _get_data(c, f"{LIVE_API}/xlive/app-ucenter/v1/guard/MainGuardCardAll",
                           {"page": a.page, "page_size": a.page_size, "ruid": ruid})
    d = data or {}
    rows = [compact({"uid": x.get("uid"), "username": x.get("username"),
                     "guard_level": x.get("guard_level"), "face": x.get("face")})
            for x in (d.get("guard_top_list") or [])]
    out = compact({"room_id": a.room_id, "ruid": ruid, "total": d.get("total_count"),
                   "has_more": bool(d.get("has_more")), "count": len(rows), "guards": rows})
    if a.raw:
        out["raw"] = d
    return out


def cmd_msg_at(c: BiliClient, a) -> dict:
    """@我的（x/msgfeed/at，需登录）。"""
    params = {"platform": "web", "mobi_app": "web", "build": 0, "web_location": 333.40164}
    if a.cursor:
        params["id"] = a.cursor
    if a.cursor_time:
        params["at_time"] = a.cursor_time
    data, body = _get_data(c, f"{API}/x/msgfeed/at", params)
    d = data or {}
    cur = d.get("cursor") or {}
    rows = []
    for x in (d.get("items") or []):
        u = x.get("user") or {}
        it = x.get("item") or {}
        rows.append(compact({
            "id": x.get("id"), "user": u.get("nickname"), "mid": u.get("mid"),
            "type": it.get("type"), "business": it.get("business"),
            "title": it.get("title"), "url": it.get("uri") or it.get("native_uri"),
            "time": x.get("at_time"), "time_str": ts_str(x.get("at_time")),
        }))
    out = compact({
        "count": len(rows[:a.limit]) if a.limit else len(rows),
        "items": rows[:a.limit] if a.limit else rows,
        "next": compact({"id": cur.get("id"), "time": cur.get("time"), "is_end": cur.get("is_end")}),
    })
    if a.raw:
        out["raw"] = d
    return out


def _like_count(item: dict, users: list) -> int:
    """「收到的赞」里 counts 有时是 int、有时是 {count: n}。"""
    raw_counts = item.get("counts")
    if isinstance(raw_counts, dict):
        return to_int(raw_counts.get("count")) or len(users)
    if isinstance(raw_counts, int):
        return raw_counts
    return len(users)


def cmd_msg_like(c: BiliClient, a) -> dict:
    """收到的赞（x/msgfeed/like；--detail <card_id> 看谁点的赞）。"""
    if a.detail:
        params = {"card_id": a.detail, "pn": a.pn, "platform": "web", "build": 0,
                  "mobi_app": "web", "web_location": 333.40164}
        if a.last_mid:
            params["last_mid"] = a.last_mid
        data, body = _get_data(c, f"{API}/x/msgfeed/like_detail", params)
        d = data or {}
        users = [compact({"mid": u.get("mid"), "name": u.get("nickname"), "follow": u.get("follow")})
                 for u in (d.get("users") or d.get("list") or [])]
        out = compact({"card_id": a.detail, "count": len(users),
                       "users": users[:a.limit] if a.limit else users})
        if a.raw:
            out["raw"] = d
        return out
    params = {"platform": "web", "mobi_app": "web", "build": 0, "web_location": 333.40164}
    if a.cursor:
        params["id"] = a.cursor
    if a.cursor_time:
        params["like_time"] = a.cursor_time
    data, body = _get_data(c, f"{API}/x/msgfeed/like", params)
    d = data or {}
    total = d.get("total") or d
    cur = total.get("cursor") or {}
    rows = []
    for x in (total.get("items") or []):
        it = x.get("item") or {}
        users = x.get("users") or []
        rows.append(compact({
            "id": x.get("id"),
            "users": [u.get("nickname") for u in users[:5]],
            "count": _like_count(x, users),
            "title": it.get("title"), "business": it.get("business"),
            "url": it.get("uri") or it.get("native_uri"),
            "time": x.get("like_time"), "time_str": ts_str(x.get("like_time")),
        }))
    out = compact({
        "count": len(rows[:a.limit]) if a.limit else len(rows),
        "items": rows[:a.limit] if a.limit else rows,
        "next": compact({"id": cur.get("id"), "time": cur.get("time"), "is_end": cur.get("is_end")}),
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_esports_match(c: BiliClient, a) -> dict:
    """电竞赛事信息（x/esports/match/info）。"""
    data, body = _get_data(c, f"{API}/x/esports/match/info", {"cid": a.cid, "platform": a.platform})
    d = data or {}
    ct = d.get("contest") or d
    home = ct.get("home_team") or {}
    away = ct.get("away_team") or {}
    season = ct.get("season") or {}
    out = compact({
        "id": ct.get("id"), "title": ct.get("title"), "stage": ct.get("game_stage"),
        "season": season.get("title"), "season_id": season.get("id"),
        "start": ct.get("stime"), "start_str": ts_str(ct.get("stime")),
        "home": home.get("name") or home.get("title"), "home_score": ct.get("home_score"),
        "away": away.get("name") or away.get("title"), "away_score": ct.get("away_score"),
        "status": ct.get("status"),
        "aid": ct.get("aid"), "bvid": ct.get("bvid") or None,
        "live_room": ct.get("live_room"),
        "collection": ct.get("collection"),
    })
    if a.raw:
        out["raw"] = ct
    return out


def cmd_bgm_recommend(c: BiliClient, a) -> dict:
    """投稿时可用的 BGM 推荐（x/copyright-music-publicity/bgm/recommend_list）。"""
    data, body = _get_data(c, f"{API}/x/copyright-music-publicity/bgm/recommend_list",
                           {"music_id": a.music_id})
    d = data or {}
    rows = []
    for x in (d.get("list") or [])[:a.limit]:
        rows.append(compact({
            "music_id": x.get("music_id"), "title": x.get("music_title") or x.get("title"),
            "author": x.get("author_name") or x.get("author"),
            "duration": x.get("duration"), "tags": x.get("tags"),
        }))
    out = {"music_id": a.music_id, "count": len(rows), "items": rows}
    if a.raw:
        out["raw"] = d
    return out


# ---------------------------------------------------------------- 私信（PiliPlus api.dart 私聊块，2026-12-31）
VC_API = "https://api.vc.bilibili.com"
MSG_API = "https://message.bilibili.com"

_IM_WEB = {"build": 0, "mobi_app": "web"}


def _im_text(content) -> str:
    """私信 content 是一层 JSON 字符串，取出可读正文；图片/卡片类只给类型说明。"""
    import json as _json
    if isinstance(content, dict):
        obj = content
    else:
        try:
            obj = _json.loads(content or "{}")
        except Exception:
            return str(content or "")
    if isinstance(obj, dict):
        if obj.get("content") is not None:
            return clean_html(str(obj.get("content"))) or ""
        for key in ("title", "text", "desc"):
            if obj.get(key):
                return clean_html(str(obj.get(key))) or ""
    return ""


# 只标注实测确认过的类型，其余原样输出数字，不猜
_IM_KIND = {1: "文本", 2: "图片", 7: "撤回", 10: "系统提示"}


def cmd_msg_sessions(c: BiliClient, a) -> dict:
    """私信会话列表（session_svr/get_sessions，WBI，需登录）。"""
    params = dict(_IM_WEB, session_type=a.session_type, group_fold=1, unfollow_fold=0,
                  sort_rule=a.sort_rule)
    data, body = _get_data(c, f"{VC_API}/session_svr/v1/session_svr/get_sessions", params, wbi=True)
    d = data or {}
    rows = []
    for s in (d.get("session_list") or []):
        last = s.get("last_msg") or {}
        rows.append(compact({
            "talker_id": s.get("talker_id"), "session_type": s.get("session_type"),
            "unread": to_int(s.get("unread_count")),
            "top": bool(to_int(s.get("top_ts"))),
            "dnd": bool(to_int(s.get("is_dnd"))),
            "following": bool(to_int(s.get("is_follow"))),
            "last_time": last.get("timestamp"),
            "last_time_str": ts_str(last.get("timestamp")),
            "last_from_me": to_int(last.get("sender_uid")) == to_int(_self_mid(c)),
            "last_type": _IM_KIND.get(to_int(last.get("msg_type"))),
            "last_preview": _im_text(last.get("content"))[:60],
        }))
    out = compact({"session_type": a.session_type, "count": len(rows[:a.limit]) if a.limit else len(rows),
                   "sessions": rows[:a.limit] if a.limit else rows})
    if a.raw:
        out["raw"] = d
    return out


def cmd_msg_chat(c: BiliClient, a) -> dict:
    """跟某个人的私信记录（svr_sync/fetch_session_msgs，WBI，需登录）。"""
    me = to_int(_self_mid(c))
    params = dict(_IM_WEB, talker_id=a.talker_id, session_type=a.session_type,
                  size=a.size, sender_device_id=1, web_location=333.1296)
    if a.last_seqno:
        params["msg_seqno"] = a.last_seqno
    data, body = _get_data(c, f"{VC_API}/svr_sync/v1/svr_sync/fetch_session_msgs", params, wbi=True)
    d = data or {}
    msgs = d.get("messages") or []
    rows = []
    for m in msgs:
        sender = to_int(m.get("sender_uid"))
        rows.append(compact({
            "seqno": m.get("msg_seqno"),
            "from_me": sender == me,
            "sender_uid": sender,
            "type": _IM_KIND.get(to_int(m.get("msg_type")), m.get("msg_type")),
            "text": _im_text(m.get("content"))[:500],
            "time": m.get("timestamp"),
            "time_str": ts_str(m.get("timestamp")),
        }))
    out = compact({
        "talker_id": a.talker_id, "count": len(rows),
        "has_more": bool(to_int(d.get("has_more"))),
        "oldest_seqno": d.get("min_seqno"), "newest_seqno": d.get("max_seqno"),
        "messages": rows,
    })
    if a.raw:
        out["raw"] = d.get("messages") or d
    return out


def cmd_msg_unread(c: BiliClient, a) -> dict:
    """私信未读数（session_svr/single_unread，WBI，需登录）。"""
    params = dict(_IM_WEB, unread_type=a.unread_type, show_unfollow_list=1)
    data, body = _get_data(c, f"{VC_API}/session_svr/v1/session_svr/single_unread", params, wbi=True)
    d = data or {}
    out = compact({
        "unread_type": a.unread_type,
        "follow_unread": to_int(d.get("follow_unread")),
        "unfollow_unread": to_int(d.get("unfollow_unread")),
        "custom_unread": to_int(d.get("custom_unread")),
        "dustbin_unread": to_int(d.get("dustbin_unread")),
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_msg_reply(c: BiliClient, a) -> dict:
    """回复我的（msgfeed/reply，需登录）。"""
    params = {"platform": "web", "mobi_app": "web", "build": 0, "web_location": 333.40164}
    if a.cursor:
        params["id"] = a.cursor
    if a.cursor_time:
        params["reply_time"] = a.cursor_time
    data, body = _get_data(c, f"{API}/x/msgfeed/reply", params)
    d = data or {}
    cur = d.get("cursor") or {}
    rows = []
    for x in (d.get("items") or []):
        u = x.get("user") or {}
        it = x.get("item") or {}
        rows.append(compact({
            "id": x.get("id"), "user": u.get("nickname"), "mid": u.get("mid"),
            "business": it.get("business"), "title": it.get("title"),
            "source": (clean_html(it.get("source_content")) or "")[:100],
            "reply": (clean_html(it.get("target_reply_content")) or "")[:200],
            "url": it.get("uri") or it.get("native_uri"),
            "time": x.get("reply_time") or x.get("time"),
            "time_str": ts_str(x.get("reply_time") or x.get("time")),
        }))
    out = compact({"count": len(rows[:a.limit]) if a.limit else len(rows),
                   "items": rows[:a.limit] if a.limit else rows,
                   "next": compact({"id": cur.get("id"), "time": cur.get("time"),
                                    "is_end": cur.get("is_end")})})
    if a.raw:
        out["raw"] = d
    return out


def cmd_msg_sys(c: BiliClient, a) -> dict:
    """系统通知（message.bilibili.com/x/sys-msg/query_notify_list，需登录）。"""
    params = dict(_IM_WEB, page_size=a.page_size)
    if a.cursor:
        params["cursor"] = a.cursor
    data, body = _get_data(c, f"{MSG_API}/x/sys-msg/query_notify_list", params)
    rows = []
    for x in (data or []):
        rows.append(compact({
            "id": x.get("id"), "type": x.get("type"), "title": x.get("title"),
            "text": _im_text(x.get("content"))[:150],
            "cursor": x.get("cursor"),
            # 系统通知的 time_at 本身就是 "2026-03-16 19:00:00" 字符串，不是时间戳
            "time": x.get("time_at"),
        }))
    out = compact({"count": len(rows[:a.limit]) if a.limit else len(rows),
                   "items": rows[:a.limit] if a.limit else rows})
    if a.raw:
        out["raw"] = data
    return out


# ---------------------------------------------------------------- 私信写接口（默认 dry-run，--yes 才发）
_MSG_WEB = {"build": 0, "mobi_app": "web"}


def _msg_dev_id(c: BiliClient) -> str:
    """私信接口要一个稳定的 dev_id；用 UA 派生，保证同一台机器每次一致。"""
    ua = c.s.headers.get("User-Agent") or "bili-skill"
    return hashlib.md5(ua.encode()).hexdigest().upper()


def cmd_msg_send(c: BiliClient, a) -> dict:
    """发私信（web_im/send_msg，WBI）。默认只打印计划，--yes 才真正发送。"""
    csrf = _need_csrf(c)
    content = json.dumps({"content": a.text}, ensure_ascii=False)
    query = c.sign({"w_src": 2, "web_location": 333.1296})
    form = {
        "msg[sender_uid]": str(_self_mid(c) or ""),
        "msg[receiver_id]": str(a.talker_id),
        "msg[receiver_type]": "1",
        "msg[msg_type]": "1",
        "msg[msg_status]": "0",
        "msg[content]": content,
        "msg[dev_id]": a.dev_id or _msg_dev_id(c),
        "msg[timestamp]": str(round(time.time())),
        "msg[new_face_version]": "0",
        "csrf": csrf, "csrf_token": csrf,
        **_MSG_WEB,
    }
    return _write(c, a, "POST", f"{VC_API}/web_im/v1/web_im/send_msg", params=query, form=form,
                  note=f"给 talker_id={a.talker_id} 发一条私信，发出后不可撤回")


def cmd_msg_ack(c: BiliClient, a) -> dict:
    """把跟某人的会话标到指定 seqno 已读（update_ack，WBI，GET）。"""
    csrf = _need_csrf(c)
    seqno = a.seqno
    if seqno is None:
        # 不给就用最新一条的 seqno，等于「全部标已读」
        me = to_int(_self_mid(c))
        d, _ = _get_data(c, f"{VC_API}/svr_sync/v1/svr_sync/fetch_session_msgs",
                         dict(_MSG_WEB, talker_id=a.talker_id, session_type=1, size=1,
                              sender_device_id=1, web_location=333.1296), wbi=True)
        seqno = (d or {}).get("max_seqno")
        if not seqno:
            raise BiliError(-404, "拿不到会话的最新 seqno，请用 --seqno 显式指定")
        del me
    params = c.sign({"talker_id": a.talker_id, "session_type": 1, "ack_seqno": seqno,
                     "csrf": csrf, "csrf_token": csrf, **_MSG_WEB})
    return _write(c, a, "GET", f"{VC_API}/session_svr/v1/session_svr/update_ack",
                  params=params, note=f"把会话 {a.talker_id} 标到 seqno={seqno} 已读")


def cmd_msg_del_session(c: BiliClient, a) -> dict:
    """删掉一个私信会话（remove_session，WBI）；对不存在的人调用是空操作。"""
    csrf = _need_csrf(c)
    form = {"talker_id": str(a.talker_id), "session_type": "1",
            "csrf_token": csrf, "csrf": csrf, **_MSG_WEB}
    query = c.sign({"w_src": 2})
    return _write(c, a, "POST", f"{VC_API}/session_svr/v1/session_svr/remove_session",
                  params=query, form=form, note=f"删除会话 {a.talker_id}（只影响自己这边的列表）")


def cmd_msg_top(c: BiliClient, a) -> dict:
    """置顶/取消置顶会话（set_top，WBI）。"""
    csrf = _need_csrf(c)
    form = {"talker_id": str(a.talker_id), "session_type": "1", "op_type": str(a.op_type),
            "csrf_token": csrf, "csrf": csrf, **_MSG_WEB}
    query = c.sign({"w_src": 2})
    return _write(c, a, "POST", f"{VC_API}/session_svr/v1/session_svr/set_top",
                  params=query, form=form,
                  note=("置顶会话" if a.op_type else "取消置顶") + f" talker_id={a.talker_id}")


def cmd_msg_dnd(c: BiliClient, a) -> dict:
    """私信免打扰开关（link_setting/set_msg_dnd）。"""
    csrf = _need_csrf(c)
    form = {"uid": str(a.talker_id), "setting": str(a.setting), "dnd_uid": str(a.talker_id),
            "csrf_token": csrf, "csrf": csrf, **_MSG_WEB}
    return _write(c, a, "POST", f"{VC_API}/link_setting/v1/link_setting/set_msg_dnd",
                  form=form, note=f"对 {a.talker_id} 设置免打扰 setting={a.setting}")


def cmd_msg_sys_read(c: BiliClient, a) -> dict:
    """把系统通知标到某个 cursor 已读（sys-msg/update_cursor）。"""
    csrf = _need_csrf(c)
    params = {"csrf": csrf, "cursor": a.cursor, "has_up": 0, "build": 0, "mobi_app": "web"}
    return _write(c, a, "POST", f"{MSG_API}/x/sys-msg/update_cursor", params=params,
                  note=f"系统通知标已读到 cursor={a.cursor}")


def cmd_msg_sys_del(c: BiliClient, a) -> dict:
    """删掉一条系统通知（sys-msg/del_notify_list），不可恢复。"""
    csrf = _need_csrf(c)
    form = {"csrf": csrf, "ids[]": str(a.id), "type": str(a.type), "mobi_app": "android",
            "build": "0"}
    return _write(c, a, "POST", f"{MSG_API}/x/sys-msg/del_notify_list",
                  params={"mobi_app": "android", "csrf": csrf}, form=form,
                  note=f"删除系统通知 id={a.id}，不可恢复")


def cmd_msg_del_feed(c: BiliClient, a) -> dict:
    """删掉消息中心的一条（msgfeed/del：回复我/@我/收到的赞都可）。"""
    csrf = _need_csrf(c)
    form = {"tp": str(a.tp), "id": str(a.id), "csrf_token": csrf, "csrf": csrf, **_MSG_WEB}
    return _write(c, a, "POST", f"{API}/x/msgfeed/del", form=form,
                  note=f"删除消息中心条目 tp={a.tp} id={a.id}（tp：1 回复我 / 2 @我 / 3 收到的赞）")


def _pp_app_sign(params: dict) -> dict:
    """app 域接口签名：appkey + ts + sign=MD5(排序后的 query + appsec)。"""
    out = {k: str(v) for k, v in params.items() if v is not None}
    out["appkey"] = APP_KEY
    out["ts"] = str(round(time.time()))
    query = "&".join(f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(v, safe='')}"
                     for k, v in sorted(out.items()))
    out["sign"] = hashlib.md5((query + APP_SEC).encode()).hexdigest()
    return out


def _pp_param_pairs(a) -> dict:
    out = {}
    for raw in getattr(a, "param", None) or []:
        if "=" not in raw:
            raise BiliError(-400, f"--param 要写成 k=v，收到的是 {raw!r}")
        k, v = raw.split("=", 1)
        out[k] = v
    return out


def cmd_pp(c: BiliClient, a, spec: dict | None = None) -> dict:
    """PiliPlus 补充端点的通用执行器：参数一律走 --param k=v。"""
    spec = spec or {}
    params = _pp_param_pairs(a)
    if spec.get("risky") and not getattr(a, "force", False):
        return {"ok": False, "endpoint": spec.get("url"),
                "note": "内部/风控类接口，默认拒绝调用；确知后果再加 --force"}
    if spec.get("app"):
        # app 域接口普遍要 build/mobi_app/platform，缺了会 -400，这里补默认值（用户传了就不覆盖）
        for k, v in (("build", "7790000"), ("mobi_app", "android"), ("platform", "android")):
            params.setdefault(k, v)
        params = _pp_app_sign(params)
    if spec.get("csrf"):
        try:
            csrf = _need_csrf(c)
        except BiliError:
            if getattr(a, "yes", False):
                raise
            csrf = None  # dry-run 时允许没登录，先看计划，csrf 留空
        if csrf:
            params.setdefault("csrf", csrf)
            params.setdefault("csrf_token", csrf)
    need_wbi = bool(getattr(a, "wbi", False) or spec.get("wbi"))
    if spec.get("method") == "POST":
        query = c.sign({"w_src": 2}) if need_wbi else None
        return _write(c, a, "POST", spec["url"], params=query, form=params,
                      note=spec.get("doc") or spec["url"])
    try:
        data, body = _get_data(c, spec["url"], params, wbi=need_wbi)
    except BiliError as e:
        # 很多 web 接口是「带不带签名都收请求，只是带错参数才 -400」，没签名被拒时补签重试一次
        if need_wbi or e.code not in (-400, -403):
            raise
        data, body = _get_data(c, spec["url"], params, wbi=True)
    out = {"ok": True, "url": spec["url"], "wbi": need_wbi}
    if isinstance(data, (dict, list)):
        out["data"] = data
    else:
        out["data"] = body.get("data") if isinstance(body, dict) else body
    return out


def cmd_pp_list(c: BiliClient, a) -> dict:
    """列出 PiliPlus 补充端点（pp-* 命令），可按关键词/方法过滤。"""
    kw = (a.search or "").lower()
    rows = []
    for spec in _PP_ENDPOINTS:
        path = spec["url"].split("://", 1)[-1]
        if kw and kw not in path.lower() and kw not in spec["cmd"].lower():
            continue
        if a.method and spec["method"] != a.method:
            continue
        rows.append(compact({"cmd": spec["cmd"], "url": spec["url"], "method": spec["method"],
                             "params": ", ".join(spec["params"]) or None,
                             "wbi": spec["wbi"] or None, "app": spec["app"] or None}))
    return {"count": len(rows), "endpoints": rows[:a.limit] if a.limit else rows}


def _pp_help(spec: dict) -> str:
    ps = ", ".join(spec.get("params") or []) or "无已知参数"
    tags = []
    if spec.get("wbi"):
        tags.append("WBI")
    if spec.get("csrf"):
        tags.append("dry-run")
    if spec.get("app"):
        tags.append("app 签名")
    if spec.get("risky"):
        tags.append("需 --force")
    suffix = ("；" + "/".join(tags)) if tags else ""
    return f"{spec['url'].split('://', 1)[-1]}（参数：{ps}{suffix}）"


def _register_pp_commands(add) -> None:
    for spec in _PP_ENDPOINTS:
        def _run(c, a, _spec=spec):
            return cmd_pp(c, a, _spec)
        sp = add(spec["cmd"], _pp_help(spec), _run)
        sp.add_argument("--param", action="append", default=[], metavar="k=v",
                        help="接口参数，可重复")
        sp.add_argument("--wbi", action="store_true", help="强制走 WBI 签名")
        if spec.get("method") == "POST":
            sp.add_argument("--yes", action="store_true", help="真的发送（默认 dry-run）")
        if spec.get("risky"):
            sp.add_argument("--force", action="store_true", help="内部接口，确认后果才调用")


def cmd_article_info(c: BiliClient, a) -> dict:
    data, body = _get_data(c, f"{API}/x/article/viewinfo", {"id": a.id})
    d = data or {}
    stats = d.get("stats") or {}
    out = compact({
        "cvid": a.id, "title": clean_html(d.get("title")), "author": d.get("author_name"),
        "mid": d.get("mid"), "cover": d.get("banner_url"),
        "view": stats.get("view"), "like": stats.get("like"),
        "favorite": stats.get("favorite"), "coin": stats.get("coin"),
        "reply": stats.get("reply"), "share": stats.get("share"),
        "pre": d.get("pre"), "next": d.get("next"), "in_list": d.get("in_list"),
        "url": f"https://www.bilibili.com/read/cv{a.id}",
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_article_list(c: BiliClient, a) -> dict:
    data, body = _get_data(c, f"{API}/x/article/list/web/articles", {"id": a.id})
    d = data or {}
    meta = d.get("list") or {}
    items = [norm_article_item(x) for x in (d.get("articles") or [])]
    out = compact({
        "id": a.id, "name": meta.get("name"), "summary": meta.get("summary"),
        "count": meta.get("articles_count"), "read": meta.get("read"),
        "articles": items,
    })
    if a.raw:
        out["raw"] = d
    return out


def cmd_audio_lyric(c: BiliClient, a) -> dict:
    data, body = _get_data(c, f"https://www.bilibili.com/audio/music-service-c/web/song/lyric",
                           {"sid": a.sid})
    out = {"sid": a.sid, "lyric": data or ""}
    if a.raw:
        out["raw"] = data
    return out


def cmd_buvid(c: BiliClient, a) -> dict:
    data, body = _get_data(c, f"{API}/x/frontend/finger/spi")
    d = data or {}
    out = compact({"buvid3": d.get("b_3"), "buvid4": d.get("b_4")})
    if a.raw:
        out["raw"] = d
    return out


def cmd_server_time(c: BiliClient, a) -> dict:
    data, body = _get_data(c, f"{API}/x/report/click/now")
    now = (data or {}).get("now")
    out = compact({"now": now, "time_str": ts_str(now)})
    if a.raw:
        out["raw"] = data
    return out


def cmd_cache(c: BiliClient, a) -> dict:
    """本地缓存维护：stats 看占用，clear 清理（clear 必须带 --yes 才真删）。"""
    os.makedirs(CACHE_DIR, exist_ok=True)
    files = []
    for root, _, names in os.walk(CACHE_DIR):
        for name in names:
            path = os.path.join(root, name)
            try:
                files.append({"path": path, "bytes": os.path.getsize(path)})
            except OSError:
                pass
    total = sum(x["bytes"] for x in files)
    out = {"cache_dir": CACHE_DIR, "files": len(files), "bytes": total, "size": human_size(total)}
    if a.action == "clear":
        if not a.yes:
            out.update({"dry_run": True, "note": "加 --yes 才会删除缓存；只删缓存目录里的文件"})
            return out
        removed, errors = 0, []
        for x in files:
            try:
                os.remove(x["path"])
                removed += 1
            except OSError as e:
                errors.append(str(e))
        out.update({"removed": removed, "errors": errors})
    return out


def cmd_doctor(c: BiliClient, a) -> dict:
    """自检：网络、登录态、WBI、依赖、ffmpeg、缓存目录与服务器时间偏差。"""
    checks = []

    def add(name, ok, detail=""):
        checks.append(compact({"name": name, "ok": bool(ok), "detail": detail}))

    add("python", sys.version_info >= (3, 9), sys.version.split()[0])
    add("requests", True, getattr(requests, "__version__", ""))
    try:
        import segno  # noqa: F401
        add("segno", True, "扫码登录可用")
    except Exception:
        add("segno", False, "未安装；login-qr 生成二维码会失败（pip install segno）")
    ffmpeg = shutil.which("ffmpeg")
    add("ffmpeg", bool(ffmpeg), ffmpeg or "未安装；download 只能保留分离音视频")
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        probe = os.path.join(CACHE_DIR, ".doctor")
        with open(probe, "w") as f:
            f.write("ok")
        os.remove(probe)
        add("cache_dir", True, CACHE_DIR)
    except Exception as e:
        add("cache_dir", False, f"{CACHE_DIR}: {e}")
    names = sorted(set(c.s.cookies.keys()))
    add("cookie_names", bool(names), ", ".join(names) if names else "未加载 Cookie（公开接口仍可用）")
    if a.skip_net:
        return {"ok": all(x["ok"] for x in checks if x["name"] in ("python", "cache_dir")),
                "checks": checks, "note": "已跳过网络检查"}
    try:
        c.mixin_key()
        add("wbi", True, "mixin_key 可用")
    except Exception as e:
        add("wbi", False, str(e)[:200])
    try:
        body = c.get_json(f"{API}/x/web-interface/nav", raw_response=True)
        d = body.get("data") or {}
        add("nav", True, f"is_login={bool(d.get('isLogin'))} uname={d.get('uname') or ''} mid={d.get('mid') or ''}")
    except Exception as e:
        add("nav", False, str(e)[:200])
    try:
        data, _ = _get_data(c, f"{API}/x/report/click/now")
        now = (data or {}).get("now")
        delta = int(now) - int(time.time()) if now else None
        add("server_time", abs(delta) <= 300 if delta is not None else False,
            f"delta={delta}s" if delta is not None else "未返回 now")
    except Exception as e:
        add("server_time", False, str(e)[:200])
    return {"ok": all(x["ok"] for x in checks if x["name"] in ("python", "cache_dir", "wbi")),
            "checks": checks}


def _collect_kv(pairs) -> dict:
    """把若干 k=v 收集成 dict；值一律按字符串传，接口需要的数字由 requests 编码。"""
    out = {}
    for kv in pairs or []:
        if "=" not in kv:
            raise SystemExit(f"--param/--form 需要 k=v 形式：{kv}")
        k, v = kv.split("=", 1)
        out[k] = v
    return out


def _catalog_index() -> dict:
    """把文档目录转成 slug -> 记录 的字典；记录是紧凑列表，见 api_catalog.py 注释。"""
    return {row[0]: row for row in CATALOG}


def cmd_api_list(c: BiliClient, a) -> dict:
    """列出 API 文档里的接口目录，可按分组/方法/关键词过滤。"""
    if not CATALOG:
        raise BiliError(-500, "接口目录未加载：缺少 scripts/api_catalog.py")
    method = (a.method or "GET").upper()
    rows = []
    for row in CATALOG:
        slug, title, group, url, m, dep, cookie, wbi, params = row
        if method != "ALL" and m != method:
            continue
        if dep and not a.all:
            continue
        if a.group and a.group.lower() not in (group.lower(), slug.lower()):
            continue
        if a.search:
            q = a.search.lower()
            if q not in (slug + " " + title + " " + url + " " + group).lower():
                continue
        item = compact({"slug": slug, "title": title, "group": group, "method": m,
                        "url": url, "deprecated": bool(dep),
                        "cookie_hint": bool(cookie), "wbi_hint": bool(wbi)})
        if a.detail:
            item["params"] = [{"name": p[0], "type": p[1], "required": bool(p[2])} for p in params]
        else:
            item["params"] = [p[0] for p in params]
        rows.append(item)
    if a.limit:
        rows = rows[:a.limit]
    return {"count": len(rows), "method": method, "items": rows}


def _find_catalog(slug: str):
    idx = _catalog_index()
    if slug in idx:
        return idx[slug]
    import difflib
    near = difflib.get_close_matches(slug, list(idx), n=5, cutoff=0.6)
    hint = f"；相近的 slug：{', '.join(near)}" if near else "；先用 api-list --search 关键词 查 slug"
    raise BiliError(-404, f"没有这个接口 slug：{slug}{hint}")


def cmd_api(c: BiliClient, a) -> dict:
    """按文档 slug 调用接口；GET 直接发，POST 等写接口默认 dry-run，--yes 才发。"""
    row = _find_catalog(a.slug)
    slug, title, group, url, method, dep, cookie_hint, wbi_hint, declared = row
    if dep:
        raise BiliError(-404, f"{slug} 在文档里已标记失效，不调用")
    params = _collect_kv(a.param)
    # 文档的“必要参数”表里混有 header/签名参数（w_rid、x-bili-* 等），
    # 这里不做硬校验，交给服务端返回具体缺参错误，避免把可选头也当 query 拦下。
    if method != "GET":
        # 写接口统一走 dry-run 出口：不传 --yes 只打印计划，传了才真发。
        body = None
        if a.json_body:
            try:
                body = json.loads(a.json_body)
            except Exception as e:
                raise SystemExit(f"--json-body 不是合法 JSON：{e}")
        form = _collect_kv(a.form) if a.form else None
        if c.csrf and "csrf" not in params and method in ("POST", "PUT", "DELETE"):
            params["csrf"] = c.csrf
        target_url = assert_safe_url("https://" + url)
        plan = _write(c, a, method, target_url, params=params, body=body, form=form,
                      note=f"{title}（文档 {slug}）")
        if plan.get("dry_run"):
            return plan
        plan.update({"slug": slug, "title": title, "group": group, "cookie_hint": bool(cookie_hint)})
        return plan
    use_wbi = (not a.no_wbi) and (a.wbi or bool(wbi_hint))
    target_url = assert_safe_url("https://" + url)
    body = c.get_json(target_url, params, wbi=use_wbi, raw_response=True)
    if a.raw:
        return body
    return compact({"slug": slug, "title": title, "group": group, "url": "https://" + url,
                    "method": method, "code": body.get("code"), "message": body.get("message"),
                    "data": body.get("data") if "data" in body else body.get("result"),
                    "cookie_hint": bool(cookie_hint)})


def cmd_raw(c: BiliClient, a) -> dict:
    """透传任意接口：给文档里没封装成子命令的端点留的后门。"""
    url = assert_safe_url(a.url)
    params = {}
    for kv in a.param or []:
        if "=" not in kv:
            raise SystemExit(f"--param 需要 k=v 形式：{kv}")
        k, v = kv.split("=", 1)
        params[k] = v
    body = c.get_json(url, params, wbi=a.wbi, raw_response=True)
    return body if a.raw else {"code": body.get("code"), "data": body.get("data", body.get("result"))}


# ---------------------------------------------------------------- 输出视图 / 补全

def _cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    text = str(value).replace("\n", " ").replace("\r", " ")
    return text[:120] + ("…" if len(text) > 120 else "")


def _rows_for(out):
    if isinstance(out, list):
        return out if all(isinstance(x, dict) for x in out) else None
    if isinstance(out, dict):
        for key, value in out.items():
            if isinstance(value, list) and value and all(isinstance(x, dict) for x in value):
                return value
    return None


def render_output(out, fmt: str = "json", pretty: bool = False) -> str:
    if fmt == "json":
        return json.dumps(out, ensure_ascii=False, indent=2 if pretty else None)
    rows = _rows_for(out)
    if not rows:
        rows = [{"字段": k, "值": _cell(v)} for k, v in (out.items() if isinstance(out, dict) else [("结果", out)])]
    columns = []
    for row in rows:
        for key in row:
            if key not in columns:
                columns.append(key)
    columns = columns[:12]
    data = [[_cell(row.get(c)) for c in columns] for row in rows[:200]]
    if fmt == "markdown":
        lines = ["| " + " | ".join(columns) + " |", "|" + "|".join("---" for _ in columns) + "|"]
        for row in data:
            lines.append("| " + " | ".join(x.replace("|", "\\|") for x in row) + " |")
        return "\n".join(lines)
    widths = [max(len(str(c)), *(len(row[i]) for row in data)) for i, c in enumerate(columns)] if data else [len(str(c)) for c in columns]
    def line(values):
        return " | ".join(str(v).ljust(widths[i]) for i, v in enumerate(values))
    head = line(columns)
    sep = "-+-".join("-" * w for w in widths)
    return "\n".join([head, sep] + [line(row) for row in data])


def cmd_completion(c: BiliClient, a) -> dict:
    names = sorted(build_parser()._subparsers._group_actions[0].choices)
    words = " ".join(names)
    if a.shell == "zsh":
        script = f'compctl -k "{words}" bili'
    elif a.shell == "fish":
        script = f'complete -c bili -f -a "{words}"'
    else:
        script = ("_bili_complete() {\n"
                  "  local cur=\"${COMP_WORDS[COMP_CWORD]}\"\n"
                  f"  COMPREPLY=( $(compgen -W \"{words}\" -- \"$cur\") )\n"
                  "}\ncomplete -F _bili_complete bili")
    return {"shell": a.shell, "commands": len(names), "script": script}


# ---------------------------------------------------------------- CLI 装配

def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--cookie", help="完整 Cookie 字符串（含 SESSDATA=buvid3 等）")
    common.add_argument("--cookie-file", help="登录态文件：k=v 串 / PiliPlus 账号 JSON / cookies.txt 均可")
    common.add_argument("--ua", default=DEFAULT_UA, help="User-Agent（不能含 curl/python 等敏感词）")
    common.add_argument("--referer", default="https://www.bilibili.com/")
    common.add_argument("--timeout", type=int, default=15)
    common.add_argument("--delay", type=float, default=0.2, help="每次请求前的等待秒数，防连击")
    common.add_argument("--no-cache", action="store_true", help="不读 WBI/view 缓存，强制重新请求")
    common.add_argument("--pretty", action="store_true", help="缩进输出")
    common.add_argument("--raw", action="store_true", help="附带接口原始 JSON（raw 字段）")
    common.add_argument("-v", "--verbose", action="store_true", help="打印请求 URL 到 stderr")

    p = argparse.ArgumentParser(description="B 站公开数据查询 CLI", parents=[common])
    p.add_argument("--version", action="version", version=f"bili.py {VERSION}")
    p.add_argument("--format", choices=("json", "table", "markdown"), default="json",
                   help="输出视图：json（默认）/table/markdown；export 子命令的 --format 仍表示导出格式")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, help_text, fn):
        sp = sub.add_parser(name, help=help_text, parents=[common])
        sp.set_defaults(fn=fn)
        return sp

    def add_all(sp, pages=50, items=500):
        sp.add_argument("--all", action="store_true", help="连续翻页，直到结束或触发上限")
        sp.add_argument("--max-pages", type=int, default=pages, help=f"最多翻几页，默认 {pages}")
        sp.add_argument("--max-items", type=int, default=items, help=f"最多收几条，默认 {items}")

    sp = add("video", "视频详情（wbi/view）", cmd_video)
    sp.add_argument("id", help="bvid / avid / 视频链接")

    sp = add("video-stats", "批量视频实时统计（逐支 view）", cmd_video_stats)
    sp.add_argument("ids", nargs="+", help="bvid/avid，多个用空格或逗号分隔")

    sp = add("batch", "从文本文件批量跑 video/user/stats，结果可落 JSONL", cmd_batch)
    sp.add_argument("file", help="每行一个 BV/av/uid，支持逗号/空格分隔和 # 注释")
    sp.add_argument("--task", choices=("video", "user", "stats"), default="video")
    sp.add_argument("--limit", type=int, default=0, help="最多处理前 N 个，0=全部")
    sp.add_argument("--out", help="结果写入 JSON/JSONL 文件")
    sp.add_argument("--jsonl", action="store_true", help="按 JSONL 写入")

    sp = add("pages", "分P列表（player/pagelist，bvid→cid）", cmd_pages)
    sp.add_argument("id")

    sp = add("playurl", "播放地址（player/wbi/playurl）", cmd_playurl)
    sp.add_argument("id")
    sp.add_argument("--cid", type=int, help="指定分P的 cid，默认第 1P")
    sp.add_argument("--qn", type=int, default=64, help="清晰度：16=360P 32=480P 64=720P 80=1080P 116=1080P60")
    sp.add_argument("--fnval", type=int, default=4048, help="视频流格式：16=DASH 1=MP4 4048=DASH+全部特性")

    sp = add("download", "下载单个视频（DASH/MP4，ffmpeg 自动合并；仅限授权内容）", cmd_download)
    sp.add_argument("id", nargs="?", help="bvid / avid / 视频链接；用 --list 时可省略")
    sp.add_argument("--page", type=int, default=1, help="分P，默认 1")
    sp.add_argument("--out", default="downloads", help="输出目录，默认 ./downloads")
    sp.add_argument("--name", help="自定义文件名（不含扩展名）")
    sp.add_argument("--qn", type=int, default=80, help="目标清晰度 16=360 32=480 64=720 80=1080 116=1080P60")
    sp.add_argument("--max-mb", type=float, default=2048, help="单文件大小上限 MB，默认 2048")
    sp.add_argument("--audio-only", action="store_true", help="只下音频")
    sp.add_argument("--video-only", action="store_true", help="只下视频")
    sp.add_argument("--overwrite", action="store_true", help="覆盖已存在文件")
    sp.add_argument("--keep-parts", action="store_true", help="合并后保留分离音视频/分片")
    sp.add_argument("--dry-run", action="store_true", help="只预览选流结果，不下载")
    sp.add_argument("--resume", action="store_true", help="断点续传：先写 .part，成功后改名")
    sp.add_argument("--retry", type=int, default=2, help="CDN 失败重试次数，默认 2")
    sp.add_argument("--cover", action="store_true", help="下载封面到 <base>.jpg")
    sp.add_argument("--metadata", action="store_true", help="写入 <base>.json 元数据")
    sp.add_argument("--list", dest="list_file", help="显式 BV/av 清单文件，每行一个；最多 20 条")
    sp.add_argument("--list-limit", type=int, default=20, help="清单最多处理几条，默认 20")

    sp = add("subtitle", "字幕文本（视频详情 subtitle.list + 字幕 JSON）", cmd_subtitle)
    sp.add_argument("id")
    sp.add_argument("--lang", default=None, help="语言过滤，如 zh-CN / ai-zh")
    sp.add_argument("--save", help="导出文件路径；多语言时自动加语言后缀")
    sp.add_argument("--format", dest="save_format", choices=("srt", "txt"), default=None, help="导出格式，默认按扩展名/ srt")

    sp = add("transcript", "字幕+弹幕+热评合成带时间轴的 Markdown", cmd_transcript)
    sp.add_argument("id")
    sp.add_argument("--page", type=int, default=1, help="分P，默认 1")
    sp.add_argument("--lang", default=None, help="字幕语言过滤，如 zh-CN / ai-zh")
    sp.add_argument("--limit", type=int, default=300, help="最多取多少条弹幕，默认 300")
    sp.add_argument("--no-comments", action="store_true", help="不抓热评")
    sp.add_argument("--save", help="写入 Markdown 文件；不填直接输出 markdown 字段")

    sp = add("tags", "视频 TAG（view/detail/tag）", cmd_tags)
    sp.add_argument("id")

    sp = add("related", "相关推荐（archive/related）", cmd_related)
    sp.add_argument("id")
    sp.add_argument("--limit", type=int, default=10)

    sp = add("online", "同时在线人数（player/online/total）", cmd_online)
    sp.add_argument("id")
    sp.add_argument("--cid", type=int)


    sp = add("chapters", "视频章节/看点（player/v2 view_points）", cmd_chapters)
    sp.add_argument("id", help="bvid / avid / 视频链接")
    sp.add_argument("--cid", type=int, help="指定分P的 cid，默认第 1P")

    sp = add("video-detail", "视频超详情（UP名片 + TAG + 热评 + 相关推荐）", cmd_video_detail)
    sp.add_argument("id", help="bvid / avid / 视频链接")

    sp = add("video-desc", "视频简介（archive/desc）", cmd_video_desc)
    sp.add_argument("id")

    sp = add("video-shot", "视频快照/预览图（videoshot）", cmd_video_shot)
    sp.add_argument("id")
    sp.add_argument("--cid", type=int, help="指定分P的 cid，默认第 1P")
    sp.add_argument("--index", type=int, default=1, help="快照索引，从 1 开始")

    sp = add("recommend-feed", "首页推荐流（wbi index/top/feed/rcmd）", cmd_recommend_feed)
    sp.add_argument("--ps", type=int, default=12, help="条数，最大 30")
    sp.add_argument("--fresh-idx", dest="fresh_idx", type=int, default=1, help="翻页号，从 1 开始")

    sp = add("rec-archives", "按关键词找某 UP 的视频（低风控）", cmd_rec_archives)
    sp.add_argument("mid", type=int)
    sp.add_argument("--keywords", default="", help="关键词，可为空")
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=20, help="最大 100")
    sp.add_argument("--order", default="pubdate", help="pubdate/views/senddate")

    sp = add("comments", "评论区（v2/reply/wbi/main，游标翻页）", cmd_comments)
    sp.add_argument("id", help="视频的 bvid/avid，或 --oid 指定的目标 id")
    sp.add_argument("--type", type=int, default=1, help="评论区类型：1=视频 12=专栏 17=动态 …（见 references/fields.md）")
    sp.add_argument("--oid", type=int, help="目标 id（非视频评论区用）")
    sp.add_argument("--pn", type=int, default=1, help="第几页（游标顺序翻页，1 表示首页）")
    sp.add_argument("--ps", type=int, default=20, help="保留参数（懒加载接口每页固定 20 条）")
    sp.add_argument("--sort", type=int, default=1, help="0=按时间 1=按热度")
    sp.add_argument("--mode", type=int, help="直接指定 mode：2=按时间 3=按热度")
    sp.add_argument("--hot", type=int, default=3, help="返回几条置顶/热门评论")
    add_all(sp, pages=50, items=500)
    sp.add_argument("--save", help="导出当前页评论，支持 .csv/.jsonl")
    sp.add_argument("--format", dest="save_format", choices=("csv", "jsonl"), default=None, help="导出格式，默认按扩展名")


    sp = add("replies", "楼中楼回复（v2/reply/reply）", cmd_replies)
    sp.add_argument("id", nargs="?", help="视频的 bvid/avid；非视频评论区改用 --oid")
    sp.add_argument("--oid", type=int, help="评论区目标 id")
    sp.add_argument("--root", type=int, required=True, help="根评论 rpid（comments 输出里的 rpid）")
    sp.add_argument("--type", type=int, default=1, help="评论区类型：1=视频 12=专栏 17=动态 …")
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=20, help="接口单页最多 20 条")
    add_all(sp, pages=50, items=500)

    sp = add("comment-count", "评论总数（v2/reply/count）", cmd_comment_count)
    sp.add_argument("id", nargs="?", help="视频的 bvid/avid；非视频评论区改用 --oid")
    sp.add_argument("--oid", type=int, help="评论区目标 id")
    sp.add_argument("--type", type=int, default=1)

    sp = add("search", "分类搜索（wbi/search/type）", cmd_search)
    sp.add_argument("keyword")
    sp.add_argument("--type", default="video",
                    help="video/media_bangumi/media_ft/live/live_room/live_user/article/topic/bili_user/photo")
    sp.add_argument("--page", type=int, default=1)
    sp.add_argument("--order", default=None, help="totalrank/click/pubdate/dm/stow 等，见文档")
    add_all(sp, pages=50, items=500)

    sp = add("search-all", "综合搜索（wbi/search/all/v2）", cmd_search_all)
    sp.add_argument("keyword")
    sp.add_argument("--limit", type=int, default=3, help="每个分区返回几条")

    sp = add("hot-search", "热搜榜（wbi/search/square）", cmd_hot_search)
    sp.add_argument("--limit", type=int, default=20, help="1-50")

    sp = add("search-suggest", "搜索建议词（s.search/main/suggest）", cmd_search_suggest)
    sp.add_argument("keyword")
    sp.add_argument("--limit", type=int, default=10, help="最多返回几条")

    sp = add("search-default", "搜索框默认内容（wbi/search/default）", cmd_search_default)

    sp = add("hot", "热门视频（web-interface/popular）", cmd_hot)
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=10)

    sp = add("ranking", "排行榜（web-interface/ranking/v2）", cmd_ranking)
    sp.add_argument("--rid", type=int, default=0, help="分区 tid，0=全站")
    sp.add_argument("--type", default="all", help="all/rookie/origin")

    sp = add("weekly-list", "每周必看期数列表（popular/series/list）", cmd_weekly_list)
    sp.add_argument("--limit", type=int, default=0, help="只返回前 N 期，0=全部")

    sp = add("weekly-one", "每周必看某一期（popular/series/one）", cmd_weekly_one)
    sp.add_argument("--number", type=int, required=True, help="期数")
    sp.add_argument("--limit", type=int, default=0, help="只返回前 N 条，0=全部")

    sp = add("precious", "入站必刷（popular/precious）", cmd_precious)
    sp.add_argument("--limit", type=int, default=0, help="只返回前 N 条，0=全部")

    sp = add("user", "用户空间信息（space/wbi/acc/info）", cmd_user)
    sp.add_argument("mid", type=int)

    sp = add("user-videos", "用户投稿（space/wbi/arc/search）", cmd_user_videos)
    sp.add_argument("mid", type=int)
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=30)
    sp.add_argument("--order", default="pubdate", help="pubdate/click/stow")
    sp.add_argument("--keyword", default=None)
    add_all(sp, pages=50, items=500)


    sp = add("user-audios", "用户投稿音频列表（music-service/web/song/upper）", cmd_user_audios)
    sp.add_argument("mid", type=int)
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=30)
    sp.add_argument("--order", type=int, default=1, help="1最新 2最多播放 3最多收藏")

    sp = add("user-stat", "粉丝/关注/播放总量（relation/stat + space/upstat）", cmd_user_stat)
    sp.add_argument("mid", type=int)

    sp = add("user-card", "用户名片（web-interface/card）", cmd_user_card)
    sp.add_argument("mid", type=int)
    sp.add_argument("--photo", action="store_true", help="同时请求主页头图")

    sp = add("user-articles", "用户专栏列表（space/wbi/article）", cmd_user_articles)
    sp.add_argument("mid", type=int)
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=30, help="1-30")
    sp.add_argument("--sort", default="publish_time", help="publish_time/view/fav")

    sp = add("following", "关注列表（relation/followings）", cmd_following)
    sp.add_argument("vmid", type=int, nargs="?", default=None, help="目标 mid，默认当前登录账号")
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=50, help="每页条数，默认 50")
    sp.add_argument("--order", choices=("normal", "attention"), default="normal",
                    help="normal=按关注顺序，attention=按最常访问（仅看自己时有效）")

    sp = add("followers", "粉丝列表（relation/followers，最多前 1000 名）", cmd_followers)
    sp.add_argument("vmid", type=int, nargs="?", default=None, help="目标 mid，默认当前登录账号")
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=50, help="每页条数，默认 50")

    sp = add("history", "观看历史（web-interface/history/cursor，游标翻页）", cmd_history)
    sp.add_argument("--type", choices=("all", "archive", "live", "article"), default="all",
                    help="分类筛选：all/archive/live/article")
    sp.add_argument("--ps", type=int, default=20, help="每页条数，接口上限 30")
    sp.add_argument("--max", dest="max_id", type=int, default=None, help="游标：上一页最后一项的目标 id")
    sp.add_argument("--business", default=None,
                    help="游标：上一页最后一项的业务类型 archive/pgc/live/article-list/article")
    sp.add_argument("--view-at", dest="view_at", type=int, default=None,
                    help="游标：上一页最后一项的查看时间戳")

    sp = add("live", "直播间信息（live room/get_info + Master/info）", cmd_live)
    sp.add_argument("room_id", type=int)

    sp = add("live-init", "直播间初始化信息（Room/room_init）", cmd_live_init)
    sp.add_argument("room_id", type=int, help="支持短号")

    sp = add("live-master", "主播信息（Master/info）", cmd_live_master)
    sp.add_argument("uid", type=int)

    sp = add("live-status", "批量主播开播状态（get_status_info_by_uids）", cmd_live_status)
    sp.add_argument("uids", help="多个 mid 用逗号分隔")

    sp = add("live-playurl", "直播流地址（Room/playUrl）", cmd_live_playurl)
    sp.add_argument("cid", type=int, help="真实房间号（非短号）")
    sp.add_argument("--platform", default="web", help="web=http-flv，h5=hls")
    sp.add_argument("--qn", type=int, default=250, help="80流畅 150高清 250超清 400蓝光 10000原画")

    sp = add("live-danmaku-history", "直播间最近弹幕（dM/gethistory）", cmd_live_danmaku_history)
    sp.add_argument("room_id", type=int)
    sp.add_argument("--limit", type=int, default=0, help="只返回前 N 条，0=全部")


    sp = add("live-areas", "直播间分区列表（Area/getList）", cmd_live_areas)
    sp.add_argument("--parent", type=int, default=None, help="只看某个父分区 id")

    sp = add("live-recommend", "直播首页推荐（webMain/getMoreRecList）", cmd_live_recommend)
    sp.add_argument("--limit", type=int, default=20)
    sp.add_argument("--platform", default="web")

    sp = add("live-watch", "轮询直播间并输出开播/下播/标题变化（适合定时任务）", cmd_live_watch)
    sp.add_argument("room_ids", nargs="+", help="一个或多个直播间房间号")
    sp.add_argument("--state", default=os.path.expanduser("~/.bilibili-skill/live_state.json"),
                    help="状态快照文件，用于对比上次结果")

    sp = add("live-record", "录制直播流（必须 --yes，默认 60 秒，仅限有权录制的内容）", cmd_live_record)
    sp.add_argument("room_id", type=int)
    sp.add_argument("--duration", "--seconds", dest="duration", type=int, default=60, help="录制秒数，1-300，默认 60")
    sp.add_argument("--out", default="live-recordings", help="输出目录")
    sp.add_argument("--platform", default="web", choices=("web", "h5"))
    sp.add_argument("--qn", type=int, default=250)
    sp.add_argument("--yes", action="store_true", help="确认录制并写文件")

    sp = add("bangumi", "番剧/影视详情（pgc/view/web/season）", cmd_bangumi)
    g = sp.add_mutually_exclusive_group(required=True)
    g.add_argument("--season-id", type=int, help="ssid")
    g.add_argument("--ep-id", type=int, help="epid")

    sp = add("bangumi-section", "番剧分节：正片/预告/花絮等（pgc/web/season/section）", cmd_bangumi_section)
    sp.add_argument("--season-id", type=int, required=True, help="ssid")


    sp = add("bangumi-timeline", "每日放送时间线（pgc/web/timeline）", cmd_bangumi_timeline)
    sp.add_argument("--types", default="1", help="1番剧 3电影 4国创，可逗号分隔，如 1,4")
    sp.add_argument("--before", type=int, default=0, help="前 N 天，0-7")
    sp.add_argument("--after", type=int, default=6, help="后 N 天，0-7")

    sp = add("bangumi-index", "番剧/影视索引（按年份、地区、状态筛选）", cmd_bangumi_index)
    sp.add_argument("--season-type", type=int, default=1, help="1番剧 2电影 3纪录片 4国创 5电视剧 7综艺")
    sp.add_argument("--page", type=int, default=1)
    sp.add_argument("--ps", type=int, default=50, help="每页条数，默认 50（36 条稿件一次拉完）")
    sp.add_argument("--year", default=None, help="年份区间，如 [2025,2026)")
    sp.add_argument("--area", default=None, help="地区代码，如 2=日本，1,6,7=中国")
    sp.add_argument("--is-finish", type=int, default=None, help="1完结 0连载，不给=全部")
    sp.add_argument("--season-month", type=int, default=None, help="1/4/7/10 季度")
    sp.add_argument("--order", type=int, default=None, help="0更新 1弹幕 2播放 3追番 4评分 5开播 6上映")
    sp.add_argument("--sort", type=int, default=None, help="1升序 0降序")
    sp.add_argument("--season-version", type=int, default=None, help="1正片 2电影 3其他")
    sp.add_argument("--spoken-language", dest="spoken_language_type", type=int, default=None,
                    help="1原声 2中配")
    sp.add_argument("--copyright", default=None, help="版权：1,2,4=其他，3=独家")
    sp.add_argument("--season-status", default=None, help="付费：1免费，2,6付费，4,6大会员")
    sp.add_argument("--release-date", default=None, help="上映日期区间（电影/电视剧/纪录片）")
    sp.add_argument("--style-id", type=int, default=None)
    sp.add_argument("--producer-id", type=int, default=None)

    sp = add("dynamic", "用户动态（polymer feed/space，建议带 Cookie）", cmd_dynamic)
    sp.add_argument("mid", type=int)
    sp.add_argument("--offset", default=None)

    sp = add("fav", "收藏夹内容（v3/fav/resource/list，需 Cookie）", cmd_fav)
    sp.add_argument("media_id", type=int)
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=20, help="1-20")
    add_all(sp, pages=50, items=500)

    sp = add("fav-info", "收藏夹元数据（v3/fav/folder/info）", cmd_fav_info)
    sp.add_argument("media_id", type=int)

    sp = add("fav-ids", "收藏夹内全部对象 id（v3/fav/resource/ids）", cmd_fav_ids)
    sp.add_argument("media_id", type=int)

    sp = add("fav-folders", "收藏夹列表：自己创建的 + 自己收藏的", cmd_fav_folders)
    sp.add_argument("vmid", type=int, nargs="?", default=None, help="目标 mid，默认当前登录账号")
    sp.add_argument("--type", choices=("created", "collected", "all"), default="all",
                    help="created=创建，collected=收藏，all=两者都查")
    sp.add_argument("--pn", type=int, default=1, help="仅对 collected 有效")
    sp.add_argument("--ps", type=int, default=20, help="仅对 collected 有效")

    sp = add("toview", "稍后再看列表（v2/history/toview）", cmd_toview)
    sp.add_argument("--limit", type=int, default=0, help="只返回前 N 条（0=全部）")

    sp = add("series", "用户的合集/视频列表（seasons_series_list）", cmd_series)
    sp.add_argument("vmid", type=int, nargs="?", default=None, help="目标 mid，默认当前登录账号")
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=50, help="每页条数，默认 50（36 条稿件一次拉完）")


    sp = add("collection-videos", "合集/视频列表内的视频明细", cmd_collection_videos)
    sp.add_argument("id", type=int, help="合集 season_id 或视频列表 series_id")
    sp.add_argument("--type", choices=("season", "series"), default="season",
                    help="season=合集（mid 可省略），series=视频列表（必须给 --mid）")
    sp.add_argument("--mid", type=int, default=0, help="创建者 mid；系列必填，合集可省略")
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=50, help="每页条数，默认 50（36 条稿件一次拉完）")
    sp.add_argument("--sort", choices=("asc", "desc"), default=None, help="series 排序：asc 升序，desc 默认")
    sp.add_argument("--sort-reverse", action="store_true", help="season 升序（默认降序）")

    sp = add("article", "专栏文章（article/view）", cmd_article)
    sp.add_argument("id", type=int, help="cvid 数字部分")
    sp.add_argument("--content", action="store_true", help="同时返回去标签的正文文本")

    sp = add("article-info", "专栏基本信息/状态数（article/viewinfo）", cmd_article_info)
    sp.add_argument("id", type=int, help="cvid 数字部分")

    sp = add("article-list", "文集内文章列表（article/list/web/articles）", cmd_article_list)
    sp.add_argument("id", type=int, help="文集 rlid")

    sp = add("audio", "音频歌曲信息（music-service-c/web/song/info，需 Cookie）", cmd_audio)
    sp.add_argument("sid", type=int, help="auid")

    sp = add("audio-lyric", "音频歌词（music-service-c/web/song/lyric）", cmd_audio_lyric)
    sp.add_argument("sid", type=int, help="auid")

    sp = add("danmaku", "弹幕（v1/dm/list.so，deflate XML）", cmd_danmaku)
    sp.add_argument("id", nargs="?", help="bvid/avid；也可只用 --cid")
    sp.add_argument("--cid", type=int)
    sp.add_argument("--limit", type=int, default=0, help="只返回前 N 条（0=全部）")
    sp.add_argument("--save", help="导出文件路径，支持 .ass/.txt/.csv")
    sp.add_argument("--format", dest="save_format", choices=("ass", "txt", "csv"), default=None, help="导出格式，默认按扩展名")

    # ---- 创作中心：只读
    sp = add("creator-stat", "创作中心首页：累计数据 + 昨日增量", cmd_creator_stat)

    sp = add("creator-trend", "近 30 天视频数据增量趋势", cmd_creator_trend)
    sp.add_argument("--type", type=int, default=1, help="1播放 2弹幕 3评论 4分享 5投币 6收藏 7充电 8点赞")

    sp = add("creator-article-trend", "近 30 天专栏增量趋势", cmd_creator_article_trend)
    sp.add_argument("--type", type=int, default=1)

    sp = add("creator-article-stat", "专栏整体状态数据", cmd_creator_article_stat)

    sp = add("creator-compare", "单稿数据对比（archive_diagnose/compare）", cmd_creator_compare)
    sp.add_argument("id", help="bvid/avid")
    sp.add_argument("--t", type=int, help="基准时间戳")
    sp.add_argument("--size", type=int, default=5)

    sp = add("creator-playsource", "播放来源占比（推荐流/搜索/动态…）", cmd_creator_playsource)
    sp = add("creator-dist", "播放分布：粉丝 vs 路人", cmd_creator_dist)

    sp = add("creator-retention", "稿件逐点留存：退出曲线 + 同分区基准 + 完播率", cmd_creator_retention)
    sp.add_argument("target", nargs="?", help="bvid/avid；也可只用 --cid")
    sp.add_argument("--cid", type=int, help="直接给 cid（analyze/graph 只认 cid，不认 bvid）")
    sp.add_argument("--page", type=int, default=1, help="给 target 时取第几 P 的 cid，默认 1")

    sp = add("creator-play-analyze", "播放分析：封标点击率/3秒跳出/互动率/播转粉", cmd_creator_play_analyze)
    sp.add_argument("target", help="bvid/avid")

    sp = add("creator-archive-index", "全稿完播率一览（ps 上限 20）", cmd_creator_archive_index)
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=20, help="1-20，超过 20 会自动收窄（该接口硬上限）")
    sp.add_argument("--order", type=int, default=0)
    add_all(sp, pages=50, items=5000)

    sp = add("creator-trans-fans", "转粉分析：这支稿带来多少新粉 / 播转粉率", cmd_creator_trans_fans)
    sp.add_argument("target", help="bvid/avid")

    sp = add("creator-source", "流量来源占比（替代恒为空的 creator-playsource）", cmd_creator_source)
    sp.add_argument("--period", type=int, default=0)

    sp = add("creator-fans-portrayal", "粉丝画像：年龄/性别/24小时活跃 + 来源渠道", cmd_creator_fans_portrayal)
    sp.add_argument("--period", type=int, default=0)

    sp = add("creator-reply-all", "UP 主稿件评论全量列表（省去逐页拉评论）", cmd_creator_reply_all)
    sp.add_argument("target", nargs="?", help="bvid/avid；也可只用 --oid")
    sp.add_argument("--oid", type=int, help="直接给 aid（与 target 二选一）")
    sp.add_argument("--order", type=int, default=1)
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=20)
    add_all(sp, pages=50, items=5000)

    sp = add("creator-dm-recent", "近期弹幕（带视频内时间点）", cmd_creator_dm_recent)
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=20)
    add_all(sp, pages=50, items=5000)

    sp = add("creator-earnings", "收益总览：首页/结算/提现/权益/激励资格", cmd_creator_earnings)
    sp.add_argument("--period", type=int, default=1)
    sp.add_argument("--with-conf", dest="with_conf", action="store_true",
                    help="附带收益模块配置（incomes/equities 枚举表）")

    sp = add("creator-tag-recommend", "按分区推荐标签（投稿时直接挂）", cmd_creator_tag_recommend)
    sp.add_argument("--tid", type=int, default=122)

    # ---- 创作中心：其余实测只读接口（2026-12-05 全量收录）
    sp = add("creator-overview-num", "核心数字卡片（play/fan/like… 及 *_last）", cmd_creator_overview_num)
    sp.add_argument("--period", type=int, default=0)
    sp.add_argument("--tab", type=int, default=0, help="实测 0/1/2 均可用")

    sp = add("creator-overview-graph", "账号级曲线 tendency/data_tendency/rank", cmd_creator_overview_graph)
    sp.add_argument("--type", required=True, help="必传：play / dm 实测可用，缺了报 20980")
    sp.add_argument("--period", type=int, default=0)

    sp = add("creator-index-stat", "累计总数（比 creator-stat 更全）", cmd_creator_index_stat)

    sp = add("creator-elec-graph", "收益 30 天曲线", cmd_creator_elec_graph)
    sp.add_argument("--period", type=int, default=1)
    sp.add_argument("--typ", type=int, default=0)

    sp = add("creator-elec-num", "收益数字（all/month/custom_total）", cmd_creator_elec_num)
    sp.add_argument("--period", type=int, default=1)

    sp = add("creator-overview-compare", "账号 vs 同类创作者中位数", cmd_creator_overview_compare)
    sp.add_argument("--period", type=int, default=0)
    sp.add_argument("--type", type=int, default=0)

    sp = add("creator-grey", "灰度开关表（判功能是否对账号开放）", cmd_creator_grey)
    sp.add_argument("--scope", default="all", choices=("all",) + tuple(GREY_SCOPES),
                    help="all=全部，或指定 data/account/archive/white/new/web")

    sp = add("creator-data-archive", "单稿数据面板（stat/group/play/area）", cmd_creator_data_archive)
    sp.add_argument("aid", type=int)

    sp = add("creator-archive-limit", "稿件流量限制状态", cmd_creator_archive_limit)
    sp.add_argument("target", help="bvid/avid")

    sp = add("creator-archive-view", "v3 稿件视图（含 state/limit 字段）", cmd_creator_archive_view)
    g = sp.add_mutually_exclusive_group(required=True)
    g.add_argument("--bvid")
    g.add_argument("--aid", type=int)

    sp = add("creator-stat-latest", "稿件结算最新快照（多为 null）", cmd_creator_stat_latest)

    sp = add("creator-fans-num", "粉丝数字卡（follow/unfollow/all_fans）", cmd_creator_fans_num)
    sp.add_argument("--period", type=int, default=0)

    sp = add("creator-fans-graph", "粉丝曲线（type 必传，实测 all_fans）", cmd_creator_fans_graph)
    sp.add_argument("--type", default="all_fans", help="new_fans 报 5000003")
    sp.add_argument("--period", type=int, default=0)

    sp = add("creator-fans-summary", "粉丝概况 + 三个榜单", cmd_creator_fans_summary)
    sp = add("creator-active-trend", "粉丝/非粉丝活跃时段（定发布时间）", cmd_creator_active_trend)

    sp = add("creator-medal", "粉丝勋章：fans/rank/recent/status", cmd_creator_medal)
    sp.add_argument("--what", default="fans", choices=tuple(MEDAL_PATHS))
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=20)

    sp = add("creator-manage-summary", "稿件列表页统计壳（class/apply_count）", cmd_creator_manage_summary)
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=20)
    sp.add_argument("--status", default="pubed", help="pubed/not_pubed/is_pubing，可逗号分隔")

    sp = add("creator-archive-filters", "稿件列表筛选项（sort_fields/play_type）", cmd_creator_archive_filters)

    sp = add("creator-drafts", "草稿箱", cmd_creator_drafts)
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=20)
    add_all(sp, pages=20, items=500)

    sp = add("creator-appeals", "申诉列表（无申诉为 null）", cmd_creator_appeals)
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=20)

    sp = add("creator-subtitle-videos", "字幕管理用：可挂字幕的分P", cmd_creator_subtitle_videos)
    sp.add_argument("aid", nargs="?", type=int, help="稿件 aid（也可用 --aid）")
    sp.add_argument("--aid", dest="aid_opt", type=int, help="与位置参数二选一")

    sp = add("creator-adorders", "商单列表", cmd_creator_adorders)
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=20)

    sp = add("creator-dm-manage", "弹幕管理（带正文 msg 与分类计数）", cmd_creator_dm_manage)
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=20)
    add_all(sp, pages=50, items=5000)

    sp = add("creator-elec-wallet", "充电钱包（balance/bpay）", cmd_creator_elec_wallet)
    sp = add("creator-elec-plan", "充电计划状态", cmd_creator_elec_plan)
    sp = add("creator-elec-income-center", "收益中心入口（多为 null）", cmd_creator_elec_income_center)
    sp = add("creator-earnings-activity", "收益页活动投放位", cmd_creator_earnings_activity)
    sp = add("creator-growup-banner", "激励计划 banner", cmd_creator_growup_banner)
    sp = add("creator-watermark", "水印设置（只读）", cmd_creator_watermark)
    sp = add("creator-switch", "账号开关集合 + 头像", cmd_creator_switch)
    sp = add("creator-set-info", "设置项（自动回复/字幕/下载/mcn）", cmd_creator_set_info)
    sp = add("creator-protection", "创作保护状态", cmd_creator_protection)
    sp = add("creator-season-used", "已被占用的合集位（多为 null）", cmd_creator_season_used)

    sp = add("creator-home", "首页/运营位杂项（白名单直连）", cmd_creator_home)
    sp.add_argument("--what", default="tool", choices=tuple(CREATOR_HOME))
    sp.add_argument("--param", action="append", help="额外查询参数 k=v，可重复（部分运营位需要）")

    sp = add("creator-survey", "稿件操作来源占比（点赞/投币/收藏…）", cmd_creator_survey)
    sp.add_argument("--type", type=int, default=1)

    sp = add("creator-daily", "单稿每日增量快照（本地 JSONL 累积）", cmd_creator_daily)
    sp.add_argument("target", nargs="?", help="bvid/avid；不给则输出最近一天全部稿件")
    sp.add_argument("--type", type=int, default=1, choices=range(1, 9), help="1 播放 2 弹幕 3 评论 4 分享 5 投币 6 收藏 7 充电 8 点赞")
    sp.add_argument("--days", type=int, default=30)
    sp.add_argument("--store", default=DEFAULT_DAILY_STORE, help="JSONL 快照路径")
    sp.add_argument("--no-store", action="store_true", help="只查询，不写本地快照")
    sp.add_argument("--limit", type=int, default=50, help="无 target 时最多显示多少条稿件")

    sp = add("creator-report", "把 creator-daily 的 JSONL 汇总成 Markdown 报告", cmd_creator_report)
    sp.add_argument("--store", default=DEFAULT_DAILY_STORE, help="JSONL 快照路径")
    sp.add_argument("--days", type=int, default=30)
    sp.add_argument("--type", type=int, default=0, choices=range(0, 9), help="只看某个指标 1-8，0=全部")
    sp.add_argument("--limit", type=int, default=10, help="Top 单稿条数")
    sp.add_argument("--out", help="写入 Markdown/HTML 文件；不填直接输出 markdown 字段")
    sp.add_argument("--html", action="store_true", help="输出离线 HTML 看板（--out 以 .html 结尾也自动启用）")
    sp.add_argument("--compare", action="store_true", help="对比上一个同样长度的周期")

    sp = add("creator-rating", "电磁力等级/分数/信用分", cmd_creator_rating)
    sp = add("creator-rating-history", "电磁力近 8 周历史", cmd_creator_rating_history)
    sp.add_argument("--type", type=int, default=1, help="1创作力 2影响力 3信用分")

    sp = add("creator-archives", "创作中心稿件列表（含完整互动数据）", cmd_creator_archives)
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=50, help="每页条数，默认 50（36 条稿件一次拉完）")
    sp.add_argument("--all", action="store_true", help="自动翻页，拉完所有稿件")

    sp = add("creator-archive", "单个稿件的创作中心基础信息", cmd_creator_archive)
    sp.add_argument("aid", type=int)

    sp = add("creator-seasons", "合集列表（含小节）", cmd_creator_seasons)
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--ps", type=int, default=50)

    sp = add("creator-section", "某小节下的视频明细", cmd_creator_section)
    sp.add_argument("--section-id", type=int, dest="section_id", default=None)
    sp.add_argument("--season-id", type=int, default=None,
                    help="兼容旧写法；接口参数其实是小节 ID，优先用 --section-id")

    sp = add("creator-season-aid", "用 aid/bvid 反查它属于哪个合集", cmd_creator_season_aid)
    sp.add_argument("aid", help="avid 或 bvid")

    sp = add("creator-templates", "上传模板列表", cmd_creator_templates)
    sp = add("creator-topics", "话题搜索（投稿挂话题用）", cmd_creator_topics)
    sp.add_argument("--kw", required=True)
    sp.add_argument("--size", type=int, default=10)
    sp = add("creator-topic-types", "话题分类列表", cmd_creator_topic_types)
    sp.add_argument("--type-id", type=int)
    sp = add("creator-tag-check", "标签可用性检查", cmd_creator_tag_check)
    sp.add_argument("tag")
    sp = add("creator-desc-format", "简介规则信息（长度/@ 规则）", cmd_creator_desc_format)
    sp.add_argument("--tid", type=int, default=122)
    sp.add_argument("--copyright", type=int, default=1)
    sp = add("creator-tids", "新版分区 ID 列表", cmd_creator_tids)

    # ---- 创作中心：写操作（默认 dry-run，加 --yes 才发送）
    sp = add("creator-season-create", "创建合集（不可撤销）", cmd_creator_season_create)
    sp.add_argument("--title", required=True)
    sp.add_argument("--desc", default=None)
    sp.add_argument("--cover", default=None, help="封面 URL，先用 creator-cover 上传")
    sp.add_argument("--yes", action="store_true")

    sp = add("creator-season-edit", "编辑合集信息", cmd_creator_season_edit)
    sp.add_argument("--season-id", type=int, required=True)
    sp.add_argument("--title", required=True)
    sp.add_argument("--desc", default=None)
    sp.add_argument("--cover", default=None)
    sp.add_argument("--yes", action="store_true")

    sp = add("creator-season-del", "删除合集（不可恢复）", cmd_creator_season_del)
    sp.add_argument("--season-id", type=int, required=True)
    sp.add_argument("--yes", action="store_true")

    sp = add("creator-section-edit", "编辑合集小节标题", cmd_creator_section_edit)
    sp.add_argument("--section-id", type=int, required=True)
    sp.add_argument("--season-id", type=int, default=None, help="不给则自动从合集列表反查")
    sp.add_argument("--title", required=True)
    sp.add_argument("--yes", action="store_true")

    sp = add("creator-episodes-add", "把稿件加进指定小节", cmd_creator_episodes_add)
    sp.add_argument("--section-id", type=int, required=True)
    sp.add_argument("--aid", required=True, help="bvid/avid")
    sp.add_argument("--cid", type=int, default=None, help="不给则自动从分P列表取")
    sp.add_argument("--title", required=True)
    sp.add_argument("--yes", action="store_true")

    sp = add("creator-season-switch", "把稿件挂到合集/小节（不给 season-id 表示移除）", cmd_creator_season_switch)
    sp.add_argument("--aid", required=True, help="bvid/avid")
    sp.add_argument("--season-id", type=int, default=None)
    sp.add_argument("--section-id", type=int, default=None)
    sp.add_argument("--title", default="")
    sp.add_argument("--yes", action="store_true")

    sp = add("creator-del-dynamic", "删除自己的一条动态（不可恢复）", cmd_creator_del_dynamic)
    sp.add_argument("dyn_id", help="动态 id（dyn_id_str）")
    sp.add_argument("--yes", action="store_true")

    sp = add("creator-del-article", "删除自己的一篇专栏（不可恢复）", cmd_creator_del_article)
    sp.add_argument("cvid", type=int)
    sp.add_argument("--yes", action="store_true")

    sp = add("creator-cover", "上传封面，返回 cover URL；--apply 时顺手写回已发布稿件", cmd_creator_cover)
    sp.add_argument("image", help="本地图片路径（jpg/png）")
    sp.add_argument("--apply", default=None, metavar="AID|BVID",
                    help="上传后把封面写回这条已发布稿件（需同时给 --filename/--tid/--tag）")
    sp.add_argument("--filename", default=None,
                    help="该稿件的上传 key（结束上传的 key 去掉 .mp4）；creator-upload 会回显 upload_key")
    sp.add_argument("--title", default=None, help="不填则自动取现稿标题")
    sp.add_argument("--cid", type=int, default=None, help="不填则取第一个分P")
    sp.add_argument("--tid", type=int, default=None, help="分区 ID，必须照抄原稿")
    sp.add_argument("--tag", default=None, help="标签，逗号分隔，必须照抄原稿")
    sp.add_argument("--desc", default="", help="简介，默认空（会覆盖原简介，请照抄）")
    sp.add_argument("--copyright", type=int, default=1, choices=[1, 2], help="1 自制 / 2 转载")
    sp.add_argument("--yes", action="store_true")

    sp = add("creator-post", "创作中心任意写接口透传（自动带 csrf）", cmd_creator_post)
    sp.add_argument("url")
    sp.add_argument("--method", default="POST")
    sp.add_argument("--param", action="append", help="URL 参数 k=v，可重复")
    sp.add_argument("--json", help="JSON 正文（字符串或 @文件路径）")
    sp.add_argument("--form", action="append", help="表单字段 k=v，可重复")
    sp.add_argument("--yes", action="store_true")

    sp = add("creator-submit", "按官方 JSON 投递稿件（add/v3）", cmd_creator_submit)
    sp.add_argument("json_file")
    sp.add_argument("--yes", action="store_true")

    sp = add("creator-edit", "编辑已有稿件（x/vu/web/edit）", cmd_creator_edit)
    sp.add_argument("json_file")
    sp.add_argument("--yes", action="store_true")

    sp = add("creator-upload", "完整投稿链路：预上传→分片→结束→投递", cmd_creator_upload)
    sp.add_argument("file", help="本地视频文件")
    sp.add_argument("--title", required=True, help="稿件标题（≤80 字）")
    sp.add_argument("--tid", type=int, default=122, help="分区 ID（用 creator-tids 查）")
    sp.add_argument("--tag", required=True, help="标签，逗号分隔，最多 10 个")
    sp.add_argument("--desc", default=None)
    sp.add_argument("--dynamic", default=None, help="粉丝动态文案")
    sp.add_argument("--copyright", type=int, default=1, help="1 自制 2 转载")
    sp.add_argument("--cover", help="本地封面图（会先上传）")
    sp.add_argument("--cover-url", help="已有封面 URL")
    sp.add_argument("--push-dynamic", action="store_true", help="同步推送到动态")
    sp.add_argument("--no-submit", action="store_true", help="只上传文件，不投递稿件")
    sp.add_argument("--probe", action="store_true", help="只跑预上传（不传分片、不投递），验证线路参数")
    sp.add_argument("--yes", action="store_true")

    sp = add("buvid", "领取 buvid3/buvid4（finger/spi）", cmd_buvid)

    sp = add("server-time", "B 站服务器时间戳（report/click/now）", cmd_server_time)

    sp = add("doctor", "自检登录态/WBI/依赖/ffmpeg/服务器时间", cmd_doctor)
    sp.add_argument("--skip-net", action="store_true", help="跳过网络检查")
    sp.add_argument("--json", action="store_true", help="输出机器可读 JSON（默认就是 JSON，保留兼容）")

    sp = add("cache", "本地缓存维护：stats / clear", cmd_cache)
    sp.add_argument("--action", choices=("stats", "clear"), default="stats")
    sp.add_argument("--yes", action="store_true", help="clear 时必须加，才会真删")

    sp = add("login-import", "导入登录态（PiliPlus/浏览器 JSON、cookies.txt、k=v 串）", cmd_login_import)
    sp.add_argument("path", help="账号导出文件路径")
    sp.add_argument("--mid", help="文件里有多个账号时，按 mid 选一个")
    sp.add_argument("--as", dest="profile", help="同时保存为账号档案（字母/数字/._-）")

    sp = add("login-qr", "扫码登录（生成二维码 / 轮询结果）", cmd_login_qr)
    sp.add_argument("--poll", help="轮询指定 qrcode_key 的扫码结果")
    sp.add_argument("--wait", action="store_true", help="生成二维码后原地等待扫码（在终端直接跑时用）")
    sp.add_argument("--poll-timeout", type=int, default=180, help="等待扫码确认的秒数")
    sp.add_argument("--png", help="二维码图片输出路径")

    sp = add("login-status", "查看当前登录态（nav）", cmd_login_status)
    sp = add("login-clear", "删除本地保存的登录态文件", cmd_login_clear)

    sp = add("login-list", "列出本地账号档案（不打印 Cookie 值）", cmd_login_list)
    sp = add("login-use", "切换到某个账号档案；不加 --yes 只预览", cmd_login_use)
    sp.add_argument("name", help="login-list 里的 name")
    sp.add_argument("--yes", action="store_true", help="确认覆盖默认登录态")
    sp = add("login-remove", "删除账号档案；必须 --yes", cmd_login_remove)
    sp.add_argument("name")
    sp.add_argument("--yes", action="store_true")

    sp = add("api-list", "列出 API 文档里的接口目录（477 条）", cmd_api_list)
    sp.add_argument("--group", help="按分组过滤，如 用户 / 直播 / 视频")
    sp.add_argument("--method", default="GET", help="GET/POST/ALL，默认只看 GET")
    sp.add_argument("--search", help="在 slug/标题/URL/分组里搜关键词")
    sp.add_argument("--detail", action="store_true", help="附带参数名与是否必填")
    sp.add_argument("--all", action="store_true", help="包含文档里已失效的接口")
    sp.add_argument("--limit", type=int, default=0, help="只返回前 N 条，0=全部")

    # ---- PiliPlus 收录的补充接口（2026-12-31）
    sp = add("video-status", "我对这支视频的赞/币/藏/关注状态（archive/relation，需登录）", cmd_video_status)
    sp.add_argument("id", help="bvid / avid / 视频链接")

    sp = add("pgc-playurl", "番剧/影视播放地址（pgc/player/web/v2/playurl）", cmd_pgc_playurl)
    sp.add_argument("--ep-id", type=int, required=True, help="分集 ep_id")
    sp.add_argument("--cid", type=int, help="该集 cid，不填就按 ep_id 反查")
    sp.add_argument("--season-id", type=int, help="可选，传了会更准")
    sp.add_argument("--qn", type=int, default=80, help="清晰度：80=1080P 112=1080P+ 120=4K")
    sp.add_argument("--fnval", type=int, default=4048, help="视频流格式，默认 4048(DASH 全特性)")

    sp = add("tv-playurl", "TV/客户端播放地址（x/tv/playurl），appkey 签名", cmd_tv_playurl)
    sp.add_argument("--cid", type=int, required=True, help="视频 cid")
    sp.add_argument("--object-id", type=int, required=True, help="aid（ugc）或 epid（pgc）")
    sp.add_argument("--playurl-type", type=int, default=1, choices=[1, 2], help="1=ugc 普通投稿，2=pgc 番剧影视")
    sp.add_argument("--qn", type=int, default=80, help="清晰度：64=720P 80=1080P 112=1080P+")
    sp.add_argument("--access-key", help="可选，app 端 access_key；会员清晰度需要")

    sp = add("pgc-status", "我对某部番剧的追番状态（pgc/view/web/season/user/status）", cmd_pgc_status)
    sp.add_argument("season_id", type=int)

    sp = add("pgc-index-options", "番剧索引筛选项：地区/年份/风格可取哪些值", cmd_pgc_index_options)
    sp.add_argument("--season-type", type=int, default=1,
                    help="1=番剧 2=电影 3=纪录片 4=国创 5=电视剧 7=综艺")
    sp.add_argument("--type", type=int, default=0, help="0=全部 1=正片 2=电影 3=其他")
    sp.add_argument("--index-type", type=int, help="可选，番剧索引的子类型")

    sp = add("pgc-reviews", "番剧长评/短评列表（pgc/review/long|short/list）", cmd_pgc_reviews)
    sp.add_argument("media_id", type=int, help="番剧 media_id（pgc/view/web/season 的 data.media_id）")
    sp.add_argument("--type", choices=("short", "long"), default="short")
    sp.add_argument("--sort", type=int, default=0, help="0=按时间 1=按热度")
    sp.add_argument("--ps", type=int, default=20, help="每页条数")
    sp.add_argument("--cursor", help="翻页游标")
    sp.add_argument("--limit", type=int, default=0, help="只输出前 N 条，0=全部")

    sp = add("search-trending", "热搜榜（v2/search/trending/ranking）", cmd_search_trending)
    sp.add_argument("--limit", type=int, default=20, help="要几条，默认 20")

    sp = add("history-search", "在我的观看历史里搜关键词（history/search，需登录）", cmd_history_search)
    sp.add_argument("keyword", nargs="?", help="关键词，不填则按时间倒序列出")
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--business", default="all", help="all/archive/live/pgc 等")
    sp.add_argument("--limit", type=int, default=0)

    sp = add("live-playurl-v2", "直播多协议流地址（getRoomPlayInfo，WBI）", cmd_live_playurl_v2)
    sp.add_argument("room_id", type=int)
    sp.add_argument("--qn", type=int, default=10000, help="10000=原画 400=蓝光 250=超清")
    sp.add_argument("--protocol", default="0,1", help="0=flv 1=hls")
    sp.add_argument("--stream-format", dest="stream_format", default="0,1,2",
                    help="流封装：0=flv 1=ts 2=fmp4，逗号分隔")
    sp.add_argument("--codec", default="0,1", help="0=avc 1=hevc")
    sp.add_argument("--hosts", type=int, default=1, help="每个流取几个备用 host，默认 1")
    sp.add_argument("--audio-only", action="store_true")
    sp.add_argument("--limit", type=int, default=0, help="最多输出几条流")

    sp = add("live-danmu-info", "直播间弹幕服务器与鉴权（getDanmuInfo，WBI）", cmd_live_danmu_info)
    sp.add_argument("room_id", type=int)
    sp.add_argument("--show-token", action="store_true", help="打印 token（默认只给长度）")

    sp = add("live-following", "我关注的直播间（web-ucenter/user/following，需登录）", cmd_live_following)
    sp.add_argument("--page", type=int, default=1)
    sp.add_argument("--page-size", type=int, default=9)

    sp = add("live-medals", "粉丝勋章墙（web-ucenter/user/MedalWall）", cmd_live_medals)
    sp.add_argument("--mid", type=int, help="查谁的勋章墙，默认当前登录账号")
    sp.add_argument("--limit", type=int, default=0)

    sp = add("live-rank", "直播间贡献榜（rank/queryContributionRank，WBI）", cmd_live_rank)
    sp.add_argument("room_id", type=int)
    sp.add_argument("--ruid", type=int, help="主播 uid，不填按房间号反查")
    sp.add_argument("--type", choices=("online", "today", "week", "month"), default="online")
    sp.add_argument("--page", type=int, default=1)
    sp.add_argument("--page-size", type=int, default=20)

    sp = add("live-guards", "直播间舰长/提督列表（guard/MainGuardCardAll）", cmd_live_guards)
    sp.add_argument("room_id", type=int)
    sp.add_argument("--ruid", type=int, help="主播 uid，不填按房间号反查")
    sp.add_argument("--page", type=int, default=1)
    sp.add_argument("--page-size", type=int, default=20)

    sp = add("msg-at", "@我的（msgfeed/at，需登录）", cmd_msg_at)
    sp.add_argument("--cursor", type=int, help="上一页 next.id")
    sp.add_argument("--cursor-time", type=int, help="上一页 next.time")
    sp.add_argument("--limit", type=int, default=0)

    sp = add("msg-like", "收到的赞；--detail 看某条动态谁点的赞（需登录）", cmd_msg_like)
    sp.add_argument("--detail", help="card_id：查这条的点赞用户列表")
    sp.add_argument("--pn", type=int, default=1)
    sp.add_argument("--last-mid", type=int, help="--detail 翻页用")
    sp.add_argument("--cursor", type=int)
    sp.add_argument("--cursor-time", type=int)
    sp.add_argument("--limit", type=int, default=0)

    sp = add("esports-match", "电竞赛事信息（esports/match/info）", cmd_esports_match)
    sp.add_argument("cid", type=int, help="赛事 contest id")
    sp.add_argument("--platform", type=int, default=2)

    sp = add("bgm-recommend", "投稿 BGM 推荐（copyright-music-publicity/bgm/recommend_list）", cmd_bgm_recommend)
    sp.add_argument("music_id", help="曲目 music_id，如 MA0000000000 形式")
    sp.add_argument("--limit", type=int, default=20)

    # ---- 私信 / 回复我 / 系统通知（2026-12-31，均需登录）
    sp = add("msg-sessions", "私信会话列表（get_sessions，WBI，需登录）", cmd_msg_sessions)
    sp.add_argument("--session-type", type=int, default=1, help="1=私聊 2=粉丝团/群")
    sp.add_argument("--sort-rule", type=int, default=2, help="2=按时间")
    sp.add_argument("--limit", type=int, default=0)

    sp = add("msg-chat", "跟某个人的私信记录（fetch_session_msgs，WBI，需登录）", cmd_msg_chat)
    sp.add_argument("talker_id", type=int, help="对方 mid，从 msg-sessions 的 talker_id 取")
    sp.add_argument("--size", type=int, default=20, help="一次拉多少条，默认 20")
    sp.add_argument("--session-type", type=int, default=1)
    sp.add_argument("--last-seqno", type=int, help="翻页：上一页最旧的 msg_seqno")

    sp = add("msg-unread", "私信未读数（single_unread，WBI，需登录）", cmd_msg_unread)
    sp.add_argument("--unread-type", type=int, default=0)

    sp = add("msg-reply", "回复我的（msgfeed/reply，需登录）", cmd_msg_reply)
    sp.add_argument("--cursor", type=int)
    sp.add_argument("--cursor-time", type=int)
    sp.add_argument("--limit", type=int, default=0)

    sp = add("msg-sys", "系统通知（message.bilibili.com/x/sys-msg/query_notify_list，需登录）", cmd_msg_sys)
    sp.add_argument("--page-size", type=int, default=20)
    sp.add_argument("--cursor", type=int, help="翻页游标，取上一页最后一条的 cursor")
    sp.add_argument("--limit", type=int, default=0)

    # ---- 私信写接口（默认 dry-run，--yes 才发）
    sp = add("msg-send", "发私信（web_im/send_msg，WBI；默认 dry-run）", cmd_msg_send)
    sp.add_argument("talker_id", type=int, help="对方 mid")
    sp.add_argument("text", help="正文，纯文本")
    sp.add_argument("--dev-id", help="dev_id，不填按 UA 派生一个稳定的")
    sp.add_argument("--yes", action="store_true", help="真的发送")

    sp = add("msg-ack", "把会话标已读（update_ack，WBI；默认 dry-run）", cmd_msg_ack)
    sp.add_argument("talker_id", type=int)
    sp.add_argument("--seqno", type=int, help="标到哪个 seqno，不填取最新一条（=全部已读）")
    sp.add_argument("--yes", action="store_true")

    sp = add("msg-del-session", "删私信会话（remove_session，WBI；默认 dry-run）", cmd_msg_del_session)
    sp.add_argument("talker_id", type=int)
    sp.add_argument("--yes", action="store_true")

    sp = add("msg-top", "置顶/取消置顶会话（set_top，WBI；默认 dry-run）", cmd_msg_top)
    sp.add_argument("talker_id", type=int)
    sp.add_argument("--op-type", type=int, choices=(1, 0), default=1, help="1=置顶 0=取消")
    sp.add_argument("--yes", action="store_true")

    sp = add("msg-dnd", "私信免打扰（set_msg_dnd；默认 dry-run）", cmd_msg_dnd)
    sp.add_argument("talker_id", type=int)
    sp.add_argument("--setting", type=int, default=1, help="1=开 0=关")
    sp.add_argument("--yes", action="store_true")

    sp = add("msg-sys-read", "系统通知标已读（sys-msg/update_cursor；默认 dry-run）", cmd_msg_sys_read)
    sp.add_argument("cursor", type=int, help="标到这个 cursor（取 msg-sys 里某条的 cursor）")
    sp.add_argument("--yes", action="store_true")

    sp = add("msg-sys-del", "删一条系统通知（sys-msg/del_notify_list；默认 dry-run）", cmd_msg_sys_del)
    sp.add_argument("id", type=int, help="msg-sys 输出里的 id")
    sp.add_argument("--type", type=int, default=4)
    sp.add_argument("--yes", action="store_true")

    sp = add("msg-del-feed", "删消息中心一条（msgfeed/del；默认 dry-run）", cmd_msg_del_feed)
    sp.add_argument("id", help="msg-at / msg-reply / msg-like 输出里的 id")
    sp.add_argument("--tp", type=int, default=1, help="1=回复我 2=@我 3=收到的赞")
    sp.add_argument("--yes", action="store_true")

    # ---- PiliPlus 补充端点：每条一个 pp-* 子命令
    _register_pp_commands(add)
    sp = add("pp-list", "列出 PiliPlus 补充端点（pp-* 命令）", cmd_pp_list)
    sp.add_argument("--search", help="按路径或命令名过滤")
    sp.add_argument("--method", choices=("GET", "POST"))
    sp.add_argument("--limit", type=int, default=0)


    sp = add("api", "按文档 slug 调用接口（GET 直接发，POST 默认 dry-run）", cmd_api)
    sp.add_argument("slug", help="api-list 里的 slug，如 x-space-top-arc")
    sp.add_argument("--param", action="append", help="查询参数 k=v，可重复")
    sp.add_argument("--form", action="append", help="表单正文 k=v，可重复（POST 用）")
    sp.add_argument("--json-body", help="JSON 正文（POST 用，给完整 JSON 字符串）")
    sp.add_argument("--yes", action="store_true", help="POST 写操作真发；不加只 dry-run")
    sp.add_argument("--wbi", action="store_true", help="强制 WBI 签名")
    sp.add_argument("--no-wbi", action="store_true", help="即使文档提示 WBI 也不签名")

    sp = add("raw", "任意接口透传（--wbi 可签名）", cmd_raw)
    sp.add_argument("url")
    sp.add_argument("--param", action="append", help="查询参数 k=v，可重复")
    sp.add_argument("--wbi", action="store_true")

    sp = add("completion", "输出 shell 补全脚本（bash/zsh/fish）", cmd_completion)
    sp.add_argument("--shell", choices=("bash", "zsh", "fish"), default="bash")

    return p


_LEADING_FLAGS = {"--pretty": "pretty", "--raw": "raw", "-v": "verbose",
                  "--verbose": "verbose", "--no-cache": "no_cache"}
_LEADING_VALUES = {"--cookie": "cookie", "--cookie-file": "cookie_file", "--ua": "ua",
                   "--referer": "referer", "--timeout": "timeout", "--delay": "delay"}


def _leading_globals(argv) -> dict:
    """收集写在子命令**前面**的全局参数。

    argparse 的 parents 机制有个坑：子命令解析器也带同一批全局参数，
    它没被传值时会把默认值写回 namespace，**覆盖掉**子命令前已经解析好的值。
    表现是 `bili.py --cookie-file X creator-stat` 静默失效、报「未登录」，
    而 `bili.py creator-stat --cookie-file X` 正常。这里把前置值捞回来补上。
    """
    out, i = {}, 0
    while i < len(argv):
        t = str(argv[i])
        if t in _LEADING_FLAGS:
            out[_LEADING_FLAGS[t]] = True
            i += 1
            continue
        if "=" in t and t.split("=", 1)[0] in _LEADING_VALUES:
            k, _, v = t.partition("=")
            out[_LEADING_VALUES[k]] = v
            i += 1
            continue
        if t in _LEADING_VALUES and i + 1 < len(argv):
            out[_LEADING_VALUES[t]] = str(argv[i + 1])
            i += 2
            continue
        if t.startswith("-"):
            i += 1
            continue
        break  # 遇到子命令名即停
    return out


def main(argv=None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    args = build_parser().parse_args(raw_argv)
    for key, val in _leading_globals(raw_argv).items():
        cur = getattr(args, key, None)
        if isinstance(cur, bool) or val is True:
            setattr(args, key, True)
        elif isinstance(cur, int):
            setattr(args, key, int(val))
        elif isinstance(cur, float):
            setattr(args, key, float(val))
        else:
            setattr(args, key, val)
    if getattr(args, "id", None) is None and args.cmd == "danmaku" and not args.cid:
        raise SystemExit("danmaku 需要 bvid/avid 或 --cid")
    client = BiliClient(cookie=args.cookie, ua=args.ua, referer=args.referer,
                        timeout=args.timeout, delay=args.delay,
                        cookie_file=args.cookie_file, verbose=args.verbose,
                        no_cache=args.no_cache)
    try:
        out = args.fn(client, args)
    except BiliError as e:
        payload = compact({"ok": False, "code": e.code, "message": e.message,
                           "hint": CODE_HINT.get(e.code), "url": e.url})
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 2
    except requests.RequestException as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False, indent=2))
        return 3
    print(render_output(out, getattr(args, "format", "json"), args.pretty))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
