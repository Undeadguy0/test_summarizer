<script setup lang="ts">
/**
 * Корневой компонент: собирает шапку, область результата, композер,
 * оверлей drag-and-drop и тост. Логика состояния — в useSummarizer.
 */
import { nextTick, ref } from "vue";
import AppHeader from "./components/AppHeader.vue";
import Composer from "./components/Composer.vue";
import EmptyState from "./components/EmptyState.vue";
import ErrorBanner from "./components/ErrorBanner.vue";
import NoTasksCard from "./components/NoTasksCard.vue";
import SkeletonCards from "./components/SkeletonCards.vue";
import SummaryCard from "./components/SummaryCard.vue";
import TasksCard from "./components/TasksCard.vue";
import { IconInfo, IconUpload } from "./components/icons";
import { useFileDrop } from "./composables/useFileDrop";
import { useSummarizer } from "./composables/useSummarizer";
import { SUPPORTED_EXTENSIONS } from "./types";

const s = useSummarizer();
const { dragging } = useFileDrop((file) => void s.attachFile(file));

const scrollArea = ref<HTMLDivElement | null>(null);
const composer = ref<InstanceType<typeof Composer> | null>(null);

async function submit() {
  const before = s.phase.value;
  await s.run();
  if (s.invalid.value) composer.value?.focus();
  if (before !== "result" && s.phase.value === "result") {
    await nextTick();
    scrollArea.value?.scrollTo({ top: 0, behavior: "smooth" });
  }
}

async function focusComposer() {
  await nextTick();
  composer.value?.focus();
}

function reset() {
  s.reset();
  void focusComposer();
}

function insertExample() {
  s.insertExample();
  void focusComposer();
}

/** Русское склонение: 1 поле, 2 поля, 5 полей. */
function plural(count: number): string {
  const mod100 = count % 100;
  const mod10 = count % 10;
  if (mod100 >= 11 && mod100 <= 19) return "полей";
  if (mod10 === 1) return "поле";
  if (mod10 >= 2 && mod10 <= 4) return "поля";
  return "полей";
}

function droppedFields(): number {
  const g = s.result.value?.meta.grounding;
  return g ? g.assigneesDropped + g.deadlinesDropped : 0;
}
</script>

<template>
  <AppHeader @reset="reset" />

  <main class="stage">
    <div ref="scrollArea" class="scroll">
      <div
        class="col content"
        :class="{ center: s.phase.value === 'empty', mid: s.phase.value === 'error' }"
      >
        <EmptyState v-if="s.phase.value === 'empty'" @example="insertExample" />

        <template v-else-if="s.phase.value === 'loading'">
          <div class="status">
            <span class="pulse" />
            Анализируем транскрипт…
            <span class="meta">{{ s.file.value ? s.file.value.name : `${s.words.value} слов` }}</span>
          </div>
          <SkeletonCards />
        </template>

        <template v-else-if="s.phase.value === 'result' && s.result.value">
          <div class="status">
            <span class="done-dot">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none">
                <path d="m5 12.5 4.5 4.5L19 7.5" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </span>
            Разбор готов
            <span class="meta">{{ s.file.value ? s.file.value.name : `${s.words.value} слов` }}</span>
          </div>

          <div v-if="s.result.value.meta.demo" class="demo-note">
            <IconInfo />
            <span>Демо-режим: на сервере не задан <code>OPENROUTER_API_KEY</code>, показан пример ответа.</span>
          </div>

          <div v-else-if="droppedFields() > 0" class="demo-note">
            <IconInfo />
            <span>
              Ответственный и сроки подтверждены цитатами из транскрипта: отброшено
              {{ droppedFields() }} {{ plural(droppedFields()) }}
            </span>
          </div>

          <SummaryCard :result="s.result.value" />
          <TasksCard
            v-if="s.result.value.tasks.length"
            :result="s.result.value"
            :done-tasks="s.doneTasks.value"
            @toggle="s.toggleTask"
          />
          <NoTasksCard v-else />
        </template>

        <ErrorBanner v-else-if="s.phase.value === 'error'" :error="s.error.value" @retry="submit" />
      </div>
    </div>

    <Composer
      ref="composer"
      :model-value="s.text.value"
      :busy="s.busy.value"
      :invalid="s.invalid.value"
      :compact="s.compact.value"
      :file="s.file.value"
      @update:model-value="s.setText"
      @submit="submit"
      @attach="(file) => s.attachFile(file)"
      @remove-file="s.removeFile"
    />
  </main>

  <div class="drop" :class="{ visible: dragging }" aria-hidden="true">
    <div class="drop-box">
      <div class="drop-icon"><IconUpload /></div>
      <strong>Отпустите файл, чтобы загрузить транскрипт</strong>
      <span class="sub">
        Поддерживаются
        <template v-for="(extension, index) in SUPPORTED_EXTENSIONS" :key="extension">
          <span class="fmt">{{ extension }}</span>{{ index < SUPPORTED_EXTENSIONS.length - 1 ? " " : "" }}
        </template>
      </span>
    </div>
  </div>

  <div class="toast" :class="{ show: s.toast.value }" role="status">{{ s.toast.value }}</div>
</template>
