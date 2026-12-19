# 灵境 Lingjing

**看见智能的进化 · See Intelligence Evolve**

灵境帮助用户按任务、能力和预算选择 AI 模型。网页和数据均可静态托管，无需在线数据库、付费 API 或用户账户。计划域名为 `ai.xingaofei.com`。

![灵境模型广场桌面版](docs/home.png)

[查看移动版截图](docs/mobile.png)

## 页面

- 模型广场支持搜索、按输出类型和能力筛选、收藏、排序以及卡片和列表视图。按 `/` 聚焦搜索。
- 模型详情提供输入输出类型、上下文、评测、价格、平台上架日期和来源链接。
- 模型排行按单项指数并列排名。打开「费用分析」可在同一用量下比较费用与得分。
- 模型对比支持分享最多四个模型的组合、只看差异和估算累计文本用量的费用。
- 进化时间线展示当前目录的月度上架数量。点击柱形或选择月份可查看模型明细。

## 本地运行

使用 Node.js 24、npm、Python 3.12 及自带 SQLite 3.38+。Python 仅使用标准库。

```sh
npm ci
npm run data
npm run dev
```

提交前验证以下步骤。

```sh
npm run check
npm run generate
python3 scripts/verify_site.py
python3 -m http.server 4173 --directory .output/public
```

Nuxt 4、Vue 3、TypeScript、Tailwind CSS 和 Lucide 负责界面。ECharts 的 SVG 渲染器按页面加载。所有模型详情在构建时生成 HTML，包含独立标题、描述、规范链接和 JSON-LD。

## 数据

`npm run refresh` 联网更新归一化快照。日常开发与构建直接读取 Git 中的快照，可离线复现。快照的第一行为来源和 UTC 采集日期，其余每行是一个模型，按 ID 排序以便审查差异。

1. `scripts/catalog.py` 从 [OpenRouter Models API](https://openrouter.ai/api/v1/models) 获取在架条目，过滤动态路由、变体与过期记录。按平台 ID 计数。价格与上架日期均为平台口径。
2. 校验唯一性、日期、模态、价格及覆盖率。记录数跌幅超过 10% 或综合指数样本少于 10 个时停止更新，先核查上游变动。
3. `data/snapshot.jsonl` 导入 SQLite，再按上架时间生成 `data/export/models.json`。静态站分发 `/catalog.sqlite` 和 `/models.json`。SQLite 的 models 表保留完整 record JSON 和常用可查询列。
4. Git 保存各次快照。使用 `git log -- data/snapshot.jsonl` 查阅历史。当前时间线使用在架条目的平台上架日期，无法还原项目采集前已经移除的记录，也不能当作厂商正式发布时间。

详情页和 `/about` 说明数据口径。评测来自 OpenRouter 返回的 Artificial Analysis 字段，漏测记为 null。模型输出类型决定所属分区。价格以美元每百万文本 Token 计，按请求收费的模型分开记录。收藏、对比和主题偏好只存于本机浏览器。实际下单前应核对供应商的实时费率与授权。

## 自动化和部署

GitHub Actions 在 PR 和 main 推送时验证静态产物。工作流进入默认分支后，每天 UTC 03:27 计划采集一次，也可以手动触发。更新任务仅在 main 上运行，需允许 GitHub Actions 写入仓库，受保护分支规则仍然有效。更新先通过测试和构建，再提交数据文件。首次上线前检查一次工作流及托管平台是否收到机器人提交。

在 Vercel 或 Cloudflare Pages 导入 GitHub 仓库，选择 Node.js 24 且含 Python 3.12 的构建环境，使用静态站配置。构建命令为 `npm run generate`，输出目录为 `.output/public`。无需运行 Nitro 服务。绑定计划域名后验证 HTTPS、`/robots.txt`、`/sitemap.xml` 及模型详情页直达。使用其他正式域名时同步修改 nuxt.config.ts 和构建校验中的域名。

## 维护

- 首页精选顺序和指标名称见 `app/utils/catalog.ts`。模型数据不手填进组件。
- 品牌图形见 `public/brand.svg`。首页山峦由 `scripts/landscape.html` 确定性绘制，点击画布即可重新导出 WebP。
- 模型、开发者及 GitHub 标记来自 [Lobe Icons](https://github.com/lobehub/lobe-icons)，授权见 [说明](public/logos/LICENSE.txt)。商标归各自权利人所有。
- 后续优先积累价格历史、引入厂商一手来源并核对不同版本的评测条件。图像、视频和音频应按各自计费单位和专属评测分别扩展。
