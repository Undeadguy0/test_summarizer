<script setup lang="ts">
/** Карточка «Резюме встречи»: абзац, тезисы и кнопка «Скопировать». */
import { computed } from "vue";
import CopyButton from "./CopyButton.vue";
import { IconDoc } from "./icons";
import type { SummarizeResponse } from "../types";

const props = defineProps<{ result: SummarizeResponse }>();

const copyText = computed(() =>
  [
    "Резюме встречи",
    "",
    props.result.summary,
    ...(props.result.highlights.length ? ["", ...props.result.highlights.map((h) => `• ${h}`)] : []),
  ].join("\n"),
);
</script>

<template>
  <section class="card summary">
    <div class="card-head">
      <h2 class="card-title">
        <span class="ticon"><IconDoc /></span>
        Резюме встречи
      </h2>
      <CopyButton :text="copyText" />
    </div>
    <p>{{ result.summary }}</p>
    <ul v-if="result.highlights.length" class="points">
      <li v-for="(point, index) in result.highlights" :key="`${index}-${point}`">{{ point }}</li>
    </ul>
  </section>
</template>
