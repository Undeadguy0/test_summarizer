<script setup lang="ts">
/** Карточка «Задачи»: счётчик, список задач с плашками и «Скопировать». */
import { computed } from "vue";
import CopyButton from "./CopyButton.vue";
import TaskRow from "./TaskRow.vue";
import { IconList } from "./icons";
import type { SummarizeResponse } from "../types";

const props = defineProps<{ result: SummarizeResponse; doneTasks: Set<number> }>();
const emit = defineEmits<{ toggle: [index: number] }>();

const copyText = computed(() =>
  [
    "Задачи",
    "",
    ...props.result.tasks.map((task, index) => {
      const parts = [`${index + 1}. ${task.title}`];
      if (task.assignee) parts.push(`— ${task.assignee}`);
      if (task.deadline) parts.push(`— ${task.deadline}`);
      return parts.join(" ");
    }),
  ].join("\n"),
);
</script>

<template>
  <section class="card">
    <div class="card-head">
      <h2 class="card-title">
        <span class="ticon"><IconList /></span>
        Задачи <span class="count">{{ result.tasks.length }}</span>
      </h2>
      <CopyButton :text="copyText" />
    </div>
    <ul class="tasks">
      <TaskRow
        v-for="(task, index) in result.tasks"
        :key="`${index}-${task.title}`"
        :task="task"
        :done="doneTasks.has(index)"
        @toggle="emit('toggle', index)"
      />
    </ul>
  </section>
</template>
