# PiliPlus 里的 B 站接口清单

这份清单不是从接口文档抄的，而是把开源客户端 [PiliPlus](https://github.com/bggRGjQaUbCoE/PiliPlus)（Flutter 版 B 站客户端，`lib/` 目录）真正调用的接口扫了一遍，再去掉本仓库 `references/api-catalog.md` 已经收录的部分得到的**补充端点**，共 167 条。

抽取方法：读 `lib/http/api.dart` 的 313 个端点常量 + `lib/http/constants.dart` 的域名映射，再把 `lib/` 下所有 `.dart` 里的 URL 字面量统一成 `域名/路径`，去掉 query 和 `/wbi/` 标记后去重，与本仓库 477 条目录逐条比对。

来源说明：只从 PiliPlus 源码里取了「端点路径 + 参数名」这类事实信息，没有搬它的代码；PiliPlus 自己的许可与版权归其作者所有。

## 怎么用

这些端点不占 `api-list` 的 slug（那份目录由上游文档生成，`scripts/api_catalog.py` 是生成物，不手改）。要打它们，用 `raw` 透传，需要 WBI 签名就加 `--wbi`：

```bash
# 例：番剧播放地址（WBI 签名 + 登录态）
python -X utf8 "<SKILL_DIR>/scripts/bili.py" raw "https://api.bilibili.com/pgc/player/web/v2/playurl" \
  --param ep_id=9401130 --param cid=44796021567 --param qn=80 --param fnval=4048 --wbi \
  --cookie-file ~/.bilibili-skill/cookie.txt

# 例：直播多协议流（WBI）
python -X utf8 "<SKILL_DIR>/scripts/bili.py" raw "https://api.live.bilibili.com/xlive/web-room/v2/index/getRoomPlayInfo" \
  --param room_id=22625025 --param qn=10000 --param protocol=0,1 --param format=0,1,2 --wbi
```

下表中标了**已封装**的端点，直接用自己的子命令就行，不用拼 URL。

## 已封装的 18 条（17 个命令）

`pgc-reviews` 一条命令吃短评和长评两个端点，所以是 18 条端点 / 17 个命令。

| 端点 | 命令 |
| --- | --- |
| `/api.bilibili.com/pgc/player/web/v2/playurl` | `pgc-playurl --ep-id <ep>` |
| `/api.bilibili.com/x/web-interface/history/search` | `history-search <关键词>` |
| `/api.live.bilibili.com/xlive/web-room/v2/index/getRoomPlayInfo` | `live-playurl-v2 <room_id>` |
| `/api.live.bilibili.com/xlive/web-room/v1/index/getDanmuInfo` | `live-danmu-info <room_id>` |
| `/api.bilibili.com/x/msgfeed/at` | `msg-at` |
| `/api.bilibili.com/x/msgfeed/like` | `msg-like` |
| `/api.bilibili.com/x/web-interface/archive/relation` | `video-status <bvid/avid>` |
| `/api.bilibili.com/pgc/season/index/condition` | `pgc-index-options` |
| `/api.bilibili.com/x/v2/search/trending/ranking` | `search-trending` |
| `/api.live.bilibili.com/xlive/web-ucenter/user/following` | `live-following` |
| `/api.bilibili.com/pgc/review/long/list` | `pgc-reviews <media_id> --type long` |
| `/api.bilibili.com/pgc/review/short/list` | `pgc-reviews <media_id>` |
| `/api.bilibili.com/x/esports/match/info` | `esports-match <cid>` |
| `/api.bilibili.com/x/copyright-music-publicity/bgm/recommend_list` | `bgm-recommend <music_id>` |
| `/api.bilibili.com/pgc/view/web/season/user/status` | `pgc-status <season_id>` |
| `/api.live.bilibili.com/xlive/general-interface/v1/rank/queryContributionRank` | `live-rank <room_id>` |
| `/api.live.bilibili.com/xlive/web-ucenter/user/MedalWall` | `live-medals` |
| `/api.live.bilibili.com/xlive/app-ucenter/v1/guard/MainGuardCardAll` | `live-guards <room_id>` |

## 私信（端点本来就在目录里，这次封成了命令）

`session_svr` / `svr_sync` / `msgfeed/reply` 这几条早就在 477 条目录里（用 `api` 也能调），只是从来没包装成命令。2026-12-31 补上，全部需登录：

| 端点 | 命令 | 备注 |
| --- | --- | --- |
| `api.vc.bilibili.com/session_svr/v1/session_svr/get_sessions` | `msg-sessions` | WBI；`session_type` `group_fold` `unfollow_fold` `sort_rule` |
| `api.vc.bilibili.com/svr_sync/v1/svr_sync/fetch_session_msgs` | `msg-chat` | WBI；`talker_id` `session_type` `size` `sender_device_id=1` `web_location=333.1296` |
| `api.vc.bilibili.com/session_svr/v1/session_svr/single_unread` | `msg-unread` | WBI；`unread_type` `show_unfollow_list=1` |
| `api.bilibili.com/x/msgfeed/reply` | `msg-reply` | `platform=web` `mobi_app=web` `build=0` `web_location=333.40164` |
| `message.bilibili.com/x/sys-msg/query_notify_list` | `msg-sys` | `page_size`（实际返回会比它少一条） |

私信的 `content` 是一层 JSON 字符串：`{"content": "..."}`，图片/卡片类没有这个字段；`msg_type` 只标注实测确认过的 1 文本 / 2 图片 / 7 撤回 / 10 系统提示，其余原样给数字。

写接口（`web_im/send_msg`、`update_ack`、`remove_session`、`set_top`、`set_msg_dnd`、`sys-msg/update_cursor`、`sys-msg/del_notify_list`）一律没封装：它们会改账号状态，要用自己走 `raw`。

## 全部补充端点（按域名分组）

「调用次数」是 PiliPlus 源码里出现的次数，可当作这个接口的常用程度参考。

### api.bilibili.com（96 条）

| 端点 | 方法 | 调用次数 | 本仓库命令 |
| --- | --- | --- | --- |
| `/mall` | GET | — | — |
| `/ogv/player/playview` | GET | — | — |
| `/pgc/player/web/v2/playurl` | GET | — | `pgc-playurl --ep-id <ep>` |
| `/pgc/review/action/dislike` | GET | — | — |
| `/pgc/review/action/like` | GET | — | — |
| `/pgc/review/long/list` | GET | — | `pgc-reviews <media_id> --type long` |
| `/pgc/review/short/del` | GET | — | — |
| `/pgc/review/short/list` | GET | — | `pgc-reviews <media_id>` |
| `/pgc/review/short/modify` | GET | — | — |
| `/pgc/review/short/post` | GET | — | — |
| `/pgc/season/episode/community` | GET | — | — |
| `/pgc/season/episode/like/triple` | GET | — | — |
| `/pgc/season/episode/web/info` | GET | — | — |
| `/pgc/season/index/condition` | GET | — | `pgc-index-options` |
| `/pgc/view/web/season/user/status` | GET | — | `pgc-status <season_id>` |
| `/pgc/web/follow/status/update` | GET | — | — |
| `/pugv/app/web/favorite/add` | GET | — | — |
| `/pugv/app/web/favorite/del` | GET | — | — |
| `/pugv/app/web/favorite/page` | GET | — | — |
| `/x/article/favorites/del` | GET | — | — |
| `/x/community/cosmo/interface/simple_action` | GET | — | — |
| `/x/copyright-music-publicity/bgm/detail` | GET | — | — |
| `/x/copyright-music-publicity/bgm/recommend_list` | GET | — | `bgm-recommend <music_id>` |
| `/x/copyright-music-publicity/bgm/wish/update` | GET | — | — |
| `/x/dm/filter/user` | GET | — | — |
| `/x/dm/filter/user/add` | GET | — | — |
| `/x/dm/filter/user/del` | GET | — | — |
| `/x/dynamic/feed/dyn/private_pub_setting` | GET | — | — |
| `/x/dynamic/feed/dynamic_report/add` | GET | — | — |
| `/x/dynamic/feed/edit/dyn` | GET | — | — |
| `/x/dynamic/feed/reserve/click` | GET | — | — |
| `/x/esports/match/info` | GET | — | `esports-match <cid>` |
| `/x/internal/gaia-gateway/ExClimbWuzhi` | GET | — | — |
| `/x/member/app/${type.name}/update` | GET | — | — |
| `/x/member/app/up/realname` | GET | — | — |
| `/x/member/web/face/update` | GET | — | — |
| `/x/msgfeed/at` | GET | — | `msg-at` |
| `/x/msgfeed/del` | GET | — | — |
| `/x/msgfeed/like` | GET | — | `msg-like` |
| `/x/msgfeed/like_detail` | GET | — | — |
| `/x/msgfeed/notice` | GET | — | — |
| `/x/new-reserve/up/reserve/create` | GET | — | — |
| `/x/new-reserve/up/reserve/info` | GET | — | — |
| `/x/new-reserve/up/reserve/update` | GET | — | — |
| `/x/note/publish/del` | GET | — | — |
| `/x/passport-user/guest/reg` | GET | — | — |
| `/x/polymer/web-dynamic/v1/feed/space/search` | GET | — | — |
| `/x/polymer/web-dynamic/v1/opus/feed/fav` | GET | — | — |
| `/x/polymer/web-dynamic/v1/uplist` | GET | — | — |
| `/x/relation/followings/followed_upper` | GET | — | — |
| `/x/relation/tag/special/add` | GET | — | — |
| `/x/relation/tag/special/del` | GET | — | — |
| `/x/relation/tags/update_sort` | GET | — | — |
| `/x/space/dynamic/search` | GET | — | — |
| `/x/space/fav/season/list` | GET | — | — |
| `/x/space/privacy/batch/modify` | GET | — | — |
| `/x/space/reserve` | GET | — | — |
| `/x/space/reserve/cancel` | GET | — | — |
| `/x/space/setting/app` | GET | — | — |
| `/x/sys-msg/del_notify_list` | GET | — | — |
| `/x/topic/fav/sub/add` | GET | — | — |
| `/x/topic/fav/sub/cancel` | GET | — | — |
| `/x/topic/like` | GET | — | — |
| `/x/topic/web/details/fold` | GET | — | — |
| `/x/topic/web/dynamic/rcmd` | GET | — | — |
| `/x/topic/web/fav/list` | GET | — | — |
| `/x/tribee/v1/dyn/all` | GET | — | — |
| `/x/tv/playurl` | GET | — | — |
| `/x/upload/web/image` | GET | — | — |
| `/x/v1/medialist/history` | GET | — | — |
| `/x/v2/history/toview/copy` | GET | — | — |
| `/x/v2/history/toview/move` | GET | — | — |
| `/x/v2/history/toview/v2/dels` | GET | — | — |
| `/x/v2/history/toview/web` | GET | — | — |
| `/x/v2/medialist/resource/list` | GET | — | — |
| `/x/v2/reply/subject/interaction-status` | GET | — | — |
| `/x/v2/reply/subject/modify` | GET | — | — |
| `/x/v2/search/trending/ranking` | GET | — | `search-trending` |
| `/x/v3/fav/folder/created/list` | GET | — | — |
| `/x/v3/fav/folder/fav` | GET | — | — |
| `/x/v3/fav/folder/sort` | GET | — | — |
| `/x/v3/fav/folder/space` | GET | — | — |
| `/x/v3/fav/folder/unfav` | GET | — | — |
| `/x/v3/fav/resource/batch-deal` | GET | — | — |
| `/x/v3/fav/resource/sort` | GET | — | — |
| `/x/v3/fav/resource/unfav-all` | GET | — | — |
| `/x/v3/fav/season/fav` | GET | — | — |
| `/x/v3/fav/season/unfav` | GET | — | — |
| `/x/vote/create` | GET | — | — |
| `/x/vote/do_vote` | GET | — | — |
| `/x/vote/update` | GET | — | — |
| `/x/vote/vote_info` | GET | — | — |
| `/x/web-interface/archive/relation` | GET | — | `video-status <bvid/avid>` |
| `/x/web-interface/dynamic/entrance` | GET | — | — |
| `/x/web-interface/history/search` | GET | — | `history-search <关键词>` |
| `/x/web-interface/suggest` | GET | — | — |

### api.live.bilibili.com（26 条）

| 端点 | 方法 | 调用次数 | 本仓库命令 |
| --- | --- | --- | --- |
| `/xlive/app-interface/v2/index/feed` | GET | — | — |
| `/xlive/app-interface/v2/index/feedback` | GET | — | — |
| `/xlive/app-interface/v2/index/getAreaList` | GET | — | — |
| `/xlive/app-interface/v2/search_live` | GET | — | — |
| `/xlive/app-interface/v2/second/getList` | GET | — | — |
| `/xlive/app-interface/v2/second/get_fav_tag` | GET | — | — |
| `/xlive/app-interface/v2/second/set_fav_tag` | GET | — | — |
| `/xlive/app-ucenter/v1/fansMedal` | GET | — | — |
| `/xlive/app-ucenter/v1/guard/MainGuardCardAll` | GET | — | `live-guards <room_id>` |
| `/xlive/app-ucenter/v1/like_info_v3/like/likeReportV3` | GET | — | — |
| `/xlive/general-interface/v1/rank/queryContributionRank` | GET | — | `live-rank <room_id>` |
| `/xlive/web-interface/v1/second/getUserRecommend` | GET | — | — |
| `/xlive/web-room/v1/dM/gethistory` | GET | — | — |
| `/xlive/web-room/v1/index/getDanmuInfo` | GET | — | `live-danmu-info <room_id>` |
| `/xlive/web-room/v1/index/getH5InfoByRoom` | GET | — | — |
| `/xlive/web-room/v1/index/getInfoByUser` | GET | — | — |
| `/xlive/web-room/v1/index/roomEntryAction` | GET | — | — |
| `/xlive/web-room/v2/index/getRoomPlayInfo` | GET | — | `live-playurl-v2 <room_id>` |
| `/xlive/web-ucenter/user/MedalWall` | GET | — | `live-medals` |
| `/xlive/web-ucenter/user/following` | GET | — | `live-following` |
| `/xlive/web-ucenter/v1/banned/AddShieldKeyword` | GET | — | — |
| `/xlive/web-ucenter/v1/banned/DelShieldKeyword` | GET | — | — |
| `/xlive/web-ucenter/v1/dMReport/Report` | GET | — | — |
| `/xlive/web-ucenter/v1/labs/ConfigPlugs` | GET | — | — |
| `/xlive/web-ucenter/v1/labs/EditPlugs` | GET | — | — |
| `/xlive/web-ucenter/v2/emoticon/GetEmoticons` | GET | — | — |

### app.bilibili.com（13 条）

| 端点 | 方法 | 调用次数 | 本仓库命令 |
| --- | --- | --- | --- |
| `/x/feed/dislike` | GET | — | — |
| `/x/feed/dislike/cancel` | GET | — | — |
| `/x/v2/feed/index/space/story/cursor` | GET | — | — |
| `/x/v2/search/recommend` | GET | — | — |
| `/x/v2/space` | GET | — | — |
| `/x/v2/space/archive/charging` | GET | — | — |
| `/x/v2/space/archive/cursor` | GET | — | — |
| `/x/v2/space/article` | GET | — | — |
| `/x/v2/space/bangumi` | GET | — | — |
| `/x/v2/space/comic` | GET | — | — |
| `/x/v2/space/season/videos` | GET | — | — |
| `/x/v2/space/series` | GET | — | — |
| `/x/v2/view/dislike` | GET | — | — |

### passport.bilibili.com（10 条）

| 端点 | 方法 | 调用次数 | 本仓库命令 |
| --- | --- | --- | --- |
| `/x/passport-login/confirm/refresh` | GET | — | — |
| `/x/passport-login/oauth2/access_token` | GET | — | — |
| `/x/passport-login/oauth2/info` | GET | — | — |
| `/x/passport-login/oauth2/login` | GET | — | — |
| `/x/passport-login/oauth2/refresh_token` | GET | — | — |
| `/x/passport-login/web` | GET | — | — |
| `/x/passport-tv-login/h5/qrcode/confirm` | GET | — | — |
| `/x/safecenter/sec/verify` | GET | — | — |
| `/x/safecenter/user/info` | GET | — | — |
| `/x/safecenter/user_login_devices` | GET | — | — |

### message.bilibili.com（2 条）

| 端点 | 方法 | 调用次数 | 本仓库命令 |
| --- | --- | --- | --- |
| `/x/sys-msg/query_notify_list` | GET | — | — |
| `/x/sys-msg/update_cursor` | GET | — | — |

### api.vc.bilibili.com（2 条）

| 端点 | 方法 | 调用次数 | 本仓库命令 |
| --- | --- | --- | --- |
| `/account/v1/user/cards` | GET | — | — |
| `/x/bplus/im/report/add` | GET | — | — |

### www.bilibili.com（6 条）

| 端点 | 方法 | 调用次数 | 本仓库命令 |
| --- | --- | --- | --- |
| `/opus/$id` | GET | — | — |
| `/opus/$oid` | GET | — | — |
| `/opus/${controller.dynItem.idStr}` | GET | — | — |
| `/opus/${item.idStr}` | GET | — | — |
| `/v/popular/history` | GET | — | — |
| `/v/popular/weekly` | GET | — | — |

### i0.hdslb.com（9 条）

| 端点 | 方法 | 调用次数 | 本仓库命令 |
| --- | --- | --- | --- |
| `/bfs/activity-plat/static/10613/11875/12044/20260819/d41d8cd98f00b204e9800998ecf8427e/4kiw9YJhz4.png` | GET | — | — |
| `/bfs/activity-plat/static/10613/11875/12044/20260819/d41d8cd98f00b204e9800998ecf8427e/g7wFd6w0FL.png` | GET | — | — |
| `/bfs/archive/3693ec9335b78ca57353ac0734f36a46f3d179a9.png` | GET | — | — |
| `/bfs/archive/552ebe8c4794aeef30ebd1568b59ad35f15e21ad.png` | GET | — | — |
| `/bfs/archive/a3f11218aaf4521b4967db2ae164ecd3052586b9.png` | GET | — | — |
| `/bfs/im_new/58eda511672db078466e7ab8db22a95c1503684976.png` | GET | — | — |
| `/bfs/live/3b46129e796df42ec7356fcba77c8a79d47db682.png` | GET | — | — |
| `/bfs/live/80f732943cc3367029df65e267960d56736a82ee.png` | GET | — | — |
| `/bfs/live/a454275dea465ac15a03f121f0d7edaf96e30bcf.png` | GET | — | — |

### live-trace.bilibili.com（1 条）

| 端点 | 方法 | 调用次数 | 本仓库命令 |
| --- | --- | --- | --- |
| `/xlive/data-interface/v1/x25Kn` | GET | — | — |

### member.bilibili.com（1 条）

| 端点 | 方法 | 调用次数 | 本仓库命令 |
| --- | --- | --- | --- |
| `/mall/upower-pay` | GET | — | — |

### message.biliimg.com（1 条）

| 端点 | 方法 | 调用次数 | 本仓库命令 |
| --- | --- | --- | --- |
| `/bfs/im/489a63efadfb202366c2f88853d2217b5ddc7a13.png` | GET | — | — |

## 刻意没收的

- **app 域要签名的接口**：`app.bilibili.com` 下一批接口必须带 `appkey` + `sign`（`appkey` 是客户端内置密钥），本 CLI 没有 app 签名链路，收了也用不了。少数在 web 端也能用的（如 `x/v2/view/dislike`）同样要求 app 头，故排除。
- **登录/授权链路**：`passport.bilibili.com` 的 `x/passport-login/*`、`x/oauth2/*`，在浏览器里走更省事，脚本里自己拼二维码会踩风控。
- **纯静态图**：`i0.hdslb.com/bfs/*` 是封面/头像/角标图片地址，不是接口。
- **网页页面**：`www.bilibili.com/v/popular/*`、`/opus/*` 是前端路由，不是 JSON 接口。
- **写操作与内部接口**：收藏批量操作（`x/v3/fav/resource/batch-deal` 等）、`ExClimbWuzhi`（风控打点）、`upload/web/image` 这类要么会改账号数据、要么是客户端内部埋点，一律不收。
- **已被现有命令覆盖的**：`/x/player/wbi/playurl`（`playurl`）、`/x/v3/fav/folder/created/list-all`（`favorites`）、`/xlive/web-room/v1/dM/gethistory`（`live-danmu-history`）、`s.search.bilibili.com/main/suggest`（`search-suggest`）等已在 477 条目录或命令里，不再重复。

## 参数与坑

- 参数名是从 PiliPlus 的调用点（`Request().get(Api.X, queryParameters: {...})`、`WbiSign.makSign({...})`）抄下来的，已按真实请求逐条验证过返回结构；换端点前先 `raw` 打一枪看 `code`，别照抄网页参数。
- `pgc/player/web/v2/playurl` **不认 `scene=normal`**，带上就回 `-400 请求错误`；`from_client=BROWSER`、`fnver=0`、`fourk=1` 是安全的。
- 番剧播放地址在响应里是 `result` 而不是 `data`（`_get_data` 两种都认）；`watch_progress` 在 `result.watch_progress`。
- `getDanmuInfo` 返回的 `token` 是按登录态签发的短期凭证，`live-danmu-info` 默认只打长度，要拿全文得显式 `--show-token`。
- 直播贡献榜/舰队列表需要主播 `ruid`，只给房间号时命令会先查 `room/v1/Room/get_info` 反查；小房间可能返回 `item: null`，不是报错。
- 直播流地址带时效（`stream_ttl`）和地区限制，`url` 拿到就该马上用，别存着。


