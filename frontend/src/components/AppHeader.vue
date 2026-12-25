<script setup lang="ts">
/** Шапка: логотип, название и кнопка «Новый разбор». */
import { IconLogo, IconPlus } from "./icons";
const emit = defineEmits<{ reset: [] }>();
</script>

<template>
  <header class="top">
    <div class="top-inner">
      <div class="brand">
        <div class="logo" aria-hidden="true"><IconLogo /></div>
        <div>
          <div class="brand-name">Конспект</div>
          <div class="brand-sub">Резюме и задачи из записи встречи</div>
        </div>
      </div>
      <button type="button" class="ghost" @click="emit('reset')">
        <IconPlus />
        Новый разбор
      </button>
    </div>
  </header>
</template>
