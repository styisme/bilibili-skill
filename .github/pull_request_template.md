## 这个 PR 做了什么

<!-- 一句话说明目的；关联 Issue 用 #123 -->

## 自查清单

- [ ] 已说明 AI 参与程度（哪些文件由 AI 生成、哪些经过人工改写）
- [ ] 已在目标环境完成编译（`python -X utf8 -m py_compile scripts/bili.py`）
- [ ] 离线单元测试通过（`python -X utf8 -m unittest discover -s tests -v`），改纯函数时已补用例
- [ ] 已在真实环境调用过受影响接口（只读贴返回摘要，写操作说明是否已清理）
- [ ] 安全敏感代码已人工逐行审阅（Cookie/凭据读取、URL 拼接、写操作、文件写入、workflows 权限）
- [ ] 文档已同步（`SKILL.md` / `references/` / `README` / `CHANGELOG` 按影响面更新）
- [ ] 未提交任何 `SESSDATA`、`bili_jct`、`accessKey`、`refresh` 或账号导出文件

## 验证记录

<!-- 命令、返回码、截图或日志摘要；敏感字段先脱敏 -->
