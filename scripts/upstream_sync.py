#!/usr/bin/env python3
"""检查上游 API 文档，发现目录变化时更新 skill 目录并可选自动发版。

监控两个源：
  - ILoveScratch2/bilibili-api-collect-new（活跃续作，main）
  - inkn/bilibili-API（原始文档快照，master）

用法：
  python3 scripts/upstream_sync.py --check
  python3 scripts/upstream_sync.py --apply
  python3 scripts/upstream_sync.py --apply --publish

`--check` 只克隆/更新文档并比较目录，不改文件，退出码 0 表示检查成功。
`--apply` 会改目录、文档计数、版本号、CHANGELOG、测试断言，并同步云电脑已安装 skill。
`--publish` 在测试通过后 commit + push；Release 由 CHANGELOG 变更触发。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import shutil
import subprocess
import sys
import time
from collections import Counter

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from build_api_catalog import scan, slugify  # noqa: E402

SOURCES = [
    {"name": "ILoveScratch2/bilibili-api-collect-new", "branch": "main",
     "url": "https://github.com/ILoveScratch2/bilibili-api-collect-new"},
    {"name": "inkn/bilibili-API", "branch": "master",
     "url": "https://github.com/inkn/bilibili-API"},
]
EXTRA_ROW = [
    "member.bilibili.com/x/web/data/archive", "单稿数据（实测补充，文档未收录）",
    "创作中心", "GET", 0, 1, 0, [["aid", "num", 1]],
]
INSTALLED_SKILL = pathlib.Path(
    "/home/user/.doubao/agent_mode/workspace/.user_skills/bilibili"
)
CATALOG_HEADER = (
    "# 由 scripts/build_api_catalog.py 从 bilibili-API-collect 文档快照自动生成，勿手改。\n"
    "# 字段：slug, 标题, 分组, URL, 方法, 是否失效, 是否提示 Cookie, 是否提示 WBI, 参数[name,type,required]\n"
)


def run(cmd: list[str], cwd: pathlib.Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, text=True,
                          capture_output=True, check=check)


def load_catalog(path: pathlib.Path) -> list[list]:
    text = path.read_text(encoding="utf-8")
    m = re.search(r"CATALOG = (.+)\n?$", text)
    if not m:
        raise RuntimeError(f"{path} 里没有 CATALOG")
    return json.loads(m.group(1))


def fetch_source(source: dict, cache_dir: pathlib.Path) -> dict:
    key = source["name"].replace("/", "__")
    dest = cache_dir / key
    branch = source["branch"]
    if (dest / ".git").exists():
        try:
            run(["git", "fetch", "--depth", "1", "origin", branch], cwd=dest)
            run(["git", "reset", "--hard", f"origin/{branch}"], cwd=dest)
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"更新 {source['name']} 失败：{exc.stderr.strip()}") from exc
    else:
        if dest.exists():
            shutil.rmtree(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            run(["git", "clone", "--depth", "1", "--branch", branch,
                 source["url"], str(dest)])
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"克隆 {source['name']} 失败：{exc.stderr.strip()}") from exc
    if not (dest / "docs").is_dir():
        raise RuntimeError(f"{source['name']} 没有 docs 目录")
    head = run(["git", "rev-parse", "HEAD"], cwd=dest).stdout.strip()
    return {"name": source["name"], "path": dest, "head": head, "docs": dest / "docs"}


def merge_catalog(current: list[list], docs_sources: list[dict]) -> tuple[list[list], set[str], set[str], set[str]]:
    """当前目录只增不减；同 URL 用较新的文档字段覆盖，但保留已有 slug。"""
    current_by_url = {row[3]: row for row in current}
    scanned: dict[str, list] = {}
    for item in docs_sources:
        for row in scan(item["docs"]):
            scanned.setdefault(row[0], row)

    merged = []
    added_urls, changed_urls = set(), set()
    for row in current:
        new = scanned.get(row[3])
        if new is None:
            merged.append(row)
            continue
        new_row = [row[0], new[1], new[2], new[0], new[3], new[4], new[5], new[6], new[7]]
        if new_row[1:] != row[1:]:
            changed_urls.add(row[3])
        merged.append(new_row)

    used_slugs = {row[0] for row in merged}
    for url, row in scanned.items():
        if url in current_by_url:
            continue
        base = slugify(url)
        slug = base
        if slug in used_slugs:
            host = url.partition("/")[0].split(".")[0]
            slug = f"{base}-{host}"
            n = 2
            while slug in used_slugs:
                slug = f"{base}-{host}-{n}"
                n += 1
        used_slugs.add(slug)
        added_urls.add(url)
        merged.append([slug, row[1], row[2], row[0], row[3], row[4], row[5], row[6], row[7]])

    # 实测补充接口始终保留；文档若已经收录，则沿用文档字段。
    extra_url = EXTRA_ROW[0]
    if extra_url not in {row[3] for row in merged}:
        slug = slugify(extra_url)
        while slug in used_slugs:
            slug += "-member"
        used_slugs.add(slug)
        merged.append([slug, EXTRA_ROW[1], EXTRA_ROW[2], EXTRA_ROW[0],
                       EXTRA_ROW[3], EXTRA_ROW[4], EXTRA_ROW[5], EXTRA_ROW[6], EXTRA_ROW[7]])

    upstream_urls = set(scanned)
    removed = {row[3] for row in current} - upstream_urls - {extra_url}
    return merged, added_urls, changed_urls, removed


def render_catalog(rows: list[list]) -> str:
    return CATALOG_HEADER + "CATALOG = " + json.dumps(
        rows, ensure_ascii=False, separators=(",", ":")) + "\n"


def render_reference(rows: list[list], sources: list[dict], date: str) -> str:
    total = len(rows)
    get = sum(1 for r in rows if r[4] == "GET")
    post = sum(1 for r in rows if r[4] == "POST")
    dep = sum(int(r[5]) for r in rows)
    groups = Counter(r[2] for r in rows).most_common()
    group_text = "、".join(f"{g} {n}" for g, n in groups)
    doc_count = total - 1
    source_text = "、".join(f"`{s['name']}`" for s in sources)
    lines = [
        "# API 文档全量目录", "",
        f"> 由 {source_text} 的 docs 合并（**{doc_count} 个去重接口**）+ **1 个实测补充**自动生成，{date} 快照。",
        "> 用途：查 slug 后直接用 `python scripts/bili.py api <slug> --param k=v`；POST 默认 dry-run，加 `--yes` 才发送。",
        "", "## 统计", "",
        f"- 总计 **{total}** 个接口：GET {get}（其中失效 {dep}）、POST {post}；文档 {doc_count} + 实测补充 1。",
        f"- 分组：{group_text}",
        "- 目录 host 覆盖 `api.`、`member.`、`passport.`、`app.`、`manga.`、`big.`、`music.`、`link.`、`pay.`、`message.`、`account.`、`customerservice.`、`s.search.`、`api.biliapi` 等 B 站接口域名。",
        "- 单稿逐日播放曲线：文档中没有历史逐日序列端点；`x/web/data/archive` 只返回昨日结算聚合，`x/web/data/survey` 只返回上一天单稿增量，`x/web/data/pandect` 只返回全账号 30 天总量。逐日曲线只能每天调用 `creator-survey` 自行落库累积。",
        "", "## 用法", "", "```bash",
        "python -X utf8 scripts/bili.py api-list --group 创作中心 --detail",
        "python -X utf8 scripts/bili.py api x-web-index-stat --cookie-file scripts/bili_cookie.txt",
        "python -X utf8 scripts/bili.py api x-web-data-survey --param type=1 --cookie-file scripts/bili_cookie.txt",
        "python -X utf8 scripts/bili.py api x-web-data-archive --param aid=115637078726572 --cookie-file scripts/bili_cookie.txt",
        "```", "", "## 全量接口", "",
        "| 分组 | slug | 标题 | 方法 | 鉴权提示 | 关键参数 |",
        "|---|---|---|---|---|---|",
    ]
    for slug, title, group, url, method, dep_flag, cookie, wbi, params in rows:
        auth = "Cookie" if cookie else ("WBI" if wbi else "无")
        param_text = ", ".join(f"{p[0]}*" if p[2] else p[0] for p in params) or "—"
        title = str(title).replace("|", "\\|")
        lines.append(f"| {group} | `{slug}` | {title} | {method} | {auth} | {param_text} |")
    return "\n".join(lines) + "\n"


def replace_counts(text: str, old: dict, new: dict) -> str:
    pairs = [
        (f"文档 {old['doc']} + 实测补充 1 = {old['total']} 个接口",
         f"文档 {new['doc']} + 实测补充 1 = {new['total']} 个接口"),
        (f"共 {old['doc']} 个接口，加 1 个实测补充共 {old['total']} 个（GET {old['get']} / POST {old['post']}）",
         f"共 {new['doc']} 个接口，加 1 个实测补充共 {new['total']} 个（GET {new['get']} / POST {new['post']}）"),
        (f"列出 {old['total']} 个接口（文档 {old['doc']} + 补充 1）",
         f"列出 {new['total']} 个接口（文档 {new['doc']} + 补充 1）"),
        (f"{old['total']} 个接口的全量目录（文档 {old['doc']} + 补充 1）",
         f"{new['total']} 个接口的全量目录（文档 {new['doc']} + 补充 1）"),
        (f"**{old['total']} 个接口（文档 {old['doc']} + 实测补充 1）**（GET {old['get']} / POST {old['post']}）",
         f"**{new['total']} 个接口（文档 {new['doc']} + 实测补充 1）**（GET {new['get']} / POST {new['post']}）"),
        (f"**{old['total']} endpoints ({old['doc']} from the docs + 1 verified supplement)** ({old['get']} GET / {old['post']} POST)",
         f"**{new['total']} endpoints ({new['doc']} from the docs + 1 verified supplement)** ({new['get']} GET / {new['post']} POST)"),
        (f"{old['total']} 个接口（文档 {old['doc']} + 实测补充 1）",
         f"{new['total']} 个接口（文档 {new['doc']} + 实测补充 1）"),
        (f"接口目录（{old['total']} 条）", f"接口目录（{new['total']} 条）"),
        (f"“已失效”的 {old['dep']} 个接口", f"“已失效”的 {new['dep']} 个接口"),
        (f"assertEqual(len(bili.CATALOG), {old['total']})",
         f"assertEqual(len(bili.CATALOG), {new['total']})"),
        (f'assertEqual(methods.count("GET"), {old["get"]})',
         f'assertEqual(methods.count("GET"), {new["get"]})'),
        (f'assertEqual(methods.count("POST"), {old["post"]})',
         f'assertEqual(methods.count("POST"), {new["post"]})'),
    ]
    for a, b in pairs:
        text = text.replace(a, b)
    return text


def bump_minor(version: str) -> str:
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
    if not m:
        raise RuntimeError(f"VERSION 不是 x.y.z：{version}")
    return f"{m.group(1)}.{int(m.group(2)) + 1}.0"


def apply_changes(root: pathlib.Path, rows: list[list], sources: list[dict],
                  old_rows: list[list], added: set[str], changed: set[str],
                  date: str, installed: pathlib.Path) -> dict:
    (root / "scripts/api_catalog.py").write_text(render_catalog(rows), encoding="utf-8")

    old = {
        "total": len(old_rows),
        "doc": len(old_rows) - 1,
        "get": sum(1 for r in old_rows if r[4] == "GET"),
        "post": sum(1 for r in old_rows if r[4] == "POST"),
        "dep": sum(int(r[5]) for r in old_rows),
    }
    new = {
        "total": len(rows),
        "doc": len(rows) - 1,
        "get": sum(1 for r in rows if r[4] == "GET"),
        "post": sum(1 for r in rows if r[4] == "POST"),
        "dep": sum(int(r[5]) for r in rows),
    }
    old_version = ""
    bili_path = root / "scripts/bili.py"
    bili_text = bili_path.read_text(encoding="utf-8")
    m = re.search(r'^VERSION\s*=\s*"([^"]+)"', bili_text, re.M)
    if not m:
        raise RuntimeError("scripts/bili.py 里没有 VERSION")
    old_version = m.group(1)
    new_version = bump_minor(old_version)

    bili_text = bili_text.replace(f'VERSION = "{old_version}"', f'VERSION = "{new_version}"')
    bili_text = replace_counts(bili_text, old, new)
    bili_path.write_text(bili_text, encoding="utf-8")

    for rel in ["SKILL.md", "README.md", "README.en.md", "AI_DISCLOSURE.md", "tests/test_helpers.py"]:
        path = root / rel
        text = path.read_text(encoding="utf-8")
        text = replace_counts(text, old, new)
        text = text.replace(f"v{old_version}", f"v{new_version}")
        text = text.replace(f"bili.py {old_version}", f"bili.py {new_version}")
        path.write_text(text, encoding="utf-8")

    (root / "references/api-catalog.md").write_text(render_reference(rows, sources, date), encoding="utf-8")

    added_lines = [f"- 新增 `{u}`（{next(r[2] for r in rows if r[3] == u)}）" for u in sorted(added)[:20]]
    if len(added) > 20:
        added_lines.append(f"- 另有 {len(added) - 20} 个新增接口，见 `references/api-catalog.md`")
    changed_lines = [f"- 更新 `{u}` 的标题/方法/参数" for u in sorted(changed)[:20]]
    if len(changed) > 20:
        changed_lines.append(f"- 另有 {len(changed) - 20} 个接口字段变化")

    changelog_path = root / "CHANGELOG.md"
    changelog = changelog_path.read_text(encoding="utf-8")
    entry = [f"## [{new_version}] - {date}", "",
             "### Changed", "",
             f"- 自动同步上游 API 文档：{old['total']} → {new['total']} 条（文档 {old['doc']} → {new['doc']}，实测补充 1）；GET {old['get']} → {new['get']}、POST {old['post']} → {new['post']}。",
             f"- 目录更新：新增 {len(added)} 条，字段变化 {len(changed)} 条；失效接口 {old['dep']} → {new['dep']}。"]
    entry += added_lines + changed_lines
    entry += ["", "### Notes", "",
              "- 由 `scripts/upstream_sync.py` 自动生成；当前目录只增不减，上游删除的接口仍保留。", ""]
    entry_text = "\n".join(entry)
    m = re.search(r"(?m)^##\s*\[", changelog)
    if m:
        changelog = changelog[:m.start()] + entry_text + "\n\n" + changelog[m.start():]
    else:
        changelog = entry_text + "\n\n" + changelog
    changelog_path.write_text(changelog, encoding="utf-8")

    sync_ops = []
    if installed.exists():
        for rel in ["SKILL.md", "references/api-catalog.md", "scripts/api_catalog.py"]:
            src = root / rel
            dst = installed / rel
            if src.exists() and dst.parent.exists():
                sync_ops.append((str(src), str(dst)))

    return {"old": old, "new": new, "old_version": old_version,
            "new_version": new_version, "sync_ops": sync_ops}


def wait_for_release(version: str, timeout: int = 180) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        p = run(["gh", "release", "view", f"v{version}", "--json", "url,assets"], check=False)
        if p.returncode == 0:
            data = json.loads(p.stdout)
            return {"status": "published", "url": data.get("url"),
                    "assets": [a.get("name") for a in data.get("assets", [])]}
        time.sleep(10)
    return {"status": "pending", "note": "GitHub Actions 尚未完成，稍后可在 Release 页面确认"}


def main() -> int:
    ap = argparse.ArgumentParser(description="同步上游 B 站 API 文档并更新 skill")
    ap.add_argument("--check", action="store_true", help="只检查，不改文件")
    ap.add_argument("--apply", action="store_true", help="应用目录和版本变更")
    ap.add_argument("--publish", action="store_true", help="提交、推送并等待 Release")
    ap.add_argument("--repo-root", default=str(REPO_ROOT))
    ap.add_argument("--cache-dir", default=str(pathlib.Path.home() / ".bilibili-skill" / "upstream"))
    ap.add_argument("--installed-skill", default=str(INSTALLED_SKILL))
    args = ap.parse_args()
    if not (args.check or args.apply):
        args.check = True
    root = pathlib.Path(args.repo_root).resolve()
    cache = pathlib.Path(args.cache_dir).expanduser()

    result = {"repo": str(root), "sources": [], "changed": False,
              "added": [], "modified": [], "removed_upstream": []}
    try:
        if args.apply:
            dirty = run(["git", "status", "--porcelain"], cwd=root).stdout.strip()
            if dirty:
                raise RuntimeError("工作区不干净，拒绝自动同步；请先处理未提交改动")
            run(["git", "fetch", "origin", "main"], cwd=root)
            merge = run(["git", "merge", "--ff-only", "origin/main"], cwd=root, check=False)
            if merge.returncode != 0:
                raise RuntimeError(f"本地 main 无法快进到 origin/main：{merge.stderr.strip()}")
        fetched = [fetch_source(s, cache) for s in SOURCES]
        result["sources"] = [{"name": f["name"], "head": f["head"]} for f in fetched]
        old_catalog_path = root / "scripts/api_catalog.py"
        old_rows = load_catalog(old_catalog_path)
        rows, added, changed, removed = merge_catalog(old_rows, fetched)
        result.update({
            "changed": bool(added or changed),
            "added": sorted(added), "modified": sorted(changed),
            "removed_upstream": sorted(removed),
            "total_before": len(old_rows), "total_after": len(rows),
            "document_before": len(old_rows) - 1, "document_after": len(rows) - 1,
        })
        if not result["changed"]:
            result["message"] = "上游目录无变化"
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.check:
            result["message"] = "检测到上游目录变化（--check 未写文件）"
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0

        (pathlib.Path("/tmp/_upstream_old_catalog.py")).write_text(
            render_catalog(old_rows), encoding="utf-8")
        today = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date().isoformat()
        applied = apply_changes(root, rows, fetched, old_rows, added, changed,
                                today,
                                pathlib.Path(args.installed_skill))
        result.update({"version_before": applied["old_version"],
                       "version_after": applied["new_version"],
                       "counts_before": applied["old"], "counts_after": applied["new"],
                       "sync_ops": applied["sync_ops"]})

        test = run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=root, check=False)
        result["tests"] = {"returncode": test.returncode,
                           "tail": (test.stderr or test.stdout).strip().splitlines()[-8:]}
        if test.returncode != 0:
            patch = run(["git", "diff"], cwd=root).stdout
            pathlib.Path("/tmp/upstream_sync_failed.patch").write_text(patch, encoding="utf-8")
            run(["git", "reset", "--hard", "HEAD"], cwd=root)
            raise RuntimeError("测试失败，已回滚；diff 保存在 /tmp/upstream_sync_failed.patch")

        synced = []
        for src, dst in result.pop("sync_ops", []):
            shutil.copy2(src, dst)
            synced.append(dst)
        result["synced"] = synced

        if not args.publish:
            result["message"] = "已更新文件和云电脑 skill；未发布"
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0

        run(["git", "add", "-A"], cwd=root)
        commit = run(["git", "commit", "-m",
                      f"chore: sync upstream API catalog ({applied['new_version']})"], cwd=root, check=False)
        if commit.returncode != 0:
            raise RuntimeError(f"git commit 失败：{commit.stderr.strip()}")
        push = run(["git", "push", "origin", "main"], cwd=root, check=False)
        result["pushed"] = push.returncode == 0
        result["push_error"] = push.stderr.strip() if push.returncode else ""
        if push.returncode != 0:
            raise RuntimeError(f"git push 失败：{push.stderr.strip()}")
        result["release"] = wait_for_release(applied["new_version"])
        result["message"] = "已提交并推送，Release 已触发"
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        result["error"] = str(exc)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
