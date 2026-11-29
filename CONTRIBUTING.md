# 贡献指南

感谢你愿意改进 bilibili-skill。项目是一个单文件 Python CLI 加一份 Agent Skill 说明，不引入构建系统、不打包成 wheel。

## 环境

- Python 3.9 或更高版本
- `requests`（唯一必需依赖）
- 可选 `segno`：只用于把登录二维码渲染成 PNG，不装也能扫码登录

检查环境：

```bash
python -X utf8 scripts/bili.py --version
python -X utf8 scripts/bili.py --help
```

## 目录约定

| 路径 | 职责 |
| --- | --- |
| `SKILL.md` | 给模型看的入口：何时用、命令速查、登录与写入纪律、已知坑 |
| `scripts/bili.py` | 唯一可执行文件，所有子命令与 WBI/Cookie 逻辑都在这里 |
| `references/*.md` | 端点表、字段说明、登录细节、创作中心实测结论 |
| `tests/` | 离线单元测试：纯函数与 CLI 表面，不访问 B 站 |
| `pyproject.toml` | 打包元数据，`pip install .` 后提供 `bili` 命令 |
| `README.md` / `README.en.md` | 给人看的门面：特性、安装、快速开始、限制 |
| `CHANGELOG.md` | 版本唯一来源，发布流水线从这里读版本号 |

修改行为时，`SKILL.md`、`references/`、`README` 三处按影响面同步更新；只改代码不改文档会让下游 Agent 按旧口径调用。

## 本地验证（提交前必做）

```bash
python -X utf8 -m unittest discover -s tests -v
python -X utf8 -m py_compile scripts/bili.py
python -X utf8 scripts/bili.py --version
python -X utf8 scripts/bili.py --help
python -X utf8 scripts/bili.py video BV1xx411c7mD --pretty   # 需要网络，可选
```

新增纯函数时顺手在 `tests/` 补用例；测试里不要实例化 `BiliClient`，它会去拉 `buvid3` 和 WBI key。改了 CLI 表面（子命令数量、版本号）时，测试与 `CHANGELOG` 一起改。

只读接口的改动请至少挑一个真实对象跑一次；写接口的改动至少跑一次不带 `--yes` 的 dry-run，确认参数与 URL 正确。真实写入请只在测试账号上做，并在 PR 描述里说明是否已清理。

## 代码约定

- 只用标准库加 `requests`，不新增重依赖；二维码渲染失败要能降级，不能阻断登录流程
- 每个子命令对应一个真实接口，参数名与网页端一致；返回做轻量归一化，完整原文走 `--raw`
- 可预期的失败统一抛 `BiliError(code, message)`，由 CLI 转成 `{ok:false, code, message, hint}`；不要把 traceback 直接给用户
- 错误信息里禁止出现 `SESSDATA`、`bili_jct`、`accessKey`、`refresh`；URL 里的 `csrf` 必须打码
- 写操作必须经 `_write()`，默认 dry-run，只有显式 `--yes` 才发请求
- 中文注释写清楚「为什么这么请求」，不要只复述代码

## 提交与 PR

- 提交信息用 Conventional Commits 前缀：`feat:`、`fix:`、`docs:`、`build:`、`refactor:`、`chore:`
- 一个 PR 只做一件事；新增或修改命令时，在 PR 里贴一条真实调用输出（敏感字段自行打码）
- 修 bug 升 PATCH，新增命令/参数升 MINOR，破坏兼容才升 MAJOR
- 用户可见的变更必须更新 `CHANGELOG.md` 顶部对应版本，并同步 `scripts/bili.py` 的 `VERSION`

## 文档来源与许可

- `references/` 里的端点、字段和错误码整理自 [inkn/bilibili-API](https://github.com/inkn/bilibili-API)（原 `SocialSisterYi/bilibili-API-collect` 的 fork，原仓库已于 2026-01-28 关停删档），许可为 **CC BY-NC 4.0**：禁止商业使用，转载请注明来源
- 提交到 `references/` 的内容必须与 CC BY-NC 4.0 兼容，不能引入不允许商用的第三方文本之外的冲突条款；不要把上游文档整篇复制进来
- `scripts/bili.py` 与 workflows 为本仓库代码，MIT；完整边界见 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)
- 本项目仅供学习与测试，不接受把项目用于刷量、爬取隐私或违反站点协议的使用方式

## AI 参与与规范

- 本项目遵循 [styisme/ai-development-guidelines](https://github.com/styisme/ai-development-guidelines)（v1.0.0，CC BY 4.0），中译版在 [docs/AI-DEVELOPMENT-GUIDELINES.md](docs/AI-DEVELOPMENT-GUIDELINES.md)
- 提交 PR 时必须在描述里说明 AI 参与程度；安全敏感代码（凭据读取、URL 拼接、写操作、文件写入、workflows 权限）必须由人类逐行审阅
- PR 模板自带三项检查：AI 参与说明、目标环境编译、真实环境调用记录
- 完整的参与范围与验证状态见 [AI_DISCLOSURE.md](AI_DISCLOSURE.md)，改代码后按第 5.3 条判断是否需要更新披露

## 版本与发布

版本号只有两个落点：`CHANGELOG.md` 顶部 `## [x.y.z]` 和 `scripts/bili.py` 的 `VERSION`，两者必须一致，CI 会校验。

发布流程：

1. 改 `VERSION` 与 CHANGELOG，提交并推送 `main`
2. `release.yml` 读取版本号；若同名 Release 已存在则跳过，否则打 `vX.Y.Z` tag、打包 `bilibili-skill-<版本>.zip` 并创建 Release

不要手工改多个文件里的版本号，也不要在 workflow 里硬编码版本。
