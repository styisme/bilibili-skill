# 开发环境、验证与发布

本文记录 bilibili-skill 的构建环境、验证方式和发布链路，方便贡献者复现问题、判断改动范围。

## 环境

| 项目 | 约束 |
| --- | --- |
| 操作系统 | 任意，Windows/macOS/Linux 行为一致 |
| Python | 3.9+（CI 矩阵 3.9–3.13，另跑 Windows 3.12） |
| 运行时依赖 | `requests`（必需）、`segno`（可选，仅二维码 PNG） |
| 打包 | `pyproject.toml`（setuptools，`pip install .` 后提供 `bili` 命令） |
| 版本来源 | `CHANGELOG.md` 顶部 + `scripts/bili.py` 的 `VERSION`（pyproject 用 dynamic attr 读同一个值） |

单文件 `scripts/bili.py` 仍可直接执行；打包只是为了 `pip install` / `pipx` 装成命令。

## 常用命令

```bash
python -X utf8 scripts/bili.py --version
python -X utf8 scripts/bili.py --help
python -X utf8 -m py_compile scripts/bili.py
python -X utf8 -m unittest discover -s tests -v
```

只读调用（需要网络）：

```bash
python -X utf8 scripts/bili.py video BV1xx411c7mD --pretty
python -X utf8 scripts/bili.py creator-seasons --cookie-file scripts/bili_cookie.txt
```

写调用（先 dry-run，确认参数后再加 `--yes`）：

```bash
python -X utf8 scripts/bili.py creator-season-create --title "测试合集" --cover "<cover URL>"
```

## 验证层级

| 层级 | 方式 | 覆盖内容 |
| --- | --- | --- |
| 编译 | `py_compile` | 语法、缩进、f-string 拼装 |
| 单元测试 | `python -m unittest discover -s tests` | 账号解析、BV/av 解析、时间/时长格式化、WBI 签名、csrf 打码、dry-run 不发请求、子命令数量 |
| 入口 | `--version` / `--help` | 参数装配、162 个子命令是否都注册上 |
| 版本 | CI 脚本 | CHANGELOG 与 `VERSION` 是否一致 |
| 技能格式 | CI 脚本 | `SKILL.md` frontmatter 的 `name` / `description` 是否存在 |
| 安装 | CI `pip install .` | `pyproject` 元数据、console script、模块可导入 |
| 只读接口 | 手动 | 21 个创作中心只读接口的真实返回 |
| 写接口 | 手动 dry-run + 测试账号 | 参数、URL、csrf、返回码 |
| 打包 | `release.yml` | zip 是否只含白名单文件、是否带进 cookie |

CI 不访问 bilibili，只做离线校验；任何网络行为都留给人手动跑，避免把账号和 IP 带进流水线。

## 发布链路

两条工作流分工：

- `ci.yml`：`push main`、PR、手动触发。装 Python 与依赖，校验版本一致性、编译、`--help`、子命令数量、`SKILL.md` frontmatter，并检查仓库里没有 cookie 文件；另有 Python 3.9–3.13 与 Windows 3.12 的离线单元测试，以及 `pip install .` 的安装验证。
- `release.yml`：只在 `CHANGELOG.md` 变更或手动触发。读取顶部版本号，若同名 Release 已存在就跳过；否则打包 `bilibili-skill-<版本>.zip`（只含 `SKILL.md`、`scripts/bili.py`、`references/`、两份 README、LICENSE、requirements），抽 CHANGELOG 当前段落当 release notes，再用 `softprops/action-gh-release` 创建 Release。

版本号不要手改多处：改 `CHANGELOG.md` 顶部和 `scripts/bili.py` 的 `VERSION`，推送后由流水线打 tag。

## 已知约束

- 公开接口大量依赖 WBI 签名，签错会得到 `-352` 或 `-412`；不要绕过签名直接拼 URL
- 未登录访问 `space/wbi/arc/search` 容易 `412`，密集连击会升级成 IP 级风控
- 创作中心写操作必须带 `bili_jct` 作 csrf；缺了只能读不能写
- `creator-upload` 的 preupload 受 IP/设备级限流（`601`），换账号无效；分片链路尚未端到端验证
- 新号或未开通合集权限的账号 `season/add` 恒 `20082`，与合集数量无关
- 封面上传的 `cover` 必须是 data URI，纯 base64 会被 `-400` 拒绝
