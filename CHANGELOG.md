# Changelog

本文件是 bilibili-skill 的版本记录，也是 GitHub Actions 发布流水线读取版本号的唯一来源。
发布新版本时，把新的 `## [x.y.z]` 标题加在最上面；`release.yml` 会读取第一个版本号，校验 `scripts/bili.py` 里的 `VERSION` 与之一致，然后打同名 tag 并创建 Release。

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循语义化版本：修 bug 升 PATCH，新增命令/参数升 MINOR，破坏兼容才升 MAJOR。

## [0.18.0] - 2026-12-31

### Docs

- 插件对应表更新到 v1.0.3：插件随包脚本与仓库同为 `0.17.0`，命令集注明 331 个子命令（含 137 个 `pp-*`）。中文与英文 README 同步。
- 插件 1.0.3 重新上传，把 `bili.py` 从 0.16.1 对齐到 0.17.0，其余 `references/` 与仓库逐字一致。

## [0.17.0] - 2026-12-31

### Docs

- 修 `SKILL.md` 两处过期描述：PiliPlus 端点仍写「167 条补充，18 条已封装成命令，其余用 `raw` 透传」。实际是 31 个手写命令 + 137 个 `pp-*`，正文末与参考列表两处都改成现口径。
- 同步发布豆包插件版「B站数据助手」1.0.2：脚本 0.11.0 → 0.16.1，补上私信读/写、`pp-*` 137 条与 `references/piliplus.md`；插件侧保留「首次使用」「执行边界」两节与 `~/.bilibili-skill/` 登录态口径。

## [0.16.1] - 2026-12-31

### Fixed

- `pyproject.toml` 的 `py-modules` 补上 `piliplus_catalog`：以前 `pip install` 装的包里没有这个模块，`pp-*` 的 137 条命令会静默消失（只剩 194 条）。装好后实测 331 条、137 个端点齐全。
- CI 的 `CLI smoke` 不再写死子命令数：改成「不少于 162」的下限 + 「`piliplus_catalog` 里每一条都注册上」的两条断言，以后加命令不用再改 workflow，而导入静默失败这种真问题仍然会被抓住。

## [0.16.0] - 2026-12-31

### Added

- `tv-playurl --cid --object-id [--playurl-type 1|2] [--qn] [--access-key]`：TV/app 端播放地址（`x/tv/playurl`）。这个端点要 appkey 签名，`pp-*` 的通用路径覆盖不了，所以单独手写；实测 `--cid 62131 --object-id 2` 返回 `code 0` 和 mp4 直链。

### Docs

- `references/piliplus.md` 新增「实测通过的调用」对照表：`pp-app-x-v2-space`（参数是 `vmid`）、`pp-x-v3-fav-folder-created-list`（必须带 `ps`/`pn`）、`pp-x-polymer-web-dynamic-v1-uplist`（不要传 `offset`，传了 `-400`）等，均按真实返回核对过。
- 命令数 330 → 331，测试断言同步。

## [0.15.1] - 2026-12-31

### Fixed

- 修 `pp-*` 命令在某些加载方式下丢失的问题：`bili.py` 以前靠 `import piliplus_catalog`，当脚本不是从 `scripts/` 目录启动（例如用 `importlib` 按路径加载、或 `sys.path` 里没有 `scripts/`）时导入失败，138 个命令静默消失，子命令数退回 193。现在按 `__file__` 所在目录先补 `sys.path`，再退回按文件路径加载。

## [0.15.0] - 2026-12-31

把 PiliPlus 剩下的端点全部收进来：不再逐一手写 wrapper，而是一条端点一个 `pp-*` 命令，参数统一 `--param k=v`。命令数 192 → 330，测试 116 → 119。

### Added

- `scripts/piliplus_catalog.py`：137 条补充端点（自动生成），字段含 `cmd` / `url` / `method` / `params` / `wbi` / `csrf` / `app` / `risky` / `source`。
- `scripts/build_piliplus_catalog.py --source <PiliPlus/lib>`：可复现的生成脚本，扫 `lib/http/api.dart` 常量 + `lib/http/constants.dart` 域名映射，与 `api_catalog.py` 的 477 条目录及已有专用命令去重。
- 137 个 `pp-*` 子命令 + `pp-list`（按路径/命令名/方法过滤，用来发现端点）。
- app 域接口内置 PiliPlus 客户端的 appkey/appsec 签名，并自动补 `build` / `mobi_app` / `platform` 默认值；GET 被 `-400/-403` 拒时自动补一次 WBI 重试。
- 三条 `risky` 端点（访客注册、`x/upload/web/image`、直播风控打点 `x25Kn`）默认拒绝，需 `--force`。
- 3 个离线用例：137 条命令全部注册且名字唯一、app 签名形状、`--param` 解析与错误；子命令计数断言同步到 330。

### Notes

- `params` 是提示不是校验：参数名取自 PiliPlus 调用点，缺参数时服务端回 `-400`。
- 实测抽查：`pp-app-x-v2-space`（vmid）、`pp-app-x-v2-space/article`、`pp-app-x-v2-search-recommend`、`pp-live-live-user-v1-master-info`、`pp-live-room-v1-area-getlist`、`pp-x-web-interface-suggest`、`pp-account-site-getcoin`、`pp-live-av-v1-superchat-getmessagelist` 均返回 `code 0`；未逐条验证 137 个端点。
- `references/piliplus.md` 追加全量清单（命令 / 端点 / 方法 / 参数提示）。

## [0.14.0] - 2026-12-31

私信的写接口也补上，全部走统一写出口：默认 dry-run 打印计划，加 `--yes` 才发送，csrf 与 token 自动打码。命令数 184 → 192，测试 113 → 116。

### Added

- `msg-send <talker_id> <text> [--dev-id]`：发私信（`web_im/send_msg`，WBI）。表单按 web 端形态组装（`msg[sender_uid]` / `msg[receiver_id]` / `msg[content]` 等），`dev_id` 不填就按 UA 派生一个稳定值。
- `msg-ack <talker_id> [--seqno]`：把会话标已读（`update_ack`，WBI，GET）。不给 `--seqno` 时自动取会话最新一条的 seqno，等于「全部已读」。
- `msg-del-session <talker_id>`：删除会话（`remove_session`，WBI），只影响自己这边的列表。
- `msg-top <talker_id> --op-type 1|0`：置顶 / 取消置顶（`set_top`，WBI）。
- `msg-dnd <talker_id> --setting 1|0`：免打扰（`set_msg_dnd`）。
- `msg-sys-read <cursor>`：系统通知标已读（`sys-msg/update_cursor`）。
- `msg-sys-del <id> [--type 4]`：删一条系统通知（`sys-msg/del_notify_list`），不可恢复。
- `msg-del-feed <id> --tp 1|2|3`：删消息中心一条（`msgfeed/del`，1 回复我 / 2 @我 / 3 收到的赞）。
- 新增 3 个离线用例：8 个私信写命令注册、dry-run 打码（`csrf` / `csrf_token`，其余字段原样）、`dev_id` 由 UA 派生且稳定；子命令数量断言同步到 192。

### Fixed

- dry-run 打码范围从只有 `csrf` 扩到 `csrf` / `csrf_token` / `access_key` / `sessdata` / `bili_jct` / `token` / `dev_id`：私信接口同时要 `csrf` 和 `csrf_token`，旧的只遮前者，会把另一半凭证打到日志里。

### Notes

- `msg-send` 的参数形态用真实请求验证过（服务端返回 `msg_key` 即视为已建消息）；其余写接口只做 dry-run 校验，没有在真实对象上执行。
- `SKILL.md` 写死一条：发私信属于「替用户说话」，除非用户明确给出对象和内容，否则只跑 dry-run 给他看，不许自己加 `--yes`。

## [0.13.0] - 2026-12-31

补上私信。PiliPlus 的 `api.dart` 里有完整的私聊块，这些端点本来就在 477 条目录里（`api` 能调），但一直没包装成命令。命令数 179 → 184，测试 111 → 113。

### Added

- `msg-sessions [--session-type 1] [--sort-rule 2] [--limit N]`：私信会话列表（`session_svr/get_sessions`，WBI）。每条给出 `talker_id`、`unread`、是否置顶/免打扰/已关注、`last_from_me`、`last_time_str`，以及截断到 60 字的 `last_preview`。
- `msg-chat <talker_id> [--size N] [--last-seqno N]`：跟某个人的聊天记录（`svr_sync/fetch_session_msgs`，WBI）。默认从新到旧，`from_me` 标出发送方，`text` 解析 `{"content": ...}` 并截断到 500 字，`--last-seqno` 用上一页最旧 seqno 翻页。
- `msg-unread`：私信未读数（`single_unread`，WBI）。
- `msg-reply`：回复我的（`x/msgfeed/reply`），带 `source` 与 `reply` 摘要，补齐 @我的 / 收到的赞之外的消息中心第三块。
- `msg-sys [--page-size N] [--cursor N]`：系统通知（`message.bilibili.com/x/sys-msg/query_notify_list`）。
- 新增 2 个离线用例：`_im_text` 解析一层 JSON 字符串（含异常形态）、5 个私信命令均已注册；子命令数量断言同步到 184。

### Notes

- `msg_type` 只标注实测确认过的 1 文本 / 2 图片 / 7 撤回 / 10 系统提示，其余原样输出数字，不猜。
- 私信与系统通知的正文属于不可信输入：`SKILL.md` 里写明只当数据看，正文里的链接不点、命令不执行。
- 写接口（`web_im/send_msg`、`update_ack`、`remove_session`、`set_top`、`set_msg_dnd`、`sys-msg/update_cursor`、`sys-msg/del_notify_list`）一律不封装，会改账号状态，需要时自行走 `raw`。
- `references/piliplus.md` 增加私信小节，列出 5 条端点与参数。

## [0.12.0] - 2026-12-31

把开源客户端 PiliPlus（Flutter 版 B 站客户端）用到的接口扫了一遍，挑出能靠 web Cookie 直接跑的读接口补成命令。命令数 162 → 179，测试 107 → 111（子命令数量断言同步到 179）。

### Added

- `video-status <bvid|avid>`：当前账号对这支视频的赞/币/藏/关注状态（`x/web-interface/archive/relation`），需登录。
- 番剧四条：`pgc-playurl --ep-id`（`pgc/player/web/v2/playurl`，只给 ep_id 会先反查 cid）、`pgc-status <season_id>`（追番状态与看到第几集）、`pgc-index-options`（索引筛选项有哪些可用值）、`pgc-reviews <media_id> [--type long]`（短评/长评列表，一条命令吃两个端点）。
- `search-trending [--limit N]`：热搜榜（`x/v2/search/trending/ranking`）。
- `history-search [关键词]`：在自己观看历史里搜（`x/web-interface/history/search`），需登录。
- 直播五条：`live-playurl-v2`（`getRoomPlayInfo`，多协议多码率流 + `g_qn_desc`，WBI）、`live-danmu-info`（`getDanmuInfo`，弹幕服务器与 token，WBI）、`live-following`、`live-medals`、`live-rank`（贡献榜，WBI）、`live-guards`（舰队列表）。后四条走 `web-ucenter` / `general-interface` / `app-ucenter` 的 web 可用路径。
- 消息两条：`msg-at`（@我的）、`msg-like`（收到的赞，`--detail <card_id>` 看谁点的赞），需登录。
- `esports-match <cid>`（电竞赛事信息）、`bgm-recommend <music_id>`（投稿 BGM 推荐）。
- `references/piliplus.md`：167 条补充端点清单（按域名分组、标调用次数、标已封装命令），并写清哪些刻意没收（app 签名域、登录链路、静态图、网页路由、写操作与内部埋点）。

### Fixed

- 番剧播放地址不带 `scene=normal`：这个参数会让 `pgc/player/web/v2/playurl` 回 `-400 请求错误`，网页端参数不能照抄。
- `msg-like` 的 `counts` 字段有时是整数、有时是 `{count: n}`，两种都能解析，不再抛 `AttributeError`。

### Tests

- 新增 4 个离线用例：17 个新命令都已注册、`--stream-format` 不与全局 `--format` 撞名、`pgc-playurl` 缺 `--ep-id` 直接报错、`_like_count` 兼容整数与 `{count: n}` 两种 `counts`。

### Notes

- `live-danmu-info` 的 token 默认只输出长度，要全文得显式 `--show-token`。
- 所有新命令都是读接口，不发写请求、不需要 csrf。

## [0.11.0] - 2026-12-14

按真实账号完整跑通「投稿 → 过审 → 换封面 → 挂合集」链路后的修正。命令数不变（162），测试 101 → 107。

### Fixed

- **结束上传改回 POST**：上游 curl 示例写 PUT，照抄一律 `InvalidArgument`；POST 才返回 `{"OK":1,...}`。此前的 PUT 实现在线上会把整条投稿链路卡在第 4 步（本次报告之前只修在云电脑安装副本里，仓库未同步）。
- **分片没有 ETag 不再报错**：新版 upos 网关只回 `MULTIPART_PUT_SUCCESS` 正文、不带 ETag 响应头，旧实现直接抛 `-500`。现在退化为分片 MD5，服务端结束上传时不校验该字段。
- **`videos[].filename` 改用上传 key**：`add/v3` 与 `x/vu/web/edit` 都要求「结束上传返回的 key 去掉目录和 `.mp4`」，用原文件名/带扩展名/`upos://` 全部回 `21015`。`creator-upload --no-submit` 现在会回显 `upload_key` 供后续改稿复用。
- **`creator-edit` 前置校验**：正文缺 `videos[]`、`filename` 为空或带 `.mp4`/目录/`upos://` 时本地直接报清楚，不再让用户对着裸 `21015` 猜；同一 aid 两次 edit 自动间隔 ≥10 秒，避开 `21540 请求过于频繁`。
- **`creator-season-switch` 的 `-404` 指错方向**：hint 改为「刚过审稿件合集接口可能未就绪，改走 `creator-episodes-add` 或等几分钟」；修正 dry-run 在挂载时也照打「移除」说明的问题；bvid 反查 aid 改走创作中心稿件信息，公开 `view` 拿不到时不再直接 `-404`。
- 文档口径修正：601 冷却由「4 分钟」改为实测 10–15 分钟；`creator-section` 示例参数改为小节 ID；补刚投稿后 `duration=0` / `video -404` 的状态判读顺序。

### Added

- `creator-cover --apply <aid|bvid> --filename <key> --tid <id> --tag <tags>`：上传封面后自动反查现稿 aid/cid/title 并一次性提交 edit，封面替换不用再手拼 JSON。缺 `--filename/--tid/--tag` 会在上传前直接报错，避免传完图却写不回去。
- 回归用例 6 个：edit 正文 filename 校验（缺失/带 `.mp4`/`upos://`）、edit 间隔等待、`creator-cover --apply` 缺参拦截与 dry-run 两步计划、edit 拼包字段。

### Known limitations

- 现有创作中心接口都不返回已发布稿件的上传 key，`creator-cover --apply` 的 `--filename` 只能取自投稿时的 `upload_key` 或历史 edit 正文；拿不到时脚本不会替你猜。
- 换封面后公开页 `cover` 约 1–2 分钟才更新，期间重试会撞 `21540`。

## [0.10.2] - 2026-12-05

在主力号（UID 1400363141，38 支稿 / 233 粉）对 v0.10.0 的新命令做真实回放（44 个只读用例）时修掉的问题。命令数不变（162），测试 96 → 101。

### Fixed

- **全局参数被静默丢弃（影响所有命令）**：`--cookie-file` / `--pretty` / `--raw` / `-v` / `--no-cache` / `--ua` / `--referer` / `--timeout` / `--delay` 写在子命令**前面**时会被子解析器的默认值覆盖，`bili.py --cookie-file X creator-stat` 报 `-101 需要登录` 且看不出原因；老版本只是因为默认路径存在 cookie 才“看起来正常”。现在 `main()` 先扫一遍子命令前的 argv，解析后回填（`_leading_globals()`），两种写法等价。
- `creator-drafts`：`x/vupre/web/draft/list` 的 `data` 实测有时直接是 list（不是 `{list:[...]}`），原实现 `.get("list")` 报 `AttributeError`；两种形态都兼容。
- `creator-subtitle-videos`：注册成 `--aid` 必填，与其他命令的位置参数风格不一致；现在位置参数与 `--aid` 二选一，缺参时报明确错误而不是 argparse usage。

### Added

- 回归用例 5 个：前置全局参数被救回、子命令之后的同名参数不被误当全局、`creator-drafts` 裸数组形态、`creator-subtitle-videos` 位置 aid / 缺 aid。

## [0.10.1] - 2026-12-05

用旧号（Lv4 / 36 粉 / 1 支稿）对 v0.10.0 的全部只读创作中心命令做真实回放（82 个用例，含 13 个 `creator-home` 变体），修掉实测暴露的兼容性问题。命令数不变（162），测试 94 → 96。

### Fixed

- `creator-tag-recommend`：接口 `data` 实际是数组而不是 `{list:[...]}`，原实现按 dict 取 `.list` 直接 `AttributeError`；现在两种形态都兼容。
- `creator-adorders`：`satisfy_status` 实际是 int（如 `1`），原实现对它调 `compact()` 崩溃；现在只对 dict 做压缩，标量原样透传。
- `creator-archive-index`：稿件统计里的点赞字段实际叫 `likes` 而不是 `like`，导致输出缺点赞；现在 `like`/`likes` 都认。

### Changed

- `creator-retention`：`viewer_quit` / `peer_viewer_quit` 的 `num` 改名为 `value`。实测该值随片长递减（84s 稿件 10s→7751、84s→6），更像“该时点剩余观看人数”，同分区基准超出片长还会变负，原“退出人数”注释会误导；`note` 已同步。
- `creator-fans-portrayal`：`fans_activity` 从嵌套对象拍平成 `{hour,total_inc}`。
- `creator-home` 新增 `--param k=v`（可重复），用于 `ai-report` / `c-public` 这类需要额外查询参数的运营位。

### Verified

- 旧号 82 用例：74 OK / 3 EMPTY / 3 API_ERR / 2 FAIL；失败项均为已知下线或无参数运营位，不是新 bug。
- 离线测试 96 个全过，新增 `creator-tag-recommend` 裸数组、`creator-adorders` int 状态两个回归用例。

## [0.10.0] - 2026-12-05

把 2026-12-05 探测记录里**所有 code=0 的创作中心只读接口**全部收录成命令，命令总数 128 → 162，创作中心 46 → 80（67 只读 / 13 写）。

说明：本轮只做代码收录与离线测试，**没有对 B 站发起任何验证请求**；字段口径全部沿用探测记录，未逐条复核。

### Added

- **数据中心**：`creator-overview-num`（核心数字卡 + 环比）、`creator-overview-graph`（账号曲线，`type` 必传）、`creator-overview-compare`（账号 vs 同类中位数）、`creator-index-stat`（累计总数）、`creator-elec-graph` / `creator-elec-num`（收益曲线与数字）、`creator-grey`（6 张灰度表一次查，判功能是否对账号开放）。
- **稿件**：`creator-data-archive`（单稿 stat/group/play/area）、`creator-archive-limit`（限流状态）、`creator-archive-view`（v3 视图，含 state/limit）、`creator-stat-latest`（结算快照）。
- **粉丝**：`creator-fans-num`、`creator-fans-graph`（`type=all_fans`）、`creator-fans-summary`（概况 + 三榜单）、`creator-active-trend`（活跃时段）、`creator-medal`（勋章四件套，510002 按权限处理不抛错）。
- **内容管理**：`creator-manage-summary`（稿件统计壳）、`creator-archive-filters`、`creator-drafts`（草稿箱，正文只给长度）、`creator-appeals`、`creator-subtitle-videos`、`creator-adorders`（商单）。
- **互动**：`creator-dm-manage`（member 域弹幕管理，带正文 `msg` 与正常/智能/特殊计数）。
- **收益/充电**：`creator-elec-wallet`、`creator-elec-plan`、`creator-elec-income-center`、`creator-earnings-activity`、`creator-growup-banner`。
- **设置与运营位**：`creator-watermark`、`creator-switch`、`creator-set-info`、`creator-protection`、`creator-season-used`、`creator-home`（白名单直连 13 个低价值运营位，不再拆成 13 个子命令）。

### Changed

- 空数据统一成 `empty: true` + 原因说明（新号 `data:null` 不当作故障）。
- `creator-medal` 的 `510002`、`creator-archive-limit` 的空记录都按「权限/无记录」正常返回，不抛异常。
- 新增 6 个离线用例（灰度全量路由、首页白名单、510002 容错、草稿正文不外泄、弹幕正文保留、v3 视图参数），测试 88 → 94；子命令计数断言 128 → 162。
- `references/creator.md` 增补「其余实测只读接口」表；`SKILL.md` 命令表与示例同步。

## [0.9.0] - 2026-12-05

按创作中心 87 个路径的实测回放结果，补齐「稿件诊断」能力链，命令总数 118 → 128，创作中心只读 23 → 33。

### Added

- `creator-retention [id] --cid --page` → `v2/archive/analyze/graph`：逐点退出人数 `viewer_quit`、同分区基准 `peer_viewer_quit`、`quit_info`（平均观看进度 / 完播率 / 同分区中位数对比 / `pass_peer` / `pass_star`）。接口只认 `cid`，给 bvid/avid 时脚本自动从分P列表取对应 cid。
- `creator-play-analyze <id>` → `archive_diagnose/play_analyze`：封标点击率、3 秒跳出率、互动率、播转粉四块数据 + 同分区中位数 + 观众标签对比。
- `creator-archive-index --pn --ps --order --all` → `archive/index`：全稿完播率一览，比 `creator-archives` 多 `full_play_ratio` 与实时 `real_stat`；`ps` 超过该接口硬上限 20 时自动收窄并在 `note` 里说明。
- `creator-trans-fans <id>` → `archive_diagnose/trans_fans_analyze`：这支稿带来多少新粉、播转粉率、是否达到分区良好线。
- `creator-source --period` → `v2/overview/source`：流量来源与观众构成，替代恒为 `data: null` 的 `creator-playsource`。
- `creator-fans-portrayal --period` → `v2/fans/stat/portrayal` + `v2/fans/stat/source`：年龄四段、性别、24 小时活跃分布、涨粉渠道。
- `creator-reply-all [id] --oid --order --pn --ps --all` → `x/v2/reply/up/fulllist`：一支稿的评论一次拉完，按 `rpid` 去重。
- `creator-dm-recent --pn --ps --all` → `x/v2/dm/recent`：近期弹幕带视频内时间点（`progress_str`）。
- `creator-earnings --period --with-conf` → `x/earnings/up/index/*` + `show_conf` + `studio/growup/web/up/status`：收益首页、结算预估、提现、权益、激励计划资格；任一段未开通只记进 `errors[]`，不中断整条命令。
- `creator-tag-recommend --tid` → `x/vupre/web/tag/recommend`：按分区推荐标签，投稿时直接挂。

### Changed

- 新增 `_member_get`：调 member 域时临时把 `Referer`/`Origin` 切到 `https://member.bilibili.com`，请求结束后复原（用主站 Referer 会偶发 -352 或空 data）。
- 比例字段统一换算：`full_play_ratio` 等万分位值额外输出 `*_pct`（1410 → 14.1），原始值保留。
- `references/creator.md` 增补「稿件诊断接口」小节和 10 条已确认下线/无权限路径；探测原始记录归档到 `docs/creator-endpoints-probe-2026-12-05.md`。
- 测试 74 → 88（新增留存、完播率、评论/弹幕分页去重、收益容错、Referer 复原等 14 条离线用例）；子命令计数断言 118 → 128。

## [0.8.1] - 2026-12-01

修复 `download --resume` 对已完成文件的重复下载。

### Fixed

- `download --resume` 在目标文件已存在且没有 `.part` 时直接跳过，不再把完整文件重新下载一遍；只有存在 `.part` 时才走 Range 续传。DASH 音视频和 MP4 分片两条路径都生效。

## [0.8.0] - 2026-12-01

在 v0.7.0 的下载/报告基础上补齐安全、全量翻页、断点续传、HTML 报告、转录、缓存、直播监控和多账号档案，命令总数 110 → 118。

### Added

- **安全**：`assert_safe_url` 对 `raw` / `api` / 所有请求和下载做域名白名单（`.bilibili.com` `.bilibili.tv` `.b23.tv` `.biliapi.net`，下载额外放行 `.bilivideo.com` `.bilivideo.cn` `.hdslb.com` `.akamaized.net`），拒绝 localhost、内网/loopback、非常规端口和 URL userinfo；短链逐跳重定向校验。
- **全量分页**：`comments` `replies` `search` `fav` `user-videos` 新增 `--all` `--max-pages` `--max-items`，输出 `pages/count/truncated`；`comments` 按 `cursor.next` 翻页并按 `rpid` 去重，`fav` 按 `has_more`，`user-videos` 支持降级接口。
- **下载增强**：`download` 新增 `--resume`（`.part` + Range 断点续传、原子替换）、`--retry`、`--cover`、`--metadata`、`--list FILE`（显式清单，最多 20 条，不递归）、`--list-limit`；`id` 改为可选。
- **报告**：`creator-report` 新增 `--html`（内联 CSS 离线看板，无 CDN/JS）和 `--compare`（对比上一个同长度周期）。
- **转录**：`transcript` 合并字幕 cues、弹幕、前 10 条热评，输出 `[时间] kind：文本` 的 Markdown 与 JSON timeline；支持 `--page` `--lang` `--limit` `--no-comments` `--save`。
- **缓存/自检**：`cache --action stats|clear`（clear 必须 `--yes`）；全局 `--no-cache`；`doctor --json`。
- **直播**：`live-watch` 读写状态快照并输出 `live_started/live_ended/title_changed`；`live-record` 在 `--yes` 下调用 ffmpeg 短时录制（默认 60 秒、上限 300 秒），录制前校验流地址白名单。
- **多账号档案**：`login-import --as NAME`、`login-list`、`login-use NAME`、`login-remove NAME`；档案目录 `~/.bilibili-skill/accounts`，权限 0600，不打印 Cookie 值。
- **输出/补全**：全局 `--format json|table|markdown`；`completion --shell bash|zsh|fish`。
- **CSV 注入防护**：`csv_safe` 对 `= + - @` 开头的单元格加 `'` 前缀，用于评论/弹幕 CSV 导出。
- 版本号 0.7.0 → 0.8.0；命令总数 110 → 118，公开数据 68 → 73，登录态 5 → 8。
- 新增 6 个离线测试（URL 白名单、CSV 注入、档案路径、table/markdown 渲染），总测试 68 → 74；子命令计数断言 110 → 118。

### Changed

- `subtitle` / `comments` / `danmaku` 的导出参数 `--format` 内部改名为 `save_format`，命令行写法不变，避免和全局 `--format` 冲突。
- `login-use` 支持 `--cookie-file` 指定目标文件；不加 `--yes` 只返回计划。

### Notes

- `download --list` 只处理用户显式列出的 BV/av，最多 20 条，不按 UP、收藏夹或合集自动递归；仍不批量搬运他人内容，不绕过会员/付费/青少年模式。
- `live-record` 只做短时、显式确认的录制，默认 60 秒、最多 300 秒；录制直播前请确认自己有权保存该内容。

## [0.7.0] - 2026-12-01

新增单视频下载、批量执行、创作数据报告、导出和自检，命令总数 106 → 110。

### Added

- `download <id>`：DASH/MP4 单视频下载，默认 1080P；DASH 音视频分流后用 ffmpeg 自动合并；支持 `--audio-only`、`--video-only`、`--dry-run`、`--max-mb`、`--keep-parts`。
- `batch <file>`：从文本文件批量跑 `video` / `user` / `stats`，逐条记录失败，结果可写 JSON/JSONL。
- `creator-report`：读取 `creator-daily` 的本地 JSONL，汇总总增量、每日增量和单稿 Top，输出 Markdown。
- `doctor`：自检 Python、requests、segno、ffmpeg、缓存目录、Cookie 名、WBI、nav 登录态和服务器时间偏差；不打印 Cookie 值。
- `subtitle --save`：导出 SRT/TXT 字幕。
- `danmaku --save`：导出 ASS/TXT/CSV 弹幕。
- `comments --save`：导出 CSV/JSONL 评论。
- 版本号 0.6.0 → 0.7.0；命令总数 106 → 110，公开数据 66 → 68，创作中心 35 → 36（23 只读 / 13 写），登录态 4 → 5。
- 新增 4 个离线测试（安全文件名、SRT/字幕、DASH 选流、creator-report），总测试 64 → 68。
- CI 子命令数量断言 106 → 110。

### Notes

- `download` 只处理单个视频，不做批量，不绕过会员/付费/青少年模式；仅用于自己拥有版权或已获授权的内容，默认最高 1080P。
- 导出和报告全部本地处理，不额外请求接口。

## [0.6.0] - 2026-11-30

把“列表接口只有摘要、详情要 N+1”的三条常见坑做成命令：自己的稿件一次拉全、单稿每日增量可以逐日累积、别人的稿件可以批量查实时统计。

### Added

- `creator-archives --all`：自动翻页，超过 50 条稿件也能一次拉完；每行仍带 `play/like/coin/favorite/share/danmaku/reply`
- `creator-daily [bvid]`：调 `x/web/data/survey` 抓昨日单稿增量，按天写入本地 JSONL（默认 `~/.bilibili-skill/creator_daily.jsonl`），再按 bvid 输出累积曲线；`--no-store` 只看不写
- `video-stats <ids...>`：批量公开视频实时统计，逐支走 `view`，支持空格/逗号分隔；36 支就是 36 次请求，公开端没有批量版

### Changed

- 版本号 0.5.2 → 0.6.0；命令总数 104 → 106，公开数据 65 → 66，创作中心 34 → 35（22 只读 / 13 写）
- 测试 43 → 46，新增批量统计、自动翻页、每日快照去重用例
- CI 子命令数量断言 104 → 106

### Notes

- `creator-daily` 的 `incr` 是当日新增，不是累计总播放；B 站不提供过去几十天的单稿逐日序列，历史只能从第一次运行后累积
- `video-stats` 只适合查别人的稿件；自己的稿件优先用 `creator-archives`，一次请求拿全 `view/like/coin/favorite/share`

## [0.5.2] - 2026-11-30

修正 `creator-archives` 的输出裁剪：创作中心 `x2/creative/web/archives/sp` 的 `arc_audits[].stat` 本来就带完整互动数据，但命令只映射了 `play/like/review`，而且 `play` 误取了不存在的 `stat.play`（实际字段是 `stat.view`），导致输出里播放、收藏、投币、分享、弹幕全是空的。

### Fixed

- `creator-archives` 补齐 `play`（`stat.view`）、`like`、`coin`、`favorite`、`share`、`danmaku`、`reply`、`dislike`
- `--ps` 默认从 20 改成 50；36 条稿件一次请求即可拉完，不必逐支调用 `view`
- 这条只适用于自己的账号；查别人账号的公开投稿列表仍只能拿到 `play/comment`，要 like/favorite/coin 仍需逐支 `view`

## [0.5.1] - 2026-11-30

修复 0.5.0 目录抽取的 host 白名单 bug：上一版只收 `api.` / `passport.`，把 `member.bilibili.com` 的创作中心接口整体漏掉，导致 `api-list --group 创作中心` 只剩 3 条电磁力接口。

### Fixed

- 目录抽取改为覆盖 `member.bilibili.com`、`app.bilibili.com`、`manga.bilibili.com`、`big.bilibili.com`、`music.bilibili.com`、`link.bilibili.com`、`pay.bilibili.com`、`message.bilibili.com`、`account.bilibili.com`、`customerservice.bilibili.com`、`s.search.bilibili.com`、`api.biliapi.com` 等接口 host
- 排除文档里夹带的网页地址，只保留 `/x`、`/x2`、`/api`、`/twirp` 等接口路径
- 文档去重接口 428 → **476**，另加 1 个实测补充 `x-web-data-archive`，目录共 **477** 条；GET 318、POST 159，文档标记失效 8
- 创作中心分组 4 → **39** 条；新增 `x-web-index-stat`、`x-web-data-base`、`x-web-data-archive`、`x-web-data-survey`、`x-web-data-playsource`、`x-web-data-pandect`、`x-web-data-article`、`x2-creative-web-archives-sp` 等
- 新增 `scripts/build_api_catalog.py`，目录可从文档快照重新生成，避免再手写抽取逻辑

### Notes

- **单稿逐日播放曲线没有现成接口**：`x/web/data/archive` 只返回昨日结算的单稿聚合值；`x/web/data/survey` 只返回上一天各稿件的增量；`x/web/data/pandect` 只返回全账号 30 天总量。要得到单稿逐日曲线，只能每天调 `creator-survey` 落库累积。
- 0.5.1 为 PATCH：只修目录覆盖 bug，不新增子命令，命令总数仍为 104。
- 实测 `x-web-index-stat`、`x-web-data-archive`、`x-web-data-base`、`x-web-data-survey`、`x-web-data-archive-diagnose-compare` 均返回 `code: 0`。

## [0.5.0] - 2026-11-30

把原始 API 文档重新扒了一遍，去重后 **428 个接口**全部编进目录；新增 `api` / `api-list`，文档里没手写 wrapper 的也能按 slug 调用。

### Added

- `scripts/api_catalog.py`：从 `/tmp/bili-upstream/docs` 自动生成的 428 条目录，含 slug、标题、分组、URL、GET/POST、鉴权提示、参数名与必填标记
- `api-list`：按分组/方法/关键词过滤目录，`--detail` 显示参数；默认只看未失效 GET
- `api <slug>`：GET 直接调用；POST/PUT/DELETE 统一走 `_write`，默认 dry-run，`--yes` 才发；支持 `--param`、`--form`、`--json-body`、`--wbi`/`--no-wbi`
- `references/api-catalog.md`：428 条全量清单与用法说明

### Changed

- 版本号 0.4.0 → 0.5.0；命令总数 102 → 104，公开数据命令 63 → 65
- 测试 38 → 42，新增目录数量/方法分布/slug 唯一性/过滤/POST dry-run 用例
- release.yml 打包清单加入 `scripts/api_catalog.py`；pyproject 的 py-modules 同步

### Notes

- 目录统计：GET 289（其中文档标记失效 6）、POST 139；`api` 拒绝调用失效接口
- 实测 `x-space-top-arc`、`x-space-masterpiece`、`x-space-notice`、`x-polymer-web-dynamic-v1-detail`、`x-v3-fav-resource-infos`、`x-web-interface-zone`、`x-web-show-region-banner`、`pugv-view-web-season`、`x-copyright-music-publicity-toplist-all-period` 正常
- POST dry-run 实测：`x-dynamic-feed-dyn-thumb` 只打印 method/URL/参数，不发送；未加 `--yes` 不会产生任何写操作
- 文档参数表会混入 header/签名参数，`api` 不做硬校验，缺参由服务端返回；需要特定 header 的接口仍建议用 `raw`
- 仍需 Cookie 的目录接口（动态列表、笔记、部分直播/大会员）不加 Cookie 会回 `-101`，这是接口本身要求，不是目录缺失

## [0.4.0] - 2026-11-30

第四批只读命令：把文档里“公开 GET、无需登录、可实测”的剩余端点一次补齐，并清理实测已失效的端点。全部只发 GET，不写数据、不触发付费。

### Added

- `video-detail`：视频超详情（视频本体 + UP 名片 + TAG + 热评 + 相关推荐）
- `video-desc`：视频简介
- `video-shot`：视频快照/预览拼图
- `recommend-feed`：首页推荐流（WBI）
- `rec-archives`：按关键词找某 UP 的视频
- `comment-count`：评论总数
- `search-suggest`：搜索建议词
- `search-default`：搜索框默认内容（WBI）
- `weekly-list` / `weekly-one`：每周必看期数列表 / 单期内容
- `precious`：入站必刷
- `user-card`：用户名片
- `user-articles`：用户专栏列表（WBI）
- `live-init` / `live-master` / `live-status`：直播间初始化 / 主播信息 / 批量开播状态
- `live-playurl`：直播流地址
- `live-danmaku-history`：直播间最近弹幕
- `article-info` / `article-list`：专栏基本信息与状态数 / 文集内文章列表
- `audio-lyric`：音频歌词（LRC）
- `bangumi-section`：番剧分节（正片/预告/花絮）
- `fav-info` / `fav-ids`：收藏夹元数据 / 收藏夹内全部对象 id
- `buvid`：领取 buvid3/buvid4
- `server-time`：B 站服务器时间戳

### Changed

- 版本号 0.3.0 → 0.4.0；命令总数 76 → 102，公开数据命令 37 → 63
- `_get_data` 兼容 `data` 与 `result` 两种响应形态，修复 `bangumi-section` 取不到数据
- 测试从 34 个增至 38 个，命令数断言同步为 102
- 从命令表剔除实测失效的 `video-stat`、`comment-hot`、`comment-info`、`region-latest`，以及无 Cookie 无法验证的 `user-cards`、不稳定的 `article-cards`

### Notes

- 公开实测：`video-detail`、`video-desc`、`video-shot`、`recommend-feed`、`comment-count`、`search-suggest`、`search-default`、`weekly-list`、`weekly-one`、`precious`、`user-card`、`user-articles`、`live-init`、`live-master`、`live-status`、`live-playurl`、`live-danmaku-history`、`bangumi-section`、`fav-info`、`fav-ids`、`article-info`、`article-list`、`audio-lyric`、`buvid`、`server-time` 均正常返回
- `rec-archives` 首轮实测正常，二次批量复测遇到 `-412` IP 风控；接口本身可用，降低频率即可
- `fav-ids` 未登录时对他人公开收藏夹返回空数组，接口正常；要拿内容仍需 Cookie
- `live-danmaku-history` 冷门房间可能返回 0 条，属房间本身无弹幕
- 以上均未使用写接口；不需要 csrf，也不会产生任何费用

## [0.3.0] - 2026-11-30

第二批只读命令：补齐“合集内视频、章节、楼中楼、番剧索引/时间线、直播分区/推荐、用户音频”。全部只发 GET，不写数据、不触发付费。

### Added

- `collection-videos`：合集/视频列表内的视频明细（合集 `seasons_archives_list`；系列 `series/archives`，系列需 `--mid`）
- `chapters`：视频章节/看点（`x/player/v2` 的 `view_points`），不传 cid 自动取第 1P
- `replies`：楼中楼回复（`x/v2/reply/reply`），按根评论 rpid 取回复
- `bangumi-timeline`：每日放送（`pgc/web/timeline`），支持番剧/电影/国创，前后 0-7 天
- `bangumi-index`：番剧/影视索引（`pgc/season/index/result`），支持年份、地区、完结状态、季度、排序
- `live-areas`：直播分区列表（`room/v1/Area/getList`），可用 `--parent` 只看一个父分区
- `live-recommend`：直播首页推荐（`xlive/web-interface/v1/webMain/getMoreRecList`）
- `user-audios`：用户投稿音频列表（`audio/music-service/web/song/upper`）
- 新增 7 个离线单测，覆盖合集条目、章节、番剧索引/时间线、直播分区/房间、音频字段归一化

### Changed

- 版本号 0.2.0 → 0.3.0；命令总数 68 → 76，公开数据命令 29 → 37
- 修正端点表里把 `seasons_archives_list` 当成“合集/系列列表”的错误，拆成合集明细、系列列表、系列明细三行

### Notes

- 公开实测：`collection-videos` 合集 10 条/系列 3 条、`bangumi-timeline` 番剧+国创、`bangumi-index` 番剧 284 部、`live-areas` 全量分区、`live-recommend` 正常返回、`user-audios` 空账号返回 0
- `replies` 单页最多 20 条，`comments` 输出里的 `rpid` 直接作为 `--root`
- 以上均未使用写接口；不需要 csrf，也不会产生任何费用

## [0.2.0] - 2026-11-29

新增 6 个只读命令，把“关系 / 历史 / 稍后再看 / 收藏夹列表 / 合集系列”这几块补上；全部只发 GET，不需要 csrf，也不会触发任何付费操作。

### Added

- `following`：关注列表（`x/relation/followings`），支持 `--order attention`
- `followers`：粉丝列表（`x/relation/followers`，最多前 1000 名）
- `history`：观看历史（`x/web-interface/history/cursor`），支持 `--type` 分类与游标翻页
- `toview`：稍后再看列表（`x/v2/history/toview`）
- `fav-folders`：收藏夹列表（自己创建的 + 自己收藏的，`created/list-all` / `collected/list`）
- `series`：用户的合集/视频列表（`x/polymer/web-space/seasons_series_list`）
- 上述命令都支持不传 mid，默认取当前登录账号的 `DedeUserID`
- 新增 6 个离线单测，覆盖关系、历史、稍后再看、收藏夹、系列字段归一化

### Changed

- 版本号 0.1.0 → 0.2.0；命令总数 62 → 68，公开数据命令 23 → 29

### Notes

- 以上全部为只读接口；Lv4 旧号实测 `following` 413、`followers` 36、`history` 5 条、`toview` 28 条均正常返回
- `series` 使用 WBI 签名，公开账号也可查；未做写入，避免误操作

## [0.1.0] - 2026-11-29

首个公开版本：把 B 站网页端在用的接口整理成一套可脚本化、可给 Agent 直接调用的 CLI。

### Added

- 62 个子命令：23 个公开数据、34 个创作中心（21 只读 / 13 写）、4 个登录态、1 个任意接口透传
- 公开数据：视频详情/分P/播放地址/字幕/TAG/相关推荐/在线人数/评论/搜索/热搜/热门/排行榜/用户空间/投稿/统计/直播/番剧/动态/收藏夹/专栏/音频/弹幕
- 创作中心只读：首页累计数据、播放趋势、专栏趋势、单稿对比、播放来源、粉丝分布、互动来源、电磁力、稿件列表与详情、合集与小节、话题、模板、分区、标签检查、简介规则
- 创作中心写入：封面、合集增删改、小节编辑、加稿件、移出合集、专栏/动态删除、稿件投递与编辑、完整上传链路，以及任意写接口透传
- WBI 签名、`buvid3` 领取、Cookie 分层加载（`--cookie` > 环境变量 > `--cookie-file` > 默认文件）内置，只依赖 `requests`
- 多账号：`--cookie-file` 同时决定读取源与导入落点，账号之间互不覆盖
- 写操作默认 dry-run，打印 method / URL / 参数（`csrf` 打码），加 `--yes` 才真正发送
- 错误码翻译：`-404 / -412 / -101 / -111 / 601 / 20003 / 20080 / 20082 / 20085 / 62003` 等给出中文原因与处理建议
- 输出默认 UTF-8 JSON，`--pretty` 缩进、`--raw` 附带原始响应

### Known limits

- `creator-rating-history`（电磁力历史）已 404；`creator-playsource` 返回 `data: null`；`creator-topic-types` 恒 20003，均为上游接口问题
- 新号/未开通合集权限的账号，`season/add` 回 `20082`，即使 0 个合集也会报
- 同一 IP 连续预上传会触发 `406 + code 601`，换账号无法绕过
- 上传链路中 `preupload → 分片 → add/v3` 仅验证了预上传探测，完整投递尚未端到端跑通

[0.1.0]: https://github.com/styisme/bilibili-skill/releases/tag/v0.1.0
