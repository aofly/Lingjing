<script setup lang="ts">
useSeoMeta({ title: '数据与方法' })
</script>
<template>
  <div class="wrap prose">
    <div class="intro">
      <h1>数据与方法</h1>
      <p>灵境 Lingjing · 看见智能的进化 · See Intelligence Evolve</p>
    </div>
    <h2>收录范围</h2>
    <p>
      本期快照采集于 {{ updated }}（UTC），来自 <a :href="source">OpenRouter Models API</a>，共
      {{ models.length }} 个模型、{{
        providers.length
      }}
      个开发者。平台聚合信息可能与厂商文档不同。本目录未覆盖全部 AI 模型，使用前请核对详情页的来源链接。
    </p>
    <p>
      以平台模型 ID
      为单位，排除带冒号的路由变体、动态别名、已识别的路由器和已到期条目。推荐排序优先展示人工选择的不同系列，再按平台上架时间倒序排列。时间线仅统计当前快照中的模型，日期取平台
      created 字段。
    </p>
    <h2>模型能力与开放性</h2>
    <p>
      根据输出类型分为语言、图像、视频与音频模型，混合输出优先按媒体类型归类。多模态指平台列出了多种输入类型。推理、工具调用与结构化输出取自支持的
      API 参数，未标注不代表模型不具备该能力。开放权重依据 is_open_weight
      字段，商用与再分发权限请另查原始许可证。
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
