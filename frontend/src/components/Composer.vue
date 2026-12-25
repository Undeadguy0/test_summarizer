<script setup lang="ts">
/** Поле ввода транскрипта: авто-рост, скрепка, чип файла, Ctrl+Enter, кнопка «Разобрать». */
import { computed, nextTick, ref, watch } from "vue";
import { IconArrow, IconFile, IconPaperclip, IconWarnCircle, IconX } from "./icons";
import { MAX_TEXT_CHARS, SUPPORTED_EXTENSIONS } from "../types";

const props = defineProps<{
  modelValue: string;
  busy: boolean;
  invalid: boolean;
  compact: boolean;
  file: { name: string; size: string } | null;
}>();

const emit = defineEmits<{
  "update:modelValue": [value: string];
  submit: [];
  attach: [file: File];
  removeFile: [];
}>();

const FORMAT_HINT = SUPPORTED_EXTENSIONS.join(" · ");

const textarea = ref<HTMLTextAreaElement | null>(null);
const fileInput = ref<HTMLInputElement | null>(null);
const focused = ref(false);

// Поле растёт вместе с текстом; после разбора сворачивается до 92 px,
// чтобы результат оставался на экране (см. design/DESIGN-NOTES.md).
async function resize() {
  await nextTick();
  const node = textarea.value;
  if (!node) return;
  node.style.height = "auto";
  const collapsed = props.compact && !focused.value;
  const max = collapsed ? 92 : 240;
  node.style.height = `${Math.min(Math.max(node.scrollHeight, 92), max)}px`;
}

watch(() => [props.modelValue, props.compact, focused.value], resize, { immediate: true });

const tooLong = computed(() => props.modelValue.length > MAX_TEXT_CHARS);

defineExpose({
  focus: () => textarea.value?.focus(),
});

function onFileChange(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  if (file) emit("attach", file);
  input.value = "";
}
</script>

<template>
  <div class="composer-wrap">
    <p v-if="invalid" class="valid-msg" role="alert">
      <IconWarnCircle />
      Вставьте текст встречи или прикрепите файл .txt, .md, .srt, .vtt
    </p>
    <p v-if="tooLong" class="valid-msg" role="alert">
      <IconWarnCircle />
      Текст длиннее {{ MAX_TEXT_CHARS.toLocaleString("ru-RU") }} символов — разбейте встречу на части
    </p>

    <div class="composer" :class="{ invalid, busy }">
      <div v-if="file" class="chips">
        <span class="file-chip">
          <IconFile />
          <span class="name">{{ file.name }}</span>
          <span class="size">· {{ file.size }}</span>
          <button type="button" aria-label="Убрать файл" @click="emit('removeFile')">
            <IconX />
          </button>
        </span>
      </div>

      <textarea
        ref="textarea"
        :value="modelValue"
        rows="3"
        placeholder="Вставьте транскрипт встречи или перетащите файл сюда…"
        aria-label="Транскрипт встречи"
        @input="emit('update:modelValue', ($event.target as HTMLTextAreaElement).value)"
        @focus="focused = true"
        @blur="focused = false"
        @keydown.ctrl.enter.prevent="emit('submit')"
        @keydown.meta.enter.prevent="emit('submit')"
      />

      <div class="toolbar">
        <button
          type="button"
          class="icon-btn"
          aria-label="Прикрепить файл"
          title="Прикрепить файл .txt, .md, .srt, .vtt"
          @click="fileInput?.click()"
        >
          <IconPaperclip />
        </button>
        <span class="fmt-hint">{{ FORMAT_HINT }}</span>
        <input
          ref="fileInput"
          type="file"
          class="hidden"
          accept=".txt,.md,.srt,.vtt,text/plain,text/markdown,text/vtt,application/x-subrip"
          @change="onFileChange"
        />
        <span class="spacer" />
        <span class="kbd-hint" aria-hidden="true"><kbd>Ctrl</kbd><kbd>Enter</kbd></span>
        <button type="button" class="primary" :disabled="busy" title="Разобрать · Ctrl+Enter" @click="emit('submit')">
          <template v-if="busy">
            <span class="spin" />
            <span class="label">Разбираем…</span>
          </template>
          <template v-else>
            <span class="label">Разобрать</span>
            <IconArrow />
          </template>
        </button>
      </div>
    </div>
  </div>
</template>
