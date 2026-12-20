# 灵境 · 数据审计与产品验收

核验日期为 2026-12-20。本文记录本次版本，后续数量以各页的来源日期与分支中 `data/checks.json` 为准。基线为 [main 的 1aa7616](https://github.com/aofly/Lingjing/commit/1aa7616334270bd46dc3e2932a20b69d36a70dd6)。[草稿 PR #3](https://github.com/aofly/Lingjing/pull/3) 独立审阅，不自动合并。

## 审计与定位

原站已有 Nuxt 静态页面、Epoch 模型档案、ECI 与部分实际单项记录、点阵地球、对比与公开用量快照。模型索引只从 Epoch AI Models 建立，外部评测只能尝试回链。Arena 依赖未提供的授权文件。AA 使用通用模型路径。OpenRouter 原日榜请求从 2025 年一次拉取至今，执行日实际返回 HTTP 400，请求 718 天，超过 366 天限制。榜单侧接入和目录侧补录都需改变。

现将研究入口组织为首页、模型、产业、算力、硬件、应用、进化史。模型下仍直接提供评测、热度和对比。专题使用同一套指标切换、图表、对象详情、关联资料与目录，避免把一个 CSV 对应成一页。折线图默认展示当前目录前五项，可勾选至多六项。对象末次观测日期不同，侧栏逐项标出日期。详情是研究页内的选择状态，支持带查询参数的链接。导航路径和读图方法见 [README](../README.md)。

## 四类来源

### Arena

- [官方数据集](https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset) · [本次修订](https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset/tree/89fca2b172af5547b5a42d9bf00dbd719fc05545) · 2026-12-19 更新 · CC BY 4.0。按上游发榜日，不假定每天有新榜。读取元数据后按 SHA 下载，检查许可与可用的 LFS 校验和。无需第三方镜像或网页抓取。
- 最新 26 组配置共 157 个榜单或类别、32,991 条观测。文本风格控制综合榜于 12 月 18 日发布，共 431 条。默认按上游名次展示前 30 条，保留同名行、并列、评测配置、评分区间、许可和上游提供的票数、观测数或会话数。不同类别、配置或版本不混分。429 条明确关联，两个同名同厂商的 Qwen3.8-27B 行未强配。
- 全量历史限两个文本综合榜。原始榜 2023-05-08 起 262 期、60,120 行，风格控制榜 2024-08-28 起 202 期、55,808 行。两系列均到 2026-12-18。464 指两榜发布期数之和，日历日可能重复。其余分类只接最新截面。2024-01-09、2025-05-16、2025-07-23 作为 Elo 与 Bradley–Terry、风格控制基准调整、频率重加权的分段边界。按各段实际发布日展示，不插补每日得分，追踪缺席或同名歧义时断线。后续方法改变仍需人工核对分段。
- 官方 Parquet 对照检查覆盖全部当前记录的榜单、模型、组织、日期、排名和分值，以及两份历史的日期、模型、排名、分值和重复次数。主榜另以回归测试核对区间、许可和票数。

### Epoch AI

[官方目录](https://epoch.ai/data) 当次共 17 项，16 项进入管线。页面和 README 标注的开放数据按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用，署名 Epoch AI 及各表所列原始来源。原始 CSV、ZIP 和 GZ 格式及路径见 [research.py](../scripts/research.py) 与 [epoch.py](../scripts/epoch.py)。目录的更新日与表内观测截止日经常不同，未公布固定频率时按实际版本检查。

- [AI Models](https://epoch.ai/data/ai-models) · [ZIP](https://epoch.ai/data/ai_models.zip) 的 all_ai_models.csv 非空字段，共 3,743 行，3,730 行有发布日期，1950-07-02 至 2026-12-18。技术指标保留原档案，多值不压成单值。训练计算成本按 2023 年美元估计。
- [Capabilities & benchmarking](https://epoch.ai/eci) · [ZIP](https://epoch.ai/data/benchmark_data.zip) · [ECI 方法](https://github.com/epoch-research/eci-public)。273 行 ECI，模型日 2023-02-24 至 2026-12-17，257 行有确切关联，16 行缺开发者。3,179 个拟合输入保留版本、转换值和来源。14 类单项只展示版本唯一对应的原始均分，1,173 次匹配，1,171 次有运行日期。当前 ECI 按发布日期回看，未取得历史每日 ECI 榜。训练算力、参数量和训练成本分别有 99、126、21 个有对应数值的 ECI 样本。选择偏差与估算误差存在，图表只表达关联。
- [ChatGPT Usage](https://epoch.ai/data/chatgpt-usage) · YouGov 对未经授权的 AI 摄取或抓取有明确限制。仅检查使用条件，未导入用户记录，也未打包工作簿。应用页提供原研究链接。进一步使用须向 YouGov 取得许可并确认可公开范围。

另 14 项生成 23 个指标、8,424 个观测。下表按通过筛选的指标行计数，不能当作互不重叠的公司、芯片或用户数。按原始文件重跑规范化，逐表核对压缩存档和前端输出。

| 研究项目与源文件 | 有效观测 | 观测范围 | 采用的口径 |
| --- | ---: | --- | --- |
| [年化营收](https://epoch.ai/data/ai-companies) · [ai_companies.zip](https://epoch.ai/data/ai_companies.zip) | 40 | 2023-03-01 至 2026-11-30 | USD。按报告时点的收入速度折算全年，仅含公司整体。与财年实收和经常性收入有别。 |
| [投后估值](https://epoch.ai/data/ai-companies) · [ai_companies.zip](https://epoch.ai/data/ai_companies.zip) | 47 | 2021-05-28 至 2026-11-19 | USD。只计已完成交易，估值按融资交割日排列。 |
| [股权融资](https://epoch.ai/data/ai-companies) · [ai_companies.zip](https://epoch.ai/data/ai_companies.zip) | 48 | 2019-03-11 至 2026-11-19 | USD。单轮一级市场股权融资额，排除债务及未完成交易。 |
| [人员规模](https://epoch.ai/data/ai-companies) · [ai_companies.zip](https://epoch.ai/data/ai_companies.zip) | 31 | 2016-12-31 至 2026-09-30 | 人。公司整体人数，排除单独部门和外包人员口径。 |
| [年度算力支出](https://epoch.ai/data/ai-companies) · [ai_companies.zip](https://epoch.ai/data/ai_companies.zip) | 3 | 2022-12-31 至 2024-12-31 | USD。仅使用上游列出的年度合计，可能包括数据费用。各公司披露范围有差异。 |
| [周活跃用户](https://epoch.ai/data/ai-companies) · [ai_companies.zip](https://epoch.ai/data/ai_companies.zip) | 14 | 2023-03-25 至 2026-09-29 | 人。按产品分别记录，各产品用户可能重叠。 |
| [在招职位](https://epoch.ai/data/frontier-lab-hiring) · [frontier_lab_hiring.zip](https://epoch.ai/data/frontier_lab_hiring.zip) | 449 | 2026-03-18 至 2026-12-13 | 个。OpenAI 与 Anthropic 官网每天仍开放的岗位数，源数据延迟七天。职位数不等于实际招聘人数。 |
| [数据中心算力](https://epoch.ai/data/ai-data-centers) · [data_centers.zip](https://epoch.ai/data/data_centers/data_centers.zip) | 516 | 2018-12-18 至 2026-12-01 | H100e。追踪设施的建设节点估算，排除未来规划。H100e 表示等效算力，不能视作实际卡数。 |
| [电力容量](https://epoch.ai/data/ai-data-centers) · [data_centers.zip](https://epoch.ai/data/data_centers/data_centers.zip) | 519 | 2018-12-18 至 2026-12-01 | MW。追踪设施的建设节点估算，排除未来规划。H100e 表示等效算力，不能视作实际卡数。 |
| [GPU 集群](https://epoch.ai/data/gpu_clusters.csv) · [gpu_clusters.csv](https://epoch.ai/data/gpu_clusters.csv) | 251 | 2014-06-01 至 2025-07-22 | H100e。按首次运行日标记可唯一识别的集群版本，排除重名及已被替代的记录。扩建可能覆盖既有资源，不与数据中心相加。 |
| [算力所有者](https://epoch.ai/data/ai-chip-owners) · [ai_chip_owners.zip](https://epoch.ai/data/ai_chip_owners.zip) | 207 | 2022-03-31 至 2025-12-31 | H100e。按所有者和芯片设计商分别估算累计持有量。采用中位数及第 5 至 95 百分位，排除未完整季度。 |
| [算力使用者](https://epoch.ai/data/ai-chip-users) · [ai_chip_users.zip](https://epoch.ai/data/ai_chip_users.zip) | 11 | 2023-12-31 至 2025-12-31 | H100e。实验室年末可用算力估算中位数，括号范围为第 5 至 95 百分位。与所有权分开统计。 |
| [张量计算性能](https://epoch.ai/data/machine-learning-hardware) · [ml_hardware.zip](https://epoch.ai/data/ml_hardware.zip) | 71 | 2017-05-01 至 2026-09-30 | TFLOP/s。仅使用 Tensor FP16/BF16 峰值规格。按产品发布日展示，能效以标称 TDP 折算。封装与设备形态有差异，非实测吞吐。 |
| [理论能效](https://epoch.ai/data/machine-learning-hardware) · [ml_hardware.zip](https://epoch.ai/data/ml_hardware.zip) | 65 | 2017-05-01 至 2026-09-30 | GFLOP/s/W。仅使用 Tensor FP16/BF16 峰值规格。按产品发布日展示，能效以标称 TDP 折算。封装与设备形态有差异，非实测吞吐。 |
| [累计芯片销量](https://epoch.ai/data/ai-chip-sales) · [ai_chip_sales.zip](https://epoch.ai/data/ai_chip_sales.zip) | 73 | 2022-03-31 至 2026-06-30 | 枚。按设计商估算累计出货量。采用中位数及第 5 至 95 百分位，排除未完整季度。 |
| [芯片进口](https://epoch.ai/data/ai-chip-imports) · [ai_chip_trade.zip](https://epoch.ai/data/ai_chip_trade/ai_chip_trade.zip) | 3,942 | 2022-03 至 2026-06 | H100e。按海关记录估算的季度进口算力。排除暂定值和欧盟汇总，目的地不一定是最终使用地。 |
| [逻辑晶圆](https://epoch.ai/data/ai-chip-components) · [ai_chip_components.zip](https://epoch.ai/data/ai_chip_components.zip) | 43 | 2024-03-31 至 2026-03-31 | 片。按芯片设计商估算的季度需求中位数及第 5 至 95 百分位。仅覆盖上游研究范围。 |
| [CoWoS 封装](https://epoch.ai/data/ai-chip-components) · [ai_chip_components.zip](https://epoch.ai/data/ai_chip_components.zip) | 43 | 2024-03-31 至 2026-03-31 | 片。按芯片设计商估算的季度需求中位数及第 5 至 95 百分位。仅覆盖上游研究范围。 |
| [HBM 成本](https://epoch.ai/data/ai-chip-components) · [ai_chip_components.zip](https://epoch.ai/data/ai_chip_components.zip) | 43 | 2024-03-31 至 2026-03-31 | USD。按芯片设计商估算的季度需求中位数及第 5 至 95 百分位。仅覆盖上游研究范围。 |
| [论文披露 AI 使用](https://epoch.ai/data/ai-research-use) · [ai_research_use_monthly.csv](https://epoch.ai/data/ai_research_use_monthly.csv) | 224 | 2020-01 至 2026-11 | %。arXiv 的数学、物理与统计论文，bioRxiv 的生物学论文。按月计算明确披露使用的比例，实际使用可能更广。 |
| [数学研究用途](https://epoch.ai/data/arxiv) · [math_acknowledgment_trends_monthly.csv.gz](https://epoch.ai/data/math_acknowledgment_trends_monthly.csv.gz) | 322 | 2023-01 至 2026-10 | %。arXiv 数学全文样本，按用途披露的论文占全部样本之比。同一篇可涉及多种用途，排除不完整月份。 |
| [美国公众态度](https://epoch.ai/data/polling/2026-11) · [polling_on_ai_usage_nov_2026.csv](https://epoch.ai/data/polling/polling_on_ai_usage_nov_2026.csv) | 5 | 2026-11 至 2026-11 | %。2026 年 11 月美国调查全样本加权结果。面对日常生活中 AI 的普及，受访者有何感受？ |
| [漏洞披露](https://epoch.ai/data/cve) · [cve_monthly_by_cna.csv](https://epoch.ai/data/cve/cve_monthly_by_cna.csv) | 1,457 | 2020-01 至 2026-12 | 条。CVE 月度披露量，按编号分配机构汇总各严重等级。披露变化无法直接归因于 AI，当月可能尚不完整。 |

当前对公司披露与媒体资料保留来源类型、已披露区间与引用，部分公司只有少数观测。对有预测的设施表排除未来节点，但日期已过也不表示竣工已核实。合计 101 座有算力节点的设施。GPU 集群原表 482 行，标准样本筛掉被替代、重名、可能重复或缺日期与指标的对象后保留 251 行。220 行有参考坐标。硬件原表 183 行，张量峰值 71 行，有 TDP 可算理论能效的 65 行。无跨精度排名。没有将一张卡、一颗芯片和整套集群折算成同一硬件排名。调查只取 2026 年 11 月美国全样本中一题，未推断其他国家或其他调查波次。CVE 只统计月度披露数量，最新月份可能未结束。

### Artificial Analysis

[免费入口](https://artificialanalysis.ai/data-api) · [官方文档](https://artificialanalysis.ai/data-api/docs) · [V2 OpenAPI](https://artificialanalysis.ai/api/v2/openapi) · [Data Platform Terms](https://artificialanalysiscdn.com/legal/ProDataPlatformTerms.pdf) 第 2.3、2.4、2.5 及 5 节。

- 请求 `/api/v2/language/models/free` 无密钥返回 401。免费配额为共享范围内每固定 24 小时 100 次，从首次请求起算，分页亦消耗额度。适配器读取 pagination、intelligence_index_version、model_creator、release_date、evaluations、pricing 与 performance_v3。按同一版本收集有数值的指数，保留各项原名、速度和延迟。仅做官方契约与离线测试，未实测带密钥的模型数量、字段完整度或账号配额，公开结果为 0。
- 带署名图表与有限引用的许可不能推导出公开批量 JSON、Git 历史、下载和竞争性评测产品的许可。更高 API 套餐本身也不足以确认这些权利。本次未购买服务、未调用用户密钥、未纳入受限数据。
- 请通过 [AA 商务联系入口](https://artificialanalysis.ai/data-api#contact) 说明站点 ai.xingaofei.com、公开仓库 aofly/Lingjing、静态可下载 JSON、模型排名与比较、每日自动更新及历史归档，请求对这些用途的书面授权，明确署名、保留期与再分发范围。若只取得图表授权，应保持本适配器关闭。取得完整许可后，在 [Actions Secrets](https://github.com/aofly/Lingjing/settings/secrets/actions) 检查或添加 `AA_API_KEY`，再在 [Variables](https://github.com/aofly/Lingjing/settings/variables/actions) 设置 `AA_PUBLIC_REDISTRIBUTION=approved`。失去许可时须及时撤下已公开产物及归档，关闭变量不会清除 Git 历史。

### OpenRouter

- [模型接口](https://openrouter.ai/api/v1/models) 无需密钥。此次响应 479 条，排除服务变体、动态别名及平台内部路由后保留 328 条基础路由，全部关联。使用事实性元数据与基础输入、输出标价，未复制整份接口描述。按十进制将 prompt、completion 每 Token 美元乘一百万，缓存、额外请求费用与提供方差异另计。两次抓取间有 4 条基础路由变价，最终与后一次响应逐项复核。该接口不套用榜单的开放许可，见 [平台条款](https://openrouter.ai/terms)。
- Source: OpenRouter (openrouter.ai/rankings), as of 2026-12-19. 当前沿用仓库内 24 小时、7 天、30 天三个 Top 10 的近似 Token 值，30 条均可关联。占比只在各自十条之内计算。窗口重叠，不能连成时间序列。平台内输入加输出 Token 不等于 API 次数、用户数或全球市场份额。
- [Data API](https://openrouter.ai/docs/cookbook/administration/data-api) 聚合榜按 CC BY 4.0。每密钥每分钟 30 次、每账户每天 500 次。实际请求超窗返回 400，缩短窗口后无凭据为 401。请在 [密钥页](https://openrouter.ai/settings/keys) 创建普通 API Key 并写入 Actions Secret `OPENROUTER_API_KEY`。会话读取仓库密钥名称遇到权限不足，无法确定两个 Secret 在 GitHub 端是否已存在，请勿把密钥发到对话里。
- 适配器从 2025-01-01 起按最多 365 天分段至前一完整 UTC 日。后续滚动回查最近 31 天，早于该窗口的修订需另行回填。检查响应版本、窗口、每日上榜项和 other。日榜份额分母含 other，厂商分子只含可见上榜型号。未上榜日断线。该路径只有离线契约测试，尚无实测鉴权历史，未用快照拼接趋势。

## 身份与质量控制

原先没有共同目录准入机制。DeepSeek V4.1 Flash 1214、MiniMax M4 均不在当次 Epoch 模型库与 ECI 中，旧代码即使读到热度名称也不会生成档案、搜索条目和静态路由。现先建立 Epoch 主记录，再按有开发者和可靠名称的正式来源补充模型。公开日榜永久标识仅在可验证时回链。两例都通过真实浏览器搜索、加入对比并核对价格。

| 模型 | OpenRouter 固定路由 | 站内路径 | 输入 / 输出美元每百万 Token |
| --- | --- | --- | ---: |
| DeepSeek V4.1 Flash 1214 | deepseek/deepseek-v4.1-flash-20261214 | /model/ba652ecdd2f4 | 0.034 / 0.60 |
| MiniMax M4 | minimax/minimax-m4-20261203 | /model/671dd4f5dac3 | 0.80 / 3.10 |

- 模型索引 4,473 行，含 730 个补充档案。3,758 行有日期。平台上架与模型发布分开。Epoch ID 由原名和署名生成，重名补日期和参考链接。补录使用首署名品牌、Unicode 规范名，保留日期、版本号、十进制与数量级。仅移除识别出的末尾括号配置进行基础档案关联，评分行保留原配置。只对已知别名归一，不以近似字符串强行链接。未建全球穷尽的法人、收购和家族谱系。模型更名、上游移除或后来被 Epoch 收录可能改变补录 ID。
- 组织按角色存储，所有者、使用者、开发者、芯片厂商互不代替。多方署名按首位着色，原档案保留完整署名。地区来自开发者来源字段或已核验品牌映射，旗帜不表示训练地点。严格开源需单独核对许可和发布内容，开放权重与明确的 MIT、Apache 许可保留原始依据。未知状态不默认闭源。
- 地理视图聚合到有代表坐标的地区，设施数量、集群数、季度进口 H100e 各自独立，未绘制推测贸易流。选中 GPU 集群地区时单独标出上游有经纬度的记录，点可能重叠，位置精度随来源而异。数据中心以国家及原始地址表示，资料不能确认的运营商不推断。模型地球按年份回放，产业和设施历史在各自指标图中查看。
- 各来源独立校验日期、重复项、数量、数值范围和指纹。专题校验区间、经纬度、百分比以及单个指标覆盖。主要数据总量下降超过 10% 或关键覆盖不足会拒绝替换，需人工审查上游变更。缺失和零分开。单位、名称、来源角色和统计方法变更仍需审阅。部分单文件来源的许可变化须人工核对。
- 下载阶段根据可用 ETag 或 Hugging Face 修订跳过未变资源，建设时间表需重新判断日期。无版本标识时会重新下载并比较指纹。只在数据内容变化时更新正式文件。ECI 与获授权 AA 旧版按内容指纹压缩，Arena 官方历史按修订保留，静态输出按榜单和时期拆分。默认风格控制时期前三名摘要约 49 KB，用户追踪模型或查看完整榜单时才读全期。历史压缩文件变动时 Git 仍可能增加存储，需要长期观察。

## 工程与浏览器验收

| 项目 | 本次结果 |
| --- | --- |
| 上游一致性 | 从原包读取的 3,743 份模型非空档案逐条相等，273 个 ECI 分数与官方表一致。专题再处理与 Arena 逐项核对见上文。价格和固定路由与最后采用的官方响应一致。 |
| 真实刷新 | 第二轮联网检查有 19 个分区内容未变。AA 与用量分别报告授权或密钥缺失。随后单独更新了变价路由。没有以缺失数据覆盖有效分区。 |
| 离线构建 | Node 24、Python 3.12，npm ci、npm run check、Nuxt 类型检查、Vercel 静态预渲染与 Python 静态校验。17 项单元与契约测试通过。模拟超时、缺指标和坏响应的测试会主动打印 failed，测试断言检查旧数据保留。 |
| 静态产物 | 4,473 个模型详情、11 个研究及入口页。核对 4,484 条规范网址、站点地图、结构化数据、页面载荷、资源、404 与站内链接。总文件大小约 138 MB，含预渲染与按需读的全量资料。未发现 AA 数据文件、密钥环境变量名、鉴权请求头或 YouGov 工作簿。 |
| 真实浏览器 | 在生成的静态文件上用 Playwright 驱动 Chromium 156。1440×1040 桌面与 390×844 移动视口逐页打开，检查主题、导航、图表、控制项、横向溢出、控制台与失败请求。另测 360、768 与 1280 像素宽。移动端为触控或视口模拟，未做实体手机多浏览器认证。 |
| 研究操作 | 旋转、暂停、拖动、缩放、标记和地区选择、四个图层、三源切换、主榜 30 根柱在桌面无横向滚动、键盘导航、中文单项、历史日期与完整榜、价格三种视图、ECI 实测日及系列前缀、两款重点模型搜索与对比、23 个指标切换、年份回放和训练算力对照。 |
| 跨页路径 | 从美国进入 Colossus 2，从 MiniMax M4 进入公司投后估值，从 xAI Colossus Memphis Phase 3 进入 NVIDIA H100 SXM5 80GB。公司入口根据专题中的真实品牌生成。硬件名称无法精确匹配时不冒充已确认的关联。 |
| 性能 | 实测平板首页初始请求未下载研究明细、模型档案分片或完整历史。当前风格控制历史正文约 5.08 MB，前三名摘要 49,229 字节。地球限制设备像素比，离屏停止绘制，尊重减少动态效果。仍有两个超过 500 kB 的压缩前脚本块以及 Nuxt CSS sourcemap 弃用警告。未测真实低端设备帧率。 |
| 发布边界 | GitHub Actions 拉取请求校验与 Vercel 预览可在 PR 的 Checks 中复查。PR 不运行带密钥的同步与 main 写回。手动触发和定时任务受 main 分支条件保护，本次未合并或生产部署，因而未验证合并后的定时调度、机器人写回与线上自动部署。 |

地球原有 49 个代表位置。本次按原始英文国名完全匹配 [Natural Earth Admin 0 Countries 1:10m](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-0-countries/) 的 NAME、NAME_LONG、ADMIN、NAME_EN 或 FORMAL_EN，补充 177 个 LABEL_X、LABEL_Y 和中文标签。边界为 [1:110m 陆地界线](https://www.naturalearthdata.com/downloads/110m-cultural-vectors/110m-admin-0-boundary-lines/)。251 个集群中 237 个有地区，涉及 31 个地区。219 个进口统计项中最近一期 113 项为正，111 项有可用代表位置。Bonaire 和未指明地区保留于目录。零值不点亮，未列入统计不能视作零。

## 运行截图

以下为本次开发期间从静态站截取的缩略图。原图按页面与交互状态另行交付。

![灵境首页与模型地球](screens/home.webp)

![全球模型能力全景及实际榜单统计](screens/ranking.webp)

![预算下的能力前沿与发展概览](screens/price.webp)

![训练算力与 Epoch AI ECI](screens/training.webp)

![产业、算力、硬件和科研应用](screens/topics.webp)

![移动端深色主题](screens/mobile.webp)
