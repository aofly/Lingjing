# 灵境 Lingjing

**看见智能的进化 · See Intelligence Evolve**

灵境记录全球 AI 模型的能力与发展历史。用户可以从一个模型出发，了解它解决什么问题，沿系列回看重要变化，再与其他模型比较。网站使用静态文件，无需账户或在线数据库。计划域名为 `ai.xingaofei.com`。

![灵境首页](docs/home.png)

[全景图](docs/panorama.png) · [当前旗舰](docs/flagships.png) · [品牌系列](docs/brand.png) · [移动版](docs/mobile.png) · [模型档案](docs/profile.png)

## 产品结构

- 首页的点阵地球连接六个代表模型。全球模型全景默认显示近两年各品牌在 ECI 上的新高。「当前旗舰」将编辑选取的通用代表款与同品牌同指标的最高纪录并排展示。「历史峰值」可按截止日查看各品牌的累计纪录，点击品牌下钻到系列。点按空白处看同期表现，点按节点看详情。选择「全部模型」查看所有受测版本，或按品牌、系列、型号组合观察。横轴可切换为另一项评测。底部可以选择时间、播放、暂停，分享链接保留当前观察范围。选择「官方发布」可探索图像、视频、音频和科学模型。
- 模型库沿用筛选、搜索、排序、收藏及列表视图。按 `/` 聚焦搜索。可单独查看有官方资料的档案。
- 详情页说明模型定位、输入输出、系列演进和评测，分开标注官方事件与第三方平台上架时间。平台规格与费用按需展开。
- 进化史按年份、系列和领域浏览官方资料。年度柱形统计收录节点，不能代表行业发布总量。
- 能力评测按单项指数排序。模型对比支持最多四个模型、差异筛选与链接分享。收藏和偏好保存在浏览器本地。

全景图上方的节点随选择范围与回放进度变化。「图中最高」只比较当前可见的纵轴数值，同分取首次达到的节点。按左右方向键逐点浏览，Home 和 End 跳到首尾。点位重叠时可从详情的「附近」菜单切换。评测页的分数可在全景定位，对比页可选共同指标，进化史支持带领域、系列与年份回到全景。

## 本地运行

使用 Node.js 24、npm 和 Python 3.12（自带 SQLite 3.38+）。数据脚本仅使用标准库。

```sh
npm ci
npm run data
npm run dev
```

提交前运行以下检查。最后一条命令可在本机查看纯静态版本。

```sh
npm run check
npm run generate
python3 scripts/verify_site.py
python3 -m http.server 4173 --directory .output/public
```

Nuxt 4、Vue 3、TypeScript、Tailwind CSS 和 Lucide 负责界面。全景图以 SVG 和本地 Logo 绘制，采用响应式坐标和标签避让，数据点不抖动。其他页面按需使用 ECharts。详情页在构建时生成独立 HTML、规范链接和 JSON-LD。

## 收录与维护

### 官方资料档案

`data/registry.jsonl` 每行是一份经人工整理的档案。收录标准包括领域代表性、技术变化和一手资料可核查性。保留重要早期版本和已停止服务的模型。更新档案时遵循以下规则。

1. 选用稳定的 `id`，格式为组织/型号，用于详情页、收藏和分享。填写开发者、名称、系列、领域、能力标签及简短中文说明。系列表示同一产品脉络，不推断训练继承关系。
2. 在 `official` 填写官方公告、模型卡、论文或更新日志的 HTTPS 地址。如果日期来自另一份官方记录，另填 `dateSource`。用 `released` 和 `event` 同时说明日期和事件种类。预览、正式发布、研究公布、官方服务上线和版本更新须区分。无法核实的日期留空。
3. 只有确认对应同一版本时才填写可选的 `route`。没有平台记录的模型直接填写输入、输出和权重状态。平台下架后，已有档案、简介、来源与历史继续保留，失效的平台指标会清空。
4. 运行 `npm run data`，检查 JSON 与来源。首页选取顺序在 `app/utils/catalog.ts` 中维护。仅有第三方记录的条目不会自动进入首页精选或进化史。

### 身份和时间

- `provider` 保留机构署名，`brand` 用于品牌导航，`family` 表示进化史系列，`series` 表示更细的产品线。例如 Claude 系列下的 Claude Opus 有独立的能力轨迹。没有可靠系列信息时保留空值。不同版本不能仅凭名称相似或发布日期接近合并。
- 补齐已有观测的一手资料时沿用原站内 ID，并在 `data/epoch-links.json` 显式锁定同一模型。论文首提交记录 arXiv 首版日期，和产品上线、平台上架、评测日期分开。档案或平台与 Epoch 权重标注相反时，`weightConflict` 为真，详情与对比并列展示。
- `/platform-history.jsonl` 保存平台快照的变化。按路由排序再对规范化 JSON 计算 SHA-256，采集日不参与计算。首次为基线，之后记录变更路由 ID 和各项 AA 覆盖量。上次至少 10 条的单项覆盖下降超过 10%、日期回退或历史与旧文件不符时停止更新。价格为平台基准字段，路由下架不等于产品停服。

### 旗舰与评测的边界

- `data/flagships.json` 记录选取日和品牌到档案 ID 的映射。参考官方档案中面向复杂任务的通用产品定位、版本和发布事件，每品牌选择一款近期代表作，保留预览标记。人工复核时一起更新日期与选择，自动刷新不更改旗舰。无共同版本的测评留空，不借用旧版本或同系列成绩。
- 历史峰值按模型日累计至截止日，包含当日，同分取首次达到者，同日同分按稳定 ID 排序。回看来自单一快照，补测成绩可能晚于截止日。选择双轴时仅在交集中计算纵轴纪录，品牌峰值面板独立使用单项指标。全部模型的分母是当前时段与筛选范围内的 Epoch 样本。开放权重筛选不跨用官方档案和 Epoch 标注。
- `data/export/epoch-history.jsonl` 以原始压缩包 SHA-256 标识连续版本，首次为基线，之后记录覆盖量、增删、既有模型 ECI 调整数量和单项观测变化的模型数。同一上游版本连续刷新不重复写入。可用 `git log -S <SHA256> -- data/export/epoch.json` 定位导出版本，复查对应原始观测。历史记录不当作新的评分数据。

### 全景数据

数据由 [Epoch AI](https://epoch.ai/) 提供。来源为 [Epoch Capabilities Index](https://epoch.ai/eci) 与 [Capabilities & benchmarking](https://epoch.ai/benchmarks)，依据 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 筛选、重排、翻译、关联模型。本站不分发试题或日志。

- `scripts/epoch.py` 获取[上游压缩包](https://epoch.ai/data/benchmark_data.zip)，也可通过 `--archive 文件路径` 读取本地副本。导出 `data/export/epoch.json`，记录采集日、压缩包 SHA-256、题集及文件名。当前数据随代码提交，离线构建无需请求第三方。
- 从 `epoch_capabilities_index/eci_scores.csv` 读取指数、估计区间、模型日期和权重。由 `processed_data_for_eci.csv` **只确定对应的 model_version**，不使用经过变换的 performance。回到七个原始表，按 Model version 唯一匹配，保留 mean_score、运行 ID 和测试开始时间。图上单项显示为均分乘以 100。FrontierMath 版本与难度分开。推理预算、工具等可能有差异，不把横纵轴合成为总分。
- `data/epoch-links.json` 逐个关联已核对的模型与站内 ID。新型号默认使用 epoch/ 独立标识，不做近似匹配。品牌与系列是导航分组，原始机构在 org 字段。新增品牌、重命名或版本调整时，检查映射与图标，重新运行采集。缺少官方资料时，Epoch 日期不写入 released。
- 纪录演进按当前指标、开放性和双轴交集筛选，按模型日期升序、同日分数降序保留各品牌严格新高，最后裁剪时间范围。连线只是连接观测记录。回放基于同一份快照，不能还原当日的榜单。ECI 会随新增数据重新拟合。可用 `git log -- data/export/epoch.json` 回溯快照，勿拼接不同快照的分数。
- `/epoch.json` 与 SQLite 的 epoch、epoch_metadata 表提供同一份观测。构建检查唯一性、记录范围、原始数据关联、静态详情页与图标。刷新时若单项记录或总量下降超过 10%，暂停写入，检查上游变化。

### 平台补充与分发

`npm run refresh` 依次更新 Epoch 与 [OpenRouter 平台数据](https://openrouter.ai/api/v1/models)，过滤路由变体、已知动态路由器和过期记录，写入 `data/snapshot.jsonl`。更新前检查唯一性、日期、模态、价格和覆盖率。数量下降超过 10% 或综合指数少于 10 条时停止。已有快照允许离线复现。

`scripts/catalog.py` 优先使用档案定义的身份与官方日期，再按显式映射关联平台观测值。未匹配的记录标为平台补充条目，保留检索、收藏与比较能力。Git 保存每次变更，可用 `git log -- data/` 查阅。平台补充评测来自平台返回的 Artificial Analysis 指数，未测留空，禁止跨不同测试口径相加。

- `/models.json` 使用 schemaVersion 4。顶层 `platform` 记录平台采集时间与来源。模型的 `released` 是官方事件日，`listed` 是平台 UTC 上架日。原始平台日期不会用于填补官方日期。
- `/catalog.sqlite` 从上述资料生成。模型表包含完整 record JSON 以及品牌、系列和产品线等常用查询列。SQLite 在构建时生成，无需提交二进制文件。
- 网站的 `/about` 说明能力、权重、排名和费用口径。

## 自动化与部署

GitHub Actions 在 PR 和 main 推送时验证静态产物。工作流进入默认分支后，每天 UTC 03:27 更新两份数据，也可手动触发。更新任务仅在 main 上运行，需允许 GitHub Actions 写入仓库，受保护分支规则仍然有效。官方档案独立维护。首次上线后检查工作流及托管平台是否收到机器人提交。

浏览器回归测试使用本地 Chrome 或 Chromium。在静态生成后安装 Python Playwright 并运行 `python3 scripts/browser_smoke.py`，脚本自动启动临时本地服务器并检查互动、深链接、移动布局和图表挂载。

### Vercel 预览

[Vercel 的首次部署规则](https://vercel.com/docs/deployments/environments#first-deployment)规定，新项目首次部署会进入 Production，即使指定 Preview 也一样。只做预览时，请使用已有部署记录的灵境项目。若项目没有部署记录，先在本地预览，不要直接导入或部署灵境。

1. 在 Vercel 选择个人 Hobby 项目，确认生产分支为 `main`，项目根目录为仓库根目录。使用 Nuxt.js 和 Node.js 24.x，关闭 Output Directory 覆盖。无需额外环境变量、数据库或定时任务。
2. 在 **Deployments → Create Deployment** 选择 `feat/lingjing-explorer` 的最新提交，确认目标为 **Preview**。若 Git 集成已自动生成对应提交的预览，直接使用该部署。
3. 在 Ready 后打开该部署的预览地址。刷新 `/model/openai--gpt-5`，检查 `/?focus=openai/gpt-5#panorama`、`/rankings`、`/compare`、`/timeline`、`/models` 和 `/about` 的下载链接。不要选择 Promote to Production 或绑定域名。

`vercel.json` 使用 `npm ci` 和随仓库提交的快照构建。Nitro 的 `vercel-static` 预设生成 Build Output API v3 配置与 `.vercel/output/static`，校验失败会中止部署。本地常规构建和 Cloudflare Pages 仍使用 `npm run generate` 与 `.output/public`。可在本地复现 Vercel 静态构建并检查交互。

```sh
npm ci
NITRO_PRESET=vercel-static npm run generate
python3 scripts/verify_site.py .vercel/output/static
python3 scripts/browser_smoke.py .vercel/output/static
```

规范链接和站点地图保留计划域名 `ai.xingaofei.com`，不会自动绑定域名。正式上线时再验证域名、HTTPS、`/robots.txt` 和 `/sitemap.xml`。

## 视觉资产

点阵标志位于 `public/brand.svg`。首页地球使用 [Natural Earth](https://www.naturalearthdata.com/) 公共领域陆地轮廓。浏览器打开 `scripts/globe.html` 加载地理数据后可点击导出 WebP。进化史沿用 `scripts/landscape.html` 绘制的点阵山峦。模型和开发者标志来自 [Lobe Icons](https://github.com/lobehub/lobe-icons)，授权见 [说明](public/logos/LICENSE.txt)。商标归各自权利人所有。
