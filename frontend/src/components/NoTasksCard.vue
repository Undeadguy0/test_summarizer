<script setup lang="ts">
/** Состояние «Задач не найдено»: спокойная заглушка вместо пустой области. */
import { IconList } from "./icons";
</script>

<template>
  <section class="card">
    <div class="card-head">
      <h2 class="card-title">
        <span class="ticon"><IconList /></span>
        Задачи <span class="count">0</span>
      </h2>
    </div>
    <div class="no-tasks">
      <div class="nt-icon">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
          <path
            d="m4 7 1.6 1.6L8.5 5.5M11 7.2h9M4 16l1.6 1.6 2.9-3.1M11 16.2h9"
            stroke="currentColor"
            stroke-width="1.6"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
      </div>
      <strong>Задач не найдено</strong>
      <span>Явных задач и поручений в этой встрече не нашлось</span>
    </div>
  </section>
</template>
