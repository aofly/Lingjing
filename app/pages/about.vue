<script setup lang="ts">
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
      {{
        profiles.length
      }}
      份有厂商资料的模型档案，记录名称、系列、能力特点和原始出处。即使模型已停止服务，档案仍可查阅。另有
      {{ models.length - profiles.length }} 个平台补充条目，供扩展检索和对比。
    </p>
    <h2>如何读懂时间和系列</h2>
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
    <h2>评测与排名</h2>
    <p>
      采用 OpenRouter 返回的
      <a href="https://artificialanalysis.ai/methodology/intelligence-benchmarking"
        >Artificial Analysis</a
      >
      指数。综合智能、编程智能体、多语言、工程、财会及法律均为独立指标。各榜按对应指数降序排列，缺失值不参与排名。评测设置和版本可能变化，分数不代表实际任务成功率。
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
