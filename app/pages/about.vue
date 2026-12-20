<script setup lang="ts">
const sources = [
  ['官方资料', profiles.length],
  ['Epoch AI', epochData.length],
  ['OpenRouter', models.filter((m) => m.listed).length],
  [
    '两家评测均有成绩',
    models.filter(
      (m) => epochById.has(m.id) && (Object.keys(metrics) as Metric[]).some((k) => m[k] !== null),
    ).length,
  ],
] as const
const disputes = models.filter((m) => m.weightConflict)
useSeoMeta({ title: '数据与方法' })
</script>
<template>
  <div class="wrap prose">
    <div class="intro">
      <h1>数据与方法</h1>
      <p>灵境 Lingjing · 看见智能的进化 · See Intelligence Evolve</p>
    </div>
    <h2>我们如何收录模型</h2>
    <p>
      灵境按模型系列和技术领域选择有代表性的作品，也保留推动行业发展的早期版本。首页由编辑选取不同系列和方向的代表模型，顺序与商业合作、调用量和价格无关。
    </p>
    <p>
      模型库包含
      {{ profiles.length }}
      份有厂商资料的模型档案，记录名称、系列、能力特点和原始出处。即使模型已停止服务，档案仍可查阅。另收录
      Epoch AI 受测模型与平台补充条目，显式关联相同版本。
    </p>
    <div class="source-grid">
      <div v-for="[name, count] in sources" :key="name">
        <span>{{ name }}</span
        ><strong>{{ count }}</strong>
        <i><em :style="{ width: (count / models.length) * 100 + '%' }" /></i>
      </div>
    </div>
    <p>
      以上按 {{ models.length }} 个站内 ID 统计，来源有重叠。双评测覆盖表示同时有 Epoch ECI
      和至少一项 Artificial Analysis 指数。仅同版本才关联，不合成跨来源总分。
    </p>
    <h2>如何读懂时间和系列</h2>
    <p>
      开发者保留机构署名，品牌用于聚合同一品牌下的不同系列。例如 Claude 系列包含 Opus、Sonnet
      等产品线。官方事件按系列浏览，能力轨迹可下钻到产品线。论文首提交采用 arXiv
      记录的第一版提交日，可能与权重或服务上线日不同。
    </p>
    <p>
      进化史只收录能追溯到官方公告、论文或更新日志的节点，区分正式发布、预览、研究公布和版本更新。「百炼上线」「接口上线」仅记录厂商自营服务的开放时间。系列中的先后顺序表示公开时间，不推断训练继承关系。无法核实官方日期时留空。
    </p>
    <p>
      平台上架日期取自 <a :href="source">OpenRouter</a> 的 created 字段，按 UTC
      换算。时区和预先登记等因素可能使它早于或晚于官方记录。平台快照日期为
      {{ updated }}。价格、支持的接口参数、上下文和评测均可能因版本而异。
    </p>
    <h2>模型能力与开放性</h2>
    <p>
      官方档案按主要任务分类，覆盖通用智能、图像、视频、音频和科学计算。平台补充条目按输出模态分类，过滤已知路由器、带冒号的变体、动态别名和过期条目。平台
      ID 按显式映射关联档案，其他条目可能包含同一系列的快照或不同版本。
    </p>
    <p>
      能力短评依据官方资料整理，未独立实测。有关联平台版本时，其输入输出、权重和支持参数采用平台口径。其他档案依据公开材料记录。未标注表示资料不足。开放权重的具体使用权限须查阅模型许可证。
    </p>
    <p v-if="disputes.length">
      {{ disputes.length }} 款模型的权重标注存在来源差异。详情与对比中同时列出两种标注。
      <NuxtLink v-for="m in disputes" :key="m.id" :to="detail(m)" class="mr-3"
        >{{ m.name }} ↗</NuxtLink
      >
    </p>
    <h2 id="epoch">模型全景与 Epoch AI 评测</h2>
    <p>
      全景图覆盖 {{ epochData.length }} 款具有 Epoch
      综合能力指数的通用模型。品牌按模型归属分组，合作机构保留在导出的 org
      字段，系列按产品线归类。全景图的开放权重筛选采用 Epoch 的 Accessibility
      group，官方事件视图与模型库采用档案或平台标注。
    </p>
    <p>
      纵轴可以选择
      <a href="https://epoch.ai/eci">Epoch Capabilities Index（ECI）</a> 或七个独立任务。ECI 由
      Epoch 联合拟合多个评测，Claude 3.5 Sonnet 与 GPT-5 分别锚定在 130 和
      150。指数没有百分比含义，估计区间重叠时，微小差距不足以判断优劣。题集、测试设置和后续补测都可能改变估计。
    </p>
    <p>
      每个单项按 Epoch 计算 ECI 时选择的受测版本，回查
      <a href="https://epoch.ai/benchmarks">Capabilities &amp; benchmarking</a> 对应原始表的
      mean_score，乘以 100
      展示。各任务独立，模型推理预算、工具、配置和测试时间可能有别。双指标视图取交集，不对两项相加。点开详情可查测试版本、日期和记录
      ID。
    </p>
    <p>
      当前旗舰由灵境按官方档案中的产品定位和近期发布情况选取，每个入选品牌一款，含预览，未覆盖所有品牌。选取日期独立于评测快照，缺测不借用其他版本的分数。历史峰值从最早记录累计至截止日，同分保留最先达到者。纪录演进先在筛选后的样本内找出各品牌严格新高，再裁剪时间，同日取最高分。全部模型仅展示所选指标有记录的版本。按
      Epoch 模型日期回看
      {{ epochDay }}
      这一份快照，不代表当日已知成绩。横轴切到能力指标后，时间控件仍按模型日期筛选。官方事件单独展示，平台上架时间不参与绘图。
    </p>
    <p>
      数据来源为 Epoch AI，依
      <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>
      重排、筛选、关联与翻译。<a :href="epochSource">上游数据包</a> 会更新，本站保留
      <a href="/epoch.json">快照与文件校验值</a>。<a href="/epoch-history.jsonl" download
        >版本记录</a
      >按上游压缩包校验值去重，记录首次采集日、各项覆盖量、增删和既有模型成绩修订数量。不同版本的
      ECI 不直接拼接。
    </p>
    <h2>其他评测与排名</h2>
    <p>
      采用 OpenRouter 返回的
      <a href="https://artificialanalysis.ai/methodology/intelligence-benchmarking"
        >Artificial Analysis</a
      >
      指数。综合智能、编程智能体、多语言、工程、财会及法律均为独立指标。各榜按对应指数降序排列，缺失值不参与排名。评测设置和版本可能变化，分数不代表实际任务成功率。
    </p>
    <p>
      <a href="/platform-history.jsonl" download>平台版本记录</a
      >按规范化后的内容去重，保留每项评测的覆盖量，以及新增、下架、价格、权重与评测字段变化的路由
      ID。路由消失不代表模型停止服务。
    </p>
    <h2>价格与单位</h2>
    <p>
      价格取平台 prompt 和 completion 字段，换算为每百万文本 Token
      的美元基准价，展示最多四位有效数字。费用估算使用未格式化的价格。媒体、缓存、推理、阶梯定价与供应商路由可能影响账单。按请求计费的模型单独标注。上下文中的
      K 表示千，M 表示百万，精确数值见详情。
    </p>
    <h2>数据与隐私</h2>
    <p>
      收藏、对比及主题设置仅保存在当前浏览器。分享链接中包含所选模型
      ID。本站无须登录。数据以静态文件提供，欢迎通过 GitHub
      核查变更或反馈错误。模型商标归各自权利人所有。
    </p>
    <div class="flex flex-wrap gap-3 mt-6">
      <a class="btn" href="/models.json" download>下载 JSON</a
      ><a class="btn" href="/catalog.sqlite" download>下载 SQLite</a
      ><a class="btn" href="https://github.com/aofly/Lingjing">项目仓库</a>
    </div>
  </div>
</template>
