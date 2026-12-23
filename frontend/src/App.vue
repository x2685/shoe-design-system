<template>
  <el-config-provider :locale="zhCn">
    <ErrorBoundary>
      <router-view />
    </ErrorBoundary>
  </el-config-provider>
</template>

<script setup>
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import ErrorBoundary from './components/ErrorBoundary.vue'
</script>
