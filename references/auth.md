# 鉴权、WBI 签名与风控

## 三套鉴权

| 方式 | 适用 | 做法 |
|---|---|---|
| 游客 + UA | 详情、分P、相关推荐、热门、榜、评论、弹幕 XML、直播信息、番剧明细 | UA 不能含 `curl`/`python`/`awa` 等敏感词，Referer 需在 `.bilibili.com` 下 |
| Cookie（SESSDATA） | 高清取流、收藏夹、历史、稍后再看、个性化推荐、音频、UP 主投稿 | `Cookie: SESSDATA=xxx` |
| WBI 签名 | 搜索、空间信息、投稿列表、播放地址、评论区懒加载、排行榜、图文等 | 见下 |

`x/space/wbi/acc/info` 额外要求：Cookie 里除 SESSDATA 外还要有空值项，总项数 ≥ 3。

## WBI 签名算法

1. **取口令**：GET `https://api.bilibili.com/x/web-interface/nav`，从 `data.wbi_img.img_url` / `sub_url` 里取**文件名**（不含 `.png`）作为 `img_key` / `sub_key`。这两个 URL 不要真去访问。口令全站统一、**每日更替**，建议按天缓存。
2. **算 mixin_key**：把 `sub_key` 拼在 `img_key` 后面得到 64 字符原始串，按重排表逐位取字符，截前 32 位。

```python
MIXIN_KEY_ENC_TAB = [
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35, 27, 43, 5, 49,
    33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13, 37, 48, 7, 16, 24, 55, 40,
    61, 26, 17, 0, 1, 60, 51, 30, 4, 22, 25, 54, 21, 56, 59, 6, 63, 57, 62, 11,
    36, 20, 34, 44, 52,
]
mixin_key = "".join((img_key + sub_key)[i] for i in MIXIN_KEY_ENC_TAB)[:32]
```

3. **签名**：给原始参数加 `wts`（当前秒级时间戳）→ 按键名升序 → 百分号编码（字母**大写**、空格 `%20`、过滤 `!'()*`）→ 拼上 `mixin_key` → MD5 得到 `w_rid`，把 `w_rid`、`wts` 一起加到请求参数里。

验算样例：`img_key=7cd084941338484aae1ad9425b84077c`、`sub_key=4932caff0ff746eab6f01bf08b70ac45`
→ `mixin_key=ea1db124af3c7062474693fa704f4ff8`；参数 `{foo:114, bar:514, zab:1919810, wts:1702204169}`
→ 签名串 `bar=514&foo=114&wts=1702204169&zab=1919810ea1db124af3c7062474693fa704f4ff8`。

`scripts/bili.py` 已实现并缓存（临时目录 `bili_skill_cache/wbi.json`），只在需要手写请求时才要自己算。

## buvid3 / buvid4

很多接口（搜索、动态）要求 Cookie 带 `buvid3`。获取方式：

- GET `https://api.bilibili.com/x/frontend/finger/spi` → `data.b_3` / `data.b_4`，分别作为 `buvid3` / `buvid4`；`b_nut` 用当前秒级时间戳。
- 或 GET `https://api.bilibili.com/x/web-frontend/getbuvid` → `data.buvid`。
- 或请求 `https://www.bilibili.com/`，从 `Set-Cookie` 里拿 `buvid3` / `b_nut`（UA 合规、别高频请求）。

脚本会自动领一个并复用同一会话。

## 公共错误码

**权限类**：`-101` 未登录 · `-102` 封停 · `-104` 硬币不足 · `-105` 验证码错 · `-111` csrf 校验失败 · `-113` 未实名 · `-115` 需先实名。

**请求类**：`-304` 无改动 · `-352` **风控校验失败（UA 或 wbi 参数不合法）** · `-400` 参数错 · `-401` 未认证 · `-403` 权限不足 · `-404` 不存在 · `-412` **请求被拦截（IP 风控）** · `-500` 服务器错 · `-503` 过载 · `-799` 请求过于频繁 · `-8888` 服务器开小差。

业务码举例：`62002` 稿件不可见 · `62004` 审核中 · `62012` 仅 UP 可见 · `12002` 评论区已关闭 · `-1200` 搜索目标类型不存在。

## 风控实操

- `-352` 常因 UA 带 `python`/`curl`、Referer 缺失、`w_rid` 算错或口令过期。先刷新 `mixin_key` 重试一次；仍失败换 UA。
- `-412` 是 IP 级拦截：降低频率（`--delay` 1~3 秒）、暂停几十秒、必要时换网络。同一接口连续失败不要死磕。
- 需要 WBI 的接口签名错时可能返回 `{"code":0,"data":{"v_voucher":"voucher_xxx"}}` 这种"假成功"，见到 `v_voucher` 就当签名失败处理。
- 取流 URL 有效期约 120 分钟；`playurl` 的 `cid` 必填，换 P 必须重取。
- `x/space/wbi/arc/search` 对未登录极不友好，脚本已内置降级到 `x/series/recArchivesByKeywords`；手写请求时也按这个顺序试。

## 登录态从哪来（三条路，脚本已封装）

### 1) 导入第三方客户端导出的账号文件

PiliPlus 导出的 `piliplus_account_<时间戳>.json` 实测结构：顶层按 `mid` 分组，每组带 `cookies / accessKey / refresh / type`：

```json
{
  "<mid>": {
    "cookies": {
      "SESSDATA": "...", "bili_jct": "...", "DedeUserID": "...",
      "DedeUserID__ckMd5": "...", "sid": "...", "buvid3": "..."
    },
    "accessKey": "...",   // APP 端 OAuth 用的 access_key，Web 接口不需要
    "refresh": "...",     // 刷新 accessKey 的 refresh_token
    "type": [[...]]       // 客户端元数据
  }
}
```

Web 接口只认 `cookies` 里的 `SESSDATA`（+ `bili_jct` 做 csrf、`buvid3` 过指纹），`accessKey`/`refresh` 不用碰。`login-import` 就是把 `cookies` 拍平写成 `k=v; k2=v2` 落盘，再用 `nav` 验真。

其他常见格式脚本同样能识别：浏览器插件导出的 `[{name, value, domain, ...}]` 数组、Netscape `cookies.txt`（7 列 TSV）、`SESSDATA=xxx; bili_jct=xxx` 串。

### 2) 扫码登录（Web 二维码）

- 生成：`GET https://passport.bilibili.com/x/passport-login/web/qrcode/generate` → `data.url`（要编码进二维码的链接）、`data.qrcode_key`。
- 轮询：`GET https://passport.bilibili.com/x/passport-login/web/qrcode/poll?qrcode_key=<key>` → `data.code`：`0` 成功、`86101` 未扫码、`86090` 已扫码未确认、`86038` 已过期。成功时 `data.url` 带 `DedeUserID` 等参数，真正的 cookie 在响应 `Set-Cookie`（Domain=`.bilibili.com`，含 `SESSDATA`/`bili_jct`/`DedeUserID`/`sid`）。
- 二维码约 180 秒有效；过期必须重新 `generate`，同一个 key 不能复用。
- 脚本命令：`login-qr`（生成 + 出 PNG）→ `login-qr --poll <key>`（轮询并落盘）。

### 3) 手动复制

浏览器登录 bilibili.com → F12 → Application/存储 → Cookies → `https://www.bilibili.com` → 复制 `SESSDATA`（高清取流、收藏夹等还需 `bili_jct`、`buvid3`、`DedeUserID`）→ 拼成 `SESSDATA=xxx; bili_jct=xxx; buvid3=xxx`。

### 验证登录态

`GET https://api.bilibili.com/x/web-interface/nav` → `data.isLogin` / `data.mid` / `data.uname` / `data.vipStatus`。未登录时该接口返回 `code: -101`。脚本的 `login-status` 就是这个。

`SESSDATA`、`bili_jct`、`accessKey`、`refresh` 都等同账号凭证：不写进回答、不提交仓库、不发给第三方，只在本机请求里用。
