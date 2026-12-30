# magi-2-5-api - MAGI-2.5 API 集成
Python 3.10+ + Node.js 22.14+ + TypeScript

beatapi_magi_2_5/ - Python 客户端与双端共享模型标识
examples/ - 两种语言的离线示例
scripts/ - 复制示例构建所需的运行文件
client.cjs - Node.js 请求校验、提交与轮询
client.d.cts - TypeScript 请求与任务契约
SKILL.md - 代理授权和任务恢复规则
PYPI.md - Python 包长描述
pyproject.toml - Python 发布元数据
package.json - 包元数据与离线检查命令
tests/ - 离线契约测试
README.md - 安装、预览和付费操作边界
.github/workflows/ - 提交与拉取请求的离线验证

默认只预览。付费提交需要明确审批与新许可。
超时或冲突时先查历史，不自动重提。
[PROTOCOL]: 变更时更新此头部，然后检查 AGENTS.md
