# API 文档全量目录

> 由 `/tmp/bili-upstream/docs`（`inkn/bilibili-API`，428 个去重接口）自动生成，2026-11-30 快照。
> 用途：查 slug 后直接用 `python scripts/bili.py api <slug> --param k=v`；POST 默认 dry-run，加 `--yes` 才发送。

## 统计

- 总计 **428** 个接口：GET 289（其中失效 6）、POST 139。
- 分组：直播 73、视频 45、登录/账号 40、用户 39、动态 35、弹幕 23、小黑屋/风纪 20、收藏夹 13、评论 13、相簿 12、转正答题 12、杂项 11、历史/稍后再看 10、榜单 9、笔记 9、番剧影视 8、专栏 6、装扮 6、充电 5、大会员 5、表情 5、音频 5、创作中心 4、客户端信息 4、搜索 4、网页组件 3、课程 3、图文 2、活动 2、APP 组件 1、广播 1

## 用法

```bash
python -X utf8 scripts/bili.py api-list --search 用户 --detail
python -X utf8 scripts/bili.py api x-space-top-arc --param vmid=37737161
python -X utf8 scripts/bili.py api x-dynamic-feed-dyn-thumb --param dyn_id=123          # POST 默认 dry-run
python -X utf8 scripts/bili.py api x-dynamic-feed-dyn-thumb --param dyn_id=123 --yes  # 真发
```

## 全量接口

| 分组 | slug | 标题 | 方法 | 鉴权提示 | 关键参数 |
|---|---|---|---|---|---|
| APP 组件 | `x-web-frontend-getappversion` | 拼接最新版本下载地址 | GET | 无 | target, cdn_url |
| 专栏 | `x-article-cards` | 获取专栏显示卡片信息 | GET | WBI | — |
| 专栏 | `x-article-favorites-add` | 收藏文章 | POST | Cookie | id*, csrf* |
| 专栏 | `x-article-like` | 点赞文章 | POST | Cookie | id*, type*, csrf* |
| 专栏 | `x-article-list-web-articles` | 获取文集基本信息 | GET | Cookie | id* |
| 专栏 | `x-article-view` | 获取专栏正文内容 | GET | WBI | — |
| 专栏 | `x-article-viewinfo` | 获取专栏文章基本信息 | GET | Cookie | id* |
| 充电 | `x-ugcpay-trade-elec-message` | 发送充电留言 | POST | Cookie | order_id*, message*, csrf* |
| 充电 | `x-ugcpay-trade-elec-pay-order-status` | 检查扫码支付结果 | GET | Cookie | qr_token* |
| 充电 | `x-ugcpay-trade-elec-pay-quick` | 老版本B币充电 | POST | Cookie | elec_num*, up_mid*, otype*, oid*, csrf* |
| 充电 | `x-ugcpay-web-v2-trade-elec-pay-qr-code-create` | 申请充电二维码及扫码秘钥 | POST | Cookie | bp_num*, is_bp_remains_prior*, up_mid*, otype*, oid*, csrf* |
| 充电 | `x-ugcpay-web-v2-trade-elec-pay-quick` | 新版本B币充电 | POST | Cookie | bp_num*, is_bp_remains_prior*, up_mid*, otype*, oid*, csrf* |
| 创作中心 | `studio-up-rating-rating-history` | 获取电磁力数值历史变化（双端） | GET | Cookie | access_key*, type* |
| 创作中心 | `studio-up-rating-rating-summary` | （失效）获取电磁力详细数值（双端） | GET | Cookie | access_key* |
| 创作中心 | `studio-up-rating-v3-rating-info` | 获取电磁力等级（web端） | GET | Cookie | — |
| 创作中心 | `x-dynamic-feed-operate-remove` | 删除动态 | POST | Cookie | csrf*, platform* |
| 动态 | `banner-svr-v1-banner-svr-show` | 动态首页公告栏 (旧版) | GET | 无 | platform*, position* |
| 动态 | `dynamic-draft-v1-dynamic-draft-get-drafts` | 获取草稿列表 | GET | Cookie | — |
| 动态 | `dynamic-draft-v1-dynamic-draft-publish-now` | 立即发布定时动态 | POST | Cookie | draft_id*, csrf* |
| 动态 | `dynamic-like-v1-dynamic-like-spec-item-likes` | 动态点赞列表 | GET | 无 | dynamic_id, pn, ps |
| 动态 | `dynamic-like-v1-dynamic-like-thumb` | 点赞动态 (旧版) | POST | Cookie | dynamic_id*, up*, csrf* |
| 动态 | `dynamic-repost-v1-dynamic-repost-repost-detail` | 动态转发列表 | GET | 无 | dynamic_id*, offset* |
| 动态 | `dynamic-svr-v1-dynamic-svr-create` | 发表纯文本动态 | POST | Cookie | dynamic_id*, type*, rid*, content*, up_choose_comment*, up_close_comment*, extension*, at_uids*, ctrl*, csrf_token*, csrf* |
| 动态 | `dynamic-svr-v1-dynamic-svr-get-dynamic-detail` | 获取特定动态卡片信息 | GET | 无 | dynamic_id* |
| 动态 | `dynamic-svr-v1-dynamic-svr-w-dyn-uplist` | 获取发布新动态的已关注者 | GET | Cookie | teenagers_mode* |
| 动态 | `dynamic-svr-v1-dynamic-svr-w-live-users` | 获取正在直播的已关注者 | GET | Cookie | size* |
| 动态 | `lottery-svr-v1-lottery-svr-lottery-notice` | 动态抽奖详情 | GET | Cookie | business_id*, bussiness_type*, csrf*, web_location* |
| 动态 | `vote-svr-v1-vote-svr-create-vote` | 创建投票 | POST | Cookie | info[title]*, info[desc]*, info[type]*, info[choice_cnt]*, info[duration]*, info[options]\[ n ][desc]*, info[options]\[ n ][img_url]*, csrf* |
| 动态 | `x-dynamic-feed-create-dyn` | 发表复杂动态 | POST | Cookie | csrf* |
| 动态 | `x-dynamic-feed-draw-upload-bfs` | 为图片动态上传图片 | POST | Cookie | file_up*, category*, biz*, csrf* |
| 动态 | `x-dynamic-feed-dyn-banner` | 动态首页公告栏 (新版) | GET | 无 | platform*, position*, web_location* |
| 动态 | `x-dynamic-feed-dyn-thumb` | 点赞动态 | POST | Cookie | csrf* |
| 动态 | `x-dynamic-feed-space-rm-top` | 取消置顶动态 | POST | Cookie | csrf* |
| 动态 | `x-dynamic-feed-space-set-top` | 设置置顶动态 | POST | Cookie | csrf* |
| 动态 | `x-polymer-web-dynamic-desktop-v1-detail` | 动态详情 | GET | Cookie；WBI | id*, timezone_offset*, platform*, gaia_source*, features*, web_location*, x-bili-device-req-json*, x-bili-web-req-json*, w_rid*, wts* |
| 动态 | `x-polymer-web-dynamic-desktop-v1-feed-space` | 获取用户空间动态 | GET | Cookie；WBI | offset*, host_mid*, timezone_offset*, platform*, features*, web_location*, dm_img_switch*, dm_img_list*, dm_img_str*, dm_cover_img_str*, dm_img_inter*, x-bili-device-req-json*, x-bili-web-req-json*, w_rid*, wts* |
| 动态 | `x-polymer-web-dynamic-v1-detail` | 动态详情 | GET | Cookie；WBI | id*, timezone_offset*, platform*, gaia_source*, features*, web_location*, x-bili-device-req-json*, x-bili-web-req-json*, w_rid*, wts* |
| 动态 | `x-polymer-web-dynamic-v1-detail-forward` | 动态转发列表 | GET | 无 | id*, offset* |
| 动态 | `x-polymer-web-dynamic-v1-detail-forward-item` | 获取转发动态信息 | GET | Cookie | — |
| 动态 | `x-polymer-web-dynamic-v1-detail-pic` | 获取动态中图片 | GET | 无 | — |
| 动态 | `x-polymer-web-dynamic-v1-detail-reaction` | 动态赞与转发列表 | GET | Cookie | id*, offset*, web_location* |
| 动态 | `x-polymer-web-dynamic-v1-feed-all` | 获取全部动态列表 | GET | Cookie | timezone_offset, type, host_mid, offset, update_baseline, page, platform, features, web_location |
| 动态 | `x-polymer-web-dynamic-v1-feed-all-update` | 检测是否有新动态 | GET | Cookie | type*, update_baseline*, web_location* |
| 动态 | `x-polymer-web-dynamic-v1-feed-nav` | 获取导航栏动态列表 | GET | Cookie | update_baseline*, offset* |
| 动态 | `x-polymer-web-dynamic-v1-feed-space` | 获取用户空间动态 | GET | Cookie；WBI | offset*, host_mid*, timezone_offset*, platform*, features*, web_location*, dm_img_switch*, dm_img_list*, dm_img_str*, dm_cover_img_str*, dm_img_inter*, x-bili-device-req-json*, x-bili-web-req-json*, w_rid*, wts* |
| 动态 | `x-polymer-web-dynamic-v1-feed-topic` | 获取话题下动态列表 | GET | 无 | topic_id*, sort_by*, offset*, page_size*, source*, features*, web_location* |
| 动态 | `x-polymer-web-dynamic-v1-mention-search` | 根据关键字搜索用户 (at别人时的填充列表) | GET | Cookie | keyword* |
| 动态 | `x-polymer-web-dynamic-v1-portal` | 最近更新UP主列表 | GET | Cookie | — |
| 动态 | `x-topic-pub-is-existed` | ~~检查话题是否存在~~（失效） | GET | Cookie | topic* |
| 动态 | `x-topic-pub-rcmd-search` | ~~推荐搜索话题?~~（失效） | GET | 无 | keywords*, upload_id*, web_location* |
| 动态 | `x-topic-pub-search` | ~~搜索发布话题~~（失效） | GET | 无 | keywords*, content*, upload_id*, page_size*, page_num*, offset*, web_location* |
| 历史/稍后再看 | `x-v2-history` | ~~获取视频观看历史记录_web端旧版~~（失效） | GET | Cookie | pn*, ps* |
| 历史/稍后再看 | `x-v2-history-clear` | 清空历史记录 | POST | Cookie | csrf* |
| 历史/稍后再看 | `x-v2-history-delete` | 删除历史记录 | POST | Cookie | kid*, csrf* |
| 历史/稍后再看 | `x-v2-history-shadow` | 查询历史记录停用状态 | GET | Cookie | — |
| 历史/稍后再看 | `x-v2-history-shadow-set` | 停用历史记录 | POST | Cookie | switch*, csrf* |
| 历史/稍后再看 | `x-v2-history-toview` | 获取稍后再看视频列表 | GET | Cookie | — |
| 历史/稍后再看 | `x-v2-history-toview-add` | 视频添加稍后再看 | POST | Cookie | aid*, bvid*, csrf* |
| 历史/稍后再看 | `x-v2-history-toview-clear` | 清空稍后再看视频列表 | POST | Cookie | csrf* |
| 历史/稍后再看 | `x-v2-history-toview-del` | 删除稍后再看视频 | POST | Cookie | viewed*, aid*, csrf* |
| 历史/稍后再看 | `x-web-interface-history-cursor` | ~~获取历史记录列表_web端~~（失效） | GET | Cookie | max*, business*, view_at*, type*, ps* |
| 图文 | `x-polymer-web-dynamic-v1-opus-detail` | 获取图文详细信息 | GET | Cookie | id*, timezone_offset*, features* |
| 图文 | `x-polymer-web-dynamic-v1-opus-feed-space` | 获取用户空间图文 | GET | WBI | host_mid*, page*, offset*, type*, web_location*, w_rid*, wts* |
| 大会员 | `pgc-activity-score-task-sign` | 大积分签到 | POST | Cookie | access_key*, csrf* |
| 大会员 | `x-vip-point-homepage-combine` | 大积分中心信息 | GET | Cookie | access_key* |
| 大会员 | `x-vip-point-list` | 大积分改变记录 | GET | Cookie | access_key*, change_type*, pn*, ps* |
| 大会员 | `x-vip-privilege-my` | 卡券状态查询 | GET | Cookie | — |
| 大会员 | `x-vip-web-vip-center-combine` | 大会员中心信息 | GET | Cookie | access_key*, platform*, mobi_app*, build* |
| 客户端信息 | `client-v1-ip-getinfonew` | 查询任意 IP 地址的归属地 | GET | 无 | ip* |
| 客户端信息 | `ip-service-v1-ip-service-get-ip-addr` | 查询任意 IP 地址的归属地 | GET | 无 | ip* |
| 客户端信息 | `x-web-interface-zone` | 根据请求IP确定属地 | GET | 无 | — |
| 客户端信息 | `xlive-web-room-v1-index-getipinfo` | 根据请求IP确定属地 | GET | 无 | — |
| 小黑屋/风纪 | `x-credit-blocked-info` | 表2：已知的违规类型代码 | GET | 无 | id* |
| 小黑屋/风纪 | `x-credit-blocked-list` | 表2：已知的违规类型代码 | GET | 无 | btype*, otype*, pn* |
| 小黑屋/风纪 | `x-credit-jury-apply` | 申请加入风纪委员会 | POST | Cookie | access_key*, csrf* |
| 小黑屋/风纪 | `x-credit-jury-case-opinion` | 投票选项码总览 | GET | 无 | cid*, ps*, pn* |
| 小黑屋/风纪 | `x-credit-jury-caseinfo` | 投票选项码总览 | GET | 无 | cid* |
| 小黑屋/风纪 | `x-credit-jury-caselist` | 投票选项码总览 | GET | Cookie | access_key*, pn*, ps* |
| 小黑屋/风纪 | `x-credit-jury-caseobtain` | 拉取新案件 | POST | Cookie | access_key*, csrf* |
| 小黑屋/风纪 | `x-credit-jury-jury` | 基本数据(旧API) | GET | Cookie | term_id |
| 小黑屋/风纪 | `x-credit-jury-jurycase` | 投票选项码总览 | GET | Cookie | access_key*, cid* |
| 小黑屋/风纪 | `x-credit-jury-kpi` | 统计信息(旧API) | GET | Cookie | access_key* |
| 小黑屋/风纪 | `x-credit-jury-vote` | 进行仲裁投票 | POST | Cookie | cid*, vote*, content*, likes*, hates*, attr*, apply_type*, origin_reason*, apply_reason*, csrf* |
| 小黑屋/风纪 | `x-credit-v2-jury-apply` | 申请加入风纪委员会 | POST | Cookie | csrf* |
| 小黑屋/风纪 | `x-credit-v2-jury-case-info` | 投票选项码总览 | GET | Cookie | access_key*, case_id* |
| 小黑屋/风纪 | `x-credit-v2-jury-case-list` | 投票选项码总览 | GET | Cookie | pn*, ps* |
| 小黑屋/风纪 | `x-credit-v2-jury-case-next` | 拉取新案件 | GET | Cookie | Cookie* |
| 小黑屋/风纪 | `x-credit-v2-jury-case-opinion` | 投票选项码总览 | GET | Cookie | Cookie* |
| 小黑屋/风纪 | `x-credit-v2-jury-jury` | 基本数据 | GET | Cookie | access_key* |
| 小黑屋/风纪 | `x-credit-v2-jury-kpi` | 统计信息 | GET | Cookie | term_id |
| 小黑屋/风纪 | `x-credit-v2-jury-requirement` | 检查申请风纪委员会资格 | GET | Cookie | access_key* |
| 小黑屋/风纪 | `x-credit-v2-jury-vote` | 进行仲裁投票 | POST | Cookie | case_id*, vote*, insiders*, content*, anonymous*, csrf* |
| 广播 | `x-web-interface-broadcast-servers` | 获取广播服务器地址 | GET | 无 | platform* |
| 弹幕 | `x-dm-adv-buy` | 购买高级弹幕发送权限 | POST | Cookie | access_key*, mode*, cid*, csrf* |
| 弹幕 | `x-dm-adv-state` | 检测高级弹幕发送权限 | GET | Cookie | access_key*, mode*, cid* |
| 弹幕 | `x-dm-recall` | 撤回弹幕 | POST | Cookie | access_key*, dmid*, cid*, csrf* |
| 弹幕 | `x-dm-report-add` | 举报弹幕 | POST | Cookie | access_key*, cid*, dmid*, reason*, content*, csrf* |
| 弹幕 | `x-v1-dm-list-so` | 获取实时弹幕1 | GET | 无 | oid* |
| 弹幕 | `x-v2-dm-ajax` | 获取弹幕快照 | GET | 无 | aid* |
| 弹幕 | `x-v2-dm-buzzword-detail` | 查询名词解释详情 | GET | 无 | id* |
| 弹幕 | `x-v2-dm-buzzword-list` | 拉取名词解释列表 | GET | 无 | type_id*, pn*, ps* |
| 弹幕 | `x-v2-dm-command-grade-post` | 发送打分弹幕 | POST | Cookie | aid*, cid*, progress*, grade_id*, grade_score, polaris_app_id*, polaris_platfrom*, spmid*, from_spmid*, csrf* |
| 弹幕 | `x-v2-dm-command-post` | 发送互动弹幕 | POST | Cookie | access_key*, type*, aid*, cid*, progress*, plat*, data*, dmid*, csrf* |
| 弹幕 | `x-v2-dm-edit-pool` | 修改字幕池 | POST | Cookie | access_key*, type*, oid*, dmids*, pool*, csrf* |
| 弹幕 | `x-v2-dm-edit-state` | 保护&删除弹幕 | POST | Cookie | access_key*, type*, oid*, dmids*, state*, csrf* |
| 弹幕 | `x-v2-dm-history` | 获取历史弹幕xml接口 | GET | Cookie | type*, oid*, date* |
| 弹幕 | `x-v2-dm-history-index` | 查询历史弹幕日期 | GET | Cookie | type*, oid*, month* |
| 弹幕 | `x-v2-dm-list-seg-so` | 获取实时弹幕 | GET | Cookie | type*, oid*, pid*, segment_index*, pull_mode*, ps*, pe* |
| 弹幕 | `x-v2-dm-post` | 发送视频弹幕 | POST | Cookie；WBI | web_location*, csrf*, w_rid*, wts* |
| 弹幕 | `x-v2-dm-thumbup-add` | 点赞弹幕 | POST | Cookie | access_key*, dmid*, oid*, op*, platform*, csrf* |
| 弹幕 | `x-v2-dm-thumbup-stats` | 查询指定dmid的点赞数 | GET | 无 | oid*, ids* |
| 弹幕 | `x-v2-dm-wbi-web-seg-so` | 获取实时弹幕 | GET | Cookie | type*, oid*, pid*, segment_index*, pull_mode*, ps*, pe* |
| 弹幕 | `x-v2-dm-web-config` | 修改弹幕个人配置（web端） | POST | Cookie | access_key*, dm_switch*, blockscroll*, blocktop*, blockbottom*, blockcolor*, blockspecial*, ai_switch*, ai_level*, preventshade*, dmask*, opacity*, dmarea*, speedplus*, fontsize*, screensync*, speedsync*, fontfamily*, bold*, fontborder*, drawType*, ts*, csrf* |
| 弹幕 | `x-v2-dm-web-history-seg-so` | 获取历史弹幕protobuf接口 | GET | Cookie | type*, oid*, date* |
| 弹幕 | `x-v2-dm-web-seg-so` | 获取实时弹幕 | GET | Cookie | type*, oid*, pid*, segment_index*, pull_mode*, ps*, pe* |
| 弹幕 | `x-v2-dm-web-view` | 获取弹幕个人配置与互动弹幕及BAS（代码）弹幕专包（web端） | GET | Cookie | type*, oid*, pid* |
| 搜索 | `x-web-interface-wbi-search-all-v2` | 综合搜索（web端） | GET | Cookie；WBI | keyword* |
| 搜索 | `x-web-interface-wbi-search-default` | 获取默认搜索内容（web端） | GET | WBI | — |
| 搜索 | `x-web-interface-wbi-search-square` | 获取热搜列表 | GET | 无 | limit*, platform* |
| 搜索 | `x-web-interface-wbi-search-type` | 分类搜索（web端） | GET | Cookie；WBI | search_type*, keyword*, order*, order_sort*, user_type*, duration*, tids*, category_id*, page* |
| 收藏夹 | `x-v3-fav-folder-add` | 新建收藏夹 | POST | Cookie | title*, intro*, privacy*, cover*, csrf* |
| 收藏夹 | `x-v3-fav-folder-collected-list` | 查询用户收藏的视频收藏夹 | GET | 无 | ps*, pn*, up_mid*, platform* |
| 收藏夹 | `x-v3-fav-folder-created-list-all` | 获取指定用户创建的所有收藏夹信息 | GET | Cookie | up_mid*, type*, rid*, web_location* |
| 收藏夹 | `x-v3-fav-folder-del` | 删除收藏夹 | POST | Cookie | media_ids*, csrf* |
| 收藏夹 | `x-v3-fav-folder-edit` | 修改收藏夹 | POST | Cookie | media_id*, title*, intro*, privacy*, cover*, csrf* |
| 收藏夹 | `x-v3-fav-folder-info` | 获取收藏夹元数据 | GET | Cookie | media_id* |
| 收藏夹 | `x-v3-fav-resource-batch-del` | 批量删除内容 | POST | Cookie | resources, media_id*, platform*, csrf* |
| 收藏夹 | `x-v3-fav-resource-clean` | 清空所有失效内容 | POST | Cookie | media_id*, csrf* |
| 收藏夹 | `x-v3-fav-resource-copy` | 批量复制内容 | POST | Cookie | src_media_id*, tar_media_id*, mid*, resources*, platform*, csrf* |
| 收藏夹 | `x-v3-fav-resource-ids` | 获取收藏夹全部内容id | GET | Cookie | media_id*, platform* |
| 收藏夹 | `x-v3-fav-resource-infos` | 批量获取指定收藏id的内容 | GET | 无 | resources*, platform* |
| 收藏夹 | `x-v3-fav-resource-list` | 获取收藏夹内容明细列表 | GET | Cookie | media_id*, tid*, keyword*, order*, type*, ps*, pn*, platform* |
| 收藏夹 | `x-v3-fav-resource-move` | 批量移动内容 | POST | Cookie | src_media_id*, tar_media_id*, mid*, resources*, platform*, csrf* |
| 杂项 | `bapis-bilibili-api-ticket-v1-ticket-genwebticket` | 接口 | POST | Cookie；WBI | key_id*, hexsign*, context[ts]*, csrf* |
| 杂项 | `share-click` | 任意短链 | POST | 无 | buvid*, build*, platform*, share_channel*, share_mode*, share_id*, share_origin*, oid* |
| 杂项 | `x-click-interface-click-now` | 获取当前时间戳 | GET | 无 | — |
| 杂项 | `x-frontend-finger-spi` | 接口获取 buvid3 / buvid4 | GET | 无 | — |
| 杂项 | `x-gaia-vgate-v1-register` | 从 v_voucher 申请 captcha | POST | Cookie | csrf*, v_voucher* |
| 杂项 | `x-gaia-vgate-v1-validate` | 从 v_voucher 申请 captcha | POST | Cookie | csrf*, challenge*, token*, validate*, seccode* |
| 杂项 | `x-report-click-now` | 获取当前时间戳 | GET | 无 | — |
| 杂项 | `x-share-click` | 任意短链 | POST | 无 | buvid*, build*, platform*, share_channel*, share_mode*, share_id*, share_origin*, oid* |
| 杂项 | `x-web-frontend-getbuvid` | 仅获取 buvid3 | GET | 无 | — |
| 杂项 | `x-web-frontend-mathjax-tex` | LaTeX | GET | 无 | formula* |
| 杂项 | `xlive-open-interface-v1-rtc-gettimestamp` | 获取适用于 RTC 的时间戳 | GET | 无 | — |
| 榜单 | `x-web-interface-dynamic-region` | 获取分区最新视频列表 | GET | 无 | pn*, ps*, rid* |
| 榜单 | `x-web-interface-dynamic-tag` | 获取分区标签近期互动列表 | GET | 无 | ps*, pn*, rid*, tag_id* |
| 榜单 | `x-web-interface-newlist` | 获取分区近期投稿列表 | GET | 无 | ps*, pn*, rid*, type* |
| 榜单 | `x-web-interface-newlist-rank` | 获取分区近期投稿列表 (带排序) | GET | 无 | main_ver*, search_type*, view_type*, copy_right*, new_web_tag*, order*, cate_id*, page*, pagesize*, time_from*, time_to* |
| 榜单 | `x-web-interface-popular` | 获取当前热门视频列表 | GET | Cookie | pn*, ps* |
| 榜单 | `x-web-interface-popular-precious` | 获取入站必刷视频 | GET | 无 | — |
| 榜单 | `x-web-interface-popular-series-list` | 每周必看全部列表 | GET | 无 | — |
| 榜单 | `x-web-interface-popular-series-one` | 每周必看选期详细信息 | GET | 无 | number* |
| 榜单 | `x-web-interface-ranking-v2` | 获取分区视频排行榜列表 | GET | WBI | rid*, type*, web_location*, w_rid*, wts* |
| 活动 | `x-activity-page-list` | 获取活动列表 | GET | 无 | plat*, mold*, http*, pn*, ps* |
| 活动 | `x-activity-subject-info` | 主题信息 | GET | 无 | sid*, bvid* |
| 用户 | `account-v1-user-cards` | 多用户详细信息2 | GET | Cookie | uids* |
| 用户 | `audio-music-service-web-song-upper` | 查询用户投稿音频明细 | GET | 无 | mid*, pn*, ps*, order* |
| 用户 | `link-draw-v1-doc-doc-list` | 查询用户投稿相簿明细 | GET | 无 | uid*, page_num*, page_size*, biz* |
| 用户 | `link-draw-v1-doc-upload-count` | 相簿投稿数 | GET | 无 | uid* |
| 用户 | `pugv-app-web-season-page` | 查询用户发布的课程列表 | GET | 无 | mid*, pn*, ps* |
| 用户 | `web-generic-check-nickname` | ~~检查昵称（已失效）~~ | GET | 无 | nickName* |
| 用户 | `web-reg-tel` | 提交注册请求 | POST | 无 | cid*, tel*, code*, nickName*, pwd*, plat*, gourl* |
| 用户 | `x-article-up-lists` | 查询用户专栏文集明细 | GET | Cookie | mid, sort, jsonp, callback |
| 用户 | `x-dynamic-feed-draw-doc-list` | 查询用户投稿相簿明细 | GET | 无 | uid*, page_num*, page_size*, biz* |
| 用户 | `x-im-user-infos` | 多用户详细信息3 | GET | Cookie | uids* |
| 用户 | `x-polymer-pc-electron-v1-user-cards` | 多用户详细信息 | GET | Cookie | uids* |
| 用户 | `x-polymer-web-dynamic-v1-name-to-uid` | 动态 | GET | Cookie | names* |
| 用户 | `x-relation-stat` | 关系状态数 | GET | Cookie | access_key*, vmid* |
| 用户 | `x-space-acc-tags` | 个人TAG | GET | 无 | mid* |
| 用户 | `x-space-acc-tags-set` | 个人TAG | POST | Cookie | tags*, csrf* |
| 用户 | `x-space-album-index` | 查询用户投稿相簿预览 | GET | 无 | mid*, ps* |
| 用户 | `x-space-bangumi-follow-list` | 查询用户追番（追剧）明细 | GET | Cookie | vmid*, pn*, ps*, type* |
| 用户 | `x-space-coin-video` | 查询用户最近访问内容 | GET | Cookie | vmid* |
| 用户 | `x-space-lastplaygame` | 查询用户最近访问内容 | GET | Cookie | mid* |
| 用户 | `x-space-lastplaygame-v2` | 查询用户最近访问内容 | GET | Cookie | mid* |
| 用户 | `x-space-like-video` | 查询用户最近访问内容 | GET | Cookie | vmid* |
| 用户 | `x-space-masterpiece` | 代表作视频 | GET | 无 | vmid* |
| 用户 | `x-space-masterpiece-add` | 代表作视频 | POST | Cookie | aid*, bvid*, reason*, csrf* |
| 用户 | `x-space-masterpiece-cancel` | 代表作视频 | POST | Cookie | aid*, bvid*, csrf* |
| 用户 | `x-space-myinfo` | 登录用户空间详细信息 | GET | Cookie | — |
| 用户 | `x-space-navnum` | 用户导航栏状态数 | GET | 无 | mid*, web_location* |
| 用户 | `x-space-notice` | 空间公告 | GET | 无 | mid* |
| 用户 | `x-space-notice-set` | 空间公告 | POST | Cookie | notice*, csrf* |
| 用户 | `x-space-top-arc` | 置顶视频 | GET | 无 | vmid* |
| 用户 | `x-space-top-arc-cancel` | 置顶视频 | POST | Cookie | csrf* |
| 用户 | `x-space-top-arc-set` | 置顶视频 | POST | Cookie | aid*, bvid*, reason*, csrf* |
| 用户 | `x-space-upstat` | UP主状态数 | GET | Cookie | access_key*, mid* |
| 用户 | `x-space-wbi-acc-info` | 用户空间详细信息 | GET | Cookie；WBI | mid*, w_rid*, wts* |
| 用户 | `x-space-wbi-arc-search` | 查询用户投稿视频明细 | GET | WBI | mid*, order*, tid*, keyword*, pn*, ps* |
| 用户 | `x-space-wbi-article` | 查询用户投稿专栏明细 | GET | Cookie；WBI | mid, pn, ps, sort |
| 用户 | `x-v1-contract-add-contract` | 加入老粉计划 | POST | Cookie | aid, up_mid*, source, scene, platform, mobi_app, csrf* |
| 用户 | `x-v1-contract-add-message` | 老粉计划发送留言 | POST | Cookie | aid, up_mid*, source, scene, content*, csrf* |
| 用户 | `x-web-interface-card` | 用户名片信息 | GET | 无 | mid*, photo* |
| 用户 | `xlive-web-ucenter-user-medalwall` | 指定用户的所有粉丝勋章信息 | GET | Cookie | target_id* |
| 番剧影视 | `pgc-player-web-playurl` | 获取番剧视频流URL | GET | Cookie | avid*, bvid*, ep_id*, cid*, qn*, fnval*, fnver*, fourk*, session*, from_client*, drm_tech_type* |
| 番剧影视 | `pgc-review-user` | 剧集基本信息（mdid方式） | GET | Cookie | media_id* |
| 番剧影视 | `pgc-season-index-result` | 获取剧集索引 | GET | Cookie | season_type*, type*, page*, pagesize*, season_version*, spoken_language_type*, area*, is_finish*, copyright*, season_status*, season_month*, year*, release_date*, style_id*, producer_id*, order*, sort*, st* |
| 番剧影视 | `pgc-view-web-season` | 获取剧集明细（web端）（ssid/epid方式） | GET | 无 | season_id*, ep_id* |
| 番剧影视 | `pgc-web-follow-add` | 追番 | POST | Cookie | season_id*, csrf* |
| 番剧影视 | `pgc-web-follow-del` | 取消追番 | POST | Cookie | season_id*, csrf* |
| 番剧影视 | `pgc-web-season-section` | 根对象 -> `result`对象 -> `section`数组中的对象 -> `episodes`数组中的对象 -> `stat_for_unity`对象 | GET | Cookie | season_id* |
| 番剧影视 | `pgc-web-timeline` | 获取番剧或影视时间线 | GET | Cookie | types*, before*, after* |
| 登录/账号 | `api-oauth2-getkey` | 获取公钥&盐(APP端) | POST | 无 | appkey*, sign* |
| 登录/账号 | `login-act-getkey` | 获取公钥&盐(web端-旧版) | GET | 无 | captchaType*, username*, password*, keep*, key*, challenge*, validate*, seccode |
| 登录/账号 | `login-exit-v2` | 退出登录(web端) | POST | Cookie | biliCSRF*, gourl* |
| 登录/账号 | `passport-tv-login-qrcode-auth-code` | 申请二维码(TV端) | POST | 无 | appkey*, local_id*, ts*, sign*, mobi_app* |
| 登录/账号 | `passport-tv-login-qrcode-poll` | 扫码登录(TV端) | POST | 无 | appkey*, auth_code*, local_id*, ts*, sign* |
| 登录/账号 | `qrcode-getloginurl` | 申请二维码(web端-旧版) | GET | 无 | — |
| 登录/账号 | `web-captcha-combine` | 申请captcha验证码 (旧版) | GET | 无 | plat* |
| 登录/账号 | `web-generic-country-list` | 获取国际冠字码_web端 | GET | 无 | — |
| 登录/账号 | `web-login-v2` | 登录操作(web端-旧版) | POST | Cookie | captchaType*, username*, password*, keep*, key*, challenge*, validate*, seccode |
| 登录/账号 | `web-site-user-info` | 查询账号安全情况 | GET | Cookie | access_key* |
| 登录/账号 | `x-member-realname-apply-status` | 查询实名认证详细信息 | GET | Cookie | access_key* |
| 登录/账号 | `x-member-realname-status` | 查询账号实名认证状态 | GET | Cookie | access_key* |
| 登录/账号 | `x-member-web-account` | 获取我的信息 | GET | Cookie | access_key* |
| 登录/账号 | `x-member-web-coin-log` | 查询硬币变化情况 | GET | Cookie | access_key* |
| 登录/账号 | `x-member-web-exp-log` | 最近一周的经验记录 | GET | Cookie | jsonp*, web_location* |
| 登录/账号 | `x-member-web-exp-reward` | 查询每日奖励状态 | GET | Cookie | access_key* |
| 登录/账号 | `x-member-web-moral-log` | 最近一周的节操记录 | GET | Cookie | jsonp*, web_location* |
| 登录/账号 | `x-member-web-sign-update` | 修改个人签名 | POST | Cookie | access_key*, user_sign*, csrf* |
| 登录/账号 | `x-passport-login-captcha-source-main-web` | 申请captcha验证码 | GET | 无 | — |
| 登录/账号 | `x-passport-login-login-sms` | 使用短信验证码登录_app端 | POST | 无 | cid*, tel*, login_session_id*, code*, captcha_key* |
| 登录/账号 | `x-passport-login-sms-send` | 发送短信验证码_app端 | POST | 无 | cid*, tel*, login_session_id*, recaptcha_token*, gee_challenge*, gee_validate*, gee_seccode, channel*, buvid*, local_id*, statistics* |
| 登录/账号 | `x-passport-login-web-confirm-refresh` | Java | POST | Cookie | csrf*, refresh_token* |
| 登录/账号 | `x-passport-login-web-cookie-info` | 检查是否需要刷新 | GET | Cookie | csrf* |
| 登录/账号 | `x-passport-login-web-cookie-refresh` | Java | POST | Cookie | csrf*, refresh_csrf*, source*, refresh_token* |
| 登录/账号 | `x-passport-login-web-exchange-cookie` | 交换 Cookie | POST | 无 | source*, code* |
| 登录/账号 | `x-passport-login-web-key` | 获取公钥&盐(web端) | GET | 无 | — |
| 登录/账号 | `x-passport-login-web-login` | 登录操作(web端) | POST | Cookie | username*, password*, keep*, token*, challenge*, validate*, seccode, go_url*, source* |
| 登录/账号 | `x-passport-login-web-login-sms` | 使用短信验证码登录_web端 | POST | Cookie | cid*, tel*, code*, source*, captcha_key*, go_url*, keep* |
| 登录/账号 | `x-passport-login-web-qrcode-generate` | 申请二维码(web端) | GET | 无 | — |
| 登录/账号 | `x-passport-login-web-qrcode-poll` | 扫码登录(web端) | GET | Cookie | qrcode_key* |
| 登录/账号 | `x-passport-login-web-sms-send` | 发送短信验证码_web端 | POST | 无 | cid*, tel*, source*, token*, challenge*, validate*, seccode |
| 登录/账号 | `x-passport-tv-login-qrcode-auth-code` | 申请二维码(TV端) | POST | 无 | appkey*, local_id*, ts*, sign*, mobi_app* |
| 登录/账号 | `x-passport-tv-login-qrcode-poll` | 扫码登录(TV端) | POST | 无 | appkey*, auth_code*, local_id*, ts*, sign* |
| 登录/账号 | `x-safecenter-captcha-pre` | 获取 captcha | POST | 无 | source* |
| 登录/账号 | `x-safecenter-common-sms-send` | 发送验证码 | POST | 无 | tmp_code*, sms_type*, recaptcha_token*, gee_challenge*, gee_validate*, gee_seccode* |
| 登录/账号 | `x-safecenter-login-tel-verify` | 验证手机验证码 | POST | Cookie | tmp_code*, captcha_key*, type*, code*, request_id*, source* |
| 登录/账号 | `x-vip-web-user-info` | 查询大会员状态 | GET | Cookie | — |
| 登录/账号 | `x-web-interface-coin-today-exp` | 查询每日投币获得经验数 | GET | Cookie | — |
| 登录/账号 | `x-web-interface-nav` | 导航栏用户信息 | GET | Cookie | — |
| 登录/账号 | `x-web-interface-nav-stat` | 登录用户状态数（双端） | GET | Cookie | access_key* |
| 直播 | `banned-service-v1-silent-del-room-block-user` | 解除禁言 | POST | Cookie | roomid*, id*, csrf_token*, csrf*, visit_id* |
| 直播 | `gift-v1-master-getgifttypes` | 获取所有礼物列表 | GET | Cookie | — |
| 直播 | `live-user-v1-master-info` | 获取主播信息 | GET | 无 | uid* |
| 直播 | `live-user-v1-userinfo-get-anchor-in-room` | 获取直播间主播信息 | GET | 无 | roomid* |
| 直播 | `msg-send` | 发送直播弹幕 | POST | Cookie；WBI | w_rid*, wts* |
| 直播 | `room-v1-area-getlist` | 获取全部直播间分区列表 | GET | 无 | — |
| 直播 | `room-v1-room-get-info` | 获取直播间信息 | GET | 无 | room_id* |
| 直播 | `room-v1-room-get-status-info-by-uids` | 批量查询直播间状态 | GET | Cookie | uids[]* |
| 直播 | `room-v1-room-getroominfoold` | 获取用户对应的直播间状态 | GET | 无 | mid* |
| 直播 | `room-v1-room-playurl` | 根据真实直播间号获取直播视频流 | GET | 无 | cid*, platform*, quality*, qn* |
| 直播 | `room-v1-room-room-init` | 获取房间页初始化信息 | GET | 无 | id* |
| 直播 | `room-v1-room-startlive` | 开始直播 | POST | Cookie | room_id*, area_v2*, platform*, csrf*, csrf_token*, version*, build*, appkey*, sign* |
| 直播 | `room-v1-room-stoplive` | 关闭直播 | POST | Cookie | platform*, room_id*, csrf* |
| 直播 | `room-v1-room-update` | 更新直播间信息 | POST | Cookie | csrf*, csrf_token*, platform*, visit_id*, room_id*, title*, area\_id*, add\_tag*, del\_tag* |
| 直播 | `sign-getlastmonthsigndays` | 上月直播签到信息 | GET | Cookie | — |
| 直播 | `xlive-app-blink-v1-anchorvideo-anchorgetreplaylist` | 获取直播回放列表 | GET | Cookie | page*, page_size* |
| 直播 | `xlive-app-blink-v1-anchorvideo-anchorgetvideoslicelist` | 获取已发布片段的信息 | GET | Cookie | page*, page_size* |
| 直播 | `xlive-app-blink-v1-anchorvideo-anchorpublishvideoslice` | 投稿直播回放片段 | POST | Cookie | live_key*, start_ts*, end_ts*, av_title*, av_cover*, av_highlight*, with_subtitle*, with_danmaku*, with_reserve*, av_speed*, csrf* |
| 直播 | `xlive-app-blink-v1-anchorvideo-anchorvideodownload` | 请求整场直播回放下载链接 | POST | Cookie | record_id*, live_key*, csrf_token*, csrf* |
| 直播 | `xlive-app-blink-v1-anchorvideo-deleteslicedraft` | 删除某个回放剪辑草稿 | POST | Cookie | draft_id*, csrf_token*, csrf* |
| 直播 | `xlive-app-blink-v1-anchorvideo-getanchorvideokeyframe` | 获取某个时间的视频帧 | POST | Cookie | csrf* |
| 直播 | `xlive-app-blink-v1-anchorvideo-getanchorvideouidrecord` | 轮询回放状态 | POST | Cookie | records*, csrf_token*, csrf* |
| 直播 | `xlive-app-blink-v1-anchorvideo-getanchorvideouidrecordssubsect` | 获取回放的信息 | GET | Cookie | record_id* |
| 直播 | `xlive-app-blink-v1-anchorvideo-getdraftlist` | 获取回放剪辑草稿列表 | GET | Cookie | page*, page_size* |
| 直播 | `xlive-app-blink-v1-anchorvideo-getlivesessiondata` | 获取直播会话数据 | GET | Cookie | live_key*, start_tm*, end_tm*, web_location |
| 直播 | `xlive-app-blink-v1-anchorvideo-getslicestream` | 获取切片视频流 | GET | Cookie | live_key*, start_time*, end_time*, web_location* |
| 直播 | `xlive-app-blink-v1-anchorvideo-usergetmanualhighlightlist` | 获取用户高光列表 | GET | Cookie | live_key*, manual_type*, live_uid*, web_location* |
| 直播 | `xlive-app-blink-v1-anchorvideo-usermanualsavehighlight` | 手动保存高亮片段 | POST | Cookie | live_key*, start_ts*, end_ts*, live_uid*, csrf* |
| 直播 | `xlive-app-blink-v1-date-overview` | 获取直播表现 | GET | Cookie | — |
| 直播 | `xlive-app-blink-v1-index-updateroomnews` | 更新直播间公告 | POST | Cookie | room_id*, uid*, content*, csrf*, csrf_token |
| 直播 | `xlive-app-blink-v1-live-stoplivedata` | 获取直播场次的直播数据 | GET | Cookie | live_key* |
| 直播 | `xlive-app-blink-v1-liveversioninfo-gethomepageliveversion` | PC直播姬版本号获取 | GET | 无 | appkey*, sign*, system_version*, ts* |
| 直播 | `xlive-app-blink-v1-prelive-createroom` | 开通直播间 | POST | Cookie | platform*, visit_id, csrf*, csrf_token |
| 直播 | `xlive-app-blink-v1-prelive-updatepreliveinfo` | 预更新直播间信息 | POST | Cookie | csrf*, csrf_token*, platform*, mobi_app*, build*, cover*, title*, coverVertical*, liveDirectionType*, visit_id* |
| 直播 | `xlive-app-room-v1-dm-interaction-createvote` | 创建直播投票 | POST | Cookie | room_id*, duration*, question*, option_a*, option_b*, template_id*, live_key*, sub_session_key*, csrf_token*, csrf*, visit_id* |
| 直播 | `xlive-app-room-v1-dm-interaction-terminatevote` | 中断直播投票 | POST | Cookie | interaction_id*, room_id*, csrf_token*, csrf*, visit_id* |
| 直播 | `xlive-app-room-v1-dm-interaction-votehistory` | 查询投票历史 | GET | Cookie | room_id* |
| 直播 | `xlive-app-room-v1-dm-interaction-votepanel` | 查询投票信息 | GET | Cookie | room_id* |
| 直播 | `xlive-app-room-v2-guardtab-toplistnew` | 查询大航海成员 | GET | Cookie | roomid*, page*, ruid*, page_size*, typ* |
| 直播 | `xlive-app-ucenter-v1-user-getmymedals` | 获取自己持有的粉丝勋章信息 | GET | Cookie | page_size*, page* |
| 直播 | `xlive-app-ucenter-v2-card-user` | 查询用户在直播间的信息 | GET | 无 | uid*, ruid* |
| 直播 | `xlive-general-interface-v1-blindfirstwin-getinfo` | 获取盲盒概率 | GET | Cookie | gift_id |
| 直播 | `xlive-general-interface-v1-guard-guardactive` | 查询自己在某直播间观看时长 | GET | Cookie | platform*, ruid* |
| 直播 | `xlive-general-interface-v1-rank-getfansmembersrank` | 查询粉丝团成员 | GET | Cookie | page*, ruid*, page_size*, rank_type*, ts* |
| 直播 | `xlive-general-interface-v1-rank-getonlinegoldrank` | 查询直播间贡献榜 | GET | 无 | roomId*, page*, pageSize*, ruid* |
| 直播 | `xlive-lottery-interface-v1-lottery-getlotteryinfoweb` | 获取指定直播间的红包信息 | GET | Cookie | roomid* |
| 直播 | `xlive-revenue-v1-giftstream-getreceivedgiftstreamnextlist` | 获取流水 | GET | Cookie | limit*, coin_type*, begin_time*, uname*, last_id*, gift_id |
| 直播 | `xlive-web-interface-v1-webmain-getmorereclist` | 主页获取直播推荐 | GET | 无 | platform*, web_location* |
| 直播 | `xlive-web-room-v1-dm-ajaxsetconfig` | 设置弹幕样式 | POST | Cookie | csrf*, csrf\_token*, room\_id*, color*, mode* |
| 直播 | `xlive-web-room-v1-dm-getdmconfigbygroup` | 获取当前用户对应直播间可发弹幕配置 | GET | Cookie；WBI | room_id*, web_location*, w_rid*, wts* |
| 直播 | `xlive-web-room-v1-dm-gethistory` | 获取直播间最近历史弹幕 | GET | 无 | roomid* |
| 直播 | `xlive-web-room-v1-fansmedal-wear` | 佩戴勋章 | POST | Cookie | medal_id*, csrf*, csrf_token* |
| 直播 | `xlive-web-room-v1-giftpanel-roomgiftlist` | 获取直播间内礼物 | GET | Cookie | platform*, room_id*, area_parent_id*, area_id* |
| 直播 | `xlive-web-room-v1-index-getdanmuinfo` | 获取信息流认证秘钥 | GET | Cookie；WBI | id*, type*, web_location*, w_rid*, wts* |
| 直播 | `xlive-web-room-v1-index-getroombaseinfo` | 获取直播间基本信息 | GET | 无 | req_biz*, room_ids* |
| 直播 | `xlive-web-room-v1-videoservice-deleteslicedraft` | 删除为某个主播剪辑的草稿 | POST | Cookie | csrf* |
| 直播 | `xlive-web-room-v1-videoservice-getanchorvideokeyframe` | 获取某个时间的视频帧 | POST | Cookie | csrf* |
| 直播 | `xlive-web-room-v1-videoservice-getdraftlist` | 获取你为某位主播剪辑的草稿 | GET | Cookie | live_uid*, page*, page_size*, web_location* |
| 直播 | `xlive-web-room-v1-videoservice-getotherslicelist` | 获取某位主播的回放列表 | GET | Cookie | live_uid*, time_range*, page*, page_size*, web_location* |
| 直播 | `xlive-web-room-v1-videoservice-getpublishedlist` | 获取你为某位主播剪辑的已发布片段 | GET | Cookie | live_uid*, page*, page_size*, web_location* |
| 直播 | `xlive-web-room-v1-videoservice-getuserlivesessiondata` | 获取某位主播的直播会话数据 | GET | Cookie | live_key*, start_tm*, end_tm*, live_uid*, web_location |
| 直播 | `xlive-web-room-v1-videoservice-getuserslicestream` | 获取某位主播的切片视频流 | GET | Cookie | live_key*, start_time*, end_time*, live_uid*, web_location* |
| 直播 | `xlive-web-room-v1-videoservice-usergetmanualhighlightlist` | 获取用户高光列表 | GET | Cookie | live_key*, manual_type*, live_uid*, web_location* |
| 直播 | `xlive-web-room-v1-videoservice-usermanualsavehighlight` | 手动保存高亮片段 | POST | Cookie | live_key*, start_ts*, end_ts*, live_uid*, csrf* |
| 直播 | `xlive-web-room-v1-videoservice-userpublishothervideoslice` | 给某位主播投稿直播回放片段 | POST | Cookie | live_uid* |
| 直播 | `xlive-web-room-v2-index-getroomplayinfo` | 获取直播间信息 | GET | Cookie | room_id*, protocol*, format*, codec*, qn, platform, ptype, dolby, panorama, only_audio* |
| 直播 | `xlive-web-ucenter-user-following` | 用户关注的所有UP的直播情况 | GET | Cookie | page*, page_size*, ignoreRecord, hit_ab |
| 直播 | `xlive-web-ucenter-v1-banned-addsilentuser` | 禁言观众 | POST | Cookie | room_id*, tuid*, msg*, mobile_app*, hour*, csrf_token*, csrf*, visit_id* |
| 直播 | `xlive-web-ucenter-v1-banned-getsilentuserlist` | 查询直播间禁言列表 | POST | Cookie | room_id*, ps*, csrf_token*, csrf*, visit_id* |
| 直播 | `xlive-web-ucenter-v1-sign-dosign` | ~~直播签到（已下线）~~ | GET | Cookie | — |
| 直播 | `xlive-web-ucenter-v1-sign-webgetsigninfo` | 本月直播签到信息 | GET | Cookie | — |
| 直播 | `xlive-web-ucenter-v1-xfetter-getweblist` | 用户关注的所有UP且正在直播的列表（PC端） | GET | Cookie | hit_ab* |
| 直播 | `xlive-web-ucenter-v2-emoticon-getemoticons` | 获取直播间的表情包 | GET | Cookie | platform*, room_id* |
| 相簿 | `link-draw-v1-doc-detail` | 获取相簿详细信息 | GET | Cookie | doc_id* |
| 相簿 | `link-draw-v1-doc-others` | 获取指定用户的相簿列表 | GET | Cookie | biz*, poster_uid*, page_num*, page_size* |
| 相簿 | `link-draw-v2-doc-drawer` | 获取画友推荐作者 | GET | 无 | num* |
| 相簿 | `link-draw-v2-doc-index` | 获取画友首页列表 | GET | Cookie | type*, page_num*, page_size* |
| 相簿 | `link-draw-v2-doc-list` | 获取画友列表 | GET | Cookie | category*, type*, page_num*, page_size* |
| 相簿 | `link-draw-v2-photo-index` | 获取摄影首页列表 | GET | Cookie | type*, page_num*, page_size* |
| 相簿 | `link-draw-v2-photo-list` | 获取摄影列表 | GET | Cookie | category*, type*, page_num*, page_size* |
| 相簿 | `link-draw-v2-photo-uper` | 获取摄影推荐作者 | GET | 无 | num* |
| 相簿 | `link-draw-v2-vote-operate` | ~~点赞相簿~~ | POST | Cookie | doc_id*, type*, csrf_token* |
| 相簿 | `photo-activity-v2-activity-list` | 获取相簿热门活动列表 | GET | 无 | type*, biz*, page_num*, page_size* |
| 相簿 | `user-plus-v1-fav-add` | ~~收藏相簿~~ | POST | Cookie | fav_id*, biz_type*, csrf_token* |
| 相簿 | `user-plus-v1-fav-delete` | 取消收藏相簿 | POST | Cookie | fav_id*, biz_type*, csrf_token* |
| 笔记 | `x-note-add` | 保存视频笔记 | POST | Cookie | oid*, oid_type*, note_id*, title*, summary*, content*, tags*, cls*, from*, cont_len*, platform*, publish*, auto_comment*, csrf* |
| 笔记 | `x-note-del` | 删除视频笔记 | POST | Cookie | oid*, note_id*, csrf* |
| 笔记 | `x-note-info` | 查询私有笔记内容 | GET | Cookie | oid*, oid_type*, note_id* |
| 笔记 | `x-note-is-forbid` | 查询该稿件是否禁止笔记 | GET | 无 | aid* |
| 笔记 | `x-note-list` | 查询用户私有笔记 | GET | Cookie | ps*, pn*, csrf* |
| 笔记 | `x-note-list-archive` | 查询稿件私有笔记 | GET | Cookie | oid*, oid_type*, csrf* |
| 笔记 | `x-note-publish-info` | 查询公开笔记内容 | GET | 无 | cvid* |
| 笔记 | `x-note-publish-list-archive` | 查询稿件公开笔记 | GET | 无 | oid*, oid_type*, ps*, pn* |
| 笔记 | `x-note-publish-list-user` | 查询用户公开笔记 | GET | Cookie | ps*, pn*, csrf* |
| 网页组件 | `x-web-interface-online` | 获取分区当日投稿稿件数 | GET | 无 | — |
| 网页组件 | `x-web-show-page-header` | 获取首页头图 | GET | 无 | resource_id* |
| 网页组件 | `x-web-show-region-banner` | 获取各分区的轮播图_web端 | GET | WBI | — |
| 表情 | `x-emote-package` | 获取指定的表情包明细 | GET | 无 | business*, ids* |
| 表情 | `x-emote-package-add` | 添加表情包 | POST | Cookie | package_id*, business*, csrf* |
| 表情 | `x-emote-package-remove` | 移除表情包 | POST | Cookie | package_id*, business*, csrf* |
| 表情 | `x-emote-setting-panel` | 获取所有表情包列表 | GET | Cookie | business* |
| 表情 | `x-emote-user-panel-web` | 获取我的表情列表 | GET | Cookie | business* |
| 装扮 | `x-garb-skin-color-list` | 获取主题色基本信息2 | GET | Cookie | mobi_app*, build* |
| 装扮 | `x-garb-v2-mall-home-search` | 装扮/收藏集搜索API | GET | 无 | key_word*, ps*, pn* |
| 装扮 | `x-garb-v2-mall-partition-item-list` | 主题装扮列表API | GET | 无 | csrf*, group_id*, location*, part_id*, pn*, ps*, sort_type*, user_info* |
| 装扮 | `x-garb-v2-mall-suit-detail` | 主题装扮信息API | GET | 无 | buvid*, csrf*, from*, from_id*, item_id*, part* |
| 装扮 | `x-vas-dlc-act-act-list` | 收藏集列表API | GET | 无 | csrf*, scene*, site* |
| 装扮 | `x-vas-dlc-act-lottery-home-detail` | 收藏集信息API | GET | 无 | act_id*, lottery_id* |
| 视频 | `archive-stat-stat` | 视频状态数（仅avid） | GET | 无 | aid* |
| 视频 | `medialist-gateway-coll-resource-deal` | 收藏视频（双端） | POST | Cookie | access_key*, rid*, type*, add_media_ids*, del_media_ids*, csrf* |
| 视频 | `pvideo` | 获取视频快照（web端）（用于封面预览） | GET | 无 | aid* |
| 视频 | `x-click-interface-click-web-h5` | 开始观看视频 (web端) | POST | Cookie；WBI | w_aid*, w_part*, w_ftime*, w_stime*, w_type*, web_location*, w_rid*, wts* |
| 视频 | `x-click-interface-web-heartbeat` | 上报视频播放心跳（web端） | POST | Cookie | w_start_ts*, w_mid*, w_aid*, w_dt*, w_realtime*, w_playedtime*, w_real_played_time*, w_video_duration*, w_last_play_progress_time*, web_location*, w_rid*, wts* |
| 视频 | `x-player-online-total` | 获取视频在线人数_web端 | GET | 无 | aid*, bvid*, cid* |
| 视频 | `x-player-pagelist` | 查询视频分P列表 (avid/bvid转cid) | GET | 无 | aid*, bvid* |
| 视频 | `x-player-v2` | web 播放器信息 | GET | WBI | aid*, bvid*, cid*, season_id*, ep_id*, w_rid*, wts* |
| 视频 | `x-player-videoshot` | 获取视频快照（web端） | GET | 无 | aid*, bvid*, cid*, index* |
| 视频 | `x-player-wbi-playurl` | 获取视频流地址_web端 | GET | Cookie；WBI | avid*, bvid*, cid*, gaia_source*, isGaiaAvoided*, qn*, fnval*, fnver*, fourk*, session*, otype*, type*, platform*, high_quality*, try_look*, cur_language* |
| 视频 | `x-player-wbi-v2` | web 播放器信息 | GET | WBI | aid*, bvid*, cid*, season_id*, ep_id*, w_rid*, wts* |
| 视频 | `x-polymer-space-seasons-archives-list` | 获取视频合集信息 | GET | WBI | mid*, season_id*, sort_reverse, page_num, page_size, gaia_vtoken, web_location, w_rid, wts |
| 视频 | `x-polymer-web-space-home-seasons-series` | 只获取系列视频 | GET | WBI | mid*, page_num*, page_size*, gaia_vtoken, w_rid*, wts* |
| 视频 | `x-polymer-web-space-seasons-archives-list` | 获取视频合集信息 | GET | WBI | mid*, season_id*, sort_reverse, page_num, page_size, gaia_vtoken, web_location, w_rid, wts |
| 视频 | `x-polymer-web-space-seasons-series-list` | 获取系列和合集视频 | GET | WBI | mid*, page_num*, page_size*, w_rid, wts, web_location |
| 视频 | `x-series-archives` | 获取指定系列视频 | GET | 无 | mid*, series_id*, only_normal, sort, pn, ps, current_mid |
| 视频 | `x-series-recarchivesbykeywords` | 根据关键词查找视频 | GET | 无 | mid*, keywords*, ps*, pn*, orderby*, series_id* |
| 视频 | `x-series-series` | 查询指定系列 | GET | 无 | series_id* |
| 视频 | `x-series-series-addarchives` | 添加稿件至视频列表 | POST | Cookie | — |
| 视频 | `x-series-series-createandaddarchives` | 创建视频列表 | POST | Cookie | csrf* |
| 视频 | `x-series-series-delarchives` | 删除视频列表中的稿件 | POST | Cookie | csrf* |
| 视频 | `x-series-series-delete` | 删除视频列表 | POST | Cookie | csrf*, mid*, series_id*, aids* |
| 视频 | `x-series-series-update` | 编辑视频列表信息 | POST | Cookie | csrf* |
| 视频 | `x-stein-edgeinfo-v2` | 获取互动视频模块详细信息 | GET | Cookie | aid*, bvid*, graph_version*, edge_id* |
| 视频 | `x-v2-fav-video-favoured` | 判断视频是否被收藏（双端） | GET | Cookie | access_key*, aid* |
| 视频 | `x-v2-history-report` | 上报观看进度（双端） | POST | Cookie | access_key*, aid*, cid*, progress*, platform*, csrf* |
| 视频 | `x-v3-fav-resource-deal` | 收藏视频（Web端） | POST | Cookie | rid*, type*, add_media_ids*, del_media_ids*, csrf*, platform*, eab_x*, ramval*, ga*, gaia_source* |
| 视频 | `x-web-interface-appeal-v2-submit` | 投诉稿件 | POST | Cookie | csrf*, aid*, tid*, desc*, attach*, buid*, Buid* |
| 视频 | `x-web-interface-archive-appeal-tags` | 获取投诉类型 | GET | 无 | code, message, ttl, data |
| 视频 | `x-web-interface-archive-coins` | 判断视频是否被投币（双端） | GET | Cookie | access_key*, aid*, bvid* |
| 视频 | `x-web-interface-archive-desc` | 获取视频简介 | GET | 无 | aid*, bvid* |
| 视频 | `x-web-interface-archive-has-like` | 判断视频近期是否被点赞（双端） | GET | Cookie | access_key*, aid*, bvid* |
| 视频 | `x-web-interface-archive-like` | 点赞视频（web端） | POST | Cookie | aid*, bvid*, like*, csrf* |
| 视频 | `x-web-interface-archive-like-triple` | 一键三连视频（web端） | POST | Cookie | aid*, bvid*, csrf* |
| 视频 | `x-web-interface-archive-related` | 获取单视频推荐列表（web端） | GET | 无 | aid*, bvid* |
| 视频 | `x-web-interface-archive-stat` | ~~视频状态数（bvid/avid）~~（失效） | GET | 无 | aid*, bvid* |
| 视频 | `x-web-interface-coin-add` | 投币视频（web端） | POST | Cookie | aid*, bvid*, multiply*, select_like*, csrf* |
| 视频 | `x-web-interface-share-add` | 分享视频 （Web端） | POST | Cookie | aid*, bvid*, csrf*, eab_x*, ramval*, source*, ga* |
| 视频 | `x-web-interface-view` | 获取视频详细信息(web端) | GET | Cookie | aid*, bvid* |
| 视频 | `x-web-interface-view-conclusion-get` | 获取AI总结内容 | GET | Cookie；WBI | aid*, bvid*, cid*, up_mid, w_rid*, wts* |
| 视频 | `x-web-interface-view-conclusion-set` | 点赞&点踩摘要 | POST | Cookie；WBI | w_rid*, wts* |
| 视频 | `x-web-interface-view-detail` | 获取视频超详细信息(web端) | GET | Cookie；WBI | aid*, bvid*, need_elec* |
| 视频 | `x-web-interface-wbi-index-top-feed-rcmd` | 获取首页视频推荐列表（web端） | GET | Cookie | fresh_type*, ps*, fresh_idx*, fresh_idx_1h*, brush*, fetch_row*, web_location*, y_num*, last_y_num*, feed_version*, homepage_ver*, screen*, seo_info*, last_showlist*, uniq_id*, w_rid*, wts* |
| 视频 | `x-web-interface-wbi-view` | 获取视频详细信息(web端) | GET | Cookie | aid*, bvid* |
| 视频 | `x-web-interface-wbi-view-detail` | 获取视频超详细信息(web端) | GET | Cookie；WBI | aid*, bvid*, need_elec* |
| 评论 | `x-v2-reply` | 获取评论区明细_翻页加载 | GET | Cookie | access_key*, type*, oid*, sort*, nohot*, ps*, pn* |
| 评论 | `x-v2-reply-action` | 点赞评论 | POST | Cookie | access_key*, type*, oid*, rpid*, action*, csrf* |
| 评论 | `x-v2-reply-add` | 发表评论 | POST | Cookie | access_key*, type*, oid*, root*, parent*, message*, plat*, csrf* |
| 评论 | `x-v2-reply-count` | 获取评论区评论总数 | GET | 无 | type*, oid* |
| 评论 | `x-v2-reply-del` | 删除评论 | POST | Cookie | access_key*, type*, oid*, rpid*, csrf* |
| 评论 | `x-v2-reply-dialog-cursor` | 获取指定评论对话树 | GET | Cookie | access_key*, type*, oid*, root*, dialog*, size*, min_floor* |
| 评论 | `x-v2-reply-hate` | 点踩评论 | POST | Cookie | access_key*, type*, oid*, rpid*, action*, csrf* |
| 评论 | `x-v2-reply-hot` | 获取评论区热评 | GET | Cookie | access_key*, type*, oid*, root*, ps*, pn* |
| 评论 | `x-v2-reply-info` | 获取指定评论信息 | GET | 无 | type*, oid*, rpid* |
| 评论 | `x-v2-reply-reply` | 获取指定评论的回复 | GET | Cookie | access_key*, type*, oid*, root*, ps*, pn* |
| 评论 | `x-v2-reply-report` | 举报评论 | POST | Cookie | access_key*, type*, oid*, rpid*, reason*, content*, csrf* |
| 评论 | `x-v2-reply-top` | 置顶评论 | POST | Cookie | access_key*, type*, oid*, rpid*, action*, csrf* |
| 评论 | `x-v2-reply-wbi-main` | 获取评论区明细_懒加载 | GET | WBI | access_key*, type*, oid*, mode*, next*, pagination_str*, plat*, seek_rpid*, web_location* |
| 课程 | `pugv-player-web-playurl` | 获取课程视频流URL（web端） | GET | Cookie | avid*, ep_id*, cid*, qn*, fnver*, fnval*, fourk* |
| 课程 | `pugv-view-web-ep-list` | 获取课程分集列表 | GET | Cookie | season_id*, ps*, pn* |
| 课程 | `pugv-view-web-season` | 获取课程基本信息 | GET | Cookie | season_id*, ep_id* |
| 转正答题 | `x-answer-v4-base` | 拉取基础题 | GET | Cookie | — |
| 转正答题 | `x-answer-v4-base-check` | 提交基础题 | POST | Cookie | question_id*, ans_hash*, csrf* |
| 转正答题 | `x-answer-v4-captcha` | 提交自选题 | GET | Cookie | — |
| 转正答题 | `x-answer-v4-captcha-check` | 提交自选题 | POST | Cookie | types*, type*, bilibili_token*, bilibili_code*, geetest_challenge*, geetest_seccode, geetest_validate*, csrf* |
| 转正答题 | `x-answer-v4-extra` | 拉取附加题 | GET | Cookie | — |
| 转正答题 | `x-answer-v4-pro` | 拉取自选题 | GET | Cookie | — |
| 转正答题 | `x-answer-v4-pro-check` | 提交自选题 | POST | Cookie | question_id*, ans_hash*, csrf* |
| 转正答题 | `x-answer-v4-pro-type` | 查询自选题分类 | GET | Cookie | — |
| 转正答题 | `x-answer-v4-pro-type-check` | 提交自选题 | POST | Cookie | types*, csrf* |
| 转正答题 | `x-answer-v4-result` | 查询答题结果 | GET | 无 | hid* |
| 转正答题 | `x-answer-v4-status` | 查询答题状态 | GET | Cookie | — |
| 转正答题 | `x-answer-v4-submit` | 提交自选题 | POST | Cookie | csrf* |
| 音频 | `audio-music-service-c-url` | 获取音频流URL（可获取付费音频） | GET | Cookie | access_key*, songid*, quality*, privilege*, mid*, platform* |
| 音频 | `x-copyright-music-publicity-toplist-all-period` | 获取音频榜单每期列表 | GET | 无 | list_type*, csrf* |
| 音频 | `x-copyright-music-publicity-toplist-detail` | 查询音频榜单单期信息 | GET | 无 | list_id*, csrf* |
| 音频 | `x-copyright-music-publicity-toplist-music-list` | 获取音频榜单单期内容 | GET | 无 | list_id*, csrf* |
| 音频 | `x-copyright-music-publicity-toplist-subscribe-update` | 订阅或退订榜单 | POST | Cookie | state*, list_id*, csrf* |
