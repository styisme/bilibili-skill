# 创作中心只读接口 · 实测清单（2026-12-05）

> **这份文件的用途**：一次性探测记录，供维护 `bilibili` skill 的人把接口正式收录进
> `references/creator.md` 和 `scripts/bili.py`。不是给模型运行时读的文档，收录完可以删。
>
> 探测方式：云端浏览器打开创作中心各页面、抓 `network_requests` 拿到前端真实调用，
> 再用 `BiliClient` 带着账号 Cookie 逐个 `GET` 回放验证（UA/Referer/Origin 用 `member.bilibili.com`）。
> 账号：UID 1400363141（Lv4、38 支稿、233 粉），测试稿 `BV1Zs1VzYE7U` / aid 117698008908626 / cid 44015812851。
> 共回放 87 个唯一路径，**77 个返回 code=0**；其余 10 个是参数缺漏、账号无权限或路径已下线（下面逐条标注了原因，别再重复踩）。

## 0. 前置条件

- 全部需要登录 Cookie（`SESSDATA` + `DedeUserID`）；只读不需要 `bili_jct`。
- **必须带 member 域 Referer/Origin**：`Referer: https://member.bilibili.com/`、`Origin: https://member.bilibili.com`。缺了容易 -352 或空 data。
- 前端会额外带 `x-bili-locale-json`、`x-bili-device-req-json`、`t`、`tmid` 几个查询参数，**实测可省略**，不影响返回。
- 分页统一 `pn`（从 1 起）/ `ps`；`ps` 超过上限会 `-400`（`archive/index` 上限 20）。

## 1. 数据中心 · 概览

| 路径 | 参数 | 返回要点 | 状态 |
|---|---|---|---|
| `member/x/web/data/v2/overview/stat/num` | `period=0`、`tab=0\|1\|2` | 核心数字卡片：`play/play_last/visitor/fan/like/fav/coin/reply/dm/share` + `*_last`。tab 0=视频 1=专栏? 2=? | ✅ |
| `member/x/web/data/v2/overview/stat/graph` | `period=0`、**`type=play`**（必传） | 账号级曲线：`tendency`、`data_tendency`、`tendency_rank`。实测 `type=play`/`type=dm` 可用 | ✅ 缺 type 报 20980 |
| `member/x/web/data/pandect` | `type=1..8` | 30 天逐日 `[{date_key,total_inc}]`，第 0 项是 1 天前 | ✅（已封装 `creator-trend`） |
| `member/x/web/data/index/stat` | — | 累计总数：`total_click/total_dm/total_reply/total_fans/total_fav/total_like...`，比 `index/stat` 更全 | ✅ |
| `member/x/web/data/v3/overview/elec/graph` | `period=1`、`typ=0` | 收益 30 天曲线 `[{date_key,total_inc}]` | ✅ |
| `member/x/web/data/v3/overview/elec/num` | `period=1` | 收益数字：`all_total/month_total/custom_total/month_switch` | ✅ |
| `member/x/web/data/v2/grey` | — | 灰度开关表，可当"某功能对当前账号是否开启"的探测：`all/arc_unfollow/archive_stat_query/fan_snapshot/fansv3/radar/show_a*` | ✅ |

## 2. 数据中心 · 账号诊断

| 路径 | 参数 | 返回要点 | 状态 |
|---|---|---|---|
| `member/x/web/data/v2/overview/compare` | `period=0`、`type=0` | 账号 vs 同类中位数：`fans/avs/play/like/new_fans/replydm` + `*_mid` 中位值 | ✅ |
| `member/x/web/data/v2/overview/source` | `period=0` | **流量来源占比**：`play_proportion{android,h5,ios,new_pc,new_others...}` 与 `audience_proportion{fan,...}` | ✅ 这是 `playsource` 的替代品 |
| `member/x/web/data/account_diagnose/grey` | — | `grey: 3` 灰度位 | ✅ |

## 3. 数据中心 · 稿件分析（价值最高的一组）

| 路径 | 参数 | 返回要点 | 状态 |
|---|---|---|---|
| `member/x/web/data/archive/index` | `pn=1`、`ps=20`、`scene=archive_compare`、`order=0` | **全稿列表**：`list[]{bvid,title,cover,duration,stat.full_play_ratio(万分位),real_stat}` + `pager`。一次拿全部稿的完播率 | ✅ `ps` 最大 20 |
| `member/x/web/data/archive` | `aid` | 单稿：`stat{play,dm,reply,like,coin,elec,fav,share}`、`group{fans,guest}`、`play{avg_duration,duration,rate}`、`area` | ✅（已封装） |
| `member/x/web/data/v2/archive/analyze/graph` | `cid`（**不是 aid/bvid**） | **逐点留存**：`viewer_quit[]{duration_key,num}`、`peer_viewer_quit[]`（同分区对照）、`dm/peer_dm`、`quit_info{avg_play_progress,duration,full_play_ratio,full_play_ratio_avg,full_play_ratio_medium,pass_peer,pass_star}`、`duration_info`、`danmu_info` | ✅ 采样粒度按视频长度自适应（192s→15s×13 点；169s→10s×17 点） |
| `member/x/web/data/archive_diagnose/play_analyze` | `bvid` | **播放分析四块**：`viewer_assistant{play_fan_rate,play_viewer_rate,play}`、`arc_audience{play_viewer_rate,play_viewer_pass_rate,tip}`、`guest_interact{interact_rate,interact_rate_med,interact_pass_rate,...}`、`improve_idea{fans_tags_all,viewer_tags_all,*_ratio_*}`。页面上的「封标点击率 / 3 秒跳出率 / 互动率 / 播转粉率」四张星级卡片就来自这里 | ✅ |
| `member/x/web/data/archive_diagnose/trans_fans_analyze` | `bvid` | 转粉分析：`play_trans_fan{tip,is_well,viewer_play_cnt,total_new_attention_cnt,total_play_trans_fan_rate,...}` | ✅ |
| `member/x/web/data/archive_diagnose/compare` | `size`（≤10）、`id`(bvid/avid 可选) | 稿件对比：`list[]{aid,bvid,title,pubtime,duration,stat,is_only_self}`，`stat` 含同分区中位数 | ✅（已封装 `creator-compare`） |
| `member/x/web/data/archive_diagnose/limit` | `bvid` | 流量限制状态：`limit_state/limit_reason/limit_url` | ✅ |
| `member/x/web/data/archive_diagnose/grey` | — | 灰度：`grey/archive_match/play_analysis_match/blue_match/play_analysis_off` | ✅ |
| `member/x/web/data/v3/archive/view` | `aid` 或 `bvid` | 稿件基础信息 + `state/limit_state/limit_reason/pubtime/ctime` | ✅ |
| `member/x/web/data/archive/stat/query/latest` | — | 返回 `data: null`（本账号未结算） | ⚠️ 空 |
| `member/x/web/data/survey` | `type=1..8` | 增量榜：`{日期: {arc_inc[], total_inc, type_rank}}`，**`arc_inc` 硬上限 10 条**，`total_inc` 才是账号全量 | ✅（已封装） |
| `member/x/web/data/playsource` | — | 恒 `data: null`，已被 `v2/overview/source` 取代 | ❌ |

## 4. 数据中心 · 粉丝分析

| 路径 | 参数 | 返回要点 | 状态 |
|---|---|---|---|
| `member/x/web/data/v2/fans/stat/num` | `period=0` | `follow/follow_last/unfollow/all_fans_acc/all_fans` | ✅ |
| `member/x/web/data/v2/fans/stat/graph` | **`type=all_fans`**、`period=0` | 粉丝曲线：`tendency`、`data_tendency` | ✅ 缺 type 报 5000003 |
| `member/x/web/data/v2/fans/stat/source` | `period=0` | 粉丝来源：`video/article/live/space/search/recommend/other` | ✅ |
| `member/x/web/data/v2/fans/stat/portrayal` | `period=0` | 画像：`fans_age{age_one..four}`、`fans_gender{male,female}`、`fans_activity[24]{hour_*}` | ✅ |
| `member/x/web/data/fan` | — | 粉丝概况 + 排行：`summary{active,da,dm,co,elec...}`、`rank_list{dynamic_act,video_act,video_play}` | ✅ |
| `member/x/web/data/trend` | 无 | 粉丝/非粉丝活跃时段：`fan{tag,ty}`、`not_fan{tag,ty}` | ✅ |
| `member/x/web/data/base` | — | 观众画像：`viewer_area{fan,not_fan}`（省份）、`viewer_base{fan,not_fan}`（性别/年龄/平台）、`period` | ✅（已封装 `creator-dist`） |

## 5. 内容管理

| 路径 | 参数 | 返回要点 | 状态 |
|---|---|---|---|
| `member/x/web/archives` | `pn`、`ps`、`status=pubed\|not_pubed\|is_pubing` | 稿件列表页的统计壳：`class{pubed,not_pubed,is_pubing}`、`apply_count{neglected,pending,processed,expired}`、`type[21]` | ✅ |
| `member/x2/creative/web/archives/sp` | `pn`、`ps` | 稿件明细 `arc_audits[].Archive/stat`，`ptime/ctime` 多为 0 | ✅（已封装 `creator-archives`） |
| `member/x/web/archive/videos` | `aid` | `archive` + `videos[]{cid,index,...}` | ✅（已封装） |
| `member/x/web/archive/list/pre` | — | 列表筛选项：`sort_fields[5]{name,value}`、`play_type` | ✅ |
| `member/x/vupre/web/draft/list` | `pn`、`ps` | 草稿：`list[]{id,mid,cid,title,cover,body,mtime,duration}` | ✅ |
| `member/x/web/appeal/v2/list` | `pn`、`ps` | 申诉列表，本账号 `data: null` | ⚠️ 空 |
| `member/x/web/archive/audio/simple` | `aid` | 字幕管理用：`simple_arc_videos[]{archive,videos}`、`page{pn,ps,count}` | ✅ |
| `member/x/vupre/web/archive/adorder/list` | `pn`、`ps` | 商单：`satisfy_status`、`official_declare{...}` | ✅ |
| `member/x/vupre/web/archive/white` | — | 投稿能力的灰度开关集合（`ai_chapter_gray_v2`、`add_complete_grey` 等） | ✅ |
| `member/x/material/up/check` | — | `405`，需要 POST 或票 | ❌ |

## 6. 互动管理

| 路径 | 参数 | 返回要点 | 状态 |
|---|---|---|---|
| `api/x/v2/reply/up/fulllist` | `order=1`、`pn`、`ps`、`type=1`、`oid=aid` | **UP 主稿件评论全量列表**：`list[]{rpid,oid,root,parent,dialog,count,rcount,state,fansgrade}` + `page{num,size,total}`。比逐稿调 `x/v2/reply` 高效得多 | ✅ 新发现 |
| `api/x/v2/dm/recent` | `pn` | **近期弹幕**：`result[]{id_str,aid,bvid,oid,mid_hash,progress(秒),mode,state}` + `page{num,size,total,...}`。是弹幕管理页的真实数据源 | ✅ 新发现 |
| `member/x/web/danmu/recent` | `pn`、`ps` | 同上但 member 域镜像：`list[]{id,id_str,aid,bvid,type,oid,mid,msg}`、`total_items`、`normal_count/sub_count/spec_count` | ✅ |
| `member/x/web/danmu/list` | — | `-400`，不存在 | ❌ |
| `member/x/web/reply/list` | — | `404`，不存在 | ❌ |

## 7. 粉丝管理

| 路径 | 参数 | 返回要点 | 状态 |
|---|---|---|---|
| `member/x/web/medal/fans` | `pn`、`ps` | 粉丝勋章粉丝列表，本账号 `data: null`（无勋章） | ⚠️ 空 |
| `member/x/web/medal/rank` | `pn`、`ps` | 勋章排行，`data: null` | ⚠️ 空 |
| `member/x/web/medal/recent` | `pn`、`ps` | 近期涨粉，`data: null` | ⚠️ 空 |
| `member/x/web/medal/status` | — | `510002 up主没有勋章资格`（权限不足，不是接口坏） | ⚠️ 无权限 |

## 8. 收益

| 路径 | 参数 | 返回要点 | 状态 |
|---|---|---|---|
| `member/x/web/elec/balance` | — | 钱包：`wallet{balance,...}`、`bpay_account`、`brokerage_audit` | ✅ |
| `member/x/web/elec/income_center` | — | `data: null`（未开通） | ⚠️ 空 |
| `member/x/web/elec/user` | — | 充电计划：`mid/state/reason` | ✅ |
| `api/x/earnings/up/index/income` | `period` | 收益首页：`date{datex,today,thirty_days_ago,last_month_*...}` | ✅ |
| `api/x/earnings/up/index/income/judge_front` | — | `income_judge_report{current_month,last_month,current_month_income,...}` | ✅ |
| `api/x/earnings/up/index/income/withdraw` | — | `withdraw_total`、`withdraw_info[]{enum,...}` | ✅ |
| `api/x/earnings/up/index/equity/info` | — | `unjoin_list[7]`、`joined_list`（权益名/图标/入口） | ✅ |
| `api/x/earnings/up/index/activity` | — | 收益活动投放 | ✅ |
| `api/x/earnings/show_conf` | — | 收益模块配置：`incomes[13]`、`equities[14]`（enum/title/入口） | ✅ |
| `api/studio/growup/web/up/status` | `s_locale=zh_CN` | 激励计划资格：`blocked`、`status[]{account_state,may_apply,forbid_type,...}` | ✅ 新发现 |
| `api/studio/growup/web/banner/list` | — | 激励计划 banner | ✅ |

## 9. 投稿辅助 / 合集 / 设置

| 路径 | 参数 | 返回要点 | 状态 |
|---|---|---|---|
| `member/x/vupre/web/tpls` | — | 投稿模板，本账号空 | ✅ |
| `member/x/vupre/web/topic/search` | `keywords`、`page_size` | `result.topics[]`、`page_info`、`has_create_jurisdiction` | ✅（已封装） |
| `member/x/vupre/web/tag/recommend` | `typeid` | 推荐标签 `list[10]{tag,checked,request_id}` | ✅ 新封装建议 |
| `member/x/vupre/web/archive/human/type2/list` | — | 分区 `type_list[30]{id,name}` | ✅（已封装） |
| `member/x/vupre/web/archive/desc/format` | `typeid`、`copyright` | 简介模板，`components` 是 JSON 字符串 | ✅（已封装） |
| `member/x/vupre/web/topic/tag/check` | `tag` | 标签校验 | ✅（已封装） |
| `member/x2/creative/web/seasons` | `pn`、`ps`（必传） | 合集 `seasons[]{season,seasonStat,sections,part_episodes}` | ✅（已封装） |
| `member/x2/creative/web/season/used` | — | `data: null` | ⚠️ 空 |
| `member/x/web/watermark` | — | 水印设置：`state/type/position` | ✅ |
| `member/x/web/switch` | — | 账号开关 + `face` 头像 | ✅ |
| `member/x/h5/set/info` | — | 设置项：`auto_reply/auto_subtitle/download/mcn` | ✅ |
| `member/x2/creative/web/creation/protection/hot/state` | — | `state` | ✅ |
| `member/x2/creative/web/creation/protection/audit` | — | `audit_state/unfreeze/join_num` | ✅ |
| `api/studio/up-rating/v3/rating/info` | — | 电磁力：`level/score/credit`，未开通时全 0 | ✅（已封装） |

## 10. 首页杂项（code=0 但基本是运营位，收录价值低）

`index/full`（data 空）、`index/newcomer`（新手任务）、`index/tool`（工具入口 `list[4]`）、
`index/scrolls`（公告轮播）、`index/notify`（空）、`index/v2/gray`（灰度 `match_new_version`）、
`web/white`（一堆功能灰度开关，可用来判断 AI 工具/数据中台等是否对账号开放）、
`web/pagetip/list`、`web/feedback/newtags`、`web/openscreen/list`、`web/activity/index`（`list[10]` 活动位）、
`askb/api/session/home_cards`（创作助手）、`askb/api/report/creative`（AI 数据周报）、
`c/data/public/pre`、`c/coupon/web/flow/coupon/tips`。

## 11. 关键参数枚举（实测）

- `v2/overview/stat/graph` 的 `type`：实测 `play`、`dm` 可用；按 `pandect` 的 8 类推测其余为 `like/coin/fav/share/reply/elec`（**未逐一验证**）。
- `v2/overview/stat/num` 的 `tab`：`0/1/2` 均返回 200。
- `archive/index` 的 `scene`：`archive_compare`；`order`：`0`。
- `v2/fans/stat/graph` 的 `type`：`all_fans`；`new_fans` 报 5000003。
- `x/web/archives` 的 `status`：`is_pubing,pubed,not_pubed`（逗号分隔）。
- `x/v2/reply/up/fulllist` 的 `order`：`1`；`type`：`1`（视频）。

## 12. 建议给 `scripts/bili.py` 新增的子命令

按价值排序，前 4 个已经能直接回答"为什么这支涨得好/差"：

1. `creator-retention --cid` → `v2/archive/analyze/graph`：逐点留存 + 同分区基准 + 完播率。（本次任务核心，目前只能手写 GET）
2. `creator-play-analyze --bvid` → `archive_diagnose/play_analyze`：封标点击率 / 3 秒跳出率 / 互动率 / 播转粉率四张卡 + 观众标签对比。
3. `creator-archive-index --pn --ps` → `archive/index`：全稿完播率一览（比 `creator-archives` 多了 `full_play_ratio`）。
4. `creator-trans-fans --bvid` → `archive_diagnose/trans_fans_analyze`。
5. `creator-source` → `v2/overview/source`（替掉恒 null 的 `creator-playsource`）。
6. `creator-fans-portrayal` → `v2/fans/stat/portrayal` + `fans/stat/source`。
7. `creator-reply-all` / `creator-dm-recent` → `x/v2/reply/up/fulllist`、`x/v2/dm/recent`。
8. `creator-earnings` → `x/earnings/up/index/*`（本账号全 0，但接口通）。

## 13. 坑（按踩到顺序）

1. **必须换 Referer/Origin 到 member 域**，用主站 Referer 会偶发空 data。
2. `analyze/graph` 的参数是 **cid**，不是 aid/bvid；cid 要从 `x/web/archive/videos?aid=` 取。
3. `archive/index` 的 `ps` 上限 20，传 50 直接 `-400`（`creator-archives/sp` 可以 50，别混）。
4. `stat/graph`、`fans/stat/graph` 都要显式 `type`，否则一个 20980 一个 5000003，错误信息都不提示缺哪个参数。
5. `full_play_ratio` 是**万分位**：1410 = 14.1%。同名字段在 `archive/index` 的 `stat` 里和 `quit_info` 里口径一致。
6. `archive/index` 里同时有 `stat`（结算到前一日）和 `real_stat`（实时），做日更表要选对。
7. `medal/*` 在无勋章账号上回 `510002`，`growup/up/status` 的 `may_apply=False` 同理——都是权限而非故障，别重试。
8. `x/web/data/v2/grey` 是个现成的功能开关表，排查"为什么别人的界面有这块我没有"时先看它。
9. 创作中心前端是 SPA，页面文字节点藏在 iframe 里；用浏览器抓接口时注意 `network_requests()` 只保留增量，每次点击前先 drain 一次。
