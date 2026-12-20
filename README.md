# 灵境 Lingjing

**看见智能的进化 · See Intelligence Evolve**

灵境以 Epoch AI 模型数据库为基础，分别观察模型的地理分布、评测、使用量和技术变化。静态 Nuxt 4 站点使用 Vue、TypeScript、Tailwind、Lucide、Canvas 和按需加载的 ECharts，无独立数据库或常驻服务。

## 浏览

- 首页的点阵地球支持拖动、缩放、暂停、地区选择和机构下钻。节点为地区代表位置。联合开发的同一条记录在每个相关地区只计一次，各地区不能直接相加。未披露地理位置、跨国标签和未设坐标的地区保留在模型库。
- 能力全景按单一来源和指标排序。可切换机构最强、最新、全球前十五、全部模型和自选模型，左右键浏览，放大差距时注意纵轴起点。各机构视图按第一署名分组并排除无署名行，同日发布取该指标高分。评测明细保留可用的上游名次，缺少名次时显示当前筛选结果序位。
- 演进图以同一份快照回看模型发布日期，已披露开始时间的单项可以改用实测日。阶梯表示所选区间内累计新高，切换快照会切换整套评分。不同评测版本不会拼接。进化史另有时光地球和六类技术指标。对数纵轴只画有日期、数值为正且单位可按原字段解读的单值，跨领域数据规模的单位可能不同。
- 模型库保留全部原始记录、搜索、收藏和按领域、机构、地区、开放权重、日期筛选。详情列出 Epoch 原始规格、备注和关联观测。对比支持最多四款、规格差异和分享链接。旧站 URL 中的厂商 ID 不复用。
- 模型热度只反映 OpenRouter。模型、机构、窗口的口径均在图旁说明。数据来源与更新页位于 `/about`。

## 数据证据与边界

| 数据集 | 接入与使用条件 |
| --- | --- |
| [Epoch AI, Data on AI models](https://epoch.ai/data/ai-models) | [官方压缩包](https://epoch.ai/data/ai_models.zip) 中的 all_ai_models.csv，全字段保留非空值。首次导入 3,743 行，3,730 行含 Publication date，1950-07-02 至 2026-12-18。库表没有 API 价格列，Training compute cost (2023 USD) 仅指训练计算成本。 |
| [Epoch AI, Capabilities & benchmarking](https://epoch.ai/eci) | [官方压缩包](https://epoch.ai/data/benchmark_data.zip) 的 ECI 表首次导入 273 款，模型日期 2023-02-24 至 2026-12-17。3,179 个拟合输入保留版本、变换后的 performance 与来源。仅用版本唯一对应的 14 个单项原始 mean_score 展示单项，1,173 次匹配中 1,171 次有 Started at。运行日覆盖 2025-01-27 至 2026-12-18。未得到过去每日 ECI 榜单。 |
| [Artificial Analysis](https://artificialanalysis.ai/data-api) | 旧接口已退役。[现行文档](https://artificialanalysis.ai/data-api/docs) 的 /api/v2/language/models 需要密钥，免费套餐不允许公开再分发。只有合同允许以本项目方式公开及归档时才设置 Actions secret AA_API_KEY 和变量 AA_PUBLIC_REDISTRIBUTION=approved。分页读取语言模型的数值评测，保留主要指数版本。未获授权时为 0 条。 |
| [Arena](https://arena.ai/leaderboard/chat/text) | [使用条款](https://arena.ai/terms-of-use) 限制自动获取、复制和分发。未确认允许公开再分发的榜单 API。默认 0 条。只有获得许可时才设置变量 ARENA_PUBLIC_REDISTRIBUTION=approved 和 ARENA_LICENSED_PATH。后者指向运行器已有的获准公开文件。导入约定为 JSON 顶层 updated、version、rows，行包括 id、name、org、可空模型日期 date、按榜单名称索引的 scores 和 ranks。该内部格式不代表存在 Arena 官方接口，尚无自动交付渠道。 |
| [OpenRouter](https://openrouter.ai/rankings) | Source: OpenRouter (openrouter.ai/rankings), as of 2026-12-19. 引用当日公开的 24 小时、7 天、30 天三组 Top 10 近似数值及环比。窗口有重叠，不能形成时间序列。通过 Actions secret OPENROUTER_API_KEY 接入[官方数据 API](https://openrouter.ai/docs/cookbook/administration/data-api)，按接口起点 2025-01-01 请求所有完整 UTC 日的 Top 50 及 other，算占比时含 other。API 的 as_of 是响应生成时间。无密钥时保留上次数据，不自动抓取网站。 |

Epoch AI 两份数据及 OpenRouter 排名按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 署名使用，灵境进行了字段选择、翻译、关联、排序及可视化。模型权重、商标及第三方内容适用各自许可。OpenRouter 的 Token 指输入与输出合计，各厂商的分词器不同，不能解释为请求次数、全球用户或市场份额。

模型 ID 由原始名称及署名生成，重名加发布日期和参考链接。经过 Unicode 规范化、大小写及分隔符处理后，只有名称唯一、首署名机构一致才关联。保留小数点、推理模式、版本和数量级。日榜带日期的永久标识还要求模型日期吻合。歧义、机构缺失或未匹配的评分仍在原榜单，绝不据此创建基础档案。更名可能导致站内 ID 变化。

## 本地运行与检查

使用 Node 24、npm 和 Python 3.12。数据处理只用 Python 标准库，构建不需要上游 API。勿将密钥放入仓库、公开环境变量或前端配置。

~~~sh
npm ci
npm run dev
npm run check
npm run generate
python3 scripts/verify_site.py
python3 -m pip install playwright==1.56.0
python3 scripts/browser_smoke.py
~~~

浏览器回归需本地 Chrome 或 Chromium。Vercel 使用以下构建与验证方式。

~~~sh
NITRO_PRESET=vercel-static npm run generate
python3 scripts/verify_site.py .vercel/output/static
python3 scripts/browser_smoke.py .vercel/output/static
~~~

`npm run data` 离线校验数据与修订指纹，生成精简搜索索引、按 ID 前缀分片的详细档案、独立评测、技术数据和热度。生成物在忽略的 generated/ 目录。所有模型详情都预渲染为 HTML，规范域名为 ai.xingaofei.com。页面中的日期保持上游精度，时刻转为北京时间，OpenRouter 的统计日保留 UTC。

## 刷新与部署

`npm run refresh` 可手动执行。默认分支上的 catalog.yml 每日 UTC 00:00（北京时间 08:00）请求运行，GitHub 可能延迟，亦支持 Run workflow。需要允许 Actions 写入 main，且 Vercel 已连接该分支。PR 只验证离线构建。每次自动发布前检查指纹、重复项、日期、数量、静态链接和浏览器交互。上游失败、覆盖显著下降或日期倒退会保留旧文件。状态写入 data/checks.json，下载失败和缺少配置分别标记。

每份评测变化前将旧快照归档至 data/history，用内容指纹去重。技术库历次修订由 Git 保留，OpenRouter 日榜按上游完整时间序列刷新。只变动检查状态时，Vercel 的 ignoreCommand 比较上次部署与当前提交并跳过重建。生产环境额外读取 main 的检查记录，仅采纳与静态快照指纹相同且检查时间较新的状态。该请求失败时保留静态记录，超过 48 小时提示逾期。实际合并后才能验证定时触发、机器人推送和托管平台的自动部署。

点阵地球沿用 [Natural Earth](https://www.naturalearthdata.com/) 公共领域陆地轮廓，land.png 为 1:110m 陆地掩膜。站点分享图保留原 globe.webp，生成工具为 scripts/globe.html。机构标志来自 [Lobe Icons](https://github.com/lobehub/lobe-icons)，见 [许可](public/logos/LICENSE.txt)。
