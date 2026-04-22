<script setup>
import { computed, onMounted, ref } from 'vue'
import { message } from 'ant-design-vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { BarChart, LineChart, PieChart } from 'echarts/charts'
import {
  GridComponent,
  LegendComponent,
  TitleComponent,
  TooltipComponent,
} from 'echarts/components'
import request from '../utils/request'

use([
  CanvasRenderer,
  BarChart,
  LineChart,
  PieChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
  TitleComponent,
])

const loading = ref(false)
const stats = ref(null)

const articleTrendOption = computed(() => ({
  tooltip: { trigger: 'axis' },
  xAxis: {
    type: 'category',
    data: (stats.value?.article_trend || []).map((item) => item.day || '未知'),
  },
  yAxis: { type: 'value' },
  series: [
    {
      name: '文章发布量',
      type: 'line',
      smooth: true,
      data: (stats.value?.article_trend || []).map((item) => item.count),
    },
  ],
}))

const commentTrendOption = computed(() => ({
  tooltip: { trigger: 'axis' },
  xAxis: {
    type: 'category',
    data: (stats.value?.comment_trend || []).map((item) => item.day || '未知'),
  },
  yAxis: { type: 'value' },
  series: [
    {
      name: '评论数量',
      type: 'bar',
      data: (stats.value?.comment_trend || []).map((item) => item.count),
      itemStyle: { color: '#7c3aed' },
    },
  ],
}))

const categoryOption = computed(() => ({
  tooltip: { trigger: 'item' },
  legend: { bottom: 0 },
  series: [
    {
      name: '分类分布',
      type: 'pie',
      radius: ['45%', '72%'],
      data: (stats.value?.category_distribution || []).map((item) => ({
        name: item.name,
        value: item.article_count,
      })),
    },
  ],
}))

async function loadStats() {
  loading.value = true
  try {
    const { data } = await request.get('/api/dashboard/stats/')
    stats.value = data
  } catch (error) {
    message.error(error.message)
  } finally {
    loading.value = false
  }
}

onMounted(loadStats)
</script>

<template>
  <div class="page-container">
    <a-spin :spinning="loading">
      <template v-if="stats">
        <a-row :gutter="16">
          <a-col
            v-for="(value, key) in stats.overview"
            :key="key"
            :xs="12"
            :lg="6"
            style="margin-bottom: 16px"
          >
            <a-card>
              <div class="muted">{{ key }}</div>
              <div class="stat-value">{{ value }}</div>
            </a-card>
          </a-col>
        </a-row>

        <a-row :gutter="20" style="margin-top: 4px">
          <a-col :xs="24" :xl="12">
            <div class="page-card">
              <h2 class="section-title">文章发布趋势</h2>
              <VChart :option="articleTrendOption" autoresize style="height: 320px" />
            </div>
          </a-col>
          <a-col :xs="24" :xl="12">
            <div class="page-card">
              <h2 class="section-title">评论增长趋势</h2>
              <VChart :option="commentTrendOption" autoresize style="height: 320px" />
            </div>
          </a-col>
        </a-row>

        <a-row :gutter="20" style="margin-top: 20px">
          <a-col :xs="24" :xl="12">
            <div class="page-card">
              <h2 class="section-title">分类分布</h2>
              <VChart :option="categoryOption" autoresize style="height: 320px" />
            </div>
          </a-col>
          <a-col :xs="24" :xl="12">
            <div class="page-card">
              <h2 class="section-title">热门文章</h2>
              <a-table :data-source="stats.hot_articles" :pagination="false" row-key="id" size="small">
                <a-table-column title="标题" data-index="title" />
                <a-table-column title="浏览" data-index="view_count" />
                <a-table-column title="点赞" data-index="likes_count" />
                <a-table-column title="收藏" data-index="favorites_count" />
              </a-table>
            </div>
          </a-col>
        </a-row>
      </template>
    </a-spin>
  </div>
</template>

<style scoped>
.stat-value {
  margin-top: 10px;
  font-size: 28px;
  font-weight: 800;
  color: #111827;
}
</style>
