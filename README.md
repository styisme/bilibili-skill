# bilibili-skill

[![CI](https://github.com/styisme/bilibili-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/styisme/bilibili-skill/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/styisme/bilibili-skill)](https://github.com/styisme/bilibili-skill/releases)
[![License](https://img.shields.io/github/license/styisme/bilibili-skill)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue)](https://github.com/styisme/bilibili-skill)
[![Doubao%20Plugin](https://img.shields.io/badge/Doubao%20Plugin-install%20in%20one%20click-5B6BF0)](https://www.doubao.com/share-plugin/cgtf6h1wfclv7wumgjk733qknfo7zyd9)

[English](README.en.md) · 中文

非官方的 B 站（bilibili）命令行工具 + Agent Skill：一条命令查公开数据，也能读写自己的创作中心。当前版本 **v0.11.0**。

> **仅供学习与测试使用，请勿滥用。**
>
> - 本项目与哔哩哔哩官方无关，接口全部来自网页端公开请求；接口文档整理自 [inkn/bilibili-API](https://github.com/inkn/bilibili-API)（`SocialSisterYi/bilibili-API-collect` 的 fork，原仓库已于 2026-01-28 关停并删除文档），按 CC BY-NC 4.0 使用
> - 请遵守站点用户协议，控制请求频率；不要用于刷量、爬取隐私数据、批量操作他人账号或任何违法用途
> - 因使用本项目造成的账号处罚、数据丢失、不良影响及后果，由使用者自行承担
> - 上传日志、Issue 或截图前请脱敏，删掉 `SESSDATA`、`bili_jct`、`accessKey`、`refresh` 等凭据

## 特性

- **331 个子命令**：241 个公开数据、个人数据与 PiliPlus 补充端点（20 个需登录；含 137 个 `pp-*` 端点命令与 `pp-list`，写操作默认 dry-run）+ 80 个创作中心（67 只读 / 13 写）+ 8 个登录态 + 1 个任意接口透传。
- **零重依赖**：只依赖 `requests`；WBI 签名、`buvid3` 领取、Cookie 分层加载都内置，不用第三方签名库。
- **多账号并存**：`--cookie-file` 同时决定读哪个账号、导入到哪个文件，互不覆盖。
- **写操作安全模型**：所有写命令默认 dry-run，只打印 method / URL / 参数（csrf 打码），加 `--yes` 才真正发送。
- **错误码翻译**：`-404 / -412 / -101 / -111 / 20082 / 20085 / 601 / 62003` 等直接给中文原因和处理建议。
- **单视频下载**：`download` 支持 DASH/MP4、1080P、ffmpeg 自动合并，断点续传 `--resume`、失败重试 `--retry`、封面/元数据落盘、`--list` 显式清单（最多 20 条，不自动爬取）；仅限自己拥有版权或已获授权的内容。
- **批量与报告**：`batch` 从文件批量跑视频/用户/统计；`creator-report` 把每日 JSONL 汇总成 Markdown 或离线 HTML，`--compare` 算环比；`transcript` 把字幕/弹幕/热评合成时间轴逐字稿；`subtitle`/`danmaku`/`comments` 支持 `--save` 导出。
- **全量翻页**：`comments` `replies` `search` `fav` `user-videos` 支持 `--all`，带页数/条数上限并标记 `truncated`，不会无限抓。
- **直播监控**：`live-watch` 对比上次开播状态快照，`live-record` 在 `--yes` 下短时录制直播流（默认 60 秒、上限 300 秒）。
- **多账号档案**：`login-import --as` 存档，`login-list` 列表，`login-use` 切换，`login-remove` 删除；档案 0600，不打印 Cookie 值。
- **自检与运维**：`doctor` 检查登录态、WBI、依赖、ffmpeg、缓存和服务器时间偏差；`cache` 查看/清理 WBI 缓存；`completion` 生成 bash/zsh/fish 补全。
- **Agent 友好**：默认输出 UTF-8 JSON，`--pretty` 缩进、`--raw` 附原始响应，全局 `--format json|table|markdown` 方便直接喂给模型；URL 白名单拦截非 B 站域名和内网地址。

## 接口文档来源

端点、参数与错误码整理自 [inkn/bilibili-API](https://github.com/inkn/bilibili-API) 的 `docs/`。它是 [SocialSisterYi/bilibili-API-collect](https://github.com/SocialSisterYi/bilibili-API-collect) 的保留副本，fork 链为 `SocialSisterYi/bilibili-API-collect → Chilfish/bilibili-API → inkn/bilibili-API`。

- 原仓库现状：2026-01-28 收到 B 站委托律师事务所的律师函，被指控“系统性收集、整理并公开传播非公开 API 文档”，已停止维护并删除全部文档与源码，原地址只剩一份 `# Deprecated` 声明
- 本项目实际参考的地址：<https://github.com/inkn/bilibili-API>（默认分支 `master`，`docs/` 仍然可读）
- 许可：该 fork 保留了 `LICENSE`，为 **CC BY-NC 4.0**——禁止商业使用、需署名；`references/` 中整理自这份文档的部分沿用此约束
- 本仓库自己的代码（`scripts/bili.py`）按 MIT 分发，详见 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)
- 文档里的提醒仍然有效：请勿滥用，仅用于学习和测试，带 `~~删除线~~` 的接口视为废弃

## 法律与使用风险

原仓库被关停的直接原因不是“文档写错了”，而是**公开传播非公开 API 文档**这一行为本身。`inkn/bilibili-API` 只是保留了被删除的副本，并没有获得额外授权；本项目的 `references/`（端点、参数、字段、错误码、签名规则）属于同类内容，公开发布存在同样性质的风险。

- 自行部署、私下学习使用，风险相对可控；公开 fork、二次分发或用于商业项目，请先自行评估当地法律与站点协议
- 如果你只是需要一个能跑的 CLI，可以只保留 `scripts/bili.py`，把 `references/` 留在本地、不入公开仓库
- 接口随时会变，文档只是快照；因使用本项目产生的账号、数据与合规风险由使用者自行承担

## 安装

需要 Python 3.9+。

直接当命令装（推荐，装完命令名是 `bili`）：

```bash
pip install "git+https://github.com/styisme/bilibili-skill.git"
bili --version
bili --help
```

需要扫码登录并把链接渲染成二维码 PNG 时，再补一个可选依赖：

```bash
pip install segno
```

克隆下来跑源码（改代码、写扩展时用）：

```bash
git clone https://github.com/styisme/bilibili-skill.git
cd bilibili-skill
pip install -r requirements.txt
python -X utf8 scripts/bili.py --help
python -X utf8 scripts/bili.py --version        # bili.py 0.11.0
```

当作 Agent Skill 使用时，把目录放到 skills 根下并把文件夹名改成 `bilibili`（与 `SKILL.md` 的 `name` 一致），例如：

```bash
# Windows
xcopy /E /I bilibili-skill "%LOCALAPPDATA%\Doubao\User Data\Default\.doubao\agent_mode\workspace\.user_skills\bilibili"
```

### 豆包插件（一键安装，不用自己配环境）

同一个能力的豆包插件版，打开链接确认安装后即可在会话里直接用：

**https://www.doubao.com/share-plugin/cgtf6h1wfclv7wumgjk733qknfo7zyd9**

- 安装后在新会话的输入框下方「技能·插件」里选「B站数据助手」，或输入 `@` 查找（业务 Skill 名为 `bilibili-data`，随包带同一份 `bili.py` 与 `references/`）
- 首次使用先跑 `doctor` 自检；依赖仍是 `python3` + `requests`，扫码登录加 `segno`，下载合并加 `ffmpeg`
- 插件**不携带任何 Cookie**，登录态只写在使用者自己机器的 `~/.bilibili-skill/cookie.txt`，用 `login-import` 或 `login-qr` 建立；不要把 Cookie 贴进对话或截图
- 插件版随作者上传更新，这个链接始终指向最新版本；插件里 `login-import` 的默认落点是家目录而不是 `scripts/`（插件包可能只读）

插件包与仓库的对应关系（以 2026-12-31 上传的插件 v1.0.4 为准）：

| 项目 | 插件 v1.0.4 | 仓库 `main` |
| --- | --- | --- |
| `scripts/bili.py` | `0.18.0` | `0.18.0` |
| `SKILL.md` | 插件适配版：`name: bilibili-data`，加 `metadata.display_name` / `icon`，多「首次使用」「执行边界」两节，Cookie 路径改家目录 | `name: bilibili`，无 `metadata` 段 |
| `references/`（`api-catalog` `auth` `creator` `endpoints` `fields` `piliplus` `upstream`） | 与仓库逐字一致 | 同左 |
| 登录态默认落点 | `~/.bilibili-skill/cookie.txt` | `scripts/bili_cookie.txt`（可用 `--cookie-file` 改） |
| 命令集 | 331 个子命令（含 137 个 `pp-*`） | 331 个子命令 |
| `tests/`、`CHANGELOG.md`、`README` | 不随包 | 有 |

插件是**打包快照**：仓库改完代码不会自动同步，需要重新上传一次插件、链接才会变新。反过来，改插件目录里的脚本等于只改了你本机这一份，不会回到仓库。

`SKILL.md` 是给模型看的入口，`references/` 放端点表、字段说明、登录与创作中心的细节，`scripts/bili.py` 是唯一可执行文件。

## 快速开始

```bash
# 1) 导入登录态（PiliPlus 导出 JSON / 浏览器 cookie JSON / cookies.txt 都认）
python -X utf8 scripts/bili.py login-import "账号导出.json" --pretty
python -X utf8 scripts/bili.py login-status          # 确认 is_login: true

# 2) 公开数据，不需要登录
python -X utf8 scripts/bili.py video BV1xx411c7mD
python -X utf8 scripts/bili.py search "罗小黑战记" --type video
python -X utf8 scripts/bili.py bangumi ss1733

# 3) 自己的创作中心
python -X utf8 scripts/bili.py creator-stat
python -X utf8 scripts/bili.py creator-archives
python -X utf8 scripts/bili.py creator-seasons --pretty

# 4) 写操作：先看计划，再加 --yes 真发
python -X utf8 scripts/bili.py creator-cover cover.jpg
python -X utf8 scripts/bili.py creator-season-create --title "测试合集" --cover "<cover URL>"
python -X utf8 scripts/bili.py creator-season-create --title "测试合集" --cover "<cover URL>" --yes
```

多账号：

```bash
python -X utf8 scripts/bili.py login-import "账号导出.json" --mid <uid> --cookie-file scripts/bili_cookie_second.txt
python -X utf8 scripts/bili.py creator-stat --cookie-file scripts/bili_cookie_second.txt
```

## 命令分组

| 分组 | 命令 |
|---|---|
| 视频 | `video` `video-stats` `video-detail` `video-desc` `video-shot` `pages` `playurl` `download` `subtitle` `transcript` `tags` `related` `online` `chapters` `replies` `danmaku` `comment-count` |
| 搜索/榜单 | `search` `search-all` `search-suggest` `search-default` `hot-search` `hot` `ranking` `weekly-list` `weekly-one` `precious` `recommend-feed` `rec-archives` |
| 用户/内容 | `user` `user-videos` `user-stat` `user-card` `user-articles` `user-audios` `following` `followers` `history` `toview` `fav` `fav-info` `fav-ids` `fav-folders` `series` `collection-videos` `dynamic` `article` `article-info` `article-list` `audio` `audio-lyric` |
| 番剧/直播 | `bangumi` `bangumi-section` `bangumi-timeline` `bangumi-index` `live` `live-init` `live-master` `live-status` `live-playurl` `live-danmaku-history` `live-areas` `live-recommend` `live-watch` `live-record` |
| 工具/全量目录 | `batch` `doctor` `cache` `completion` `buvid` `server-time` `api` `api-list` |
| 创作中心·看板 | `creator-stat` `creator-trend` `creator-article-trend` `creator-article-stat` `creator-compare` `creator-playsource` `creator-dist` `creator-survey` `creator-daily` `creator-report` |
| 创作中心·稿件 | `creator-archives --all` `creator-archive` `creator-rating` `creator-rating-history` |
| 创作中心·合集 | `creator-seasons` `creator-section` `creator-season-aid` `creator-season-create` `creator-season-edit` `creator-season-del` `creator-section-edit` `creator-episodes-add` `creator-season-switch` |
| 创作中心·投稿辅助 | `creator-templates` `creator-topics` `creator-topic-types` `creator-tag-check` `creator-desc-format` `creator-tids` |
| 创作中心·写 | `creator-cover` `creator-submit` `creator-edit` `creator-upload` `creator-del-article` `creator-del-dynamic` `creator-post` |
| 登录/透传 | `login-import` `login-qr` `login-status` `login-clear` `login-list` `login-use` `login-remove` `raw` |

每个命令的参数用 `--help` 查；端点与字段细节见 [`references/endpoints.md`](references/endpoints.md)、[`references/fields.md`](references/fields.md)、[`references/creator.md`](references/creator.md)。

### 下载、批量与导出

```bash
# 下载单个视频：默认 1080P，ffmpeg 自动合并音视频
python -X utf8 scripts/bili.py download BV1xx411c7mD --out downloads

# 只预览选流，不写文件
python -X utf8 scripts/bili.py download BV1xx411c7mD --qn 64 --dry-run

# 从文件批量查视频/用户/统计，结果写 JSONL
python -X utf8 scripts/bili.py batch ids.txt --task video --out result.jsonl --jsonl

# 把 creator-daily 的 JSONL 汇总成 Markdown 月报
python -X utf8 scripts/bili.py creator-report --days 30 --out report.md

# 导出字幕/弹幕/评论
python -X utf8 scripts/bili.py subtitle BV1xx411c7mD --save subs.srt
python -X utf8 scripts/bili.py danmaku BV1xx411c7mD --save danmaku.ass
python -X utf8 scripts/bili.py comments BV1xx411c7mD --save comments.csv
```

`download` 只处理单个视频，不做批量，不绕过会员/付费/青少年模式；默认最高 1080P。仅用于下载自己拥有版权或已获授权的视频，不要转载或二次分发。

## 全量接口目录

`scripts/api_catalog.py` 把原始 API 文档里的 **477 个接口（文档 476 + 实测补充 1）**（GET 318 / POST 159）全部编成目录，`api` / `api-list` 两个命令直接按 slug 调用，不用再手写 wrapper：

```bash
# 查有哪些接口：按分组、关键词、方法过滤
python -X utf8 scripts/bili.py api-list --group 用户 --detail
python -X utf8 scripts/bili.py api-list --search 置顶
python -X utf8 scripts/bili.py api-list --method POST --limit 10

# GET 直接调用
python -X utf8 scripts/bili.py api x-space-top-arc --param vmid=37737161
python -X utf8 scripts/bili.py api x-web-interface-zone

# POST 默认 dry-run，参数确认后加 --yes 才发
python -X utf8 scripts/bili.py api x-dynamic-feed-dyn-thumb --param dyn_id=123
python -X utf8 scripts/bili.py api x-dynamic-feed-dyn-thumb --param dyn_id=123 --yes
```

完整清单见 [`references/api-catalog.md`](references/api-catalog.md)；PiliPlus 客户端里额外扫出的 167 条补充端点见 [`references/piliplus.md`](references/piliplus.md)。文档里标“已失效”的 6 个接口在目录中保留但拒绝调用；POST 写接口默认只打印计划，不会误操作。

## 凭证纪律

`SESSDATA`、`bili_jct`、`accessKey`、`refresh` 等价于账号密码。

- 默认写到 `scripts/bili_cookie.txt`，已在 `.gitignore` 里排除；**不要提交、截图或贴进 issue**。
- 任何回显都会把 `csrf` 打成 `***`，但 dry-run 的 URL 里仍可能出现其他参数，发 issue 前先自查。
- 不用了跑 `login-clear`（可配合 `--cookie-file` 删除指定账号的文件）。

## 已验证 / 已知限制

- 21 个创作中心只读接口逐个实跑过；`creator-rating-history` 已 404，`creator-playsource` 返回 `data: null`，`creator-topic-types` 恒 20003，属于上游接口本身的问题。
- 合集写入链路（建合集 → 改信息 → 改小节 → 加稿件 → 移除 → 删合集）在粉丝量足够的账号上跑通过，测试数据已清理。
- 新号/未开通合集权限的账号，`season/add` 会回 `20082 您创建的合集个数太多了`——即使 0 个合集也这么报，实际是权限未开通。
- 同一 IP 连续预上传会触发 `406 + code 601`，换账号也一样，属于 IP/设备级冷却。
- `preupload` 之后的分片上传、`add/v3` 真正投递视频尚未端到端验证，代码按 upos 官方流程实现，首次使用建议先用 `creator-upload --probe --yes` 只探通道。

## 目录结构

```
SKILL.md                 # Agent 入口：何时用、怎么调、坑在哪
scripts/bili.py          # 唯一可执行文件，331 个子命令
references/
  auth.md                # 登录态：导入 / 扫码 / 凭证纪律
  endpoints.md           # 公开接口 + 创作中心端点表
  fields.md              # 常用返回字段
  creator.md             # 创作中心详解 + 写入实测结论
  upstream.md            # 上游文档来源与取舍
  piliplus.md            # PiliPlus 客户端的补充端点全量清单（手写 30 + pp-* 137）
```

## AI 参与与开发规范

本项目按 [styisme/ai-development-guidelines](https://github.com/styisme/ai-development-guidelines)（v1.0.0，CC BY 4.0）执行：人类负责需求、审阅、验证与发布决策，AI 负责生成，生成内容必须可验证、可披露。

- [AI_DISCLOSURE.md](AI_DISCLOSURE.md) —— AI 参与范围、人类工作、验证状态与已知风险（约 95% 代码由 AI 生成）
- [docs/AI-DEVELOPMENT-GUIDELINES.md](docs/AI-DEVELOPMENT-GUIDELINES.md) —— 完整规范中译版
- [.github/pull_request_template.md](.github/pull_request_template.md) —— PR 必查：AI 参与说明、目标环境编译、敏感代码人工审阅

## 开发与发布

版本号只有两个落点：`CHANGELOG.md` 顶部和 `scripts/bili.py` 的 `VERSION`，CI 会校验两者一致。

- `ci.yml`：每次 push / PR 跑版本一致性、`py_compile`、`--version`、`--help`、331 个子命令数量、`SKILL.md` frontmatter，检查没有登录态文件；另有三组离线测试（Python 3.9–3.13、Windows 3.12）和一次 `pip install .` 后的 `bili --version`。全程不访问 bilibili。
- `release.yml`：只有 `CHANGELOG.md` 变更或手动触发时运行。读顶部版本号，同名 Release 已存在就跳过；否则打包 `bilibili-skill-<版本>.zip`（只含 SKILL.md、脚本、references、README、LICENSE、requirements），抽 CHANGELOG 当前段落当 release notes，再创建 Release。

本地提交前至少跑：

```bash
python -X utf8 -m unittest discover -s tests -v
python -X utf8 -m py_compile scripts/bili.py
python -X utf8 scripts/bili.py --version
python -X utf8 scripts/bili.py --help
```

发版就把 CHANGELOG 顶部加 `## [x.y.z]`、同步 `VERSION`，推送 main 即可。细节见 [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) 和 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 关联文档

- [CHANGELOG.md](CHANGELOG.md) —— 版本记录，也是发布流水线读取版本号的唯一来源
- [CONTRIBUTING.md](CONTRIBUTING.md) —— 环境、目录约定、验证与提交规范
- [AI_DISCLOSURE.md](AI_DISCLOSURE.md) —— AI 参与范围与验证状态
- [docs/AI-DEVELOPMENT-GUIDELINES.md](docs/AI-DEVELOPMENT-GUIDELINES.md) —— AI 开发规范（上游 v1.0.0）
- [SECURITY.md](SECURITY.md) —— 凭据处理与私密报告渠道
- [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) —— 上游接口文档、依赖与商标归属
- [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) —— 验证层级、CI 约束与发布链路
- [references/](references/) —— 端点表、字段说明、登录细节、创作中心实测结论

## 声明

本项目为非官方工具，与哔哩哔哩无隶属关系。**整理自上游快照的接口文档部分仅供学习与测试，禁止商业使用**；代码部分遵循 MIT。接口可能随站点改版失效，因使用本项目产生的账号、数据与合规风险由使用者自行承担。

## License 与来源

- 本仓库自己的代码（`scripts/bili.py`、workflow）采用 [MIT](LICENSE)
- `references/` 整理自 [inkn/bilibili-API](https://github.com/inkn/bilibili-API)（`SocialSisterYi/bilibili-API-collect` 的 fork，原仓库已关停删档）
- 该 fork 的 `LICENSE` 为 **CC BY-NC 4.0**：禁止商业使用、需署名；`references/` 按此约束沿用
- 完整说明见 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)
