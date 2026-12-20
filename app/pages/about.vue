<script setup lang="ts">
useHead({ title: '数据来源与更新' })
const { health, state, stale } = useStatus()
</script>
<template>
  <div class="wrap about">
    <div class="intro">
      <div class="eyebrow"><i />Data sources</div>
      <h1>数据来源与更新</h1>
      <p>
        计划每日北京时间 08:00 检查。时间默认
        UTC+8，来源只披露日期时保留原日历日期。检查时间包含接入条件检查，授权不足时不会发起采集。
      </p>
      <p>
        上游更新仅采用官方标注。最近同步指成功获取并校验，内容无变化时沿用已有快照。检查超过 48
        小时会提示逾期。
      </p>
    </div>
    <section v-for="k in sources" class="source-row">
      <div class="section-head">
        <h2>
          <a :href="credits[k][1]" target="_blank" rel="noopener">{{ credits[k][0] }} ↗</a>
        </h2>
        <span
          class="chip"
          :class="{ warn: stale(health[k]) || ['blocked', 'failed'].includes(health[k].status) }"
          >{{ state(health[k])
          }}{{ stale(health[k]) && health[k].status === 'blocked' ? ' · 检查逾期' : '' }}</span
        >
      </div>
      <div class="facts">
        <div>
          <small>记录数</small><b>{{ num(health[k].count) }}</b>
        </div>
        <div>
          <small>{{
            k === 'usage'
              ? '统计截止日覆盖 · UTC'
              : k === 'arena'
                ? '文本风格控制榜发布日'
                : '模型发布日期覆盖'
          }}</small>{{ health[k].span.join(' 至 ') || '暂无' }}
        </div>
        <div>
          <small>数据截至</small>{{ k === 'usage' ? health[k].span[1] + ' UTC' : '未单列披露' }}
        </div>
        <div>
          <small>{{ k === 'usage' ? 'API 响应生成' : '上游更新' }}</small>{{
            displayTime(health[k].upstream)
          }}
        </div>
        <div><small>最近成功同步</small>{{ displayTime(health[k].synced) }}</div>
        <div><small>最近检查</small>{{ displayTime(health[k].checked) }}</div>
      </div>
      <p v-if="health[k].message" class="warn">
        {{ health[k].message }} {{ health[k].count ? '· 保留上次有效数据' : '' }}
      </p>
      <p>{{ credits[k][3] }}</p>
      <p v-if="k === 'eci'">
        可核验单项 {{ health.eci.runs }} 条，已披露的运行开始时间从
        {{ displayTime(health.eci.runSpan?.[0]) }} 至
        {{ displayTime(health.eci.runSpan?.[1]) }}。模型日期覆盖不等于历史榜单覆盖。
      </p>
      <p v-if="k === 'usage'">
        Source: OpenRouter (openrouter.ai/rankings), as of
        {{ health.usage.upstream || health.usage.span[1] }}.
        {{
          health.usage.version === 'Top 10'
            ? '当前为日、周、30 日三榜各十条公开近似值。日榜 API 等待密钥。'
            : '每日 Top 50 与其他模型合计。'
        }}
      </p>
      <p v-if="k !== 'models' && health[k].count">
        可靠关联 {{ health[k].linked }} 条，其余保留原始身份。{{
          k === 'arena'
            ? '各类别合计 ' + num(health.arena.total || 0) + ' 条。'
            : k !== 'usage'
              ? '可选评测快照 ' + (1 + health[k].history.length) + ' 份。'
              : ''
        }}
      </p>
      <p class="credit">
        <span>{{ credits[k][2] }}</span><a v-if="health[k].count" :href="'/' + k + '.json'" download
          >下载数据 ↗</a
        ><a v-if="k === 'eci'" href="/eci-inputs.json" download>拟合输入（非原始均分）↗</a
        ><a
          v-if="k === 'arena'"
          href="https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset"
          >数据集说明 ↗</a
        >
      </p>
    </section>
    <h2>OpenRouter · 模型与价格</h2>
    <p>
      采集于 {{ priceTime }}。按<a class="blue" href="https://openrouter.ai/api/v1/models"
        >官方 API</a
      >
      的 prompt、completion 标价换算美元 / 百万
      Token。未含缓存、服务变体及附加费用。日榜数据许可仅适用于聚合榜单。
    </p>
    <h2 class="mt-8">Epoch AI · 专题数据</h2>
    <div class="scroll">
      <table>
        <thead>
          <tr>
            <th>指标与来源</th>
            <th>观测量</th>
            <th>数据范围</th>
            <th>采集时间</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="m in indicators">
            <td>
              <a :href="sourceUrl(m.page)" class="blue">{{ m.title }} ↗</a>
            </td>
            <td>{{ num(m.count) }}</td>
            <td>{{ m.start }} — {{ m.end }}</td>
            <td>{{ displayTime(m.captured) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <div class="notice">
      <h3>如何阅读这些数据</h3>
      <p>
        模型技术档案以 Epoch AI 为主，结合 Arena、ECI 和 OpenRouter
        补充已确认身份的记录。评测来自各独立机构，不合并分数。联合署名不表示每家机构都在所有列出的地区设有办公室。地球节点是地区代表位置，未列出地点的记录保留在库中。
      </p>
      <p>
        灵境对 Epoch AI 的 Data on AI models、Capabilities &amp; benchmarking、Arena Leaderboard
        Dataset 及 OpenRouter 榜单及 Epoch AI 专题数据进行了筛选、翻译、关联、排序与可视化，依据
        <a class="blue" href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>
        使用。模型本身的许可另计。地球边界采用 Natural Earth 1:110m，仅供概略定位。
      </p>
    </div>
  </div>
</template>
