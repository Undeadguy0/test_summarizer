<script setup lang="ts">
/** Ошибка обработки: понятное сообщение и кнопка «Повторить». Текст в поле сохраняется. */
import { IconAlert, IconRetry } from "./icons";
import { DEFAULT_ERROR_MESSAGE, type ErrorState } from "../composables/useSummarizer";

defineProps<{ error: ErrorState }>();
const emit = defineEmits<{ retry: [] }>();
</script>

<template>
  <div class="error" role="alert">
    <div class="err-icon"><IconAlert /></div>
    <div>
      <h3>Не удалось обработать транскрипт</h3>
      <p>{{ error?.message ?? DEFAULT_ERROR_MESSAGE }}</p>
    </div>
    <button type="button" class="retry" @click="emit('retry')">
      <IconRetry />
      Повторить
    </button>
  </div>
</template>
