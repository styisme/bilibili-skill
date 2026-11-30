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
3. **PUT 分片**：`https://<endpoint>/<upos_uri>`，URL 参数 `partNumber`（从 1 起）、`uploadId`、`chunk`（从 0 起）、`chunks`（总片数）、`size`、`start`、`end`、`total`；header `Authorization: <auth>`。每片响应头 `ETag` 记录。
4. **结束上传**：同 URL，参数 `output=json`、`name`、`profile=ugcfx/bup`、`uploadId`、`bizid`；body 为 `{"parts":[{"eTag":...,"partNumber":...}],"fname":...,"profile":"ugcfx/bup","uploadId":...,"cid":biz_id}`。上游文档正文写 POST，curl 示例是 PUT——按 upos 惯例用 PUT。
5. **投递**：`POST x/vu/web/add/v3`，表单 `csrf` + `data`（JSON 字符串），字段见上游 `upload.md`：`title`、`copyright`、`tid`、`tag`、`desc`、`cover`、`videos[]`（含 `filename`=upos_uri、`title`、`cid`）。

实测（2026-11-29，Lv4 账号走完整条链路，Lv0 新号被 601 限流）：
- `--probe --yes` 只打第一段，确认 `endpoint/upos_uri/auth/biz_id/chunk_size` 是否齐全，不传字节。
- `preupload` 必须带 `buvid=<buvid3>`，不带容易被判异常；新号会回 `HTTP 406 + code 601 您上传视频过快`（带 `v_voucher`），等冷却后再说。
- 分片与结束上传的 `eTag` 取响应头、结束上传用 PUT 的假设，仅在 Lv4 账号实跑过一次纯图片探测，**真正的视频分片链路仍未验证**。

## 其他写接口

| 命令 | 接口 | 说明 |
|---|---|---|
| `creator-cover` | `x/vu/web/cover/up` | 表单 `csrf` + `cover`（**必须 data URI**：`data:image/jpeg;base64,...`），返回 `url`；比例建议 16:10。实测 Lv0 也能成功 |
| `creator-submit` | `x/vu/web/add/v3` | 原样投递官方 JSON |
| `creator-edit` | `x/vu/web/edit` | 编辑已有稿件，body 与 add 类似但需 `aid`/`cid` |
| `creator-del-article` | `x/web/article/delete` | `aid`(cvid) + `csrf`，不可恢复 |
| `creator-del-dynamic` | `api.bilibili.com/x/dynamic/feed/operate/remove` | `dyn_id` + `csrf`，不可恢复 |
| `creator-post` | 任意 | 透传写接口，自动补 `csrf`，支持 `--json @file`；URL 回显里 csrf 已打码 |

## 写入实测结论（2026-11-29）

在 Lv4 账号上把合集写入链路完整跑通并清理干净：

1. `season/add`（title + cover + csrf）→ `data: <新 season id>`；返回的合集自带一个默认小节「正片」。
2. `season/edit` 正文必须是 `{season:{id,title,cover,desc}, sorts:[]}`；漏 `sorts` 或把字段平铺都会 `-400`。
3. `section/edit` 正文 `{section:{id,seasonId,title,type:1}, sorts:[]}`，`seasonId` 必填（脚本会翻合集列表自动反查）。
4. `section/episodes/add` 正文 `{sectionId, episodes:[{title,aid,cid,charging_pay:0}]}`；一个稿件只能进一个合集，已在别处会回 `20080`。
5. `season/switch` 用 `{aid, season_id:null, section_id:null, title}` 移除；注意 `null` 必须真的发出去，被裁剪掉就变 `-400`。
6. `season/del` 删掉测试合集，`creator-seasons` 数量回落，确认无残留。

Lv0 账号：`season/add` 一律 `20082 您创建的合集个数太多了`；`cover/up` 正常。
Lv4 旧号（36 粉，0 合集，1 个稿件）：`season/add` **同样 20082**——说明该码在 0 合集时出现代表“合集权限未开通”，不是真的到上限；官方口径是合集功能需权益等级 Lv≥2，但这个号满足等级仍被拒，具体门槛只能靠多账号对比。
同一台机器三个账号 `preupload` 全 601，冷却 4 分钟仍 601 → 属 IP/设备级限流，不是单账号问题。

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
