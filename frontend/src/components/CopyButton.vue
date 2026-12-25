<script setup lang="ts">
/** Кнопка «Скопировать»: на 1,8 с превращается в «Скопировано ✓». */
import { onBeforeUnmount, ref } from "vue";
import { IconCheck, IconCopy } from "./icons";

const props = defineProps<{ text: string; label?: string }>();

const copied = ref(false);
let timer: ReturnType<typeof setTimeout> | null = null;

async function handleCopy() {
  let ok = false;
  try {
    await navigator.clipboard.writeText(props.text);
    ok = true;
  } catch {
    // Запасной вариант для браузеров без доступа к clipboard API.
    const area = document.createElement("textarea");
    area.value = props.text;
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    try {
      area.select();
      ok = document.execCommand("copy");
    } catch {
      ok = false;
    } finally {
      area.remove();
    }
  }
  // Показываем «Скопировано» только если копирование действительно вышло.
  if (!ok) return;
  copied.value = true;
  if (timer) clearTimeout(timer);
  timer = setTimeout(() => (copied.value = false), 1800);
}

onBeforeUnmount(() => {
  if (timer) clearTimeout(timer);
});
</script>

<template>
  <button type="button" class="copy" :class="{ ok: copied }" @click="handleCopy">
    <IconCheck v-if="copied" />
    <IconCopy v-else />
    <span>{{ copied ? "Скопировано" : (label ?? "Скопировать") }}</span>
  </button>
</template>
