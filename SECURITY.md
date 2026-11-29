# 安全说明

bilibili-skill 是非官方工具，直接携带你的登录 Cookie 请求 B 站接口。使用前请了解下面几条边界。

## 报告漏洞

不要在公开 Issue 里贴漏洞细节、Cookie、账号信息或可复现的敏感数据。

- 安全漏洞走 GitHub Security Advisories（仓库 Security → Report a vulnerability）
- 一般使用问题开 Issue 前先看 [README](README.md) 的「已知限制」和 `references/` 对应文档

## 凭据处理

`SESSDATA`、`bili_jct`、`accessKey`、`refresh` 等价于账号密码。

- 登录态默认落在 `scripts/bili_cookie.txt`，已被 `.gitignore` 排除；不要提交、截图或贴进 Issue
- 传多个账号时用独立文件（如 `scripts/bili_cookie_second.txt`），避免互相覆盖
- 程序输出会对 `csrf` 打码，但 dry-run 的 URL 里仍可能带其他参数，分享日志前先自查
- 不再使用时执行 `login-clear`（可配合 `--cookie-file` 删除指定账号）

## 工具自身的行为边界

- 写操作默认 dry-run，只有 `--yes` 才真正发请求；删除合集、删专栏、删动态、投递稿件都是不可逆操作
- 不内置任何遥测、不上传仓库或账号信息；只会请求 bilibili 域名
- 不修改系统配置、不安装软件、不写入仓库目录以外的位置
- `creator-post` 是任意写接口透传，能打到任何需要 csrf 的写端点，使用前必须确认参数

## 上游文档与许可

- 接口文档整理自 [inkn/bilibili-API](https://github.com/inkn/bilibili-API)（`SocialSisterYi/bilibili-API-collect` 的 fork，原仓库 2026-01-28 因律师函关停删档），遵循其 **CC BY-NC 4.0**：禁止商业使用，转载请注明来源
- 本仓库代码（`scripts/bili.py`、workflows）为 MIT；两者边界见 [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)
- 项目仅供学习与测试，请勿滥用；与哔哩哔哩官方无隶属关系

## 使用风险

- 接口来自网页端，可能随站点改版失效；失效时返回码会变化，不要靠猜
- 高频请求可能触发风控（`-412`、`601`），请控制频率，不要用于刷量或批量操作他人账号
- 因使用本项目导致的账号处罚、数据丢失或合规问题由使用者自行承担
