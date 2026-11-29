# 上游文档来源（inkn/bilibili-API）

本技能的 `endpoints.md`、`fields.md` 只保留高频字段。遇到“这个字段到底什么意思”“这个接口还有哪些参数”时，
去 `inkn/bilibili-API` 的 `docs/` 目录查对应文件。

## 实际参考的仓库

- 主页：<https://github.com/inkn/bilibili-API>
- 默认分支：`master`
- 单篇文档：`https://github.com/inkn/bilibili-API/blob/master/docs/<path>`
- 原始内容：`https://raw.githubusercontent.com/inkn/bilibili-API/master/docs/<path>`

它是 `SocialSisterYi/bilibili-API-collect` 的保留副本，fork 链为：

```
SocialSisterYi/bilibili-API-collect  (2026-01-28 关停、删除文档)
        └── Chilfish/bilibili-API
                └── inkn/bilibili-API   ← 本项目参考的就是这一层
```

原仓库的 README 现在只剩一份 `# Deprecated`：维护者收到 B 站委托律师事务所的律师函，被指控“系统性收集、整理并公开传播非公开 API 文档”，即日起停止维护并删除全部文档和源码。fork 里还保留着 `docs/` 和 `LICENSE`，所以查资料走 fork，不要再去原地址。

## 本地副本

用户机器上常有一份解压后的仓库，典型位置：

```
~/Downloads/bilibili-api-collect-master/docs/
```

（GitHub 归档包的目录名取决于下载时的仓库名，fork 下载下来可能是 `bilibili-API-master/`，两者内容同源。）

用 Glob 找一下即可，不必记死路径：

```
Glob: **/bilibili-API*/docs/**/*.md
```

找到后直接 `Read` / `Grep` 对应文件，比联网稳。

`raw.githubusercontent.com` 在部分网络环境会被重置，失败就退回 GitHub 页面用 `web_fetch`，或直接用 Browser Use 打开。

## 许可与使用范围

fork 内保留了 `LICENSE`，为 **CC BY-NC 4.0**：禁止商业使用，转载请注明作者 ID；`references/` 中整理自它的端点、字段和错误码同样受此约束。代码部分（`scripts/bili.py`）是本仓库的 MIT 实现，不包含上游原文。

使用边界沿用原项目的声明：仅用于学习和测试，请勿滥用；分享请求信息前脱敏 `SESSDATA`、`bili_jct` 等 Cookie。

## 注：原仓库为什么关停

不是文档写错，而是“公开传播非公开 API 文档”这一行为本身被追责。fork 只是保留了被删除的副本，没有额外授权；把 `references/` 这类内容再公开分发，风险与原项目同档。详见仓库根目录 `README.md` 的「法律与使用风险」。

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
- 该 fork 是 2026-01-28 前后的冻结副本，不会再有更新；接口后来变了，以实测为准。
