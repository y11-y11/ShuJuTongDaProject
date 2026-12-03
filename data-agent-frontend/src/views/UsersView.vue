<template>
  <div class="users">
    <div class="users__head">
      <el-input v-model="keyword" placeholder="搜索用户名" clearable style="width: 240px" @keyup.enter="load" />
      <el-button type="primary" @click="load">搜索</el-button>
      <el-button type="primary" @click="openCreate">创建用户</el-button>
    </div>

    <el-table v-loading="loading" :data="items" border>
      <el-table-column prop="username" label="用户名" min-width="120" />
      <el-table-column prop="display_name" label="显示名" min-width="100" />
      <el-table-column prop="role" label="角色" width="100" />
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'">{{ row.is_active ? '启用' : '禁用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="170" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="openRole(row)">改角色</el-button>
          <el-button link :type="row.is_active ? 'danger' : 'success'" @click="toggleStatus(row)">
            {{ row.is_active ? '禁用' : '启用' }}
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="users__pager">
      <el-pagination v-model:current-page="page" :page-size="pageSize" :total="total" layout="prev, pager, next, total" @current-change="load" />
    </div>

    <el-dialog v-model="createVisible" title="创建用户" width="460px">
      <el-form label-width="80px">
        <el-form-item label="用户名"><el-input v-model="createForm.username" /></el-form-item>
        <el-form-item label="密码"><el-input v-model="createForm.password" type="password" show-password /></el-form-item>
        <el-form-item label="角色">
          <el-select v-model="createForm.role">
            <el-option label="viewer" value="viewer" />
            <el-option label="analyst" value="analyst" />
            <el-option label="admin" value="admin" />
          </el-select>
        </el-form-item>
        <el-form-item label="显示名"><el-input v-model="createForm.display_name" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" @click="create">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="roleVisible" title="修改角色" width="360px">
      <el-select v-model="roleForm.role" style="width: 100%">
        <el-option label="viewer" value="viewer" />
        <el-option label="analyst" value="analyst" />
        <el-option label="admin" value="admin" />
      </el-select>
      <template #footer>
        <el-button @click="roleVisible = false">取消</el-button>
        <el-button type="primary" @click="changeRole">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { createUser, listUsers, updateUserRole, updateUserStatus } from '@/api'
import type { User } from '@/types'

const items = ref<User[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = 20
const keyword = ref('')
const loading = ref(false)

const createVisible = ref(false)
const createForm = reactive({ username: '', password: '', role: 'viewer', display_name: '' })

const roleVisible = ref(false)
const roleForm = reactive({ id: '', role: 'viewer' })

async function load() {
  loading.value = true
  try {
    const data = await listUsers(page.value, pageSize, keyword.value || undefined)
    items.value = data.items
    total.value = data.total
  } catch (e) {
    ElMessage.error((e as Error).message)
  } finally {
    loading.value = false
  }
}

function openCreate() {
  createForm.username = ''
  createForm.password = ''
  createForm.role = 'viewer'
  createForm.display_name = ''
  createVisible.value = true
}

async function create() {
  if (!createForm.username || !createForm.password) return
  try {
    await createUser({ ...createForm })
    ElMessage.success('已创建')
    createVisible.value = false
    load()
  } catch (e) {
    ElMessage.error((e as Error).message)
  }
}

function openRole(row: User) {
  roleForm.id = row.id
  roleForm.role = row.role
  roleVisible.value = true
}

async function changeRole() {
  try {
    await updateUserRole(roleForm.id, roleForm.role)
    ElMessage.success('已更新角色')
    roleVisible.value = false
    load()
  } catch (e) {
    ElMessage.error((e as Error).message)
  }
}

async function toggleStatus(row: User) {
  await ElMessageBox.confirm(`确定${row.is_active ? '禁用' : '启用'}用户 ${row.username}？`, '提示', { type: 'warning' })
  try {
    await updateUserStatus(row.id, !row.is_active)
    ElMessage.success('已更新')
    load()
  } catch (e) {
    ElMessage.error((e as Error).message)
  }
}

onMounted(load)
</script>

<style scoped>
.users {
  display: flex;
  flex-direction: column;
  gap: var(--da-space);
}
.users__head {
  display: flex;
  gap: var(--da-space-sm);
}
.users__pager {
  display: flex;
  justify-content: flex-end;
}
</style>
