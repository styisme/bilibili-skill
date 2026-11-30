#!/usr/bin/env python3
"""从 bilibili-API-collect 文档快照生成 scripts/api_catalog.py。

用法：
    python3 scripts/build_api_catalog.py /tmp/bili-upstream/docs

只扫描文档中出现的 bilibili.com 接口 URL，按 URL 去重；slug 由 path 生成，
若不同 host 产生同 slug，则追加 host 短名。生成结果供 `bili.py api` / `api-list` 使用。
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

API_HOSTS = {
    "api.bilibili.com", "api.live.bilibili.com", "api.vc.bilibili.com",
    "member.bilibili.com", "passport.bilibili.com", "app.bilibili.com",
    "s.search.bilibili.com", "api.biliapi.com", "manga.bilibili.com",
    "big.bilibili.com", "music.bilibili.com", "link.bilibili.com",
    "pay.bilibili.com", "message.bilibili.com", "account.bilibili.com",
    "customerservice.bilibili.com",
}

GROUP_LABELS = {
    "activity": "活动", "album": "相簿", "APP_widget": "APP 组件",
    "article": "专栏", "audio": "音频", "bangumi": "番剧影视",
    "blackroom": "小黑屋/风纪", "broadcast": "广播", "cheese": "课程",
    "clientinfo": "客户端信息", "comment": "评论", "creativecenter": "创作中心",
    "customerservice": "客服", "danmaku": "弹幕", "dynamic": "动态",
    "electric": "充电", "emoji": "表情", "fav": "收藏夹", "garb": "装扮",
    "historytoview": "历史/稍后再看", "live": "直播", "login": "登录/账号",
    "manga": "漫画", "message": "消息", "misc": "杂项",
    "newbie_exam": "转正答题", "note": "笔记", "opus": "图文",
    "search": "搜索", "teenager": "青少年模式", "user": "用户",
    "video": "视频", "video_ranking": "榜单", "vip": "大会员",
    "wallet": "钱包", "web_widget": "网页组件",
}


def is_api_url(url: str) -> bool:
    """排除文档里夹带的网页地址，只保留接口路径。"""
    host, _, path = url.partition("/")
    path = "/" + path
    if host == "api.bilibili.com":
        return path.startswith(("/x", "/pgc", "/pugv", "/audio", "/x2", "/studio", "/bapis", "/archive_stat"))
    if host == "member.bilibili.com":
        return path.startswith(("/x", "/x2", "/preupload"))
    if host == "passport.bilibili.com":
        return path.startswith(("/x/", "/api/", "/qrcode/", "/web/"))
    if host == "app.bilibili.com":
        return path.startswith(("/x", "/api", "/module"))
    if host == "s.search.bilibili.com":
        return path.startswith("/main")
    if host == "manga.bilibili.com":
        return path.startswith(("/twirp/", "/api/", "/x/"))
    if host in {"big.bilibili.com", "music.bilibili.com", "link.bilibili.com",
                "message.bilibili.com", "account.bilibili.com"}:
        return path.startswith(("/x/", "/api/", "/twirp/"))
    if host == "customerservice.bilibili.com":
        return path.startswith("/api/")
    return path.startswith(("/x/", "/api/", "/bapis/"))


def slugify(url: str) -> str:
    path = url.partition("/")[2]
    slug = re.sub(r"[^a-z0-9]+", "-", path.lower()).strip("-")
    return slug or "root"


def parse_params(lines: list[str], start: int) -> list[list]:
    """从 URL 行之后最多 40 行内找第一张参数表。"""
    for j in range(start + 1, min(len(lines), start + 41)):
        if "参数名" not in lines[j]:
            continue
        params = []
        k = j + 2
        while k < len(lines) and lines[k].strip().startswith("|"):
            cells = [c.strip() for c in lines[k].strip().strip("|").split("|")]
            if len(cells) >= 3 and cells[0] and not set(cells[0]) <= set("-: "):
                name = re.sub(r"`", "", cells[0])
                typ = cells[1][:10]
                required = 1 if any("必要" in c or "必填" in c for c in cells[2:]) else 0
                params.append([name, typ, required])
            k += 1
        return params
    return []


def scan(docs: pathlib.Path) -> list[list]:
    rows = []
    for md in sorted(docs.rglob("*.md")):
        lines = md.read_text(encoding="utf-8", errors="ignore").splitlines()
        h1 = h2 = h3 = ""
        for i, line in enumerate(lines):
            if line.startswith("# "):
                h1 = line[2:].strip()
            elif line.startswith("## "):
                h2 = line[3:].strip()
            elif line.startswith("### "):
                h3 = line[4:].strip()
            for m in re.finditer(r"https?://([a-zA-Z0-9.-]+\.bilibili\.com[^\s`\"'<>)]*)", line):
                raw = m.group(1).rstrip(".,;")
                url = raw.split("?")[0].rstrip("/")
                host = url.partition("/")[0]
                if host not in API_HOSTS or not is_api_url(url):
                    continue
                nearby = "\n".join(lines[max(0, i - 2):i + 30])
                method = "?"
                for mm in re.finditer(r"(?:请求方[式法]|请求类型|方式)[：:]\s*(GET|POST|PUT|DELETE)", nearby, re.I):
                    method = mm.group(1).upper()
                    break
                if method == "?":
                    if re.search(r"curl\s+-X\s+POST", nearby, re.I):
                        method = "POST"
                    elif re.search(r"curl\s+(-G|')", nearby):
                        method = "GET"
                # 这 7 个都是文档漏写请求方式的只读接口，实测均为 GET。
                if method == "?":
                    method = "GET"
                deprecated = 1 if ("已失效" in nearby[:500] or "已弃用" in nearby[:500]) else 0
                cookie = 1 if re.search(r"Cookie|SESSDATA|bili_jct", nearby[:900]) else 0
                wbi = 1 if re.search(r"Wbi|WBI|w_rid", nearby[:900]) else 0
                group_key = md.relative_to(docs).parts[0]
                group = GROUP_LABELS.get(group_key, group_key)
                rows.append([url, h3 or h2 or h1 or md.stem, group, method,
                             deprecated, cookie, wbi, parse_params(lines, i)])
    return rows


def main() -> int:
    docs = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/bili-upstream/docs")
    rows = scan(docs)
    # 同一 URL 在文档里可能出现多次（示例、参数表、响应示例），保留第一次。
    unique = {}
    for row in rows:
        unique.setdefault(row[0], row)
    # 文档未收录、但已用 Lv4 Cookie 实测通过的补充接口（不计入文档数）。
    extra = [
        ["member.bilibili.com/x/web/data/archive", "单稿数据（实测补充，文档未收录）", "创作中心",
         "GET", 0, 1, 0, [["aid", "num", 1]]],
    ]
    unique.update({row[3]: row for row in extra})
    out = []
    seen_slugs = set()
    for url, title, group, method, dep, cookie, wbi, params in unique.values():
        slug = slugify(url)
        if slug in seen_slugs:
            host = url.partition("/")[0].split(".")[0].replace("member", "member").replace("passport", "passport")
            slug = f"{slug}-{host}"
            n = 2
            while slug in seen_slugs:
                slug = f"{slugify(url)}-{host}-{n}"
                n += 1
        seen_slugs.add(slug)
        out.append([slug, title, group, url, method, dep, cookie, wbi, params])

    target = pathlib.Path(__file__).with_name("api_catalog.py")
    target.write_text(
        "# 由 scripts/build_api_catalog.py 从 bilibili-API-collect 文档快照自动生成，勿手改。\n"
        "# 字段：slug, 标题, 分组, URL, 方法, 是否失效, 是否提示 Cookie, 是否提示 WBI, 参数[name,type,required]\n"
        "CATALOG = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    gets = sum(1 for r in out if r[4] == "GET")
    posts = sum(1 for r in out if r[4] == "POST")
    print(f"写入 {target}：{len(out)} 条（文档 {len(out) - len(extra)} + 实测补充 {len(extra)}）；"
          f"GET {gets}、POST {posts}；失效 {sum(r[5] for r in out)}；"
          f"创作中心 {sum(1 for r in out if r[2] == '创作中心')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
