# BOSS 直聘求职助手

把个人求职的重复操作打包成可复用的 Agent Skill。输入求职方向、城市配额和公司人数门槛，Agent 通过 BOSS 直聘网页核对职位、跳过已沟通的岗位、发送账号已有的招呼语，并按城市汇报结果。账号本人扫码。首次使用可以只筛选、预览。

## 一句话启动

打开 Codex、TRAE 或豆包工作的**桌面客户端**，在本地会话里复制下面这条消息。助手会拉取项目、打开本机浏览器，并告诉你还需要哪些信息。

> 帮我拉取 https://github.com/pjl05/boss-outreach-skill，按 README 和 AGENTS.md 启动。请用「电脑控制」直接操作我电脑上已安装的 Edge 或 Chrome，打开 BOSS 直聘官网，我自己扫码。请一次告诉我还需要提供什么信息，登录后先帮我预览岗位。

如果你有多个浏览器配置，可以直接加一句「用我的 Edge 个人配置」或「用 Chrome 的求职配置」。指定配置后，助手会在对应窗口操作。

通常只要回复想找的**岗位和城市**。公司人数、经验或薪资门槛可以按需补充。如果要自动沟通，再给出每日数量和开始时间。例如：

> 我想找软件测试和测试开发，深圳优先，其次杭州。公司至少 100 人，优先校招和初级岗位。先看几个岗位，合适的话再安排每天北京时间上午 11 点执行。

助手会在当前客户端能力允许时准备好网页登录和只读预览。收到明确的发送授权后，再使用你在 BOSS 直聘设置的默认招呼语。

## 手动配置（可选）

1. 下载或克隆本项目，用你要操作的浏览器个人资料打开 BOSS 直聘，由账号本人扫码。
2. 将 [config.example.json](config.example.json) 复制为 `config.local.json`。填入实际账号显示名、个人资料、岗位关键词、每日上限和城市上限。示例是每天 12 个，深圳 8 个、杭州 4 个，公司规模至少 100 人，平台已知最后 5 次机会留给本人。公司规模不限时，将 `company_min_employees` 填为 `0`。
3. 在支持本地项目的 Agent 中打开仓库，使用下方的预览提示语。检查职位城市、公司规模和已沟通状态之后，再发起一小批有明确授权的沟通。

> 使用 boss-outreach 技能和本项目的 config.local.json，在配置指定的浏览器窗口核对 BOSS 直聘账号。先预览最多 5 个匹配职位，给我职位链接、城市、公司规模和沟通状态。这一轮只读。

## 客户端需要哪些能力

| 客户端 | 怎么接入 | 怎么运行 |
| --- | --- | --- |
| Codex 桌面端 | 按本地项目打开本仓库，使用项目内的 `.agents/skills/boss-outreach` | 本地会话通过电脑控制打开系统里的 Edge 或 Chrome。手动验证后，可创建本地定时任务。需操作本机浏览器时，让电脑保持唤醒和联网，且桌面端保持运行。 |
| TRAE | 使用桌面端的本地 Agent 会话。需要自动发现技能时，可在设置 → 技能与命令中启用 `.agents` 技能目录。 | 优先用「电脑控制」操作系统里的 Edge 或 Chrome。外部 Chrome 扩展是「浏览器控制」的另一种连接方式，电脑控制可用时可直接从本机打开浏览器。 |
| 豆包工作 | 在工作会话里选「本地电脑」，再发送上面的一句话。 | 用本地电脑操作已安装的 Edge 或 Chrome，由本人扫码。定时能力以当前客户端入口为准。 |

如果本地电脑控制未连接或无权限，助手会说明卡在哪一步。要改用内置或虚拟浏览器时，先确认你愿意在那个浏览器里另行扫码。

参考 [Codex 技能](https://learn.chatgpt.com/docs/build-skills)、[Codex 定时任务](https://learn.chatgpt.com/docs/automations)、[TRAE 技能](https://docs.trae.cn/ide_skills)、[TraeWork 电脑控制](https://docs.trae.cn/work_computer-use)、[TraeWork 浏览器控制](https://docs.trae.cn/work_browser-use)、[TraeWork 定时任务](https://docs.trae.cn/work_automated-tasks)、[豆包工作介绍](https://www.bytedance.com/newsroom/introducing-doubao-work?locale=zh)。

### 定时任务提示语

先把时间、时区和账号填进宿主的定时任务，再使用这段提示语。没有项目文件访问能力的客户端，可同时粘贴技能正文与实际参数。

> 每次运行使用 boss-outreach 技能，读取 config.local.json。已授权在配置的 BOSS 直聘账号中，按配置的城市、职位方向、公司规模与每城及每日上限发起首次沟通，沿用该账号的默认招呼语。先核对账号和本地发送记录，处理任何待确认发送。结束后汇报每城实际成功数。浏览器、账号或发送状态无法核对时暂停，汇报具体原因。

## 发送记录

本地记账脚本使用 Python 3 标准库和 SQLite。它处理额度、发送前占位、发送后确认及跨日去重。要看当天记录，在仓库根目录运行：

```sh
python3 .agents/skills/boss-outreach/scripts/ledger.py --config config.local.json status
```

如有两套账号，为每套配置使用不同且固定的 `account_id`，同时指定各自的浏览器个人资料。本地配置与数据库位于忽略列表内。分享时只提交示例配置、技能和代码。平台验证、登录异常或每日额度用尽时停止该次运行。使用前查看 [BOSS 直聘平台规则](https://about.zhipin.com/agreement)。

## 许可

[MIT](LICENSE)。本项目由社区维护，与 BOSS 直聘及各 Agent 客户端无隶属关系。
