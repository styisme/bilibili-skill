# API 文档全量目录

> 由 `/tmp/bili-upstream/docs`（`inkn/bilibili-API`，**476 个去重接口**）+ **1 个实测补充**自动生成，2026-11-30 快照。
> 用途：查 slug 后直接用 `python scripts/bili.py api <slug> --param k=v`；POST 默认 dry-run，加 `--yes` 才发送。

## 统计

- 总计 **477** 个接口：GET 318（其中失效 8）、POST 159；文档 476 + 实测补充 1。
- 分组：用户 68、视频 57、登录/账号 45、创作中心 39、动态 28、弹幕 23、小黑屋/风纪 21、漫画 18、充电 16、搜索 15、评论 14、收藏夹 13、转正答题 12、历史/稍后再看 10、消息 10、杂项 10、笔记 9、榜单 9、番剧影视 8、大会员 8、专栏 7、装扮 7、APP 组件 5、音频 5、表情 5、网页组件 4、课程 3、活动 2、客户端信息 2、图文 2、广播 1、青少年模式 1
- 0.5.1 修复：上一版只收 `api.` / `passport.` 两个 host，漏掉 `member.bilibili.com` 等创作中心接口；本版纳入 `member`、`app`、`manga`、`big`、`music`、`link`、`pay`、`message`、`account`、`customerservice`、`s.search`、`api.biliapi` 等 host，创作中心从 4 条补到 39 条。
- 单稿逐日播放曲线：文档中没有历史逐日序列端点。`x/web/data/archive` 只返回昨日结算的聚合值；`x/web/data/survey` 只返回上一天各稿件的增量；`x/web/data/pandect` 只返回全账号 30 天总量。要得到单稿逐日曲线，只能每天调 `creator-survey` / `api x-web-data-survey --param type=1` 自行落库累积。

## 用法

```bash
python -X utf8 scripts/bili.py api-list --group 创作中心 --detail
python -X utf8 scripts/bili.py api x-web-index-stat --cookie-file scripts/bili_cookie.txt
python -X utf8 scripts/bili.py api x-web-data-survey --param type=1 --cookie-file scripts/bili_cookie.txt
python -X utf8 scripts/bili.py api x-web-data-archive --param aid=115637078726572 --cookie-file scripts/bili_cookie.txt
```

## 全量接口

| 分组 | slug | 标题 | 方法 | 鉴权提示 | 关键参数 |
|---|---|---|---|---|---|
| APP 组件 | `x-v2-splash-brand-list` | 获取APP端开屏图片列表 | GET | 无 | appkey*, ts*, sign* |
| APP 组件 | `x-v2-splash-list` | 获取APP端开屏幕广告信息 | GET | 无 | build*, mobi_app*, platform*, height*, width*, birth* |
| APP 组件 | `x-v2-version` | 获取版本信息 | GET | 无 | mobi_app* |
| APP 组件 | `x-v2-version-fawkes-upgrade` | 版本升级 | GET | 无 | abi*, appid*, brand*, build*, channel*, deviceid*, env*, iv*, mobi_app*, model*, nt*, ov*, platform*, screen*, sn*, vn* |
| APP 组件 | `x-web-frontend-getappversion` | 拼接最新版本下载地址 | GET | 无 | target, cdn_url |
| 活动 | `x-activity-subject-info` | 主题信息 | GET | 无 | sid*, bvid* |
| 活动 | `x-activity-page-list` | 获取活动列表 | GET | 无 | plat*, mold*, http*, pn*, ps* |
| 专栏 | `x-article-like` | 点赞文章 | POST | Cookie | id*, type*, csrf* |
| 专栏 | `x-web-interface-coin-add` | 投币文章 | POST | Cookie | aid*, upid*, multiply*, avtype*, csrf* |
| 专栏 | `x-article-favorites-add` | 收藏文章 | POST | Cookie | id*, csrf* |
| 专栏 | `x-article-list-web-articles` | 获取文集基本信息 | GET | Cookie | id* |
| 专栏 | `x-article-cards` | 获取专栏显示卡片信息 | GET | WBI | — |
| 专栏 | `x-article-viewinfo` | 获取专栏文章基本信息 | GET | Cookie | id* |
| 专栏 | `x-article-view` | 获取专栏正文内容 | GET | WBI | — |
| 音频 | `audio-music-service-c-url` | 获取音频流URL（可获取付费音频） | GET | Cookie | access_key*, songid*, quality*, privilege*, mid*, platform* |
| 音频 | `x-copyright-music-publicity-toplist-all-period` | 获取音频榜单每期列表 | GET | 无 | list_type*, csrf* |
| 音频 | `x-copyright-music-publicity-toplist-detail` | 查询音频榜单单期信息 | GET | 无 | list_id*, csrf* |
| 音频 | `x-copyright-music-publicity-toplist-music-list` | 获取音频榜单单期内容 | GET | 无 | list_id*, csrf* |
| 音频 | `x-copyright-music-publicity-toplist-subscribe-update` | 订阅或退订榜单 | POST | Cookie | state*, list_id*, csrf* |
| 番剧影视 | `pgc-web-follow-add` | 追番 | POST | Cookie | season_id*, csrf* |
| 番剧影视 | `pgc-web-follow-del` | 取消追番 | POST | Cookie | season_id*, csrf* |
| 番剧影视 | `pgc-review-user` | 剧集基本信息（mdid方式） | GET | Cookie | media_id* |
| 番剧影视 | `pgc-view-web-season` | 获取剧集明细（web端）（ssid/epid方式） | GET | 无 | season_id*, ep_id* |
| 番剧影视 | `pgc-web-season-section` | 根对象 -> `result`对象 -> `section`数组中的对象 -> `episodes`数组中的对象 -> `stat_for_unity`对象 | GET | Cookie | season_id* |
| 番剧影视 | `pgc-season-index-result` | 获取剧集索引 | GET | Cookie | season_type*, type*, page*, pagesize*, season_version*, spoken_language_type*, area*, is_finish*, copyright*, season_status*, season_month*, year*, release_date*, style_id*, producer_id*, order*, sort*, st* |
| 番剧影视 | `pgc-web-timeline` | 获取番剧或影视时间线 | GET | Cookie | types*, before*, after* |
| 番剧影视 | `pgc-player-web-playurl` | 获取番剧视频流URL | GET | Cookie | avid*, bvid*, ep_id*, cid*, qn*, fnval*, fnver*, fourk*, session*, from_client*, drm_tech_type* |
| 小黑屋/风纪 | `x-credit-blocked-list` | 表2：已知的违规类型代码 | GET | 无 | btype*, otype*, pn* |
| 小黑屋/风纪 | `x-credit-blocked-info` | 表2：已知的违规类型代码 | GET | 无 | id* |
| 小黑屋/风纪 | `x-credit-v2-jury-apply` | 申请加入风纪委员会 | POST | Cookie | csrf* |
| 小黑屋/风纪 | `x-credit-jury-apply` | 申请加入风纪委员会 | POST | Cookie | access_key*, csrf* |
| 小黑屋/风纪 | `x-credit-v2-jury-case-next` | 拉取新案件 | GET | Cookie | Cookie* |
| 小黑屋/风纪 | `x-credit-jury-caseobtain` | 拉取新案件 | POST | Cookie | access_key*, csrf* |
| 小黑屋/风纪 | `x-credit-v2-jury-vote` | 进行仲裁投票 | POST | Cookie | case_id*, vote*, insiders*, content*, anonymous*, csrf* |
| 小黑屋/风纪 | `x-credit-jury-vote` | 进行仲裁投票 | POST | Cookie | cid*, vote*, content*, likes*, hates*, attr*, apply_type*, origin_reason*, apply_reason*, csrf* |
| 小黑屋/风纪 | `x-credit-v2-jury-jury` | 基本数据 | GET | Cookie | access_key* |
| 小黑屋/风纪 | `x-credit-jury-jury` | 基本数据(旧API) | GET | Cookie | term_id |
| 小黑屋/风纪 | `x-credit-v2-jury-kpi` | 统计信息 | GET | Cookie | term_id |
| 小黑屋/风纪 | `x-credit-jury-kpi` | 统计信息(旧API) | GET | Cookie | access_key* |
| 小黑屋/风纪 | `x-credit-jury-requirement` | 检查申请风纪委员会资格 | GET | Cookie | access_key* |
| 小黑屋/风纪 | `x-credit-v2-jury-requirement` | 检查申请风纪委员会资格 | GET | Cookie | access_key* |
| 小黑屋/风纪 | `x-credit-v2-jury-case-info` | 投票选项码总览 | GET | Cookie | access_key*, case_id* |
| 小黑屋/风纪 | `x-credit-jury-jurycase` | 投票选项码总览 | GET | Cookie | access_key*, cid* |
| 小黑屋/风纪 | `x-credit-jury-caseinfo` | 投票选项码总览 | GET | 无 | cid* |
| 小黑屋/风纪 | `x-credit-v2-jury-case-list` | 投票选项码总览 | GET | Cookie | pn*, ps* |
| 小黑屋/风纪 | `x-credit-jury-caselist` | 投票选项码总览 | GET | Cookie | access_key*, pn*, ps* |
| 小黑屋/风纪 | `x-credit-v2-jury-case-opinion` | 投票选项码总览 | GET | Cookie | Cookie* |
| 小黑屋/风纪 | `x-credit-jury-case-opinion` | 投票选项码总览 | GET | 无 | cid*, ps*, pn* |
| 广播 | `x-web-interface-broadcast-servers` | 获取广播服务器地址 | GET | 无 | platform* |
| 课程 | `pugv-view-web-season` | 获取课程基本信息 | GET | Cookie | season_id*, ep_id* |
| 课程 | `pugv-view-web-ep-list` | 获取课程分集列表 | GET | Cookie | season_id*, ps*, pn* |
| 课程 | `pugv-player-web-playurl` | 获取课程视频流URL（web端） | GET | Cookie | avid*, ep_id*, cid*, qn*, fnver*, fnval*, fourk* |
| 客户端信息 | `x-web-interface-zone` | 根据请求IP确定属地 | GET | 无 | — |
| 客户端信息 | `x-resource-ip` | 根据请求IP确定属地 | GET | 无 | — |
| 评论 | `x-v2-reply-add` | 发表评论 | POST | Cookie | access_key*, type*, oid*, root*, parent*, message*, plat*, csrf* |
| 评论 | `x-v2-reply-action` | 点赞评论 | POST | Cookie | access_key*, type*, oid*, rpid*, action*, csrf* |
| 评论 | `x-v2-reply-hate` | 点踩评论 | POST | Cookie | access_key*, type*, oid*, rpid*, action*, csrf* |
| 评论 | `x-v2-reply-del` | 删除评论 | POST | Cookie | access_key*, type*, oid*, rpid*, csrf* |
| 评论 | `x-v2-reply-top` | 置顶评论 | POST | Cookie | access_key*, type*, oid*, rpid*, action*, csrf* |
| 评论 | `x-v2-reply-report` | 举报评论 | POST | Cookie | access_key*, type*, oid*, rpid*, reason*, content*, csrf* |
| 评论 | `x-v2-reply` | 获取评论区明细_翻页加载 | GET | Cookie | access_key*, type*, oid*, sort*, nohot*, ps*, pn* |
| 评论 | `x-v2-reply-wbi-main` | 获取评论区明细_懒加载 | GET | WBI | access_key*, type*, oid*, mode*, next*, pagination_str*, plat*, seek_rpid*, web_location* |
| 评论 | `x-v2-reply-main` | 获取评论区明细_懒加载 | GET | WBI | access_key*, type*, oid*, mode*, next*, pagination_str*, plat*, seek_rpid*, web_location* |
| 评论 | `x-v2-reply-reply` | 获取指定评论的回复 | GET | Cookie | access_key*, type*, oid*, root*, ps*, pn* |
| 评论 | `x-v2-reply-dialog-cursor` | 获取指定评论对话树 | GET | Cookie | access_key*, type*, oid*, root*, dialog*, size*, min_floor* |
| 评论 | `x-v2-reply-hot` | 获取评论区热评 | GET | Cookie | access_key*, type*, oid*, root*, ps*, pn* |
| 评论 | `x-v2-reply-info` | 获取指定评论信息 | GET | 无 | type*, oid*, rpid* |
| 评论 | `x-v2-reply-count` | 获取评论区评论总数 | GET | 无 | type*, oid* |
| 创作中心 | `x-dynamic-feed-operate-remove` | 删除动态 | POST | Cookie | csrf*, platform* |
| 创作中心 | `x-web-article-delete` | 删除专栏 | POST | Cookie | aid*, csrf* |
| 创作中心 | `studio-up-rating-v3-rating-info` | 获取电磁力等级（web端） | GET | Cookie | — |
| 创作中心 | `x-web-elec-user` | 获取电磁力等级（web端） | GET | Cookie | access_key* |
| 创作中心 | `studio-up-rating-rating-summary` | （失效）获取电磁力详细数值（双端） | GET | Cookie | access_key* |
| 创作中心 | `studio-up-rating-rating-history` | 获取电磁力数值历史变化（双端） | GET | Cookie | access_key*, type* |
| 创作中心 | `x2-creative-web-seasons` | 获取合集列表 | GET | Cookie | pn*, ps*, order*, sort*, draft* |
| 创作中心 | `x2-creative-web-season-add` | 创建合集 | POST | Cookie | csrf* |
| 创作中心 | `x2-creative-web-season-section-episodes-add` | 添加视频到合集 | POST | Cookie | csrf* |
| 创作中心 | `x2-creative-web-season-section-edit` | 编辑合集小节 | POST | Cookie | csrf* |
| 创作中心 | `x2-creative-web-season-edit` | 编辑合集信息 | POST | Cookie | csrf* |
| 创作中心 | `x2-creative-web-season-del` | 删除合集 | POST | Cookie | id*, csrf* |
| 创作中心 | `x2-creative-web-season-section` | 获取合集小节中的视频 | GET | Cookie | id* |
| 创作中心 | `x2-creative-web-season-switch` | 编辑投稿视频合集 | POST | Cookie | t*, csrf* |
| 创作中心 | `x2-creative-web-season-aid` | aid反查合集id | GET | Cookie | id* |
| 创作中心 | `x-web-index-stat` | UP主视频状态数据 | GET | Cookie | — |
| 创作中心 | `x-web-data-archive-diagnose-compare` | 新版UP主视频数据比较 | GET | Cookie | t, size |
| 创作中心 | `x-web-data-article` | UP主专栏状态数据 | GET | Cookie | — |
| 创作中心 | `x-web-data-pandect` | 视频数据增量趋势 | GET | Cookie | type* |
| 创作中心 | `x-web-data-article-thirty` | 专栏数据增量趋势 | GET | Cookie | type* |
| 创作中心 | `x-web-data-survey` | 稿件操作来源占比情况 | GET | Cookie | type* |
| 创作中心 | `x-web-data-playsource` | 播放来源占比情况（平台及方式） | GET | Cookie | — |
| 创作中心 | `x-web-data-base` | 播放分布情况（粉丝与路人） | GET | Cookie | — |
| 创作中心 | `x-vu-web-cover-up` | 上传封面 | POST | Cookie | ts* |
| 创作中心 | `x-vupre-web-tpls` | 获取上传模板列表 | GET | Cookie | t* |
| 创作中心 | `x-vupre-web-tpl-update` | 编辑上传模板 | POST | Cookie | t* |
| 创作中心 | `x-vupre-web-topic-type` | 查询话题 | GET | Cookie | type_id*, pn*, ps*, title*, t* |
| 创作中心 | `x-vupre-web-topic-search` | 话题搜索 | GET | Cookie | page_size*, offset*, keywords*, t* |
| 创作中心 | `x-vupre-web-topic-tag-check` | 标签可用性检查 | GET | Cookie | tag* |
| 创作中心 | `x-vupre-web-archive-desc-format` | 获取简介相关信息 | GET | Cookie | typeid*, copyright*, t* |
| 创作中心 | `preupload` | 获取上传线路 | GET | 无 | — |
| 创作中心 | `x-vupre-web-archive-types-predict` | 预测稿件类型 | POST | Cookie | ts*, csrf* |
| 创作中心 | `x-vupre-web-tag-recommend` | 预测稿件标签 | GET | Cookie | upload_id*, subtype_id*, title*, filename*, description*, cover_url*, t* |
| 创作中心 | `x-vu-web-add-v3` | 投递视频稿件（Web） | POST | Cookie | ts*, csrf* |
| 创作中心 | `x-vu-web-edit` | 编辑视频稿件（Web） | POST | Cookie | t*, csrf* |
| 创作中心 | `x-vupre-web-archive-human-type2-list` | 获取新分区ID | GET | Cookie | t* |
| 创作中心 | `x2-creative-web-archives-sp` | 获取稿件列表 | GET | Cookie | pn*, ps* |
| 创作中心 | `x-web-archive-videos` | 视频基础信息 | GET | Cookie | aid* |
| 弹幕 | `x-v2-dm-post` | 发送视频弹幕 | POST | Cookie + WBI | web_location*, csrf*, w_rid*, wts* |
| 弹幕 | `x-v2-dm-command-post` | 发送互动弹幕 | POST | Cookie | access_key*, type*, aid*, cid*, progress*, plat*, data*, dmid*, csrf* |
| 弹幕 | `x-v2-dm-command-grade-post` | 发送打分弹幕 | POST | Cookie | aid*, cid*, progress*, grade_id*, grade_score, polaris_app_id*, polaris_platfrom*, spmid*, from_spmid*, csrf* |
| 弹幕 | `x-dm-recall` | 撤回弹幕 | POST | Cookie | access_key*, dmid*, cid*, csrf* |
| 弹幕 | `x-dm-adv-buy` | 购买高级弹幕发送权限 | POST | Cookie | access_key*, mode*, cid*, csrf* |
| 弹幕 | `x-dm-adv-state` | 检测高级弹幕发送权限 | GET | Cookie | access_key*, mode*, cid* |
| 弹幕 | `x-v2-dm-thumbup-add` | 点赞弹幕 | POST | Cookie | access_key*, dmid*, oid*, op*, platform*, csrf* |
| 弹幕 | `x-dm-report-add` | 举报弹幕 | POST | Cookie | access_key*, cid*, dmid*, reason*, content*, csrf* |
| 弹幕 | `x-v2-dm-edit-state` | 保护&删除弹幕 | POST | Cookie | access_key*, type*, oid*, dmids*, state*, csrf* |
| 弹幕 | `x-v2-dm-edit-pool` | 修改字幕池 | POST | Cookie | access_key*, type*, oid*, dmids*, pool*, csrf* |
| 弹幕 | `x-v2-dm-buzzword-list` | 拉取名词解释列表 | GET | 无 | type_id*, pn*, ps* |
| 弹幕 | `x-v2-dm-buzzword-detail` | 查询名词解释详情 | GET | 无 | id* |
| 弹幕 | `x-v2-dm-web-config` | 修改弹幕个人配置（web端） | POST | Cookie | access_key*, dm_switch*, blockscroll*, blocktop*, blockbottom*, blockcolor*, blockspecial*, ai_switch*, ai_level*, preventshade*, dmask*, opacity*, dmarea*, speedplus*, fontsize*, screensync*, speedsync*, fontfamily*, bold*, fontborder*, drawType*, ts*, csrf* |
| 弹幕 | `x-v2-dm-web-seg-so` | 获取实时弹幕 | GET | Cookie | type*, oid*, pid*, segment_index*, pull_mode*, ps*, pe* |
| 弹幕 | `x-v2-dm-wbi-web-seg-so` | 获取实时弹幕 | GET | Cookie | type*, oid*, pid*, segment_index*, pull_mode*, ps*, pe* |
| 弹幕 | `x-v2-dm-list-seg-so` | 获取实时弹幕 | GET | Cookie | type*, oid*, pid*, segment_index*, pull_mode*, ps*, pe* |
| 弹幕 | `x-v2-dm-web-view` | 获取弹幕个人配置与互动弹幕及BAS（代码）弹幕专包（web端） | GET | Cookie | type*, oid*, pid* |
| 弹幕 | `x-v1-dm-list-so` | 获取实时弹幕1 | GET | 无 | oid* |
| 弹幕 | `x-v2-dm-history-index` | 查询历史弹幕日期 | GET | Cookie | type*, oid*, month* |
| 弹幕 | `x-v2-dm-web-history-seg-so` | 获取历史弹幕protobuf接口 | GET | Cookie | type*, oid*, date* |
| 弹幕 | `x-v2-dm-history` | 获取历史弹幕xml接口 | GET | Cookie | type*, oid*, date* |
| 弹幕 | `x-v2-dm-ajax` | 获取弹幕快照 | GET | 无 | aid* |
| 弹幕 | `x-v2-dm-thumbup-stats` | 查询指定dmid的点赞数 | GET | 无 | oid*, ids* |
| 动态 | `x-dynamic-feed-dyn-thumb` | 点赞动态 | POST | Cookie | csrf* |
| 动态 | `x-dynamic-feed-space-set-top` | 设置置顶动态 | POST | Cookie | csrf* |
| 动态 | `x-dynamic-feed-space-rm-top` | 取消置顶动态 | POST | Cookie | csrf* |
| 动态 | `x-polymer-web-dynamic-v1-feed-all` | 获取全部动态列表 | GET | Cookie | timezone_offset*, type*, host_mid*, offset*, update_baseline*, page*, platform*, features*, web_location* |
| 动态 | `x-polymer-web-dynamic-v1-feed-all-update` | 检测是否有新动态 | GET | Cookie | type*, update_baseline*, web_location* |
| 动态 | `x-polymer-web-dynamic-v1-mention-search` | 根据关键字搜索用户 (at别人时的填充列表) | GET | Cookie | keyword* |
| 动态 | `x-dynamic-feed-dyn-banner` | 动态首页公告栏 (新版) | GET | 无 | platform*, position*, web_location* |
| 动态 | `x-polymer-web-dynamic-v1-detail` | 动态详情 | GET | Cookie + WBI | id*, timezone_offset*, platform*, gaia_source*, features*, web_location*, x-bili-device-req-json*, x-bili-web-req-json*, w_rid*, wts* |
| 动态 | `x-polymer-web-dynamic-desktop-v1-detail` | 动态详情 | GET | Cookie + WBI | id*, timezone_offset*, platform*, gaia_source*, features*, web_location*, x-bili-device-req-json*, x-bili-web-req-json*, w_rid*, wts* |
| 动态 | `x-polymer-web-dynamic-v1-detail-reaction` | 动态赞与转发列表 | GET | Cookie | id*, offset*, web_location* |
| 动态 | `x-polymer-web-dynamic-v1-detail-forward` | 动态转发列表 | GET | 无 | id*, offset* |
| 动态 | `x-polymer-web-dynamic-v1-detail-pic` | 获取动态中图片 | GET | 无 | — |
| 动态 | `x-polymer-web-dynamic-v1-detail-forward-item` | 获取转发动态信息 | GET | Cookie | — |
| 动态 | `x-polymer-web-dynamic-v1-portal` | 最近更新UP主列表 | GET | Cookie | — |
| 动态 | `x-polymer-web-dynamic-v1-feed-nav` | 获取导航栏动态列表 | GET | Cookie | update_baseline*, offset* |
| 动态 | `x-dynamic-feed-draw-upload-bfs` | 为图片动态上传图片 | POST | Cookie | file_up*, category*, biz*, csrf* |
| 动态 | `x-dynamic-feed-create-dyn` | 发表复杂动态 | POST | Cookie | csrf* |
| 动态 | `x-polymer-web-dynamic-v1-feed-space` | 获取用户空间动态 | GET | Cookie + WBI | offset*, host_mid*, timezone_offset*, platform*, features*, web_location*, dm_img_switch*, dm_img_list*, dm_img_str*, dm_cover_img_str*, dm_img_inter*, x-bili-device-req-json*, x-bili-web-req-json*, w_rid*, wts* |
| 动态 | `x-polymer-web-dynamic-desktop-v1-feed-space` | 获取用户空间动态 | GET | Cookie + WBI | offset*, host_mid*, timezone_offset*, platform*, features*, web_location*, dm_img_switch*, dm_img_list*, dm_img_str*, dm_cover_img_str*, dm_img_inter*, x-bili-device-req-json*, x-bili-web-req-json*, w_rid*, wts* |
| 动态 | `x-polymer-web-dynamic-v1-feed-topic` | 获取话题下动态列表 | GET | 无 | topic_id*, sort_by*, offset*, page_size*, source*, features*, web_location* |
| 动态 | `x-topic-web-details-cards` | 获取话题下动态列表 | GET | 无 | topic_id*, sort_by*, offset*, page_size*, source*, features*, web_location* |
| 动态 | `x-topic-pub-search` | 搜索发布话题 | GET | 无 | keywords*, content*, upload_id*, page_size*, page_num*, offset*, web_location* |
| 动态 | `x-topic-pub-search-api` | 搜索发布话题 | GET | 无 | keywords*, content*, upload_id*, page_size*, page_num*, offset*, web_location* |
| 动态 | `x-topic-pub-rcmd-search` | 推荐搜索话题? | GET | 无 | keywords*, upload_id*, web_location* |
| 动态 | `x-topic-pub-rcmd-search-api` | 推荐搜索话题? | GET | 无 | keywords*, upload_id*, web_location* |
| 动态 | `x-topic-web-dynamic-rcmd` | 推荐话题 | GET | 无 | source*, page_size*, web_location* |
| 动态 | `x-topic-pub-is-existed` | 检查话题是否存在 | GET | Cookie | topic* |
| 动态 | `x-topic-web-details-top` | 获取指定话题详细信息 | GET | 无 | topic_id*, source*, web_location* |
| 充电 | `x-ugcpay-web-v2-trade-elec-pay-quick` | 新版本B币充电 | POST | Cookie | bp_num*, is_bp_remains_prior*, up_mid*, otype*, oid*, csrf* |
| 充电 | `x-ugcpay-trade-elec-pay-quick` | 老版本B币充电 | POST | Cookie | elec_num*, up_mid*, otype*, oid*, csrf* |
| 充电 | `x-ugcpay-web-v2-trade-elec-pay-qr-code-create` | 申请充电二维码及扫码秘钥 | POST | Cookie | bp_num*, is_bp_remains_prior*, up_mid*, otype*, oid*, csrf* |
| 充电 | `x-ugcpay-trade-elec-pay-qr-code-create` | 申请充电二维码及扫码秘钥 | GET | Cookie | qr_token* |
| 充电 | `x-ugcpay-trade-elec-pay-qr-code-gateway` | 申请充电二维码及扫码秘钥 | GET | Cookie | qr_token* |
| 充电 | `x-ugcpay-trade-elec-pay-order-status` | 检查扫码支付结果 | GET | Cookie | qr_token* |
| 充电 | `x-ugcpay-rank-elec-month-up` | 获取空间充电公示列表 | GET | 无 | up_mid* |
| 充电 | `x-web-interface-elec-show` | 获取视频充电鸣谢名单 | GET | 无 | mid*, aid*, bvid* |
| 充电 | `x-h5-elec-rank-recent` | 查询历史充电数据 | GET | Cookie | pn*, ps* |
| 充电 | `x-ugcpay-trade-elec-message` | 发送充电留言 | POST | Cookie | order_id*, message*, csrf* |
| 充电 | `x-web-elec-remark-list` | 查询我收到的充电留言 | GET | Cookie | begin*, end*, pn*, ps* |
| 充电 | `x-web-elec-remark-detail` | 查询充电留言详情 | GET | Cookie | id* |
| 充电 | `x-web-elec-remark-reply` | 回复充电留言 | POST | Cookie | csrf*, id*, msg* |
| 充电 | `x-upower-item-detail` | 充电档位代码（`privilege_type`）与定价 | GET | 无 | up_mid* |
| 充电 | `x-upower-charge-follow-info` | 充电档位代码（`privilege_type`）与定价 | GET | Cookie | up_mid* |
| 充电 | `x-upower-up-member-rank-v2` | 充电档位代码（`privilege_type`）与定价 | GET | Cookie | up_mid*, ps*, pn*, privilege_type* |
| 表情 | `x-emote-package-add` | 添加表情包 | POST | Cookie | package_id*, business*, csrf* |
| 表情 | `x-emote-package-remove` | 移除表情包 | POST | Cookie | package_id*, business*, csrf* |
| 表情 | `x-emote-user-panel-web` | 获取我的表情列表 | GET | Cookie | business* |
| 表情 | `x-emote-package` | 获取指定的表情包明细 | GET | 无 | business*, ids* |
| 表情 | `x-emote-setting-panel` | 获取所有表情包列表 | GET | Cookie | business* |
| 收藏夹 | `x-v3-fav-folder-add` | 新建收藏夹 | POST | Cookie | title*, intro*, privacy*, cover*, csrf* |
| 收藏夹 | `x-v3-fav-folder-edit` | 修改收藏夹 | POST | Cookie | media_id*, title*, intro*, privacy*, cover*, csrf* |
| 收藏夹 | `x-v3-fav-folder-del` | 删除收藏夹 | POST | Cookie | media_ids*, csrf* |
| 收藏夹 | `x-v3-fav-resource-copy` | 批量复制内容 | POST | Cookie | src_media_id*, tar_media_id*, mid*, resources*, platform*, csrf* |
| 收藏夹 | `x-v3-fav-resource-move` | 批量移动内容 | POST | Cookie | src_media_id*, tar_media_id*, mid*, resources*, platform*, csrf* |
| 收藏夹 | `x-v3-fav-resource-batch-del` | 批量删除内容 | POST | Cookie | resources*, media_id*, platform*, csrf* |
| 收藏夹 | `x-v3-fav-resource-clean` | 清空所有失效内容 | POST | Cookie | media_id*, csrf* |
| 收藏夹 | `x-v3-fav-folder-info` | 获取收藏夹元数据 | GET | Cookie | media_id* |
| 收藏夹 | `x-v3-fav-folder-created-list-all` | 获取指定用户创建的所有收藏夹信息 | GET | Cookie | up_mid*, type*, rid*, web_location* |
| 收藏夹 | `x-v3-fav-folder-collected-list` | 查询用户收藏的视频收藏夹 | GET | 无 | ps*, pn*, up_mid*, platform* |
| 收藏夹 | `x-v3-fav-resource-infos` | 批量获取指定收藏id的内容 | GET | 无 | resources*, platform* |
| 收藏夹 | `x-v3-fav-resource-list` | 获取收藏夹内容明细列表 | GET | Cookie | media_id*, tid*, keyword*, order*, type*, ps*, pn*, platform* |
| 收藏夹 | `x-v3-fav-resource-ids` | 获取收藏夹全部内容id | GET | Cookie | media_id*, platform* |
| 装扮 | `x-garb-skin-color-list` | 获取主题色基本信息2 | GET | Cookie | mobi_app*, build* |
| 装扮 | `x-garb-v2-mall-home-search` | 装扮/收藏集搜索API | GET | 无 | key_word*, ps*, pn* |
| 装扮 | `x-vas-dlc-act-lottery-home-detail` | 收藏集信息API | GET | 无 | act_id*, lottery_id* |
| 装扮 | `x-garb-v2-mall-suit-detail` | 主题装扮信息API | GET | 无 | buvid*, csrf*, from*, from_id*, item_id*, part* |
| 装扮 | `x-garb-v2-mall-partition-item-list` | 主题装扮列表API | GET | 无 | csrf*, group_id*, location*, part_id*, pn*, ps*, sort_type*, user_info* |
| 装扮 | `x-vas-dlc-act-act-list` | 收藏集列表API | GET | 无 | csrf*, scene*, site* |
| 装扮 | `x-resource-show-skin` | 获取主题及加载动画 | GET | 无 | access_key*, appkey*, build*, ts*, sign* |
| 历史/稍后再看 | `x-web-interface-history-cursor` | 获取历史记录列表_web端 | GET | Cookie | max*, business*, view_at*, type*, ps* |
| 历史/稍后再看 | `x-v2-history` | 获取视频观看历史记录_web端旧版 | GET | Cookie | pn*, ps* |
| 历史/稍后再看 | `x-v2-history-delete` | 删除历史记录 | POST | Cookie | kid*, csrf* |
| 历史/稍后再看 | `x-v2-history-clear` | 清空历史记录 | POST | Cookie | csrf* |
| 历史/稍后再看 | `x-v2-history-shadow-set` | 停用历史记录 | POST | Cookie | switch*, csrf* |
| 历史/稍后再看 | `x-v2-history-shadow` | 查询历史记录停用状态 | GET | Cookie | — |
| 历史/稍后再看 | `x-v2-history-toview-add` | 视频添加稍后再看 | POST | Cookie | aid*, bvid*, csrf* |
| 历史/稍后再看 | `x-v2-history-toview` | 获取稍后再看视频列表 | GET | Cookie | — |
| 历史/稍后再看 | `x-v2-history-toview-del` | 删除稍后再看视频 | POST | Cookie | viewed*, aid*, csrf* |
| 历史/稍后再看 | `x-v2-history-toview-clear` | 清空稍后再看视频列表 | POST | Cookie | csrf* |
| 登录/账号 | `x-passport-login-web-cookie-info` | 检查是否需要刷新 | GET | Cookie | csrf* |
| 登录/账号 | `x-passport-login-web-cookie-refresh` | Java | POST | Cookie | csrf*, refresh_csrf*, source*, refresh_token* |
| 登录/账号 | `x-passport-login-web-confirm-refresh` | Java | POST | Cookie | csrf*, refresh_token* |
| 登录/账号 | `x-passport-login-web-qrcode-generate` | 申请二维码(web端) | GET | 无 | — |
| 登录/账号 | `x-passport-login-web-qrcode-poll` | 扫码登录(web端) | GET | Cookie | qrcode_key* |
| 登录/账号 | `qrcode-getloginurl` | 申请二维码(web端-旧版) | GET | 无 | — |
| 登录/账号 | `qrcode-h5-login` | 申请二维码(web端-旧版) | POST | Cookie | oauthKey*, gourl* |
| 登录/账号 | `qrcode-getlogininfo` | 扫码登录(web端-旧版) | POST | Cookie | oauthKey*, gourl* |
| 登录/账号 | `qrcode-getlogininfo-passport` | 扫码登录(web端-旧版) | GET | 无 | — |
| 登录/账号 | `x-passport-tv-login-qrcode-auth-code` | 申请二维码(TV端) | POST | 无 | appkey*, local_id*, ts*, sign*, mobi_app* |
| 登录/账号 | `x-passport-tv-login-h5-qrcode-auth` | 申请二维码(TV端) | POST | 无 | appkey*, auth_code*, local_id*, ts*, sign* |
| 登录/账号 | `x-passport-tv-login-qrcode-poll` | 扫码登录(TV端) | POST | 无 | appkey*, auth_code*, local_id*, ts*, sign* |
| 登录/账号 | `api-v2-sso` | 扫码登录(TV端) | GET | 无 | — |
| 登录/账号 | `web-generic-country-list` | 获取国际冠字码_web端 | GET | 无 | — |
| 登录/账号 | `x-passport-login-sms-send` | 发送短信验证码_app端 | POST | 无 | cid*, tel*, login_session_id*, recaptcha_token*, gee_challenge*, gee_validate*, gee_seccode*, channel*, buvid*, local_id*, statistics* |
| 登录/账号 | `x-passport-login-web-sms-send` | 发送短信验证码_web端 | POST | 无 | cid*, tel*, source*, token*, challenge*, validate*, seccode* |
| 登录/账号 | `x-passport-login-login-sms` | 使用短信验证码登录_app端 | POST | 无 | cid*, tel*, login_session_id*, code*, captcha_key* |
| 登录/账号 | `x-passport-login-web-login-sms` | 使用短信验证码登录_web端 | POST | Cookie | cid*, tel*, code*, source*, captcha_key*, go_url*, keep* |
| 登录/账号 | `x-passport-login-web-key` | 获取公钥&盐(web端) | GET | 无 | — |
| 登录/账号 | `x-passport-login-web-login` | 登录操作(web端) | POST | Cookie | username*, password*, keep*, token*, challenge*, validate*, seccode*, go_url*, source* |
| 登录/账号 | `web-login-v2` | 登录操作(web端-旧版) | POST | Cookie | captchaType*, username*, password*, keep*, key*, challenge*, validate*, seccode* |
| 登录/账号 | `api-oauth2-getkey` | 获取公钥&盐(APP端) | POST | 无 | appkey*, sign* |
| 登录/账号 | `x-safecenter-captcha-pre` | 获取 captcha | POST | 无 | source* |
| 登录/账号 | `x-safecenter-common-sms-send` | 发送验证码 | POST | 无 | tmp_code*, sms_type*, recaptcha_token*, gee_challenge*, gee_validate*, gee_seccode* |
| 登录/账号 | `x-safecenter-login-tel-verify` | 验证手机验证码 | POST | 无 | tmp_code*, captcha_key*, type*, code*, request_id*, source* |
| 登录/账号 | `x-passport-login-web-exchange-cookie` | 交换 Cookie | POST | Cookie | source*, code* |
| 登录/账号 | `x-passport-login-captcha` | 申请captcha验证码 | GET | 无 | — |
| 登录/账号 | `web-captcha-combine` | 申请captcha验证码 (旧版) | GET | 无 | plat* |
| 登录/账号 | `x-web-interface-nav` | 导航栏用户信息 | GET | Cookie | — |
| 登录/账号 | `x-web-interface-nav-api` | 导航栏用户信息 | GET | Cookie | — |
| 登录/账号 | `x-v2-account-myinfo` | 登录用户信息（APP端） | GET | 无 | access_key*, appkey*, ts*, sign* |
| 登录/账号 | `x-web-interface-nav-stat` | 登录用户状态数（双端） | GET | Cookie | access_key* |
| 登录/账号 | `x-safecenter-login-notice` | 查询登录记录 | GET | Cookie | mid*, buvid* |
| 登录/账号 | `x-member-web-login-log` | 最近一周的登录情况 | GET | Cookie | jsonp*, web_location* |
| 登录/账号 | `x-member-web-account` | 获取我的信息 | GET | Cookie | access_key* |
| 登录/账号 | `x-member-web-exp-reward` | 查询每日奖励状态 | GET | Cookie | access_key* |
| 登录/账号 | `x-web-interface-coin-today-exp` | 查询每日投币获得经验数 | GET | Cookie | — |
| 登录/账号 | `x-vip-web-user-info` | 查询大会员状态 | GET | Cookie | — |
| 登录/账号 | `web-site-user-info` | 查询账号安全情况 | GET | Cookie | access_key* |
| 登录/账号 | `x-member-realname-status` | 查询账号实名认证状态 | GET | Cookie | access_key* |
| 登录/账号 | `x-member-realname-apply-status` | 查询实名认证详细信息 | GET | Cookie | access_key* |
| 登录/账号 | `x-member-web-coin-log` | 查询硬币变化情况 | GET | Cookie | access_key* |
| 登录/账号 | `x-member-web-sign-update` | 修改个人签名 | POST | Cookie | access_key*, user_sign*, csrf* |
| 登录/账号 | `x-member-web-exp-log` | 最近一周的经验记录 | GET | Cookie | jsonp*, web_location* |
| 登录/账号 | `x-member-web-moral-log` | 最近一周的节操记录 | GET | Cookie | jsonp*, web_location* |
| 漫画 | `twirp-activity-v1-activity-sharecomic` | 分享漫画 | POST | Cookie | platform* |
| 漫画 | `twirp-activity-v1-activity-clockin` | 签到 | POST | Cookie | platform*, device* |
| 漫画 | `twirp-activity-v1-activity-getclockininfo` | 查询签到状态 | POST | Cookie | — |
| 漫画 | `twirp-comic-v1-comic-buyepisode` | 购买漫画章节 | POST | Cookie | access_key*, appkey*, mobi_app*, version*, build*, channel*, platform*, device*, buvid*, machine*, is_teenager*, no_recommend*, ts* |
| 漫画 | `twirp-comic-v1-comic-comicdetail` | 获取漫画详情 | POST | Cookie | access_key*, appkey*, mobi_app*, version*, build*, channel*, platform*, device*, buvid*, machine*, is_teenager*, no_recommend*, ts* |
| 漫画 | `twirp-comic-v1-comic-getimageindex` | 获取当前话全部图片地址 | POST | Cookie | access_key*, appkey*, mobi_app*, version*, build*, channel*, platform*, device*, buvid*, machine*, is_teenager*, no_recommend*, ts* |
| 漫画 | `twirp-comic-v1-comic-imagetoken` | 获取某一图片的token | POST | Cookie | access_key*, appkey*, mobi_app*, version*, build*, channel*, platform*, device*, buvid*, machine*, is_teenager*, no_recommend*, ts* |
| 漫画 | `twirp-user-v1-season-getseasoninfo` | 获取赛季信息 | POST | Cookie | — |
| 漫画 | `twirp-user-v1-season-takeseasongifts` | 赛季奖励领取 | POST | Cookie | season_id* |
| 漫画 | `twirp-user-v1-user-getcoupons` | 获取拥有的漫读券列表 | POST | Cookie | access_key* |
| 漫画 | `twirp-user-v1-user-getautobuycomics` | 获取已购漫画 | POST | Cookie | device*, platform* |
| 漫画 | `twirp-card-v1-card-getuserlightcard` | 获取轻享卡信息 | POST | Cookie | access_key |
| 漫画 | `twirp-card-v1-card-getlightcoupon` | 领取轻享卡奖励 | POST | Cookie | access_key |
| 漫画 | `twirp-pointshop-v1-pointshop-getuserpoint` | 获取当前持有点数 | POST | Cookie | — |
| 漫画 | `twirp-pointshop-v1-pointshop-listproduct` | 获取兑换奖品列表 | POST | 无 | — |
| 漫画 | `twirp-pointshop-v1-pointshop-exchange` | 兑换物品 | POST | Cookie | product_id*, product_num*, point* |
| 漫画 | `twirp-activity-v1-activity-getprizelist` | 获取兑换历史记录 | POST | Cookie | act_id* |
| 漫画 | `twirp-pointshop-v1-pointshop-getexchangerule` | 获取玩法说明 | POST | 无 | — |
| 消息 | `x-msgfeed-unread` | 获取未读消息数 | GET | Cookie | build*, mobi_app* |
| 消息 | `x-im-web-msgfeed-unread` | 获取未读消息数 | GET | Cookie | build*, mobi_app* |
| 消息 | `x-msgfeed-reply` | 获取"回复我的"信息 | GET | Cookie | build*, mobi_app*, id*, reply_time*, platform*, web_location* |
| 消息 | `x-im-feed-infoweb` | 获取多个视频、番剧、专栏的信息 | GET | Cookie | aids*, ep_ids*, article_ids*, build*, mobi_app* |
| 消息 | `x-im-link-setting-get-block-words` | 获取消息屏蔽词 | GET | Cookie | build*, mobi_app* |
| 消息 | `x-im-link-setting-add-block-word` | 添加消息屏蔽词 | POST | Cookie | content*, build*, mobi_app*, csrf_token*, csrf* |
| 消息 | `x-im-link-setting-del-block-word` | 删除消息屏蔽词 | POST | Cookie | content*, build*, mobi_app*, csrf_token*, csrf* |
| 消息 | `x-im-auto-reply-get-reply-text` | 获取自动回复文本/关键词回复规则 | GET | Cookie | type\[\]*, uid*, build*, mobi_app* |
| 消息 | `x-im-auto-reply-set-reply-text` | 修改自动回复文本/关键词回复规则 | POST | Cookie | type*, reply*, id*, title*, key1*, key2*, build*, mobi_app*, csrf_token*, csrf* |
| 消息 | `x-im-auto-reply-del-reply-text` | 删除关键词回复规则 | POST | Cookie | id*, build*, mobi_app*, csrf_token*, csrf* |
| 杂项 | `x-share-click` | 任意短链 | POST | 无 | buvid*, build*, platform*, share_channel*, share_mode*, share_id*, share_origin*, oid* |
| 杂项 | `x-web-frontend-getbuvid` | 仅获取 buvid3 | GET | 无 | — |
| 杂项 | `x-frontend-finger-spi` | 接口获取 buvid3 / buvid4 | GET | 无 | — |
| 杂项 | `x-web-frontend-mathjax-tex` | LaTeX | GET | 无 | formula* |
| 杂项 | `bapis-bilibili-api-ticket-v1-ticket-genwebticket` | 接口 | POST | Cookie | key_id*, hexsign*, context[ts]*, csrf* |
| 杂项 | `x-gaia-vgate-v1-register` | 从 v_voucher 申请 captcha | POST | Cookie | csrf*, v_voucher* |
| 杂项 | `x-gaia-vgate-v1-validate` | 从 v_voucher 申请 captcha | POST | Cookie | csrf*, challenge*, token*, validate*, seccode* |
| 杂项 | `x-space-wbi-acc-info` | Golang | GET | WBI | — |
| 杂项 | `x-report-click-now` | 获取当前时间戳 | GET | 无 | — |
| 杂项 | `x-click-interface-click-now` | 获取当前时间戳 | GET | 无 | — |
| 转正答题 | `x-answer-v4-base-check` | 提交基础题 | POST | Cookie | question_id*, ans_hash*, csrf* |
| 转正答题 | `x-answer-v4-pro-check` | 提交自选题 | POST | Cookie | question_id*, ans_hash*, csrf* |
| 转正答题 | `x-answer-v4-captcha` | 提交自选题 | GET | Cookie | — |
| 转正答题 | `x-answer-v4-captcha-check` | 提交自选题 | POST | Cookie | types*, type*, bilibili_token*, bilibili_code*, geetest_challenge*, geetest_seccode*, geetest_validate*, csrf* |
| 转正答题 | `x-answer-v4-pro-type-check` | 提交自选题 | POST | Cookie | types*, csrf* |
| 转正答题 | `x-answer-v4-submit` | 提交自选题 | POST | Cookie | csrf* |
| 转正答题 | `x-answer-v4-base` | 拉取基础题 | GET | Cookie | — |
| 转正答题 | `x-answer-v4-extra` | 拉取附加题 | GET | Cookie | — |
| 转正答题 | `x-answer-v4-pro` | 拉取自选题 | GET | Cookie | — |
| 转正答题 | `x-answer-v4-status` | 查询答题状态 | GET | Cookie | — |
| 转正答题 | `x-answer-v4-pro-type` | 查询自选题分类 | GET | Cookie | — |
| 转正答题 | `x-answer-v4-result` | 查询答题结果 | GET | 无 | hid* |
| 笔记 | `x-note-add` | 保存视频笔记 | POST | Cookie | oid*, oid_type*, note_id*, title*, summary*, content*, tags*, cls*, from*, cont_len*, platform*, publish*, auto_comment*, csrf* |
| 笔记 | `x-note-del` | 删除视频笔记 | POST | Cookie | oid*, note_id*, csrf* |
| 笔记 | `x-note-is-forbid` | 查询该稿件是否禁止笔记 | GET | 无 | aid* |
| 笔记 | `x-note-info` | 查询该稿件是否禁止笔记 | GET | Cookie | oid*, oid_type*, note_id* |
| 笔记 | `x-note-publish-info` | 查询公开笔记内容 | GET | 无 | cvid* |
| 笔记 | `x-note-list-archive` | 查询稿件私有笔记 | GET | Cookie | oid*, oid_type*, csrf* |
| 笔记 | `x-note-list` | 查询用户私有笔记 | GET | Cookie | ps*, pn*, csrf* |
| 笔记 | `x-note-publish-list-archive` | 查询稿件公开笔记 | GET | 无 | oid*, oid_type*, ps*, pn* |
| 笔记 | `x-note-publish-list-user` | 查询用户公开笔记 | GET | Cookie | ps*, pn*, csrf* |
| 图文 | `x-polymer-web-dynamic-v1-opus-detail` | 获取图文详细信息 | GET | Cookie | id*, timezone_offset*, features* |
| 图文 | `x-polymer-web-dynamic-v1-opus-feed-space` | 获取用户空间图文 | GET | WBI | host_mid*, page*, offset*, type*, web_location*, w_rid*, wts* |
| 搜索 | `x-web-interface-wbi-search-default` | 获取默认搜索内容（web端） | GET | WBI | — |
| 搜索 | `x-web-interface-search-default` | 获取默认搜索内容（web端） | GET | WBI | — |
| 搜索 | `x-web-interface-search-default-api` | 获取默认搜索内容（web端） | GET | 无 | limit*, platform* |
| 搜索 | `x-web-interface-wbi-search-square` | 获取热搜列表 | GET | 无 | limit*, platform* |
| 搜索 | `x-web-interface-search-square` | 获取热搜列表 | GET | 无 | limit*, platform* |
| 搜索 | `x-web-interface-search-square-api` | 获取热搜列表 | GET | 无 | — |
| 搜索 | `main-hotword` | 获取热搜列表（web端） | GET | 无 | — |
| 搜索 | `x-v2-search-trending-ranking` | 获取热搜列表（手机端） | GET | 无 | limit* |
| 搜索 | `x-web-interface-wbi-search-all-v2` | 综合搜索（web端） | GET | Cookie + WBI | keyword* |
| 搜索 | `x-web-interface-search-all-v2` | 综合搜索（web端） | GET | Cookie + WBI | keyword* |
| 搜索 | `x-web-interface-search-all-v2-api` | 综合搜索（web端） | GET | Cookie | — |
| 搜索 | `x-web-interface-wbi-search-type` | 分类搜索（web端） | GET | Cookie + WBI | search_type*, keyword*, order*, order_sort*, user_type*, duration*, tids*, category_id*, page* |
| 搜索 | `x-web-interface-search-type` | 分类搜索（web端） | GET | Cookie + WBI | search_type*, keyword*, order*, order_sort*, user_type*, duration*, tids*, category_id*, page* |
| 搜索 | `x-web-interface-search-type-api` | 分类搜索（web端） | GET | Cookie | — |
| 搜索 | `main-suggest` | 获取搜索建议关键词（web端） | GET | 无 | term*, main_ver*, highlight*, func*, suggest_type*, sub_type*, userid*, bangumi_acc_num*, special_acc_num*, topic_acc_num*, upuser_acc_num*, tag_num*, special_num*, bangumi_num*, upuser_num*, rnd*, buvid*, spmid* |
| 青少年模式 | `x-v2-account-teenagers-update` | 开启/关闭 | POST | 无 | appkey*, ts*, sign*, access_key*, device_model*, channel*, mobi_app*, platform*, c_locale*, s_locale*, statistics*, pwd*, teenagers_mode*, teenagers_status* |
| 用户 | `x-polymer-web-dynamic-v1-name-to-uid` | 动态 | GET | Cookie | names* |
| 用户 | `web-generic-check-nickname` | ~~检查昵称（已失效）~~ | GET | 无 | nickName* |
| 用户 | `x-v1-contract-add-contract` | 加入老粉计划 | POST | Cookie | aid, up_mid*, source, scene, platform, mobi_app, csrf* |
| 用户 | `x-v1-contract-add-message` | 老粉计划发送留言 | POST | Cookie | aid, up_mid*, source, scene, content*, csrf* |
| 用户 | `x-space-acc-info` | 用户空间详细信息 | GET | Cookie + WBI | mid*, w_rid*, wts* |
| 用户 | `x-web-interface-card` | 用户名片信息 | GET | 无 | mid*, photo* |
| 用户 | `x-space-myinfo` | 登录用户空间详细信息 | GET | Cookie | — |
| 用户 | `x-polymer-pc-electron-v1-user-cards` | 多用户详细信息 | GET | Cookie | uids* |
| 用户 | `x-im-user-infos` | 多用户详细信息3 | GET | Cookie | uids* |
| 用户 | `web-sms-general-v2-send` | 发送短信验证码 | POST | 无 | cid*, tel*, code*, nickName*, pwd*, plat*, gourl* |
| 用户 | `web-reg-tel` | 提交注册请求 | POST | 无 | cid*, tel*, code*, nickName*, pwd*, plat*, gourl* |
| 用户 | `x-relation-fans` | 查询用户粉丝明细（新） | GET | Cookie | vmid*, ps*, pn*, offset*, last_access_ts*, from* |
| 用户 | `x-relation-followers` | 查询用户粉丝明细（旧） | GET | Cookie | access_key*, vmid*, ps*, pn* |
| 用户 | `x-relation-followers-unread-count` | 获取自己粉丝列表的未读状态 | GET | Cookie | — |
| 用户 | `x-relation-followings` | 查询用户关注明细 | GET | Cookie | access_key*, vmid*, order_type*, ps*, pn* |
| 用户 | `x-relation-followings-search` | 搜索关注明细 | GET | Cookie | access_key*, vmid*, name*, ps*, pn* |
| 用户 | `x-relation-same-followings` | 查询共同关注明细 | GET | Cookie | access_key*, vmid*, ps*, pn* |
| 用户 | `x-relation-whispers` | 查询悄悄关注明细 | GET | Cookie | access_key* |
| 用户 | `x-relation-friends` | 查询互相关注明细 | GET | Cookie | access_key* |
| 用户 | `x-relation-blacks` | 查询黑名单明细 | GET | Cookie | access_key*, ps*, pn* |
| 用户 | `x-relation-modify` | 操作用户关系 | POST | Cookie | access_key*, fid*, act*, re_src*, csrf* |
| 用户 | `x-relation-batch-modify` | 批量操作用户关系 | POST | Cookie | access_key*, fids*, act*, re_src*, csrf* |
| 用户 | `x-relation` | 查询用户与自己关系（仅关注） | GET | Cookie | access_key*, fid* |
| 用户 | `x-space-wbi-acc-relation` | 查询用户与自己关系（互相关系） | GET | Cookie + WBI | access_key*, mid*, w_rid*, wts* |
| 用户 | `x-web-interface-relation` | 查询用户与自己关系（互相关系） | GET | Cookie + WBI | access_key*, mid*, w_rid*, wts* |
| 用户 | `x-space-acc-relation` | 查询用户与自己关系（互相关系） | GET | WBI | access_key*, mid*, w_rid*, wts* |
| 用户 | `x-relation-relations` | 批量查询用户与自己关系 | GET | Cookie | access_key*, fids* |
| 用户 | `x-relation-tags` | 查询关注分组列表 | GET | Cookie | access_key* |
| 用户 | `x-relation-tag` | 查询关注分组明细 | GET | Cookie | access_key*, tagid*, order_type*, ps*, pn* |
| 用户 | `x-relation-tag-user` | 查询目标用户所在的分组 | GET | Cookie | access_key*, fid* |
| 用户 | `x-relation-tag-special` | 查询所有特别关注 mid | GET | Cookie | access_key* |
| 用户 | `x-relation-tag-create` | 创建分组 | POST | Cookie | access_key*, tag*, csrf* |
| 用户 | `x-relation-tag-update` | 重命名分组 | POST | Cookie | access_key*, tagid*, name*, csrf* |
| 用户 | `x-relation-tag-del` | 删除分组 | POST | Cookie | access_key*, tagid*, csrf* |
| 用户 | `x-relation-tags-addusers` | 修改分组成员 | POST | Cookie | access_key*, fids*, tagids*, csrf* |
| 用户 | `x-relation-tags-copyusers` | 复制关注到分组 | POST | Cookie | access_key*, fids*, tagids*, csrf* |
| 用户 | `x-relation-tags-moveusers` | 移动关注到分组 | POST | Cookie | access_key*, beforeTagids*, afterTagids*, fids*, csrf* |
| 用户 | `x-space-top-arc` | 置顶视频 | GET | 无 | vmid* |
| 用户 | `x-space-top-arc-set` | 置顶视频 | POST | Cookie | aid*, bvid*, reason*, csrf* |
| 用户 | `x-space-top-arc-cancel` | 置顶视频 | POST | Cookie | csrf* |
| 用户 | `x-space-masterpiece` | 代表作视频 | GET | 无 | vmid* |
| 用户 | `x-space-masterpiece-add` | 代表作视频 | POST | Cookie | aid*, bvid*, reason*, csrf* |
| 用户 | `x-space-masterpiece-cancel` | 代表作视频 | POST | Cookie | aid*, bvid*, csrf* |
| 用户 | `x-space-acc-tags` | 个人TAG | GET | 无 | mid* |
| 用户 | `x-space-acc-tags-set` | 个人TAG | POST | Cookie | tags*, csrf* |
| 用户 | `x-space-notice` | 空间公告 | GET | 无 | mid* |
| 用户 | `x-space-notice-set` | 空间公告 | POST | Cookie | notice*, csrf* |
| 用户 | `x-space-lastplaygame` | 查询用户最近访问内容 | GET | Cookie | mid* |
| 用户 | `x-space-lastplaygame-v2` | 查询用户最近访问内容 | GET | Cookie | mid* |
| 用户 | `x-space-coin-video` | 查询用户最近访问内容 | GET | Cookie | vmid* |
| 用户 | `x-v2-space-coinarc` | 查询用户最近访问内容 | GET | 无 | access_key*, appkey*, vmid*, pn*, ps* |
| 用户 | `x-space-like-video` | 查询用户最近访问内容 | GET | Cookie | vmid* |
| 用户 | `x-v2-space-likearc` | 查询用户最近访问内容 | GET | 无 | access_key*, appkey*, vmid*, pn*, ps* |
| 用户 | `x-space-wbi-arc-search` | 查询用户投稿视频明细 | GET | WBI | mid*, order*, tid*, keyword*, pn*, ps* |
| 用户 | `x-space-arc-search` | 查询用户投稿视频明细 | GET | WBI | mid*, order*, tid*, keyword*, pn*, ps* |
| 用户 | `x-space-arc-search-api` | 查询用户投稿视频明细 | GET | 无 | — |
| 用户 | `x-space-album-index` | 查询用户投稿相簿预览 | GET | 无 | mid*, ps* |
| 用户 | `x-dynamic-feed-draw-doc-list` | 查询用户投稿相簿明细 | GET | 无 | uid*, page_num*, page_size*, biz* |
| 用户 | `x-space-wbi-article` | 查询用户投稿专栏明细 | GET | Cookie + WBI | mid, pn, ps, sort |
| 用户 | `x-space-article` | 查询用户投稿专栏明细 | GET | Cookie + WBI | mid, pn, ps, sort |
| 用户 | `x-space-article-api` | 查询用户投稿专栏明细 | GET | 无 | — |
| 用户 | `x-article-up-lists` | 查询用户专栏文集明细 | GET | Cookie | mid, sort, jsonp, callback |
| 用户 | `audio-music-service-web-song-upper` | 查询用户投稿音频明细 | GET | 无 | mid*, pn*, ps*, order* |
| 用户 | `pugv-app-web-season-page` | 查询用户发布的课程列表 | GET | 无 | mid*, pn*, ps* |
| 用户 | `x-space-bangumi-follow-list` | 查询用户追番（追剧）明细 | GET | Cookie | vmid*, pn*, ps*, type* |
| 用户 | `x-relation-stat` | 关系状态数 | GET | Cookie | access_key*, vmid* |
| 用户 | `x-space-upstat` | UP主状态数 | GET | Cookie | access_key*, mid* |
| 用户 | `x-space-navnum` | 用户导航栏状态数 | GET | 无 | mid*, web_location* |
| 视频 | `x-web-interface-archive-like` | 点赞视频（web端） | POST | Cookie | aid*, bvid*, like*, csrf* |
| 视频 | `x-v2-view-like` | 点赞视频（APP端） | POST | 无 | access_key*, aid*, like* |
| 视频 | `x-web-interface-archive-has-like` | 判断视频近期是否被点赞（双端） | GET | Cookie | access_key*, aid*, bvid* |
| 视频 | `x-v2-view-coin-add` | 投币视频（APP端） | POST | 无 | access_key*, aid*, multiply*, select_like* |
| 视频 | `x-web-interface-archive-coins` | 判断视频是否被投币（双端） | GET | Cookie | access_key*, aid*, bvid* |
| 视频 | `x-v3-fav-resource-deal` | 收藏视频（Web端） | POST | Cookie | rid*, type*, add_media_ids*, del_media_ids*, csrf*, platform*, eab_x*, ramval*, ga*, gaia_source* |
| 视频 | `x-v2-fav-video-favoured` | 判断视频是否被收藏（双端） | GET | Cookie | access_key*, aid* |
| 视频 | `x-web-interface-archive-like-triple` | 一键三连视频（web端） | POST | Cookie | aid*, bvid*, csrf* |
| 视频 | `x-v2-view-like-triple` | 一键三连视频（APP端） | POST | 无 | access_key*, aid* |
| 视频 | `x-web-interface-share-add` | 分享视频 （Web端） | POST | Cookie | aid*, bvid*, csrf*, eab_x*, ramval*, source*, ga* |
| 视频 | `x-web-interface-archive-appeal-tags` | 获取投诉类型 | GET | 无 | code, message, ttl, data |
| 视频 | `x-web-interface-appeal-v2-submit` | 投诉稿件 | POST | Cookie | csrf*, aid*, tid*, desc*, attach*, buid*, Buid* |
| 视频 | `x-web-interface-view` | attribute字段值(稿件属性位) | GET | 无 | — |
| 视频 | `x-polymer-web-space-seasons-archives-list` | 获取视频合集信息 | GET | WBI | mid*, season_id*, sort_reverse, page_num, page_size, gaia_vtoken*, web_location, w_rid, wts |
| 视频 | `x-polymer-space-seasons-archives-list` | 获取视频合集信息 | GET | WBI | mid*, season_id*, sort_reverse, page_num, page_size, gaia_vtoken*, web_location, w_rid, wts |
| 视频 | `x-polymer-web-space-home-seasons-series` | 只获取系列视频 | GET | WBI | mid*, page_num*, page_size*, gaia_vtoken*, w_rid*, wts* |
| 视频 | `x-polymer-web-space-seasons-series-list` | 获取系列和合集视频 | GET | WBI | mid*, page_num*, page_size*, w_rid, wts, web_location |
| 视频 | `x-series-series` | 查询指定系列 | GET | 无 | series_id* |
| 视频 | `x-series-archives` | 获取指定系列视频 | GET | 无 | mid*, series_id*, only_normal, sort, pn, ps, current_mid |
| 视频 | `x-series-recarchivesbykeywords` | 根据关键词查找视频 | GET | 无 | mid*, keywords*, ps*, pn*, orderby*, series_id* |
| 视频 | `x-series-series-createandaddarchives` | 创建视频列表 | POST | Cookie | csrf* |
| 视频 | `x-series-series-delete` | 删除视频列表 | POST | Cookie | csrf*, mid*, series_id*, aids* |
| 视频 | `x-series-series-delarchives` | 删除视频列表中的稿件 | POST | Cookie | csrf* |
| 视频 | `x-series-series-addarchives` | 添加稿件至视频列表 | POST | Cookie | — |
| 视频 | `x-series-series-update` | 编辑视频列表信息 | POST | Cookie | csrf* |
| 视频 | `x-web-interface-wbi-view` | 获取视频详细信息(web端) | GET | Cookie | aid*, bvid* |
| 视频 | `x-web-interface-view-detail` | 获取视频超详细信息(web端) | GET | Cookie + WBI | aid*, bvid*, need_elec* |
| 视频 | `x-web-interface-wbi-view-detail` | 获取视频超详细信息(web端) | GET | Cookie + WBI | aid*, bvid*, need_elec* |
| 视频 | `x-web-interface-archive-desc` | 获取视频简介 | GET | 无 | aid*, bvid* |
| 视频 | `x-archive-desc` | 获取视频简介 | GET | 无 | aid*, bvid* |
| 视频 | `x-player-pagelist` | 查询视频分P列表 (avid/bvid转cid) | GET | 无 | aid*, bvid* |
| 视频 | `x-stein-edgeinfo-v2` | 获取互动视频模块详细信息 | GET | Cookie | aid*, bvid*, graph_version*, edge_id* |
| 视频 | `x-player-online-total` | 获取视频在线人数_web端 | GET | 无 | aid*, bvid*, cid* |
| 视频 | `x-v2-view-video-online` | 获取视频在线人数_APP端 | GET | 无 | aid*, appkey*, cid*, ts*, sign* |
| 视频 | `x-player-wbi-v2` | web 播放器信息 | GET | WBI | aid*, bvid*, cid*, season_id*, ep_id*, w_rid*, wts* |
| 视频 | `x-player-v2` | web 播放器信息 | GET | WBI | aid*, bvid*, cid*, season_id*, ep_id*, w_rid*, wts* |
| 视频 | `x-resource-laser2` | 播放反馈 | POST | Cookie | mid*, buvid*, app_key*, url*, task_type* |
| 视频 | `x-web-interface-archive-related` | 获取单视频推荐列表（web端） | GET | 无 | aid*, bvid* |
| 视频 | `x-web-interface-wbi-index-top-feed-rcmd` | 获取首页视频推荐列表（web端） | GET | Cookie | fresh_type*, ps*, fresh_idx*, fresh_idx_1h*, brush*, fetch_row*, web_location*, y_num*, last_y_num*, feed_version*, homepage_ver*, screen*, seo_info*, last_showlist*, uniq_id*, w_rid*, wts* |
| 视频 | `x-v2-feed-index-story` | 根据点击视频获取的短视频播放列表 | GET | 无 | aid*, display_id*, access_key*, ad_extra*, appkey*, auto_play*, build*, bvid*, c_locale*, channel*, cid*, contain*, creative_id*, device_name*, disable_rcmd*, epid*, feed_status*, fnval*, fnver*, force_host*, fourk*, from*, from_spmid*, goto*, mobi_app*, network*, ogv_style*, platform*, player_net*, pull*, pn*, request_from*, s_locale*, spmid*, statistics*, story_param*, trackid*, ts*, video_mode*, voice_balance*, sign* |
| 视频 | `x-v2-feed-index` | 获取短视频模式视频列表 | GET | Cookie | fnval*, fnver*, force_host*, fourk*, guidance*, https_url_req*, inline_danmu*, inline_sound*, interest_id*, login_event*, mobi_app*, network*, open_event*, platform*, pull*, qn*, recsys_mode*, s_locale*, video_mode*, accessKey*, voice_balance* |
| 视频 | `x-v2-history-report` | 上报观看进度（双端） | POST | Cookie | access_key*, aid*, cid*, progress*, platform*, csrf* |
| 视频 | `x-click-interface-web-heartbeat` | 上报视频播放心跳（web端） | POST | Cookie | w_start_ts*, w_mid*, w_aid*, w_dt*, w_realtime*, w_playedtime*, w_real_played_time*, w_video_duration*, w_last_play_progress_time*, web_location*, w_rid*, wts* |
| 视频 | `x-click-interface-click-web-h5` | 开始观看视频 (web端) | POST | Cookie + WBI | w_aid*, w_part*, w_ftime*, w_stime*, w_type*, web_location*, w_rid*, wts* |
| 视频 | `x-player-videoshot` | 获取视频快照（web端） | GET | 无 | aid*, bvid*, cid*, index* |
| 视频 | `x-v2-view-video-shot` | 获取视频快照（APP端） | GET | 无 | aid*, appkey*, cid*, ts*, sign* |
| 视频 | `archive-stat-stat` | 视频状态数（仅avid） | GET | 无 | aid* |
| 视频 | `x-web-interface-archive-stat` | 视频状态数（bvid/avid） | GET | 无 | aid*, bvid* |
| 视频 | `x-web-interface-view-conclusion-get` | 获取AI总结内容 | GET | Cookie + WBI | aid*, bvid*, cid*, up_mid, w_rid*, wts* |
| 视频 | `x-web-interface-view-conclusion-set` | 点赞&点踩摘要 | POST | Cookie + WBI | w_rid*, wts* |
| 视频 | `x-web-interface-view-detail-tag` | 获取视频TAG信息（新） | GET | Cookie | aid*, bvid*, cid* |
| 视频 | `x-tag-archive-tags` | 获取视频TAG信息（旧） | GET | Cookie | aid*, bvid* |
| 视频 | `x-tag-archive-like2` | 点赞&取消点赞视频TAG | POST | Cookie | aid*, tag_id*, csrf* |
| 视频 | `x-tag-archive-hate2` | 点踩&取消点踩视频TAG | POST | Cookie | aid*, tag_id*, csrf* |
| 视频 | `x-player-wbi-playurl` | 获取视频流地址_web端 | GET | Cookie + WBI | avid*, bvid*, cid*, gaia_source*, isGaiaAvoided*, qn*, fnval*, fnver*, fourk*, session*, otype*, type*, platform*, high_quality*, try_look*, cur_language* |
| 视频 | `x-player-playurl` | 获取视频流地址_web端 | GET | Cookie + WBI | avid*, bvid*, cid*, gaia_source*, isGaiaAvoided*, qn*, fnval*, fnver*, fourk*, session*, otype*, type*, platform*, high_quality*, try_look*, cur_language* |
| 视频 | `x-player-playurl-api` | FLV/MP4格式 | GET | Cookie | — |
| 榜单 | `x-web-interface-dynamic-region` | 获取分区最新视频列表 | GET | 无 | pn*, ps*, rid* |
| 榜单 | `x-web-interface-dynamic-tag` | 获取分区标签近期互动列表 | GET | 无 | ps*, pn*, rid*, tag_id* |
| 榜单 | `x-web-interface-newlist` | 获取分区近期投稿列表 | GET | 无 | ps*, pn*, rid*, type* |
| 榜单 | `x-web-interface-newlist-rank` | 获取分区近期投稿列表 (带排序) | GET | 无 | main_ver*, search_type*, view_type*, copy_right*, new_web_tag*, order*, cate_id*, page*, pagesize*, time_from*, time_to* |
| 榜单 | `x-web-interface-popular` | 获取当前热门视频列表 | GET | Cookie | pn*, ps* |
| 榜单 | `x-web-interface-popular-series-list` | 每周必看全部列表 | GET | 无 | — |
| 榜单 | `x-web-interface-popular-series-one` | 每周必看选期详细信息 | GET | 无 | number* |
| 榜单 | `x-web-interface-popular-precious` | 获取入站必刷视频 | GET | 无 | — |
| 榜单 | `x-web-interface-ranking-v2` | 获取分区视频排行榜列表 | GET | WBI | rid*, type*, web_location*, w_rid*, wts* |
| 大会员 | `x-vip-privilege-receive` | 兑换卡券 | POST | Cookie | type*, csrf* |
| 大会员 | `x-vip-experience-add` | 大会员每日经验 | POST | Cookie | csrf* |
| 大会员 | `x-vip-web-vip-center-combine` | 大会员中心信息 | GET | Cookie | access_key*, platform*, mobi_app*, build* |
| 大会员 | `x-vip-point-homepage-combine` | 大积分中心信息 | GET | Cookie | — |
| 大会员 | `x-vip-point-list` | 大积分改变记录 | GET | Cookie | access_key*, change_type*, pn*, ps* |
| 大会员 | `pgc-activity-score-task-sign` | 大积分签到 | POST | Cookie | access_key*, csrf* |
| 大会员 | `x-vip-privilege-my` | 卡券状态查询 | GET | Cookie | — |
| 大会员 | `x-vip-privilege-receive-action-md` | 卡券状态查询 | GET | Cookie | — |
| 网页组件 | `x-activity-operation-list` | dynamic类型 | GET | 无 | — |
| 网页组件 | `x-web-show-region-banner` | 获取各分区的轮播图_web端 | GET | WBI | — |
| 网页组件 | `x-web-show-page-header` | 获取首页头图 | GET | 无 | resource_id* |
| 网页组件 | `x-web-interface-online` | 获取分区当日投稿稿件数 | GET | 无 | — |
| 创作中心 | `x-web-data-archive` | 单稿数据（实测补充，文档未收录） | GET | Cookie | aid* |
