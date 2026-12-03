<template>
  <div class="layout">
    <aside class="layout__side">
      <div class="layout__logo">
        <span class="logo-mark">通</span>
        <span>数据通达</span>
      </div>

      <el-menu class="layout__menu" :default-active="activeMenu" router>
        <el-menu-item index="/chat">
          <el-icon><ChatDotRound /></el-icon><span>智能问答</span>
        </el-menu-item>
        <el-menu-item index="/history">
          <el-icon><Clock /></el-icon><span>查询历史</span>
        </el-menu-item>
        <el-menu-item index="/dashboard">
          <el-icon><DataLine /></el-icon><span>数据看板</span>
        </el-menu-item>
        <el-menu-item v-if="auth.isAdmin" index="/eval">
          <el-icon><TrendCharts /></el-icon><span>评测看板</span>
        </el-menu-item>
        <el-menu-item v-if="auth.isAdmin" index="/users">
          <el-icon><User /></el-icon><span>用户管理</span>
        </el-menu-item>
        <el-menu-item v-if="auth.isAdmin" index="/permissions">
          <el-icon><Lock /></el-icon><span>权限管理</span>
        </el-menu-item>
      </el-menu>

      <div class="layout__user">
        <span class="layout__user-name">{{ auth.user?.display_name || auth.user?.username }}</span>
        <el-button link type="primary" @click="logout">退出</el-button>
      </div>
    </aside>

    <main class="layout__main">
      <router-view />
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ChatDotRound, Clock, DataLine, Lock, TrendCharts, User } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const activeMenu = computed(() => route.path)

function logout() {
  auth.logout()
  router.push('/login')
}
</script>

<style scoped>
.layout {
  display: flex;
  height: 100%;
}
.layout__side {
  width: 220px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--da-surface);
  border-right: 1px solid var(--da-border);
}
.layout__logo {
  display: flex;
  align-items: center;
  gap: var(--da-space-sm);
  padding: var(--da-space-lg);
  font-size: var(--da-font-lg);
  font-weight: 600;
}
.logo-mark {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: var(--da-radius);
  background: var(--da-primary);
  color: #fff;
  font-size: var(--da-font-base);
}
.layout__menu {
  flex: 1;
  border-right: none;
}
.layout__user {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--da-space);
  border-top: 1px solid var(--da-border);
}
.layout__user-name {
  font-size: var(--da-font-sm);
  color: var(--da-text-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.layout__main {
  flex: 1;
  overflow: auto;
  padding: var(--da-space-lg);
}
</style>
