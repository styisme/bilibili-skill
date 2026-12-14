# 创作中心接口（member.bilibili.com / api.bilibili.com/studio）

上游文档：`inkn/bilibili-API` 的 `docs/creativecenter/` 下 6 个文件（opus、railgun、season、statistics&data、upload、videos），共 38 个接口（该仓库是已关停的 `bilibili-API-collect` 的 fork）。本文只记实际会用到的：路径、参数、返回要点、实测结论。字段全集回查 fork 的文档。

## 鉴权

- 全部接口要求登录 Cookie（`SESSDATA`、`DedeUserID`、`buvid3` 等）。
- 写操作还要求 `bili_jct` 作 csrf：表单字段 `csrf` 或 URL 参数 `csrf`，值与 `bili_jct` 相同。
- Referer 建议 `https://member.bilibili.com/`。
- 实测：`creator-stat` 等只读接口缺 `bili_jct` 也能读，但 `_need_csrf` 统一要求两项齐全，避免读成功写失败。

## 只读接口

| 命令 | 接口 | 参数 | 返回要点 | 实测 |
|---|---|---|---|---|
| `creator-stat` | `x/web/index/stat` | — | total_click/fans/like/fav/coin/reply/dm/share/elec + 对应 incr_* | ✅ 正常 |
| `creator-trend` | `x/web/data/pandect` | `type` 1-8 | `[{date_key, total_inc}]`，30 天，第 0 项是 1 天前 | ✅ 30 天 14976 播放 |
| `creator-article-trend` | `x/web/data/article/thirty` | `type` 1-8 | 同上，专栏维度 | ✅ |
| `creator-article-stat` | `x/web/data/article` | — | view/reply/like/coin/fav/share + incr_* | ✅ |
| `creator-compare` | `x/web/data/archive_diagnose/compare` | `id`(bvid/avid)、`t`、`size` | `data.list[]`，每项含 stat（play/like/fav/coin/tm_rate/interact_rate/full_play_ratio 等）与 hour_stat | ✅ 含同分区中位数 |
| `creator-playsource` | `x/web/data/playsource` | 无（带 `type` 也无效） | 应为各来源占比 | ⚠️ `data: null` |
| `creator-dist` | `x/web/data/base` | — | `viewer_area.fan/not_fan`（省份人数）、`viewer_base.fan/not_fan`（male/female、age_one~four、plat_pc/h5/ios/android/out/other_app）、`period` 更新时间说明 | ✅ 观众画像就在这 |
| `creator-survey` | `x/web/data/survey` | `type` 1-8 | `{日期: {arc_inc: [{bvid,title,incr,ptime,cover}], total_inc, type_rank}}` | ✅ |
| `creator-rating` | `studio/up-rating/v3/rating/info` | — | mid/level/score/credit/update_date | ✅ 但全 0（未开通电磁力） |
| `creator-rating-history` | `studio/up-rating/rating/history` | `type` 1创作力 2影响力 3信用分 | date[] + score[] | ❌ 404（v3 也 404） |
| `creator-archives` | `x2/creative/web/archives/sp` | `pn`、`ps`（默认 50） | `data.arc_audits[].Archive/stat`，`stat` 含 view/like/coin/favorite/share/danmaku/reply，`page.count` 总稿数 | ✅ 36 条稿件一次拉完；ptime/ctime 多为 0（官方注明） |
| `creator-archive` | `x/web/archive/videos` | `aid` | archive 基础 + videos[].cid | ✅ |
| `creator-seasons` | `x2/creative/web/seasons` | `pn`、`ps`（**必传**，缺了 -400） | `data.seasons[].season` / `seasonStat` / `sections.sections` / `part_episodes` | ✅ |
| `creator-section` | `x2/creative/web/season/section` | `id`=合集 id | `section` 恒空；真实数据在 `data.episodes[]` | ✅（注意结构） |
| `creator-season-aid` | `x2/creative/web/season/aid` | `id`=aid | 返回所属合集 id/title/cover/desc | ✅ |
| `creator-templates` | `x/vupre/web/tpls` | — | 模板数组 | ✅ 该账号为空 |
| `creator-topics` | `x/vupre/web/topic/search` | `keywords`、`page_size` | `result.topics[]`（id/name/arc_play_vv…） | ✅ |
| `creator-topic-types` | `x/vupre/web/topic/type` | `type_id`、`pn`、`ps` | 话题分类 | ❌ 恒 `20003 数据服务异常` |
| `creator-tag-check` | `x/vupre/web/topic/tag/check` | `tag` | `{code, content}` | ✅ |
| `creator-desc-format` | `x/vupre/web/archive/desc/format` | `typeid`、`copyright` | `components` 是 JSON 字符串（强制字段/占位提示），脚本已解析成数组 | ✅ 分区 31 有翻唱模板 |
| `creator-tids` | `x/vupre/web/archive/human/type2/list` | — | `type_list[]`（1001 影视 … 1031 生活经验） | ✅ |

## 稿件诊断接口（2026-12-05 浏览器抓包 + 回放实测收录）

这一组是「这支稿为什么涨/为什么不涨」的完整答案链：留存 → 播放分析 → 转粉，配完播率总表。

| 命令 | 接口 | 参数 | 返回要点 |
|---|---|---|---|
| `creator-retention` | `x/web/data/v2/archive/analyze/graph` | **`cid`**（不认 bvid/aid） | `viewer_quit[{duration_key,num}]`（脚本输出为 `value`；实测 `num` 更像“该时点剩余观看人数”，不是退出人数，同区基准超出片长会变负）、`peer_viewer_quit[]` 同分区基准、`quit_info{avg_play_progress,full_play_ratio,full_play_ratio_avg,full_play_ratio_medium,pass_peer,pass_star}`、`dm/peer_dm`、`duration_info` |
| `creator-play-analyze` | `x/web/data/archive_diagnose/play_analyze` | `bvid` | `viewer_assistant{play_fan_rate,play_viewer_rate,play}`、`arc_audience{play_viewer_rate,play_viewer_pass_rate,tip}`、`guest_interact{interact_rate,interact_rate_med,interact_pass_rate}`、`improve_idea{fans_tags_all,viewer_tags_all,*_ratio_*}`——就是页面上封标点击率/3 秒跳出/互动率/播转粉四张星级卡 |
| `creator-archive-index` | `x/web/data/archive/index` | `pn`、`ps`（**上限 20**）、`scene=archive_compare`、`order` | `list[]{bvid,title,cover,duration,stat.full_play_ratio,real_stat}` + `pager`；一次拿全部稿的完播率 |
| `creator-trans-fans` | `x/web/data/archive_diagnose/trans_fans_analyze` | `bvid` | `play_trans_fan{tip,is_well,viewer_play_cnt,total_new_attention_cnt,total_play_trans_fan_rate}` |
| `creator-source` | `x/web/data/v2/overview/source` | `period` | `play_proportion{android,h5,ios,new_pc,new_others…}`、`audience_proportion{fan,…}`——恒 null 的 `playsource` 的替代品 |
| `creator-fans-portrayal` | `x/web/data/v2/fans/stat/portrayal` + `v2/fans/stat/source` | `period` | `fans_age{age_one..four}`、`fans_gender`、`fans_activity[24]`（按 0-23 点）+ 涨粉来源 `video/article/live/space/search/recommend/other` |
| `creator-reply-all` | `api/x/v2/reply/up/fulllist` | `order=1`、`pn`、`ps`、`type=1`、`oid`=aid | `list[]{rpid,oid,root,parent,dialog,count,rcount,state,fansgrade}` + `page{num,size,total}`；一次拉完一支稿的评论 |
| `creator-dm-recent` | `api/x/v2/dm/recent` | `pn`、`ps` | `result[]{id_str,aid,bvid,oid,mid_hash,progress,state}` + `page`；`progress` 是视频内秒数 |
| `creator-earnings` | `x/earnings/up/index/income`、`/judge_front`、`/withdraw`、`/equity/info`、`x/earnings/show_conf`、`studio/growup/web/up/status` | `period`、`s_locale=zh_CN` | 收益首页 `date{datex,today,thirty_days_ago,…}`、结算预估、提现、权益列表、激励资格 `status[]{account_state,may_apply,forbid_type}`；任一段失败只记 `errors[]` 不中断 |
| `creator-tag-recommend` | `x/vupre/web/tag/recommend` | `typeid` | **`data` 直接是数组** `[{tag,checked,request_id}]`（不是 `{list:[...]}`，两种都兼容） |

实测口径（同一 Lv4 账号、38 支稿；探测细节见 `docs/creator-endpoints-probe-2026-12-05.md`）：

- `analyze/graph` 的采样粒度按片长自适应：192s → 15s×13 点，169s → 10s×17 点，别假设固定间隔。
- `full_play_ratio` 是**万分位**：1410 = 14.1%。`archive/index` 的 `stat` 与 `quit_info` 口径一致，脚本统一额外给 `*_pct`。
- `archive/index` 的 `ps` 上限 20，传 50 直接 `-400`；`archives/sp` 才能 50，两者别混。
- `stat/graph`、`fans/stat/graph` 必须显式 `type`（`play` / `all_fans`），缺了分别报 20980、5000003，且不提示缺哪个参数。
- member 域请求必须带 `Referer: https://member.bilibili.com/` 与 `Origin: https://member.bilibili.com`，否则偶发 -352 或空 data；脚本内部临时切换后复原。
- 前端额外带的 `x-bili-locale-json`、`x-bili-device-req-json`、`t`、`tmid` 可省略，不影响返回。
- `v2/overview/stat/graph` 的 `type` 实测 `play`/`dm` 可用，其余按 `pandect` 8 类推测，未逐一验证。

## 其余实测只读接口（同批全量收录）

| 命令 | 接口 | 参数 | 返回要点 |
|---|---|---|---|
| `creator-overview-num` | `v2/overview/stat/num` | `period=0`、`tab=0\|1\|2` | `play/fan/like/fav/coin/reply/dm/share` + `*_last` |
| `creator-overview-graph` | `v2/overview/stat/graph` | **`type` 必传**、`period` | `tendency`、`data_tendency`、`tendency_rank`；缺 type 报 20980 |
| `creator-overview-compare` | `v2/overview/compare` | `period`、`type` | 账号 vs 同类中位数：`fans/avs/play/like/new_fans/replydm` + `*_mid` |
| `creator-index-stat` | `x/web/data/index/stat` | — | `total_click/total_dm/total_reply/total_fans/total_fav/total_like…` |
| `creator-elec-graph` | `v3/overview/elec/graph` | `period=1`、`typ=0` | 收益 30 天 `[{date_key,total_inc}]` |
| `creator-elec-num` | `v3/overview/elec/num` | `period=1` | `all_total/month_total/custom_total/month_switch` |
| `creator-grey` | `v2/grey`、`account_diagnose/grey`、`archive_diagnose/grey`、`x/vupre/web/archive/white`、`index/v2/gray`、`x/web/white` | `--scope` | 各灰度位；判「别人有我没有」先查这里 |
| `creator-data-archive` | `x/web/data/archive` | `aid` | `stat`、`group{fans,guest}`、`play{avg_duration,duration,rate}`、`area` |
| `creator-archive-limit` | `archive_diagnose/limit` | `bvid` | `limit_state/limit_reason/limit_url` |
| `creator-archive-view` | `v3/archive/view` | `aid` 或 `bvid` | 基础信息 + `state/limit_state/limit_reason/pubtime/ctime` |
| `creator-stat-latest` | `archive/stat/query/latest` | — | 本账号 `data:null`（未结算） |
| `creator-fans-num` | `v2/fans/stat/num` | `period` | `follow/follow_last/unfollow/all_fans/all_fans_acc` |
| `creator-fans-graph` | `v2/fans/stat/graph` | **`type=all_fans`**、`period` | `tendency`、`data_tendency`；缺 type 报 5000003 |
| `creator-fans-summary` | `x/web/data/fan` | — | `summary{active,da,dm,co,elec}`、`rank_list{dynamic_act,video_act,video_play}` |
| `creator-active-trend` | `x/web/data/trend` | — | `fan{tag,ty}`、`not_fan{tag,ty}` 活跃时段 |
| `creator-medal` | `x/web/medal/fans\|rank\|recent\|status` | `pn`、`ps` | 无勋章账号回 `510002` 或 `data:null` |
| `creator-manage-summary` | `x/web/archives` | `pn`、`ps`、`status` | `class{pubed,not_pubed,is_pubing}`、`apply_count`、`type[21]` |
| `creator-archive-filters` | `x/web/archive/list/pre` | — | `sort_fields[5]`、`play_type` |
| `creator-drafts` | `x/vupre/web/draft/list` | `pn`、`ps` | `list[]{id,mid,cid,title,cover,body,mtime,duration}`；脚本只给 `body_len` |
| `creator-appeals` | `x/web/appeal/v2/list` | `pn`、`ps` | 无申诉时 `data:null` |
| `creator-subtitle-videos` | `x/web/archive/audio/simple` | `aid` | `simple_arc_videos[]{archive,videos}`、`page` |
| `creator-adorders` | `x/vupre/web/archive/adorder/list` | `pn`、`ps` | `satisfy_status` 实测是 **int**（如 1），`official_declare` 是对象；两者都可能缺 |
| `creator-dm-manage` | `x/web/danmu/recent` | `pn`、`ps` | `list[]{id_str,aid,bvid,type,oid,msg}`、`total_items`、`normal/sub/spec_count`——带正文，是 `dm/recent` 的 member 镜像 |
| `creator-elec-wallet` | `x/web/elec/balance` | — | `wallet{balance}`、`bpay_account`、`brokerage_audit` |
| `creator-elec-plan` | `x/web/elec/user` | — | `mid/state/reason` |
| `creator-elec-income-center` | `x/web/elec/income_center` | — | 未开通为 `data:null` |
| `creator-earnings-activity` | `x/earnings/up/index/activity` | — | 收益活动投放 |
| `creator-growup-banner` | `studio/growup/web/banner/list` | — | 激励计划 banner |
| `creator-watermark` | `x/web/watermark` | — | `state/type/position` |
| `creator-switch` | `x/web/switch` | — | 账号开关集合 + `face`；脚本只给 `face`、键名与布尔/数字开关 |
| `creator-set-info` | `x/h5/set/info` | — | `auto_reply/auto_subtitle/download/mcn` |
| `creator-protection` | `x2/creative/web/creation/protection/hot/state` + `/audit` | — | `state`、`audit_state/unfreeze/join_num` |
| `creator-season-used` | `x2/creative/web/season/used` | — | 多为 `data:null` |
| `creator-home` | `index/full|newcomer|tool|scrolls|notify|v2/gray`、`web/pagetip/list`、`web/feedback/newtags`、`web/openscreen/list`、`web/activity/index`、`askb/api/session/home_cards`、`askb/api/report/creative`、`c/data/public/pre`、`c/coupon/web/flow/coupon/tips` | `--what` | 运营位，多数字段为运营投放，收录价值低但可探测账号是否命中灰度 |


## 合集写接口（表单，均需 csrf）

| 命令 | 接口 | 参数 |
|---|---|---|
| `creator-season-create` | `x2/creative/web/season/add` | `title` `desc` `cover`（**上游文档 URL 写成 `ttps://`，少 h，真实是 https**） |
| `creator-season-edit` | `x2/creative/web/season/edit` | `id` `title` `desc` `cover` |
| `creator-season-del` | `x2/creative/web/season/del` | `id`（不可恢复，稿件会散出） |
| `creator-section-edit` | `x2/creative/web/season/section/edit` | `id`(section) `title` |
| `creator-episodes-add` | `x2/creative/web/season/section/episodes/add` | `sectionId` `aid` `title` |
| `creator-season-switch` | `x2/creative/web/season/switch` | `aid` `seasonId` `sectionId`；不给 seasonId 即移除 |

## 投稿上传（5 段链路）

1. **preupload**：`GET https://member.bilibili.com/preupload?name=<文件名>&size=<字节>&r=upos&profile=ugcfx/bup&ssl=0&version=2.14.26&build=2142600&buvid=<buvid3>`
   - 返回 `endpoint`、`upos_uri`（形如 `upos://ugcfx/bup/...`）、`auth`、`biz_id`、`chunk_size`。
   - `r=probe` 可探测线路。
2. **POST 元数据**：`https://<endpoint>/<upos_uri 去掉 upos:// 前缀，扩展名改 .json>`，body 含 `name/upload_id/profiles/size/...`，返回 `upload_id`。
3. **PUT 分片**：`https://<endpoint>/<upos_uri>`，URL 参数 `partNumber`（从 1 起）、`uploadId`、`chunk`（从 0 起）、`chunks`（总片数）、`size`、`start`、`end`、`total`；header `Authorization: <auth>`。
   - 旧网关每片响应头带 `ETag`；**新版网关只回 `MULTIPART_PUT_SUCCESS` 正文、完全没有 ETag 头**（2026-12-14 实测）。脚本此时退化为分片 MD5 当 `eTag`，服务端结束上传时并不校验该字段内容，可以正常合成。
4. **结束上传**：同 URL，参数 `output=json`、`name`、`profile=ugcfx/bup`、`uploadId`、`bizid`；body 为 `{"parts":[{"eTag":...,"partNumber":...}],"fname":...,"profile":"ugcfx/bup","uploadId":...,"cid":biz_id}`。
   - **只认 POST**。上游正文写 POST、curl 示例写 PUT，照示例发 PUT 一律 `InvalidArgument`；改成 POST 后返回 `{"OK":1,"location":...}`（2026-12-14 实测）。
   - 响应里的 `key` 形如 `/ugcfx/bup/n261214tx5u0mfy7g5v0d19kja7o3unc.mp4`，这就是下一步要用的上传 key。
5. **投递**：`POST x/vu/web/add/v3`，表单 `csrf` + `data`（JSON 字符串），字段见上游 `upload.md`：`title`、`copyright`、`tid`、`tag`、`desc`、`cover`、`videos[]`（含 `filename`、`title`、`cid`）。
   - **`videos[].filename` 必须是「上传 key 去掉目录和 `.mp4`」**，即 `n261214tx5u0mfy7g5v0d19kja7o3unc` 这种纯 key。原文件名、带 `.mp4` 的 key、`ugcfx/bup/...`、`upos://...` 全部回 `21015 第(1)个视频可能上传过程出现问题`（2026-12-14 实测）。
   - 同一条规则对 `x/vu/web/edit` 同样成立，是**全局规则**，不是 add 独有。

实测（2026-11-29，Lv4 账号走完整条链路，Lv0 新号被 601 限流）：
- `--probe --yes` 只打第一段，确认 `endpoint/upos_uri/auth/biz_id/chunk_size` 是否齐全，不传字节。
- `preupload` 必须带 `buvid=<buvid3>`，不带容易被判异常；新号会回 `HTTP 406 + code 601 您上传视频过快`（带 `v_voucher`），等冷却后再说。
- **601 的冷却比想象的长**：2026-12-14 实测等 300 秒仍复现，再等 600 秒才恢复，实际约 10–15 分钟。别按“4 分钟”去反复试探。

实测（2026-12-14，mid 1400363141 真实投稿成功一次：单 P、2:39、720×1568、13.9MB）：
- 上面的链路五步全部走通，aid `117785032133747` / `BV1gYC9zaEJ4`。
- 与上游文档的三处差异就是「ETag 可能没有」「结束上传只认 POST」「filename 是纯 key」，已写进代码和本页。
- `creator-upload --no-submit` 只跑到结束上传，会回显 `upload_key`，**记下来**：之后换封面/改稿要用它当 `videos[].filename`。

## 改稿与换封面（2026-12-14 实测）

`creator-edit` 打 `x/vu/web/edit`，正文必须带 `videos[]`，`filename` 规则见上（纯 key，无 `.mp4`）。

- **`21540 请求过于频繁`**：同一稿件连续 edit，第 2 次起就中。脚本现在会在发送前等待，保证同一 aid 的两次 edit 间隔 ≥10 秒；文档层面也不要连打。
- **换封面不是立刻生效**：改完 edit 后 `video` 接口仍返回旧的自动截帧（如 `70d3c4d7….jpg`），约 2 分钟后才变成新图（如 `cf8c8bd4….png`）。这段时间**不要重试**，重试会撞 21540。
- **只改封面也要整份重写**：`title/tid/tag/desc` 必须照抄原稿，漏一个或写错一个字就会覆盖掉现稿。

一次到位的用法（脚本已封装）：

```bash
# 上传并写回（filename/tid/tag 必须给，title/cid 自动取现稿）
bili.py creator-cover cover.png --apply BV1gYC9zaEJ4 \
  --filename n261214tx5u0mfy7g5v0d19kja7o3unc --tid 122 --tag "调试,数码" --yes
```

**已知限制**：现有创作中心接口（`x/web/archive/videos`、`creator-archives`、`creator-archive-view`）都**不返回已发布稿件的上传 key**，所以 `--filename` 只能来自投稿时 `creator-upload` 的 `upload_key`，或 `x/vu/web/edit` 的历史正文。拿不到时只能重新走 `creator-upload` 或人工在创作中心后台确认，脚本不会替你猜。

另外注意：`creator-archives` / `creator-archive` 返回的 `archive.cover` **恒为空**，不能用来判断“有没有封面”；换封面后要核对只能看 `video <BV>` 的 `cover`。`creator-archive-view` 只返回字段名列表，不含真实值。

## 其他写接口

| 命令 | 接口 | 说明 |
|---|---|---|
| `creator-cover` | `x/vu/web/cover/up` | 表单 `csrf` + `cover`（**必须 data URI**：`data:image/jpeg;base64,...`），返回 `url`；比例建议 16:10。实测 Lv0 也能成功。带 `--apply <aid|bvid>` 时上传完会接着打 `x/vu/web/edit` 写回已发布稿件 |
| `creator-submit` | `x/vu/web/add/v3` | 原样投递官方 JSON |
| `creator-edit` | `x/vu/web/edit` | 编辑已有稿件，body 与 add 类似但需 `aid`/`cid`；`videos[].filename` 缺失或形态不对会本地直接报错（不再裸 21015），同一稿件两次 edit 自动隔 10 秒 |
| `creator-del-article` | `x/web/article/delete` | `aid`(cvid) + `csrf`，不可恢复 |
| `creator-del-dynamic` | `api.bilibili.com/x/dynamic/feed/operate/remove` | `dyn_id` + `csrf`，不可恢复 |
| `creator-post` | 任意 | 透传写接口，自动补 `csrf`，支持 `--json @file`；URL 回显里 csrf 已打码 |

## 写入实测结论（2026-11-29）

在 Lv4 账号上把合集写入链路完整跑通并清理干净：

1. `season/add`（title + cover + csrf）→ `data: <新 season id>`；返回的合集自带一个默认小节「正片」。
2. `season/edit` 正文必须是 `{season:{id,title,cover,desc}, sorts:[]}`；漏 `sorts` 或把字段平铺都会 `-400`。
3. `section/edit` 正文 `{section:{id,seasonId,title,type:1}, sorts:[]}`，`seasonId` 必填（脚本会翻合集列表自动反查）。
4. `section/episodes/add` 正文 `{sectionId, episodes:[{title,aid,cid,charging_pay:0}]}`；一个稿件只能进一个合集，已在别处会回 `20080`。**新过审稿件首次归集优先用它**：2026-12-14 实测刚通过审核的稿件（`state=0`、`play=46`）打 `season/switch` 连续两次都回 `-404 啥都木有`，同样参数换 `episodes/add` 一次成功。
5. `season/switch` 用 `{aid, season_id:null, section_id:null, title}` 移除；注意 `null` 必须真的发出去，被裁剪掉就变 `-400`。
6. `season/del` 删掉测试合集，`creator-seasons` 数量回落，确认无残留。

Lv0 账号：`season/add` 一律 `20082 您创建的合集个数太多了`；`cover/up` 正常。
Lv4 旧号（36 粉，0 合集，1 个稿件）：`season/add` **同样 20082**——说明该码在 0 合集时出现代表“合集权限未开通”，不是真的到上限；官方口径是合集功能需权益等级 Lv≥2，但这个号满足等级仍被拒，具体门槛只能靠多账号对比。
同一台机器三个账号 `preupload` 全 601，属 IP/设备级限流，不是单账号问题；2026-12-14 实测真正恢复要 10–15 分钟（300 秒探一次若仍 601，再等 600 秒）。

请求体结构的旁证（不产生副作用）：传不存在的 id 时，`season/edit`/`season/del` 回 `-500`，`section/edit` 回 `20085 合集当前状态不允许编辑`，`episodes/add` 回 `-404`。都过了参数校验，说明嵌套 JSON + `sorts` 的写法是对的。

## 类型码

- `pandect` / `article/thirty` / `survey` 的 `type`：1 播放 2 弹幕 3 评论 4 分享 5 投币 6 收藏 7 充电 8 点赞。
- 电磁力 history `type`：1 创作力 2 影响力 3 信用分。
- `creator-tids` 的 `type_list`：1001 影视、1002 娱乐、1003 音乐、1004 舞蹈、1005 动画、1006 绘画、1007 鬼畜、1008 游戏、1009 资讯、1010 知识、1011 人工智能、1012 科技数码、1013 汽车、1014 时尚美妆、1015 家装房产、1016 户外潮流、1017 健身、1018 体育运动、1019 手工、1020 美食、1021 小剧场、1022 旅游出行、1023 三农、1024 动物、1025 亲子、1026 健康、1027 情感、1029 vlog、1030 生活兴趣、1031 生活经验。
- 稿件 `state`：0 正常（-50 为审核不通过，实测 `creator-section` 里能看到）。

## 已知不可用 / 坑

- `x/web/index/stat` 对新号（Lv0、无稿件）返回 `data: null`；同理 trend 0 天、dist 全 0、seasons total 0、archives count 0。是账号没数据，不是接口错。
- `creator-compare` 传别人的 bvid 不会报错，只返回 `data.list: []`；`creator-season-aid` 传别人的 aid 报 `20103 当前合集不属于你`。两个都要拿自己账号的数据才有意义。
- `studio/up-rating/rating/history`：404，接口已下线。
- `x/web/data/playsource`：`data: null`。
- `x/vupre/web/topic/type`：20003 数据服务异常。
- `x2/creative/web/archives/sp`：`ptime`/`ctime` 常为 0，发布时间查 `x/web/archive/videos` 或 `video` 命令。
- `x2/creative/web/seasons`：不传 `pn`/`ps` 返回 -400；传 `order=mtime` 同样 -400，别加。
- `x2/creative/web/season/section`：参数 `id` 是**小节 ID**（文档写“合集 ID”是错的）；`section` 恒空，读 `episodes`。
- 封面上传 `cover` 必须 `data:image/*;base64,` 前缀，纯 base64 回 `-400`（实测 A/B 对比得到）。
- 错误 URL 里会带 `?csrf=...`，脚本在所有 BiliError/日志里统一打成 `csrf=***`，别在别处再回显。
- `season/add` 上游文档 URL 少一个 `h`（写成 `ttps://`）。
- **刚投完稿的状态别误读**（2026-12-14 实测时间线）：投递成功瞬间 `creator-archives` 就会出现该 aid，但 `state=0`、`duration=0`、`cover=""`；约 10 分钟后 `duration` 变正、`play` 开始涨、`pubtime` 才出现，稿件才真正公开。`duration=0` 表示还在转码/审核；`video BV...` 在公开前回 `-404` 是正常现象，不是失败。
- `season/switch` 对刚过审的稿件可能回 `-404 啥都木有`（稿件确实存在且公开），改用 `creator-episodes-add` 或等几分钟重试；脚本的 `-404` hint 已改成指向这条路。

## 已确认下线/无权限的创作中心路径（2026-12-05 实测，别重复踩）

87 个路径回放里 10 个不通，原因分三类，都不是「接口写错了」：

| 路径 | 结果 | 真实原因 |
|---|---|---|
| `x/web/data/playsource` | `data: null` | 已被 `v2/overview/source` 取代 |
| `x/web/data/archive/stat/query/latest` | `data: null` | 该账号未结算 |
| `x/web/danmu/list` | `-400` | 路径不存在 |
| `x/web/reply/list` | `404` | 路径不存在 |
| `x/material/up/check` | `405` | 需要 POST 或上传票 |
| `x/web/appeal/v2/list` | `data: null` | 该账号无申诉 |
| `x/web/elec/income_center` | `data: null` | 未开通 |
| `x2/creative/web/season/used` | `data: null` | 空 |
| `x/web/medal/status` | `510002` | up 主没有勋章资格，权限问题 |
| `studio/growup/web/up/status` | `may_apply=False` | 激励计划不满足准入，同样是权限

## 旧号完整实测（2026-12-05，第二轮）

用 Lv4、36 粉、1 支稿的旧号（稿件 `BV13LSTBFEfD` / cid `34383399136`，84 秒）跑 82 个只读用例，13 个 `creator-home` 变体全测，不碰写接口：

- **74 OK / 3 EMPTY / 3 API_ERR / 2 FAIL**。
- EMPTY：`creator-home --what full/notify/coupon`（账号无对应数据）。
- API_ERR：`creator-season-aid`（稿件不在合集，`-404` 符合预期）、`creator-home --what ai-report/c-public`（恒 `-400`，这两条运营位需要额外参数，`creator-home` 已加 `--param k=v` 透传）。
- FAIL：`creator-rating-history`（接口 404 已下线）、`creator-topic-types`（`20003` 数据服务异常）。
- `creator-compare` 上一轮的 504 是瞬时超时，本轮正常。

本轮修掉 3 个真实问题：

1. `creator-tag-recommend`：`data` 是数组时按 dict 取 `.list` 会崩，已兼容两种形态。
2. `creator-adorders`：`satisfy_status` 是 int 时被丢给 `compact()` 会崩，已按类型分流。
3. `creator-archive-index`：列表统计里点赞字段实际叫 `likes` 而不是 `like`，导致点赞一直为空，已兼容 `likes`。

另外两处输出可读性调整：`creator-retention` 的 `num` 改名 `value` 并加语义提示（避免被当“退出人数”）；`creator-fans-portrayal` 的 `fans_activity` 拍平成 `{hour,total_inc}`。
