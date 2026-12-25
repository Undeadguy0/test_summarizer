<script setup lang="ts">
/** Пустой экран с кнопкой «Вставить пример». */
import { IconEmptyDoc, IconSpark } from "./icons";
import { SUPPORTED_EXTENSIONS } from "../types";

const emit = defineEmits<{ example: [] }>();
</script>

<template>
  <div class="empty">
    <div class="empty-art" aria-hidden="true"><IconEmptyDoc /></div>
    <h1 class="empty-title">
      Превратите запись встречи<br />
      в резюме и задачи
    </h1>
    <p class="empty-text">Вставьте транскрипт в поле ниже или перетащите файл</p>
    <div class="fmts">
      <span v-for="extension in SUPPORTED_EXTENSIONS" :key="extension" class="fmt">{{ extension }}</span>
    </div>
    <button type="button" class="btn-secondary" @click="emit('example')">
      <IconSpark />
      Вставить пример
    </button>
    <div class="empty-hint">Пример подставится в поле — останется нажать «Разобрать»</div>
  </div>
</template>
