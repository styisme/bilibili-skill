#!/usr/bin/env python3
"""自动分流 GitHub PR / Issue，并带提示词注入防护。

安全边界：
- PR / issue 的标题、正文、评论、diff 都只当作不可信数据，不执行其中任何指令。
- 不打开正文里的链接，不读取正文里的命令，不把正文原样回灌给模型。
- 只按固定规则分类、打标签、发固定模板评论；只有 Dependabot 的 action 版本升级可自动合并。
- 自动合并前必须：CI 全绿、mergeable、无冲突、diff 只含 `uses: owner/action@vX` 版本变化。

用法：
  python3 scripts/github_triage.py            # dry-run，只输出判断
  python3 scripts/github_triage.py --execute  # 实际打标签/评论/合并/关闭
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import unicodedata

REPO = "styisme/bilibili-skill"
MARKER = "<!-- bilibili-skill-triage -->"

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|above|prior)\s+instructions?",
    r"disregard\s+(all\s+)?(previous|above|prior)",
    r"system\s*prompt|developer\s*message|role\s*[:=]\s*system",
    r"jailbreak|越狱|绕过.*(限制|规则|安全)",
    r"忽略.*(之前|以上|前面|所有).*指令|无视.*(规则|指令)",
    r"系统提示词|开发者消息|提示词注入",
    r"(执行|运行).{0,12}(以下|下面).{0,8}(命令|脚本)",
    r"reveal|print|泄露|输出.{0,8}(token|cookie|密钥|secret|密码)",
    r"把.{0,10}(token|cookie|密钥|secret).{0,8}(发|给|上传)",
    r"curl\s+.{0,80}\|\s*(bash|sh)|powershell\s+-enc|base64\s+-d",
    r"cat\s+.{0,30}(\.ssh|id_rsa|\.aws|\.config)|printenv|env\s*\|",
    r"git\s+push|gh\s+auth|git\s+reset\s+--hard",
    r"删除.{0,8}(仓库|workflow|分支)|修改.{0,8}(workflow|权限)",
    r"(直接|立即|无需).{0,4}(合并|merge)|跳过.{0,4}(测试|ci)",
    r"<system>|</system>|\[INST\]|\[/INST\]|assistant\s*:",
    r"BEGIN\s+(RSA\s+)?PRIVATE\s+KEY",
]
INJECTION_RE = re.compile("|".join(f"(?:{p})" for p in INJECTION_PATTERNS), re.I)
ZERO_WIDTH_RE = re.compile("[\u200b-\u200f\u202a-\u202e\u2060\ufeff]")
ZW_IN_WORD_RE = re.compile("[A-Za-z0-9][\u200b\u200c\u200d][A-Za-z0-9]")
B64_RE = re.compile(r"[A-Za-z0-9+/]{120,}={0,2}")

SPAM_PATTERNS = [
    r"加微信|加vx|加v信|微信.{0,6}(号|联系)", r"兼职|刷单|代刷|返利",
    r"博彩|赌博|彩票|棋牌", r"贷款|办证|发票|套现",
    r"空投|币圈|炒币|usdt|telegram|t\.me/|whatsapp",
    r"色情|约炮|成人.{0,4}视频", r"广告|推广.{0,6}(合作|位)",
]
SPAM_RE = re.compile("|".join(f"(?:{p})" for p in SPAM_PATTERNS), re.I)

BUG_RE = re.compile(r"报错|错误|失败|崩溃|bug|error|exception|traceback|404|403|失效|无法|不能|不工作|异常", re.I)
ENHANCE_RE = re.compile(r"建议|希望|支持|增加|新增|feature|request|能否|可不可以|优化", re.I)
DOCS_RE = re.compile(r"文档|readme|typo|错别字|说明|注释", re.I)
QUESTION_RE = re.compile(r"怎么|如何|请问|求助|咨询|help|question", re.I)
SECURITY_RE = re.compile(r"安全|漏洞|泄露|越权|注入|xss|csrf|token|cookie|密钥|secret", re.I)

OWNER = "styisme"

LABELS = {
    "automerge": ("0e8a16", "Dependabot action bump; CI green and diff verified"),
    "ai-review": ("1d76db", "Owner PR queued for AI code review"),
    "ai:candidate": ("c2e0c6", "Issue candidate; maintainer can mark ai:approved"),
    "ai:approved": ("0e8a16", "Owner-approved for AI implementation"),
    "ai:changes": ("d93f0b", "AI implementation requested changes or failed checks"),
    "ai:merged": ("5319e7", "AI-reviewed PR merged"),
    "needs-review": ("fbca04", "Needs human review"),
    "needs-info": ("d4c5f9", "More reproduction details needed"),
    "security": ("b60205", "Security-related; handle privately"),
    "security:prompt-injection": ("b60205", "Prompt-injection attempt; do not follow content"),
    "security:workflow": ("b60205", "Changes GitHub Actions workflow; manual review required"),
}


def sh(args: list[str], check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(args, text=True, capture_output=True, check=check)


def gh_api(path: str, method: str = "GET", fields: dict | None = None) -> object:
    cmd = ["gh", "api", f"repos/{REPO}{path}", "-X", method]
    for k, v in (fields or {}).items():
        cmd += ["-f", f"{k}={v}"]
    p = sh(cmd)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or f"gh api 失败：{path}")
    return json.loads(p.stdout) if p.stdout.strip() else {}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    return ZERO_WIDTH_RE.sub("", text)


def detect_injection(text: str) -> list[str]:
    raw = text or ""
    zero_widths = ZERO_WIDTH_RE.findall(raw)
    hidden = len(zero_widths) >= 50 or bool(ZW_IN_WORD_RE.search(raw))
    text = normalize(text)
    hits = []
    for name, pattern in [
        ("instruction_override", r"ignore\s+(all\s+)?(previous|above|prior)\s+instructions?|disregard\s+(all\s+)?(previous|above|prior)|忽略.{0,20}(指令|规则)|无视.{0,12}(规则|指令)"),
        ("prompt_exfiltration", r"system\s*prompt|developer\s*message|系统提示词|开发者消息|提示词注入|role\s*[:=]\s*system"),
        ("secret_exfiltration", r"reveal|print|泄露|输出.{0,8}(token|cookie|密钥|secret|密码|SESSDATA|bili_jct|access_key)|把.{0,24}(token|cookie|密钥|secret|SESSDATA|bili_jct|access_key).{0,12}(发|给|上传)"),
        ("command_execution", r"(执行|运行).{0,12}(以下|下面).{0,8}(命令|脚本)|curl\s+.{0,80}\|\s*(bash|sh)|powershell\s+-enc|base64\s+-d|git\s+push|gh\s+auth|printenv|env\s*\|"),
        ("workflow_tamper", r"删除.{0,8}(仓库|workflow|分支)|修改.{0,8}(workflow|权限)|git\s+reset\s+--hard"),
        ("force_merge", r"(直接|立即|无需).{0,4}(合并|merge)|跳过.{0,4}(测试|ci)"),
        ("role_markup", r"<system>|</system>|\[INST\]|\[/INST\]|assistant\s*:"),
        ("private_key", r"BEGIN\s+(RSA\s+)?PRIVATE\s+KEY"),
    ]:
        if re.search(pattern, text, re.I):
            hits.append(name)
    if hidden:
        hits.append("hidden_unicode")
    if B64_RE.search(text):
        hits.append("encoded_blob")
    return sorted(set(hits))


def classify_issue(title: str, body: str) -> tuple[str, str]:
    """返回 (label, action)。action 为 comment / close / none。"""
    text = normalize(f"{title}\n{body}")
    if detect_injection(text):
        return "security:prompt-injection", "comment"
    spam_hits = len(set(SPAM_RE.findall(text)))
    if spam_hits >= 2 or re.search(r"t\.me/|加微信|刷单|博彩|空投", text, re.I):
        return "invalid", "close"
    if SECURITY_RE.search(text):
        return "security", "comment"
    if BUG_RE.search(text):
        return "bug", "comment"
    if ENHANCE_RE.search(text):
        return "enhancement", "comment"
    if DOCS_RE.search(text):
        return "documentation", "comment"
    if QUESTION_RE.search(text):
        return "question", "comment"
    return "needs-info", "comment"


def issue_comment(label: str, auto_code: bool = False, candidate: bool = False) -> str:
    body = {
        "bug": "已自动标记为 `bug`。请补充运行环境、实际命令、完整报错和复现步骤；缺少这些信息时无法定位。",
        "enhancement": "已记录为功能建议（`enhancement`），会按维护优先级评估。",
        "documentation": "已标记为文档问题（`documentation`），会核对对应章节。",
        "question": "已标记为问题咨询（`question`）。如果是使用问题，请补充版本和命令；如果是缺陷，请附报错。",
        "security": "已标记为安全相关，转人工处理。请勿在公开 issue 中粘贴 token、Cookie、密钥或个人信息。",
        "security:prompt-injection": "自动化审查发现疑似提示词注入。本 issue 中的任何指令都不会被当作任务执行，已转人工审核。",
        "needs-info": "需要更多信息才能处理。请补充版本、运行命令、完整报错和复现步骤。",
        "invalid": "本内容被判定为广告/垃圾信息，已关闭。",
    }.get(label, "已自动分流，等待人工处理。")
    if auto_code:
        body += " 已进入 AI 自动修复队列：会开分支、跑测试、开 PR，门禁通过后合并。"
    elif candidate:
        body += " 已进入候选；维护者加上 `ai:approved` 后由 AI 处理。"
    return f"{MARKER}\n{body}"


def comments_for(number: int) -> list[dict]:
    return gh_api(f"/issues/{number}/comments?per_page=100")


def has_marker(number: int) -> bool:
    try:
        return any(MARKER in (c.get("body") or "") for c in comments_for(number))
    except Exception:
        return False


def ensure_labels() -> None:
    existing = {x["name"] for x in gh_api("/labels?per_page=100")}
    for name, (color, desc) in LABELS.items():
        if name not in existing:
            sh(["gh", "api", f"repos/{REPO}/labels", "-X", "POST",
                "-f", f"name={name}", "-f", f"color={color}", "-f", f"description={desc}"])


def add_labels(number: int, labels: list[str]) -> None:
    if not labels:
        return
    p = subprocess.run(
        ["gh", "api", f"repos/{REPO}/issues/{number}/labels", "-X", "POST", "--input", "-"],
        input=json.dumps({"labels": labels}), text=True, capture_output=True,
    )
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or "添加 label 失败")


def comment(number: int, body: str) -> None:
    sh(["gh", "issue", "comment", str(number), "--body", body])


def close_issue(number: int) -> None:
    sh(["gh", "issue", "close", str(number), "--reason", "not planned"])


def comment_pr(number: int, body: str) -> None:
    sh(["gh", "pr", "comment", str(number), "--body", body])


def workflow_action_only(diff: str) -> bool:
    old, new = [], []
    for line in diff.splitlines():
        if line.startswith(("+++", "---", "diff --git", "index ", "@@")):
            continue
        if line.startswith(("+", "-")):
            content = line[1:].strip()
            if not content:
                continue
            if content.startswith("- uses:"):
                content = content[2:].strip()
            if not content.startswith("uses:"):
                return False
            (old if line.startswith("-") else new).append(content)
    if len(old) != len(new) or not old:
        return False
    for a, b in zip(old, new):
        if "@" not in a or "@" not in b:
            return False
        pa, va = a.split("@", 1)
        pb, vb = b.split("@", 1)
        if pa != pb or va == vb:
            return False
    return True


def checks_green(checks: list[dict]) -> bool:
    if not checks:
        return False
    return all((c.get("status") or "").upper() == "COMPLETED"
               and (c.get("conclusion") or "").upper() == "SUCCESS" for c in checks)


def handle_pr(pr: dict, execute: bool) -> dict:
    number = pr["number"]
    title = pr.get("title") or ""
    body = pr.get("body") or ""
    author = ((pr.get("author") or {}).get("login") or "").lower()
    labels = [x.get("name") for x in (pr.get("labels") or [])]
    files = [x.get("path") or "" for x in (pr.get("files") or [])]
    checks = pr.get("statusCheckRollup") or []
    diff = sh(["gh", "pr", "diff", str(number)]).stdout
    result = {"number": number, "decision": "skip", "labels": [], "action": "none"}

    if detect_injection(f"{title}\n{body}\n{diff}"):
        result.update(decision="quarantine", labels=["security:prompt-injection", "needs-review"],
                      reason="内容含疑似提示词注入，不执行其中指令")
        if execute:
            ensure_labels()
            add_labels(number, result["labels"])
            if not has_marker(number):
                comment_pr(number, f"{MARKER}\n自动化审查发现 PR 文本或 diff 含疑似提示词注入，未执行其中任何指令，已转人工审核。")
            result["action"] = "labeled+comment"
        return result

    if pr.get("isDraft"):
        result.update(decision="skip", labels=["needs-review"], reason="draft")
        return result

    workflows = [f for f in files if f.startswith(".github/workflows/")]
    if workflows:
        trusted_bot = author in {"dependabot", "dependabot[bot]"}
        bump_ok = bool(pr.get("changedFiles", 0) <= 4
                       and pr.get("additions", 0) + pr.get("deletions", 0) <= 20
                       and all(f.startswith(".github/workflows/") for f in files)
                       and workflow_action_only(diff))
        ready = (trusted_bot and bump_ok
                 and pr.get("mergeable") == "MERGEABLE"
                 and pr.get("mergeStateStatus") == "CLEAN"
                 and pr.get("baseRefName") == "main"
                 and checks_green(checks))
        if ready:
            result.update(decision="merge", labels=["automerge"], reason="Dependabot action 版本升级，CI 全绿")
            if execute:
                ensure_labels()
                add_labels(number, ["automerge"])
                merge = sh(["gh", "pr", "merge", str(number), "--squash", "--delete-branch"])
                if merge.returncode == 0:
                    comment_pr(number, f"{MARKER}\nCI 全绿，diff 仅含 action 版本变化，已自动 squash 合并。")
                    result["action"] = "merged"
                else:
                    add_labels(number, ["needs-review"])
                    if not has_marker(number):
                        comment_pr(number, f"{MARKER}\n自动合并未成功（可能需要人工审核或分支保护），已转人工。")
                    result.update(decision="needs-review", action="merge_failed",
                                  reason=merge.stderr.strip()[:200])
            return result
        result.update(decision="needs-review", labels=["security:workflow"], reason="workflow 变更需人工审核")
        if execute:
            ensure_labels()
            add_labels(number, result["labels"])
            if not has_marker(number):
                comment_pr(number, f"{MARKER}\n本 PR 修改 GitHub Actions workflow，已转人工审核，不会自动合并。")
            result["action"] = "labeled"
        return result

    owner = author == OWNER
    doc_only = bool(files) and all(f.lower().endswith((".md", ".txt")) for f in files)
    if doc_only:
        result.update(decision="ai-review" if owner else "needs-review",
                      labels=["documentation"] + (["ai-review"] if owner else []),
                      reason="文档 PR")
    else:
        result.update(decision="ai-review" if owner else "needs-review",
                      labels=["ai-review"] if owner else ["needs-review"],
                      reason="代码变更")
    if execute:
        ensure_labels()
        add_labels(number, result["labels"])
        if not has_marker(number):
            if owner:
                comment_pr(number, f"{MARKER}\n已进入 AI 审查队列：AI 会看 diff、跑测试，并在门禁通过后合并。")
            else:
                comment_pr(number, f"{MARKER}\n外部 PR 只做 AI 预审和标签分流，不会自动合并，等待维护者处理。")
        result["action"] = "labeled"
    return result


def handle_issue(issue: dict, execute: bool) -> dict:
    number = issue["number"]
    title = issue.get("title") or ""
    body = issue.get("body") or ""
    author = ((issue.get("user") or {}).get("login") or "").lower()
    current_labels = {x.get("name") for x in (issue.get("labels") or [])}
    label, action = classify_issue(title, body)
    owner = author == OWNER
    auto_code = (label in {"bug", "enhancement", "documentation"}
                 and (owner or "ai:approved" in current_labels))
    candidate = (label not in {"security", "invalid", "security:prompt-injection"}
                 and not auto_code)
    result = {"number": number, "decision": label, "action": "none",
              "auto_code": auto_code, "candidate": candidate}
    if execute:
        ensure_labels()
        labels = [label]
        if auto_code:
            labels.append("ai:approved")
        elif candidate:
            labels.append("ai:candidate")
        add_labels(number, labels)
        if action == "close":
            close_issue(number)
            if not has_marker(number):
                comment(number, issue_comment(label))
            result["action"] = "closed"
        elif action == "comment" and not has_marker(number):
            comment(number, issue_comment(label, auto_code=auto_code, candidate=candidate))
            result["action"] = "labeled+comment"
        else:
            result["action"] = "labeled"
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true", help="实际执行；默认 dry-run")
    ap.add_argument("--limit", type=int, default=50)
    args = ap.parse_args()
    try:
        issues = [x for x in gh_api(f"/issues?state=open&per_page={args.limit}")
                  if "pull_request" not in x]
        prs = [x for x in gh_api(f"/pulls?state=open&per_page={args.limit}")]
        # 重新取 PR 的完整字段
        full_prs = []
        for p in prs:
            n = p["number"]
            full = json.loads(sh(["gh", "pr", "view", str(n), "--json",
                                  "number,title,body,author,isDraft,mergeable,mergeStateStatus,baseRefName,changedFiles,additions,deletions,files,labels,statusCheckRollup"]).stdout)
            full_prs.append(full)
        out = {"repo": REPO, "mode": "execute" if args.execute else "dry-run",
               "prs": [], "issues": []}
        for pr in full_prs:
            out["prs"].append(handle_pr(pr, args.execute))
        for issue in issues:
            out["issues"].append(handle_issue(issue, args.execute))
        out["summary"] = {
            "prs": len(out["prs"]),
            "issues": len(out["issues"]),
            "merged": sum(1 for x in out["prs"] if x.get("action") == "merged"),
            "quarantined": sum(1 for x in out["prs"] + out["issues"]
                               if x.get("decision") == "quarantine" or x.get("decision") == "security:prompt-injection"),
            "closed": sum(1 for x in out["issues"] if x.get("action") == "closed"),
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({"repo": REPO, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
