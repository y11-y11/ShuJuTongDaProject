<template>
  <div class="perm">
    <div class="perm__head">
      <el-select v-model="roleFilter" placeholder="全部角色" clearable style="width: 160px" @change="load">
        <el-option label="viewer" value="viewer" />
        <el-option label="analyst" value="analyst" />
        <el-option label="admin" value="admin" />
      </el-select>
      <el-button type="primary" @click="openAdd">添加权限</el-button>
    </div>

    <el-table v-loading="loading" :data="items" border>
      <el-table-column prop="role" label="角色" width="120" />
      <el-table-column label="资源类型" width="120">
        <template #default="{ row }">{{ row.resource_type === 'table' ? '表' : '字段' }}</template>
      </el-table-column>
      <el-table-column prop="resource_name" label="资源名" min-width="160">
        <template #default="{ row }">{{ row.resource_name || row.resource_id }}</template>
      </el-table-column>
      <el-table-column label="操作" width="90" fixed="right">
        <template #default="{ row }">
          <el-button link type="danger" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="addVisible" title="添加权限" width="460px">
      <el-form label-width="80px">
        <el-form-item label="角色">
          <el-select v-model="form.role" style="width: 100%">
            <el-option label="viewer" value="viewer" />
            <el-option label="analyst" value="analyst" />
            <el-option label="admin" value="admin" />
          </el-select>
        </el-form-item>
        <el-form-item label="资源类型">
          <el-select v-model="form.resource_type" style="width: 100%">
            <el-option label="表（table）" value="table" />
            <el-option label="字段（column）" value="column" />
          </el-select>
        </el-form-item>
        <el-form-item label="资源 ID">
          <el-input v-model="form.resource_id" placeholder="table_info.id 或 column_info.id" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addVisible = false">取消</el-button>
        <el-button type="primary" @click="add">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { addPermission, deletePermission, listPermissions } from '@/api'
import type { Permission } from '@/types'

const items = ref<Permission[]>([])
const loading = ref(false)
const roleFilter = ref('')
const addVisible = ref(false)
const form = reactive({ role: 'viewer', resource_type: 'table', resource_id: '' })

async function load() {
  loading.value = true
  try {
    items.value = await listPermissions(roleFilter.value || undefined)
  } catch (e) {
    ElMessage.error((e as Error).message)
  } finally {
    loading.value = false
  }
}

function openAdd() {
  form.role = 'viewer'
  form.resource_type = 'table'
  form.resource_id = ''
  addVisible.value = true
}

async function add() {
  if (!form.resource_id.trim()) return
  try {
    await addPermission({ ...form })
    ElMessage.success('已添加')
    addVisible.value = false
    load()
  } catch (e) {
    ElMessage.error((e as Error).message)
  }
}

async function remove(row: Permission) {
  await ElMessageBox.confirm('确定删除该权限？', '提示', { type: 'warning' })
  try {
    await deletePermission(row.id)
    ElMessage.success('已删除')
    load()
  } catch (e) {
    ElMessage.error((e as Error).message)
  }
}

onMounted(load)
</script>

<style scoped>
.perm {
  display: flex;
  flex-direction: column;
  gap: var(--da-space);
}
.perm__head {
  display: flex;
  gap: var(--da-space-sm);
}
</style>
