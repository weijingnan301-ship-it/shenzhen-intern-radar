# 深圳实习/继任雷达（shenzhen-intern-radar）

一个给自己用的「深圳实习 / 继任机会监控」MVP。

当前完成 **Stage 1 + Stage 2 + Stage 3**：公众号 → RSS → 关键词过滤 → LLM 结构化 + 四维打分 + 可信度分级 → 飞书推送 + Mac 定时任务。

## 工作流

```
公众号（we-mp-rss / Wechat2RSS → RSS）
        │
        ▼
   radar fetch  （抓取 + 解析 RSS / Atom）
        │
        ▼
   关键词过滤   必须命中「深圳 / 区」且命中「实习 / 继任 / 急招 / 内推 / 招聘」
        │        排除「已招满」
        ▼
   radar analyze  （DeepSeek：结构化提取 + 四维打分 + 反诈可信度分级）
        │          公司 35% · 薪资 25% · 地点 20% · 急迫度 20%
        ▼
   radar push     （生成 digest → 飞书机器人 webhook）
        │
        ▼
   每日定时     macOS launchd，每天 9:00 自动跑一次
```

## 快速开始

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp config.example.yaml config.yaml
# 编辑 config.yaml，把 feeds 里的地址换成你自己的 RSS 订阅地址

python -m radar doctor     # 体检：每个 feed 是否可达 + 两个 key 是否已设置
python -m radar fetch
python -m radar fetch --json --limit 5

cp .env.example .env
# 在 .env 里填入 DEEPSEEK_API_KEY，然后：
python -m radar analyze

python -m radar push --dry-run    # 只打印 digest，不发飞书
python -m radar push              # 发飞书（需要 .env 里的 FEISHU_WEBHOOK，只推新命中）

./scripts/install_launchd.sh      # 每天 9:00 自动跑（可传 HOUR MINUTE，如 8 30）
```

`fetch` 输出示例：

```
共 1 条命中：

1. [6.0] 深圳南山 招继任 互联网运营实习 急招
   某公众号 · Thu, 18 Dec 2026 10:00:00 +0800
   https://example.com/posts/1
```

`analyze` 输出示例：

```
共分析 1 条：

1. [3.95/5 · 可信度 B] 深圳南山 招继任 互联网运营实习 急招
   示例科技 · 运营实习生 · 深圳南山 · 150元/天
   深圳南山运营实习急招继任
   可信度理由：公众号招聘帖
   https://example.com/posts/1
```

## Stage 2：LLM 结构化提取 + 打分 + 可信度

`radar analyze` 把过滤后的每条帖子发给 DeepSeek（`deepseek-chat`，OpenAI 兼容接口），返回 JSON：

- **结构化字段**：company / role / location / salary / urgency / contact / is_internship / is_succession / summary
- **四维打分（各 0–5）**：company（公司平台）35% · salary（薪资吸引力）25% · location（深圳通勤）20% · urgency（急迫度）20%，加权为 `total`（0–5）
- **可信度（反诈）分级**：A = 信息完整可核验；B = 正常公众号帖、无法完全核验；C = 可疑

规则兜底（不依赖 LLM 的判断）：
- 文案命中「押金 / 培训费 / 报名费 / 先交钱 / 转账 / 刷单 / 身份证号 / 银行卡号 / 验证码」等风险词 → 直接降为 **C**
- 要标 **A**，必须同时有公司名和联系方式，否则降为 **B**

使用环境变量 `DEEPSEEK_MODEL` 可覆盖模型（默认 `deepseek-chat`）。没有 `DEEPSEEK_API_KEY` 时 `radar analyze` 会提示并退出，不会发请求。

## Stage 3：飞书推送 + 本地定时

1. 在飞书群里添加「自定义机器人」，把 webhook 填进 `.env` 的 `FEISHU_WEBHOOK`。
2. 先试跑 `python -m radar push --dry-run`（只打印 digest，不发请求），确认没问题后去掉 `--dry-run`。
3. 本地定时（macOS launchd）：

```bash
./scripts/install_launchd.sh        # 默认每天 9:00
./scripts/install_launchd.sh 8 30   # 每天 8:30
./scripts/uninstall_launchd.sh      # 卸载
```

定时任务运行 `scripts/daily.sh`（等价于 `python -m radar push`），日志写到 `data/daily.log`。
安装脚本会把「装了依赖的 python3」（优先 `.venv/bin/python`）写进 plist 的 `RADAR_PYTHON`；
因为 launchd 的 PATH 只有 `/usr/bin:/bin`，系统自带 python3 没有 httpx 等依赖。
如果自动探测不对，可用 `RADAR_PYTHON=/path/to/python3 ./scripts/install_launchd.sh` 指定。

**去重**：`radar push` 默认把已成功推送的链接记到 `data/seen.json`（可用 `--state` 换路径），
第二天再跑只推「新命中」；已推送过的会被跳过。没有新命中时跳过发送，不会每天重复铺同一条。
只有飞书返回成功才会写入 seen；发送失败不会记录，下次会自动重试。`--dry-run` 也不会写 seen。

## 配置（config.yaml）

`config.yaml` 已被 `.gitignore`，不会上传到 GitHub。

| 字段 | 说明 | 默认 |
| --- | --- | --- |
| `city` | 城市名（仅展示用） | 深圳 |
| `city_keywords` | 命中任一即视为「提到深圳」 | 深圳 + 11 个区/新区 |
| `include_keywords` | 命中任一才算岗位信号 | 实习、继任、急招、内推、招聘 |
| `exclude_keywords` | 命中直接丢弃 | 已招满 |
| `timeout` | 单个 feed 请求超时（秒） | 30 |
| `feeds` | 每个 feed：`name` / `url` / `source` | — |

## 数据源：公众号怎么变成 RSS

微信公众号没有官方 RSS，需要先用现成工具转成 RSS：

- **we-mp-rss**（<https://github.com/rachelos/we-mp-rss>）：自部署，扫码后抓公众号文章并输出 RSS。
- **Wechat2RSS**（<https://wechat2rss.xlab.app/>）：付费现成服务，直接给你 RSS 地址。
- **RSSHub** 的少数公众号路由也可以，但很多已弃用，自行确认。

把你的 RSS 地址填进 `config.yaml` 的 `feeds` 即可（`name` 随便起，`source` 可写 `wechat`）。

### 建议优先订阅的深圳相关公众号

按公开的求职分享整理，建议先在这些号里挑 2–3 个试水（订阅前确认 we-mp-rss / Wechat2RSS 能搜到）：

- **本地宝深圳招聘**、**深圳工多多**、**深圳千里马国际猎头有限公司**：深圳本地岗位信息
- **深大就业**、**深圳市人才服务中心**、**i 优才**：校招 / 国企 / 人才引进
- **应届生求职网**、**国招人才**、**简职HK**：实习与校招汇总
- **罗湖就业**、**龙岗人力资源**、**深圳龙华人资**、**湾区人才港（宝安）**、**坪山工匠园**、**云聘盐田**、**大鹏人才服务**：各区就业号

实习「继任 / 急招」帖更分散，主要出现在 **小红书**（后续阶段再接入）和少量招聘号里。
先用 2–3 个号把「RSS → 过滤 → 打分 → 飞书」跑通，再逐步加号。

## 项目结构

```
radar/
  __init__.py
  __main__.py        # python -m radar
  cli.py             # argparse: fetch / analyze / push / doctor
  config.py          # YAML 配置 + 默认关键词
  models.py          # Post 数据模型
  filters.py         # 关键词过滤 + 打分
  pipeline.py        # collect → filter
  analysis.py        # LLM 结构化 + 四维打分 + 可信度分级
  llm.py             # DeepSeek chat/completions 客户端
  digest.py          # 纯文本每日 digest
  notify.py          # 飞书自定义机器人 webhook
  state.py           # 已推送去重状态（data/seen.json）
  sources/rss.py     # RSS 2.0 / Atom 解析
scripts/
  daily.sh           # 定时入口
  install_launchd.sh / uninstall_launchd.sh
tests/               # 34 个测试
config.example.yaml
```

## 测试

```bash
python -m pytest -q
```

## Roadmap

- [x] **Stage 1**：公众号 RSS → 关键词过滤 → 命令行输出
- [x] **Stage 2**：LLM 结构化提取（公司/岗位/地点/薪资/急迫度）+ 四维打分 + 可信度（反诈）分级（单元测试通过，待真实 API key 实测）
- [x] **Stage 3**：飞书机器人每日推送 + 本地 Mac 定时任务（代码完成，未用真实 webhook/定时实测）
- [ ] 用真实 RSS + DEEPSEEK_API_KEY + FEISHU_WEBHOOK 跑通全链路（待你的配置）
- [x] 每日推送去重（data/seen.json，只推新命中）
- [ ] 小红书数据源接入（xhs / xhs-cli-headless，先验证数据源）
- [x] GitHub 公开仓库 + 复盘

## 合规与免责声明

本项目仅供学习交流与个人求职信息整理使用，不用于商业用途或转载。
抓取第三方内容时请遵守目标平台协议与法律法规，并自行承担相应风险。
配置、cookie、token 只放在 `config.yaml` / `.env`（均已 gitignore）。
