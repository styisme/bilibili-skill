# 需要更细的字段时怎么找上游文档

本技能的 `endpoints.md`、`fields.md` 只保留了高频字段。遇到"这个字段到底什么意思""这个接口还有哪些参数"时，
去上游仓库 **SocialSisterYi/bilibili-API-collect** 的 `docs/` 目录查对应文件。

## 本地副本优先

用户机器上常有一份解压后的仓库（本次任务就是从一个 zip 来的），典型位置：

```
~/Downloads/bilibili-api-collect-master/docs/
```

用 Glob 找一下就行，不必记死路径：

```
Glob: **/bilibili-api-collect*/docs/**/*.md
```

找到后直接 `Read` / `Grep` 对应文件，比联网稳。

## 在线（本地没有副本时）

- 仓库主页：`https://github.com/SocialSisterYi/bilibili-API-collect`
- 单篇文档：`https://github.com/SocialSisterYi/bilibili-API-collect/blob/master/docs/<path>`
- 原始内容：`https://raw.githubusercontent.com/SocialSisterYi/bilibili-API-collect/master/docs/<path>`

`raw.githubusercontent.com` 在部分网络环境会被重置，失败就退回 GitHub 页面用 `web_fetch`，或直接用 Browser Use 打开。

## 许可与使用范围

上游文档按 **CC BY-NC 4.0** 分发：禁止商业使用，转载请注明作者 ID；`references/` 中整理自上游的端点、字段和错误码同样受此约束。代码部分（`scripts/bili.py`）是本仓库的 MIT 实现，不包含上游原文。详见仓库根目录的 `THIRD-PARTY-NOTICES.md`。

上游自己的声明是「请勿滥用，仅用于学习和测试」，并要求分享请求信息前脱敏 `SESSDATA`、`bili_jct` 等 Cookie；本技能沿用同样的边界。

## 目录地图

| 主题 | 文件（相对 `docs/`） |
|---|---|
| 视频详情/简介/分P/超详情 | `video/info.md` |
| 取流（清晰度、DASH） | `video/videostream_url.md` |
| 视频点赞/投币/收藏/三连 | `video/action.md` |
| 合集与系列 | `video/collection.md` |
| TAG、快照、在线人数、AI 总结 | `video/tags.md` `video/snapshot.md` `video/online.md` `video/summary.md` |
| 播放器信息（字幕、互动） | `video/player.md` |
| 分区 tid 对照 | `video/video_zone.md`、`video/video_zone_v2.md` |
| 弹幕（XML/protobuf/历史/发送） | `danmaku/` 下各文件 |
| 评论（列表/回复/热评/发送） | `comment/list.md`、`comment/readme.md`、`comment/action.md` |
| 搜索（请求/响应/热搜/建议） | `search/search_request.md`、`search/search_response.md`、`search/hot.md` |
| 用户（信息/名片/关系/投稿/状态数） | `user/` 下各文件 |
| 动态（列表/详情/发布/枚举） | `dynamic/` 下各文件 |
| 图文 opus 结构 | `opus/detail.md`、`opus/features.md` |
| 直播（房间/弹幕流/礼物/大航海） | `live/` 下各文件 |
| 番剧/影视/课程 | `bangumi/`、`cheese/` |
| 专栏、音频、收藏夹、历史 | `article/`、`audio/`、`fav/`、`historytoview/` |
| 登录、Cookie 刷新 | `login/` |
| WBI、APP 签名、buvid、错误码 | `misc/sign/`、`misc/buvid3_4.md`、`misc/errcode.md` |

## 读文档时的坑

- 带 `~~删除线~~` 的接口/字段是**已废弃**，别照着做。
- 同一功能常有好几条 URL（web/APP/旧版），优先 web 端、优先带 `wbi` 的那条。
- 字段表里 `(?)`、`作用尚不明确` 的字段不要当权威含义对外解释。
- `code` 字段 0 才算成功；有些接口成功码不是 0（如直播相关用 `code:0` 一般一致，但老接口可能返回 `code:0,msg:"ok"` 之外的结构，按文档样例判断）。
- 图片 URL 常见 `//i0.hdslb.com/...` 协议相对写法，展示前补 `https:`。
