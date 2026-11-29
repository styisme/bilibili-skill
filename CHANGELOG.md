# Changelog

本文件是 bilibili-skill 的版本记录，也是 GitHub Actions 发布流水线读取版本号的唯一来源。
发布新版本时，把新的 `## [x.y.z]` 标题加在最上面；`release.yml` 会读取第一个版本号，校验 `scripts/bili.py` 里的 `VERSION` 与之一致，然后打同名 tag 并创建 Release。

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循语义化版本：修 bug 升 PATCH，新增命令/参数升 MINOR，破坏兼容才升 MAJOR。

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
