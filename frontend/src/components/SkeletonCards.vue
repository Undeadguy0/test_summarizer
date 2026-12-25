<script setup lang="ts">
/** Загрузка: shimmer-скелетоны обеих карточек. */
import { IconDoc, IconList } from "./icons";
</script>

<template>
  <section class="card">
    <div class="card-head">
      <h2 class="card-title"><span class="ticon"><IconDoc /></span>Резюме встречи</h2>
    </div>
    <div class="sk" style="width: 96%; height: 12px; margin-top: 2px" />
    <div class="sk" style="width: 88%; height: 12px; margin-top: 10px" />
    <div class="sk" style="width: 62%; height: 12px; margin-top: 10px" />
    <div style="height: 8px" />
    <div class="sk" style="width: 74%; height: 11px; margin-top: 12px" />
    <div class="sk" style="width: 80%; height: 11px; margin-top: 12px" />
    <div class="sk" style="width: 58%; height: 11px; margin-top: 12px" />
  </section>
  <section class="card">
    <div class="card-head">
      <h2 class="card-title"><span class="ticon"><IconList /></span>Задачи</h2>
    </div>
    <div v-for="row in 3" :key="row" class="sk-row">
      <div class="sk" style="width: 18px; height: 18px; border-radius: 6px; flex: none" />
      <div style="flex: 1">
        <div class="sk" style="width: 64%; height: 12px; margin-top: 3px" />
        <div class="sk" style="width: 26%; height: 20px; margin-top: 10px; border-radius: 999px" />
      </div>
    </div>
  </section>
</template>

<style scoped>
.sk-row {
  display: flex;
  gap: 12px;
  padding: 12px 0;
  border-top: 1px solid #eceaf5;
}
</style>
