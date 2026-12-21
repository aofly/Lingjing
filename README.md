# 灵境 Lingjing · Global AI Observatory

**看见智能的进化 · See Intelligence Evolve**

灵境是一个全球人工智能发展观测与研究平台。以模型为起点，沿着厂商、算力、硬件与应用追溯技术变化。使用 Nuxt 4、Vue、TypeScript、Tailwind、Canvas、按需加载的 ECharts 与离线 Python 数据管线。无需常驻服务器。

[数据审计、授权与验收记录](docs/ACCEPTANCE.md) · [在线数据说明](https://ai.xingaofei.com/about)

## 探索路径

| 入口 | 可研究的问题 |
| --- | --- |
| 首页 `/` | 哪些地区有模型、数据中心、GPU 集群或芯片进口记录？不同机构如何分别评测模型？同一评测下，给定输入或输出预算能获得怎样的能力？ |
| 模型库 `/models` | 搜索名称、开发者、版本与路由，按领域、地区、开放权重和日期查找。详情列出档案来源、已知参数、相关评测、价格及热度。 |
| 能力评测 `/rankings` | 按厂商、自选模型或单项研究，浏览明细与上游名次，分享筛选视图。首页只使用最新有效版本。 |
| 热度与对比 `/usage`、`/compare` | 分开观察 OpenRouter 模型与厂商 Token 用量。选择至多四款模型对比已披露的规格、价格和评测。 |
| 产业 `/industry` | 探索公司年化营收、投后估值、股权融资、人员、用户、支出及岗位等序列。 |
| 算力 `/compute` | 对照设施建设节点、电力、集群与持有、使用两种算力口径。 |
| 硬件 `/hardware` | 比较张量峰值和理论能效，观察出货、进口、晶圆、CoWoS 与 HBM。 |
| 应用 `/impact` | 阅读科研披露、数学研究用途、美国调查及安全披露统计。 |
| 进化史 `/timeline` | 按年份回放已发布模型的地理变化，查看实际发榜、能力前沿、训练规模及四个主题的长期序列。地球年份只约束模型地图。 |
| 来源 `/about` | 查询采集日期、统计范围、上游链接和缺失原因。 |

**榜单读法**　固定顺序为 Artificial Analysis、Arena、Epoch AI，按该次序选择有可用数据的来源。默认展示主要指标前 30 条，保留配置与上游名次。Arena 的实际历届榜单分方法时期读取。以模型发布日期回看当期评分和按单项实测日排列是两种不同分析。价格按每百万 Token 美元标价，前沿线取预算内最高分，仅含能关联且所选价格为正的模型。推理强度、缓存和服务路由可能改变实际成本。

**地球读法**　拖动旋转、按钮缩放，选择标记或地区列表查看关联记录。节点为代表位置。联合开发在每个相关地区计一次，地区不能直接相加。未公开地点或缺坐标的对象留在目录。H100e 为等效算力，不能解释为真实卡数。数据中心与集群可能重叠。芯片进口仅显示目的地，不能由此推断最终部署地点。

## 本地运行

使用 Node 24、npm、Python 3.12。日常构建只需已提交的正式数据，不需要第三方密钥。

~~~sh
npm ci
npm run dev
~~~

~~~sh
npm run check
npm run generate
python3 scripts/verify_site.py
python3 -m pip install playwright==1.56.0
python3 scripts/browser_smoke.py
~~~

浏览器测试使用系统 Chrome 或 Chromium。设置 `LINGJING_SCREENSHOTS` 为已有目录可以保存截图。Vercel 使用下列等效命令。

~~~sh
NITRO_PRESET=vercel-static npm run generate
python3 scripts/verify_site.py .vercel/output/static
python3 scripts/browser_smoke.py .vercel/output/static
~~~

## 数据与部署

- `npm run data` 离线验证内容指纹、日期、数值和覆盖，再生成搜索索引、路由、按 ID 前缀分片的档案和按指标拆分的研究数据。生成目录 `generated/` 不入库。所有模型页预渲染，规范域名为 ai.xingaofei.com。
- 维护者运行 `python3 -m pip install pyarrow==22.0.0` 后可用 `npm run refresh` 检查上游。仅刷新阶段需要 Parquet 读取器。评测和技术档案由 `scripts/sync.py` 与 `epoch.py`、`arena.py` 获取，专题及报价经 `feeds.py`、`research.py` 处理，`identities.py` 和 `catalog.py` 统一关联与投影。
- [工作流](.github/workflows/catalog.yml) 在 main 每日 UTC 00:00 即北京时间 08:00 请求运行，亦可手动触发。GitHub 可能延迟。PR 仅离线检查。刷新失败保留上次有效记录，状态与内容分开存储。无业务数据变化时跳过安装前端依赖和重建，Vercel 的 ignoreCommand 同样忽略单独的检查记录变化。
- 更新作业需要仓库允许 Actions 向 main 写入以及 Vercel 连接该分支。仅在授权范围内将变量和密钥放入 [Actions 设置](https://github.com/aofly/Lingjing/settings/secrets/actions)。OpenRouter 历史需要 `OPENROUTER_API_KEY`。AA 需要 `AA_API_KEY`，且必须先取得涵盖本项目公开展示、机器可读再分发和历史存储的书面许可，才可将仓库变量 `AA_PUBLIC_REDISTRIBUTION` 设为 `approved`。完整条件见[授权说明](docs/ACCEPTANCE.md)。
- `data/checks.json` 区分检查、成功同步、上游更新时间与内容修订。生产站点只在修订相同且检查时间更新时采用 main 的检查结果。外部读取失败沿用本地记录。页面时刻按北京时间显示，纯日期保留原精度，平台统计日按 UTC。

## 署名

[Epoch AI 数据](https://epoch.ai/data)、[Arena Leaderboard Dataset](https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset) 及 [OpenRouter 聚合榜](https://openrouter.ai/data) 的适用数据按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 署名。灵境进行了筛选、翻译、匹配、单位转换和可视化。各模型、商标、另有限制的数据及模型路由 API 分别遵守原条款。

地球沿用 [Natural Earth](https://www.naturalearthdata.com/) 公共领域 1:110m 陆地掩膜，加入陆地边界概略线。品牌分享图为 globe.webp，生成工具见 scripts/globe.html。品牌图标取自 [Lobe Icons](https://github.com/lobehub/lobe-icons) 的[矢量资产](public/logos/LICENSE.txt)，旗帜取自 [flag-icons](https://github.com/lipis/flag-icons) 的 [MIT 许可图形](public/flags/LICENSE.txt)。缺少映射时回退至首字或留空。
