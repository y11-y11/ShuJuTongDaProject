import { defineStore } from 'pinia'

export const useAppStore = defineStore('app', {
  state: () => ({ appName: '数据通达' }),
})
