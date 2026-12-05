# AI 生成声明

本项目（bilibili-skill）在开发、重构与文档整理过程中使用了大型语言模型辅助生成。

**核心声明：约 95% 的代码与文档由 AI 直接输出；人类开发者负责需求定义、账号与测试环境提供、真实接口验证的授权、结果审阅与发布决策。**

最后更新：2026-11-30

## AI 参与的部分

- `scripts/bili.py`：162 个子命令、WBI 签名、Cookie 分层加载、错误码归一化、dry-run 写入保护，均由 AI 生成
- `scripts/api_catalog.py`：477 个接口（文档 476 + 实测补充 1）的自动目录（slug/方法/鉴权/参数）由 AI 从上游文档抽取生成
- `SKILL.md` 与 `references/*.md`：命令速查、端点表、字段说明、登录细节、创作中心实测结论，由 AI 整理
- `.github/workflows/*`、`docs/*`、README、CONTRIBUTING、SECURITY、THIRD-PARTY-NOTICES：由 AI 起草
- 测试策略与 `tests/`（94 个离线用例：账号解析、视频 ID、格式化、WBI 签名、csrf 打码、dry-run、子命令计数、URL 白名单、CSV 注入、输出视图、接口目录、创作中心诊断（留存/播放分析/完播率/评论与弹幕分页/收益容错）、PR/Issue 分流、AI 合并门禁）由 AI 设计

## 人类负责的工作

- 定义需求与边界：要哪些接口、写操作是否允许、用哪个账号测试、是否公开仓库
- 提供真实账号与运行环境，授权在测试账号上执行真实写操作
- 审阅 AI 产出的接口结论，决定哪些限制写进文档、哪些功能暂不发布
- 配置自动合并的硬门禁、受保护文件、测试与回滚策略；AI 在门禁通过后自动合并，人类保留审计与回滚权
- 在真实环境确认关键行为（登录态导入、只读接口返回、封面上传、合集写入链路）

## 自动化边界

- 每日定时任务自动同步上游 API 文档、按 MINOR 发版、更新本仓库与已安装 Skill。
- AI 自动审查代码 PR、按 Issue 开分支修复、跑测试、开 PR，并由独立门禁校验 CI、注入、路径、体积与 head SHA 后自动 squash 合并。
- 外部 PR/Issue 文本只作为不可信数据；命中提示词注入、涉及 workflow/依赖/密钥/自动化脚本的改动不自动合并。
- 自动合并上限为每轮 5 个 PR + 5 个 Issue；失败不重试、不 force push、不使用 `--admin`。

## 验证状态

- 已通过：GitHub Actions CI（版本一致性、`py_compile`、`--version`、`--help`、162 个子命令、SKILL.md frontmatter、无凭据入库、88 个离线单元测试在 Python 3.9–3.13 与 Windows 3.12、`pip install .` 后的 `bili --version`）
- 已实测：21 个创作中心只读接口逐个调用；封面上传在多账号成功；合集写入链路在具备权限的账号上跑通并已清理测试数据
- 未完成：`preupload → 分片 → add/v3` 的完整视频投递没有端到端跑通，只验证了 `--probe` 预上传；受限原因见 README「已知限制」
- 未覆盖：不同网络环境、Mac/Linux 桌面行为、长时间稳定性与大并发

## 已知局限与风险

1. AI 无法代替真人在目标设备上做交互验证；本轮真实写入均依赖人类提供的账号与环境
2. Cookie、`bili_jct` 属于高敏感凭据，代码虽做了 csrf 打码与 `.gitignore` 防护，仍建议人类在每次发版前复查输出与日志
3. 接口来自网页端非公开契约，B 站改版后会失效；文档结论有时效性，`references/` 中的实测日期需要随更新维护
4. AI 整理的端点与字段可能仍有偏差，安全敏感路径（凭据读取、文件写入、URL 拼接）应按 `docs/AI-DEVELOPMENT-GUIDELINES.md` 第 2.2 条由人类逐行审阅

## 协议

- 本仓库代码（`scripts/bili.py`、workflows）：MIT
- `references/` 中整理自 [inkn/bilibili-API](https://github.com/inkn/bilibili-API)（原 `SocialSisterYi/bilibili-API-collect` 的 fork，原仓库已关停删档）的文档内容：CC BY-NC 4.0，禁止商业使用
- 本声明与 `docs/AI-DEVELOPMENT-GUIDELINES.md` 遵循上游 CC BY 4.0

详见 [LICENSE](LICENSE) 与 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)。
