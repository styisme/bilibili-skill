import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_catalog as ac
ROOT = None
for i, arg in enumerate(sys.argv):
    if arg == "--source" and i + 1 < len(sys.argv):
        ROOT = os.path.abspath(sys.argv[i + 1])
if not ROOT:
    sys.exit("用法：python3 scripts/build_piliplus_catalog.py --source <PiliPlus 的 lib 目录>")

hosts = {}
for name, url in re.findall(r"static const String (\w+) = '([^']+)'",
                            open(os.path.join(ROOT, 'http/constants.dart'), encoding='utf-8').read()):
    if url.startswith('http'):
        hosts[name] = url.rstrip('/')

api_txt = open(os.path.join(ROOT, 'http/api.dart'), encoding='utf-8').read()
consts = re.findall(r"static const String (\w+)\s*=\s*(.+?);", api_txt, re.S)
PREFIX = [('/xlive/', 'https://api.live.bilibili.com'), ('/room/v', 'https://api.live.bilibili.com'),
          ('/live/', 'https://api.live.bilibili.com'), ('/session_svr/', 'https://api.vc.bilibili.com'),
          ('/svr_sync/', 'https://api.vc.bilibili.com'), ('/web_im/', 'https://api.vc.bilibili.com'),
          ('/link_setting/', 'https://api.vc.bilibili.com'), ('/account/v', 'https://api.vc.bilibili.com'),
          ('/x/im', 'https://api.vc.bilibili.com'), ('/dynamic_svr/', 'https://api.vc.bilibili.com'),
          ('/vote_svr/', 'https://api.vc.bilibili.com'), ('/x/sys-msg/', 'https://message.bilibili.com')]

def resolve(v):
    v = v.strip()
    m = re.match(r"^'?\$\{HttpString\.(\w+)\}(.*?)'?$", v)
    if m:
        b = hosts.get(m.group(1)); return (b + m.group(2)) if b else None
    m = re.match(r"^'([^']+)'$", v) or re.match(r'^"([^"]+)"$', v)
    if not m: return None
    p = m.group(1)
    if p.startswith('http'): return p
    if not p.startswith('/'): return None
    for pref, h in PREFIX:
        if p.startswith(pref): return h + p
    return 'https://api.bilibili.com' + p

names = {}
for n, v in consts:
    u = resolve(v)
    if u: names[n] = u
# 手工补上扫不到的域名常量（PiliPlus constants.dart 里有，但没对应 Api 常量）
for n, v in consts:
    pass
extra = {
 'reportMember': 'https://space.bilibili.com/ajax/report/add',
 'getCoin': 'https://account.bilibili.com/site/getCoin',
 'spaceShop': 'https://mall.bilibili.com/community-hub/small_shop/feed/tab/item',
 '_liveTrace': 'https://live-trace.bilibili.com/xlive/data-interface/v1/x25Kn',
}
for k, v in extra.items():
    names.setdefault(k, v)

texts = {}
for dirpath, _, fs in os.walk(ROOT):
    for f in fs:
        if f.endswith('.dart'):
            fp = os.path.join(dirpath, f)
            texts[os.path.relpath(fp, ROOT)] = open(fp, encoding='utf-8', errors='ignore').read()
blob = "\n".join(texts.values())

key_re = re.compile(r"'([A-Za-z0-9_\[\]]+)'\s*:")
def params_for(name):
    got, method = set(), 'GET'
    for m in re.finditer(r"Api\.%s\b" % re.escape(name), blob):
        seg = blob[m.end(): m.end() + 900]
        stop = seg.find('Request(')
        if stop > 0:
            seg = seg[:stop]
        for pm in re.finditer(r"(?:queryParameters|data)\s*:\s*\{(.*?)\}", seg, re.S):
            got |= {k.replace('[]', '') for k in key_re.findall(pm.group(1))}
        before = blob[max(0, m.start() - 200): m.start()]
        calls = re.findall(r"\.(get|post)\(", before)
        if calls and calls[-1] == 'post' and not seg.strip().startswith('Parameters'):
            method = 'POST'
    return sorted(got), method

def slug(url):
    path = url.split('://', 1)[1]
    path = re.sub(r"\?.*$", "", path)
    return path.replace('/', '-').replace('.', '-').replace('_', '-').lower()

CATALOG_URLS = {e[3] for e in ac.CATALOG}
ALREADY = {
 'https://api.bilibili.com/x/web-interface/archive/relation': 'video-status',
 'https://api.bilibili.com/pgc/player/web/v2/playurl': 'pgc-playurl',
 'https://api.bilibili.com/pgc/view/web/season/user/status': 'pgc-status',
 'https://api.bilibili.com/pgc/season/index/condition': 'pgc-index-options',
 'https://api.bilibili.com/pgc/review/short/list': 'pgc-reviews',
 'https://api.bilibili.com/pgc/review/long/list': 'pgc-reviews',
 'https://api.bilibili.com/x/v2/search/trending/ranking': 'search-trending',
 'https://api.bilibili.com/x/web-interface/history/search': 'history-search',
 'https://api.live.bilibili.com/xlive/web-room/v2/index/getRoomPlayInfo': 'live-playurl-v2',
 'https://api.live.bilibili.com/xlive/web-room/v1/index/getDanmuInfo': 'live-danmu-info',
 'https://api.live.bilibili.com/xlive/web-ucenter/user/following': 'live-following',
 'https://api.live.bilibili.com/xlive/web-ucenter/user/MedalWall': 'live-medals',
 'https://api.live.bilibili.com/xlive/general-interface/v1/rank/queryContributionRank': 'live-rank',
 'https://api.live.bilibili.com/xlive/app-ucenter/v1/guard/MainGuardCardAll': 'live-guards',
 'https://api.bilibili.com/x/msgfeed/at': 'msg-at',
 'https://api.bilibili.com/x/msgfeed/like': 'msg-like',
 'https://api.bilibili.com/x/esports/match/info': 'esports-match',
 'https://api.bilibili.com/x/copyright-music-publicity/bgm/recommend_list': 'bgm-recommend',
 'https://api.vc.bilibili.com/session_svr/v1/session_svr/get_sessions': 'msg-sessions',
 'https://api.vc.bilibili.com/svr_sync/v1/svr_sync/fetch_session_msgs': 'msg-chat',
 'https://api.vc.bilibili.com/session_svr/v1/session_svr/single_unread': 'msg-unread',
 'https://api.bilibili.com/x/msgfeed/reply': 'msg-reply',
 'https://message.bilibili.com/x/sys-msg/query_notify_list': 'msg-sys',
 'https://api.vc.bilibili.com/session_svr/v1/session_svr/update_ack': 'msg-ack',
 'https://api.vc.bilibili.com/session_svr/v1/session_svr/remove_session': 'msg-del-session',
 'https://api.vc.bilibili.com/session_svr/v1/session_svr/set_top': 'msg-top',
 'https://api.vc.bilibili.com/link_setting/v1/link_setting/set_msg_dnd': 'msg-dnd',
 'https://message.bilibili.com/x/sys-msg/update_cursor': 'msg-sys-read',
 'https://message.bilibili.com/x/sys-msg/del_notify_list': 'msg-sys-del',
 'https://api.bilibili.com/x/msgfeed/del': 'msg-del-feed',
 'https://api.vc.bilibili.com/web_im/v1/web_im/send_msg': 'msg-send',
}
SKIP = {'https://api.github.com/repos/bggRGjQaUbCoE/PiliPlus/releases'}
RISKY = {
 'https://live-trace.bilibili.com/xlive/data-interface/v1/x25Kn',
 'https://api.bilibili.com/x/passport-user/guest/reg',
 'https://api.bilibili.com/x/upload/web/image',
}
entries, seen, by_url = [], {}, {}
for name, url in names.items():
    url = url.split('?')[0]
    bare = url.split('://', 1)[-1]
    if bare in CATALOG_URLS or url in ALREADY or url in SKIP or url in by_url:
        continue
    by_url[url] = name
    params, method = params_for(name)
    hostmap = {'api.bilibili.com': '', 'api.live.bilibili.com': 'live-',
               'api.vc.bilibili.com': 'vc-', 'app.bilibili.com': 'app-',
               'passport.bilibili.com': 'passport-', 'message.bilibili.com': 'msg-',
               'space.bilibili.com': 'space-', 'account.bilibili.com': 'account-',
               'mall.bilibili.com': 'mall-', 'live-trace.bilibili.com': 'trace-'}
    h = url.split('://', 1)[-1].split('/')[0]
    path_part = slug(url).split('-', 1)[1] if slug(url).startswith(slug(url).split('-')[0]) else slug(url)
    base = 'pp-' + hostmap.get(h, h.replace('.', '-') + '-') + re.sub(r"^%s-" % h.replace('.', '-'), "", slug(url))
    cmd = base
    n = 2
    while cmd in seen:
        cmd = f"{base}-{n}"; n += 1
    seen[cmd] = url
    host = url.split('://', 1)[-1].split('/')[0]
    entries.append({
        "cmd": cmd,
        "url": url,
        "method": method,
        "params": params,
        "wbi": ('/wbi/' in url),
        "csrf": method == 'POST',
        "app": host in ('app.bilibili.com',),
        "risky": url in RISKY,
        "source": name,
    })
entries.sort(key=lambda e: e["cmd"])
print("entries", len(entries), file=sys.stderr)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "piliplus_catalog.py")
HEAD = '''"""PiliPlus（Flutter 版 B 站客户端）源码里扫出来的补充端点。

自动生成，**不要手改**；重新生成：`python3 scripts/build_piliplus_catalog.py --source <PiliPlus/lib>`。

来源与口径：
- 端点来自 PiliPlus 的 `lib/http/api.dart`（端点常量）与 `lib/http/constants.dart`（域名映射），
  再与本仓库 `scripts/api_catalog.py` 的 477 条文档目录、以及 bili.py 已有的专用命令逐条去重。
- `params` 是从 PiliPlus 的调用点（`queryParameters` / `data` 块）抄下来的参数名，**只作提示**：
  很多接口参数是条件必填，脚本不替你校验，缺什么让服务端报。
- `method` 按调用点判断，GET 居多；标成 POST 的默认 dry-run，要加 `--yes` 才发。
- `wbi` 表示 PiliPlus 调它时走了 WBI 签名（`/wbi/` 路径或 WbiSign）；`csrf` 表示写操作要 bili_jct。
- `app` 表示 app 域接口，需要 appkey + sign，脚本内置 PiliPlus 客户端的那组 appkey/appsec。
- `risky` 是内部/风控类接口，默认拒绝调用，要 `--force` 才放行。
"""

PILIPLUS = [
'''
lines = []
for e in entries:
    lines.append('    {"cmd": %r, "url": %r, "method": %r,\n'
                 '     "params": %r, "wbi": %r, "csrf": %r, "app": %r,\n'
                 '     "risky": %r, "source": %r},'
                 % (e["cmd"], e["url"], e["method"], e["params"], e["wbi"], e["csrf"],
                    e["app"], e["risky"], e["source"]))
TAIL = """
]

BY_CMD = {e["cmd"]: e for e in PILIPLUS}
"""
open(OUT, "w", encoding="utf-8").write(HEAD + "\n".join(lines) + TAIL)
print("wrote", len(entries), "->", OUT)
