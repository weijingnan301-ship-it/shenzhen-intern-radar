# 深圳实习/继任雷达（shenzhen-intern-radar）

一个给自己用的「深圳实习 / 继任机会监控」MVP。

当前完成 **Stage 1**：公众号 → RSS → 关键词过滤 → 命令行输出。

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
   打分排序    标题命中 > 正文命中；标题出现城市名再加分
```

## 快速开始

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp config.example.yaml config.yaml
# 编辑 config.yaml，把 feeds 里的地址换成你自己的 RSS 订阅地址

python -m radar fetch
python -m radar fetch --json --limit 5
```

输出示例：

```
共 1 条命中：

1. [6.0] 深圳南山 招继任 互联网运营实习 急招
   某公众号 · Thu, 18 Dec 2026 10:00:00 +0800
   https://example.com/posts/1
```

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

## 项目结构

```
radar/
  __init__.py
  __main__.py        # python -m radar
  cli.py             # argparse: fetch
  config.py          # YAML 配置 + 默认关键词
  models.py          # Post 数据模型
  filters.py         # 关键词过滤 + 打分
  pipeline.py        # collect → filter
  sources/rss.py     # RSS 2.0 / Atom 解析
tests/               # 11 个测试
config.example.yaml
```

## 测试

```bash
python -m pytest -q
```

## Roadmap

- [x] **Stage 1**：公众号 RSS → 关键词过滤 → 命令行输出
- [ ] **Stage 2**：LLM 结构化提取（公司/岗位/地点/薪资/急迫度）+ 四维打分 + 可信度（反诈）分级
- [ ] **Stage 3**：飞书机器人每日推送 + 本地 Mac 定时任务
- [ ] 小红书数据源接入（xhs / xhs-cli-headless，先验证数据源）
- [ ] GitHub 公开仓库 + 复盘

## 合规与免责声明

本项目仅供学习交流与个人求职信息整理使用，不用于商业用途或转载。
抓取第三方内容时请遵守目标平台协议与法律法规，并自行承担相应风险。
配置、cookie、token 只放在 `config.yaml` / `.env`（均已 gitignore）。
