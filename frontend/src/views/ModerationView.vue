<script setup>
import { onMounted, reactive, ref } from 'vue'
import { message, Modal } from 'ant-design-vue'
import request from '../utils/request'

const loading = ref(false)
const moderating = ref(false)
const comments = ref([])
const filters = reactive({
  status: 'pending',
  article: '',
})
const reviewVisible = ref(false)
const reviewForm = reactive({
  id: null,
  status: 'approved',
  moderation_reason: '',
})

async function loadComments() {
  loading.value = true
  try {
    const { data } = await request.get('/api/comments/', {
      params: {
        status: filters.status || undefined,
        article: filters.article || undefined,
      },
    })
    comments.value = data.results || data || []
  } catch (error) {
    message.error(error.message)
  } finally {
    loading.value = false
  }
}

function openReview(record, statusValue) {
  reviewForm.id = record.id
  reviewForm.status = statusValue
  reviewForm.moderation_reason =
    statusValue === 'approved' ? '人工审核通过' : '人工审核拒绝'
  reviewVisible.value = true
}

async function submitReview() {
  moderating.value = true
  try {
    await request.post(`/api/comments/${reviewForm.id}/moderate/`, {
      status: reviewForm.status,
      moderation_reason: reviewForm.moderation_reason,
    })
    message.success('审核结果已提交')
    reviewVisible.value = false
    await loadComments()
  } catch (error) {
    message.error(error.message)
  } finally {
    moderating.value = false
  }
}

function confirmDelete(record) {
  Modal.confirm({
    title: '确认删除评论？',
    content: `将删除来自 ${record.user?.username || '未知用户'} 的评论`,
    async onOk() {
      try {
        await request.delete(`/api/comments/${record.id}/`)
        message.success('评论已删除')
        await loadComments()
      } catch (error) {
        message.error(error.message)
      }
    },
  })
}

onMounted(loadComments)
</script>

<template>
  <div class="page-container">
    <div class="page-card" style="margin-bottom: 20px">
      <h2 class="section-title">评论审核</h2>
      <a-row :gutter="12">
        <a-col :xs="24" :md="8">
          <a-select
            v-model:value="filters.status"
            allow-clear
            placeholder="审核状态"
            :options="[
              { value: 'pending', label: '待审核' },
              { value: 'approved', label: '已通过' },
              { value: 'rejected', label: '已拒绝' },
            ]"
            style="width: 100%"
          />
        </a-col>
        <a-col :xs="24" :md="10">
          <a-input
            v-model:value="filters.article"
            placeholder="按文章 slug 筛选评论"
            @pressEnter="loadComments"
          />
        </a-col>
        <a-col :xs="24" :md="6">
          <a-button type="primary" block @click="loadComments">刷新评论</a-button>
        </a-col>
      </a-row>
    </div>

    <div class="page-card">
      <a-spin :spinning="loading">
        <a-table :data-source="comments" :pagination="false" row-key="id">
          <a-table-column title="文章 ID" data-index="article" key="article" />
          <a-table-column title="用户" key="user">
            <template #default="{ record }">
              {{ record.user?.username || '-' }}
            </template>
          </a-table-column>
          <a-table-column title="评论内容" data-index="content" key="content" :ellipsis="true" />
          <a-table-column title="状态" key="status">
            <template #default="{ record }">
              <a-tag
                :color="
                  record.status === 'approved'
                    ? 'green'
                    : record.status === 'rejected'
                      ? 'red'
                      : 'orange'
                "
              >
                {{ record.status }}
              </a-tag>
            </template>
          </a-table-column>
          <a-table-column title="审核说明" data-index="moderation_reason" key="moderation_reason" />
          <a-table-column title="操作" key="actions" width="240">
            <template #default="{ record }">
              <a-space wrap>
                <a-button size="small" type="primary" @click="openReview(record, 'approved')">
                  通过
                </a-button>
                <a-button size="small" danger ghost @click="openReview(record, 'rejected')">
                  拒绝
                </a-button>
                <a-button size="small" danger @click="confirmDelete(record)">删除</a-button>
              </a-space>
            </template>
          </a-table-column>
        </a-table>
      </a-spin>
    </div>

    <a-modal v-model:open="reviewVisible" title="提交审核结果" @ok="submitReview" :confirm-loading="moderating">
      <a-form layout="vertical">
        <a-form-item label="审核状态">
          <a-select
            v-model:value="reviewForm.status"
            :options="[
              { value: 'approved', label: '通过' },
              { value: 'rejected', label: '拒绝' },
            ]"
          />
        </a-form-item>
        <a-form-item label="审核说明">
          <a-textarea v-model:value="reviewForm.moderation_reason" :rows="4" />
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>
