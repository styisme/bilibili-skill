# 关键字段与枚举速查

## 视频 `x/web-interface/wbi/view` → `data`

| 字段 | 含义 |
|---|---|
| bvid / aid | 稿件 BV 号 / av 号 |
| videos | 分P总数 |
| tid / tname | 分区 id / 名称（新字段为 tid_v2 / tname_v2） |
| pic | 封面 URL |
| title / desc | 标题 / 简介 |
| pubdate / ctime | 发布时间 / 投稿时间（秒级时间戳） |
| duration | 总时长（秒，含所有分P） |
| owner | `{mid, name, face}` UP 主 |
| stat | `{view, danmaku, reply, favorite, coin, share, like, now_rank, his_rank}` |
| pages | 分P数组：`{cid, page, part, duration, dimension}` |
| subtitle | `{list:[{lan, lan_doc, subtitle_url}]}`，`subtitle_url` 以 `//` 开头需补 `https:` |
| ugc_season | 合集信息（不在合集则无） |
| staff | 合作成员（多人联合投稿时才有） |
| redirect_url | 番剧/影视专有的跳转（av/bv→ep） |

常见 `code`：`0` 成功；`-400` 参数错；`-403` 权限不足；`-404` 无视频；`62002` 不可见；`62004` 审核中；`62012` 仅 UP 可见。

## 评论 `x/v2/reply/wbi/main` → `data`

| 字段 | 含义 |
|---|---|
| cursor | `{is_end, next, all_count, mode}`；`next` 传给下一次请求的 `next` 参数实现翻页 |
| replies | 一级评论数组（每条见下） |
| top / top_replies | UP 主置顶评论 / 置顶热评 |
| upper | 评论区 UP 主相关（`{mid, top}`） |
| config | `{showtopic, show_up_flag, read_only}` |

单条评论：`rpid`（评论 id）、`oid`、`root`/`parent`（楼中楼定位）、`member{uname, mid, level_info, avatar}`、`content{message, emote, jump_url}`、`ctime`、`like`、`rcount`（回复数）、`replies`（楼中楼，**仅嵌套一层**）、`reply_control{is_top, location}`、`state`。

评论区类型码（`type`）：`1` 视频稿件 · `2` 话题 · `4` 活动 · `5` 小视频 · `6` 小黑屋 · `7` 公告 · `8` 直播活动 · `11` 相簿/图片动态 · `12` 专栏 · `14` 音频 · `15` 风纪委员会 · `17` 动态 · `22` 漫画 · `33` 课程。`oid` 填对应对象的 id（视频填 avid）。

## 搜索 `x/web-interface/wbi/search/type` → `data`

外层：`page`、`pagesize`(固定20)、`numResults`（上限1000）、`numPages`（上限50）、`result`。

- `search_type=video`：每条含 `bvid/aid/title/author/mid/play/video_review(弹幕)/like/review(评论)/favorites?/description/tag/pubdate/duration("MM:SS")/pic(“//”开头)/arcurl`；标题带 `<em class="keyword">` 高亮标签，展示前要剥掉。
- `search_type=bili_user`：`mid/uname/usign/fans/videos/level/upic/official_verify{type,desc}`。
- `search_type=media_bangumi|media_ft`：`season_id/media_id/title/cover/season_type_name/index_title`。
- `search_type=article`：`id`(cvid)、`title`、`author`、`mid`、`like`。
- `search_type=live_room|live_user`：`result` 是对象而非数组，直播间在 `live_room` 下。

`order`：视频/专栏/相簿 `totalrank`(默认)/`click`/`pubdate`/`dm`/`stow`/`scores`；直播间 `online`/`live_time`；用户 `0`/`fans`/`level`。

## 用户 `x/space/wbi/acc/info` → `data`

`mid`、`name`、`sex`、`face`、`sign`、`level`、`coins`、`fans`、`following`、`birthday`、`official{role,title,desc}`、`vip{status,label}`、`archive_count`（部分版本是对象 `{video}`）。

`x/relation/stat` → `data`：`{mid, following, follower}`。`x/space/upstat` → `data`：`{archive{view,danmaku,reply,favorite,coin,share,like}, likes}`。

## 直播 `room/v1/Room/get_info` → `data`

`uid`（主播 mid）、`room_id`（长号）、`short_id`（短号，0=无）、`attention`（关注数）、`online`（人气）、`live_status`（0 未开播 / 1 直播中 / 2 轮播）、`title`、`description`、`area_id`/`area_name`/`parent_area_name`、`keyframe`（关键帧）、`user_cover`、`live_time`。

## 番剧 `pgc/view/web/season` → `result`

`season_id`、`title`、`type_name`、`cover`、`evaluate`（简介）、`stat{views,favorites,danmakus,coins,share,reply}`、`new_ep{desc,is_new}`、`episodes`（正片：`{id(epid), aid, bvid, title, long_title, cover, duration, pub_time, pub_index}`）、`section`（花絮/PV 等，需另调 `pgc/web/season/section`）。

## 动态 `polymer feed/space` → `data.items[]`

每条：`id_str`（动态 id，页面 `https://t.bilibili.com/{id_str}`）、`type`（`DYNAMIC_TYPE_AV/FORWARD/DRAW/WORD/ARTICLE/LIVE/...`）、`modules`：

| 模块 | 关键字段 |
|---|---|
| `module_author` | `name, mid, face, pub_ts, pub_time` |
| `module_dynamic` | `desc{text, rich_text_nodes}`, `major{type, archive/draw/opus/...}` |
| `module_stat` | `comment{count}`, `forward{count}`, `like{count}` |

`data.offset` 作为下一次请求的 `offset` 参数翻页；`has_more` 表示是否还有。

## 评论区类型、分区、清晰度

**视频流 qn**：`16` 360P · `32` 480P · `64` 720P · `74` 720P60 · `80` 1080P · `112` 1080P+ · `116` 1080P60 · `120` 4K · `125` HDR · `126` 杜比视界 · `127` 8K。`74` 以上需要登录，`112` 以上需要大会员。

**fnval**（二进制属性位，可 OR 组合）：`1` MP4 · `16` DASH · `64` HDR · `128` 4K · `256` 杜比音频 · `512` 杜比视界 · `1024` 8K。FLV 已下线。

**主分区 tid**：动画 `1` · 番剧 `13` · 国创 `167` · 音乐 `3` · 舞蹈 `129` · 游戏 `4` · 知识 `36` · 科技 `188` · 运动 `234` · 汽车 `223` · 生活 `160` · 美食 `211` · 动物圈 `217` · 鬼畜 `119` · 时尚 `155` · 资讯 `202` · 娱乐 `5` · 影视 `181` · 纪录片 `177` · 电影 `23` · 电视剧 `11`。`ranking --rid` 只支持主分区；细分 tid 见上游 `video/video_zone.md`。

## 弹幕 XML 结构

`<d p="出现时间,模式,字号,颜色,发送时间戳,弹幕池,用户hash,dmid">文本</d>`

模式：`1/2/3` 滚动 · `4` 底部 · `5` 顶部 · `6` 逆向 · `7` 高级 · `8` 代码 · `9` BAS。颜色为十进制 RGB（`16777215`=白）。
