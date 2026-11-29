# 第三方来源与许可

本仓库包含自己写的代码，也包含整理自社区文档的接口说明，两者许可不同，下面分开写清楚。

## 1. 接口文档：inkn/bilibili-API（原 SocialSisterYi/bilibili-API-collect 的 fork）

- 实际参考仓库：<https://github.com/inkn/bilibili-API>（默认分支 `master`）
- 来源链：`SocialSisterYi/bilibili-API-collect` → `Chilfish/bilibili-API` → `inkn/bilibili-API`
- 原仓库现状：2026-01-28 收到 B 站委托律师事务所的律师函，被指控“系统性收集、整理并公开传播非公开 API 文档”，已停止维护、删除全部文档与源码，现仅剩 `# Deprecated` 声明
- 许可：fork 内保留的 `LICENSE` 为 **CC BY-NC 4.0**（署名—非商业性使用 4.0 国际）
- 本项目用到的部分：`references/endpoints.md`、`references/fields.md`、`references/creator.md`、`references/auth.md` 中的端点路径、参数名、返回字段、错误码与签名规则，均参照该仓库 `docs/` 整理，未整篇复制
- 约束：**禁止商业使用**；转载请注明来源与作者 ID；fork 只是副本，不构成额外授权
- 原项目声明（摘要）：仅用于学习和测试、请勿滥用、因使用造成的后果与其作者无关、上传信息前必须脱敏（`SESSDATA`、`bili_jct` 等）

如果要把本项目的文档部分用于商业场景，请先自行联系权利人取得授权；`scripts/bili.py` 的代码许可不覆盖这部分文档内容。

## 2. AI 开发规范：styisme/ai-development-guidelines

- 仓库：<https://github.com/styisme/ai-development-guidelines>
- 许可：**CC BY 4.0**
- 本项目用到的部分：`docs/AI-DEVELOPMENT-GUIDELINES.md`（上游 v1.0.0 中文版全文，已标注来源）、`AI_DISCLOSURE.md` 与 PR 模板据其模板改写
- 约束：可自由引用、修改与再分发，保留出处即可；不随代码的 MIT 许可改变其许可

## 3. 本仓库代码

- `scripts/bili.py`、`.github/workflows/*`、构建与校验脚本：**MIT**，见 [LICENSE](LICENSE)
- 你可以商用、修改、再分发这些代码，但需保留版权声明；代码里不包含上游文档原文

## 4. 运行时依赖

| 依赖 | 许可 | 用途 |
| --- | --- | --- |
| [requests](https://github.com/psf/requests) | Apache-2.0 | 唯一必需的 HTTP 依赖 |
| [segno](https://github.com/heuer/segno) | BSD-3-Clause | 可选，仅用于把登录链接渲染成二维码 PNG |

两者都不会随本仓库分发，由使用者通过 `pip install -r requirements.txt` 自行安装。

## 5. 商标与隶属关系

「哔哩哔哩」「bilibili」「B 站」及相关标识归其权利人所有。本项目为非官方工具，与哔哩哔哩及其关联公司无任何隶属、合作或背书关系；项目名称仅用于说明接口用途。

## 6. 使用声明

- 整理自上游的文档内容仅供学习与测试，禁止商业使用；代码部分按 MIT 许可，但不得用于滥用、违法或违反站点协议的场景
- 请遵守哔哩哔哩用户协议与相关法律法规，控制请求频率，不用于刷量、爬取隐私数据、批量操作他人账号或任何违法用途
- 接口随时可能变更或失效；因使用本项目造成的账号处罚、数据丢失、法律与合规风险，由使用者自行承担
- 在 Issue、日志、截图中分享请求信息前，请删除 `SESSDATA`、`bili_jct`、`accessKey`、`refresh` 等凭据

