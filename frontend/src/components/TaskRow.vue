<script setup lang="ts">
/**
 * Строка задачи. Плашки необязательные: ответственный и срок рисуются,
 * только если они есть; порядок всегда «ответственный, потом срок».
 */
import { IconCalendar, IconCheckSmall } from "./icons";
import type { Task } from "../types";

defineProps<{ task: Task; done: boolean }>();
const emit = defineEmits<{ toggle: [] }>();

function initials(name: string): string {
  const first = name.trim().charAt(0);
  return first ? first.toUpperCase() : "?";
}

/** Стабильный цвет аватара по имени: одна и та же задача всегда одного цвета. */
function avatarClass(name: string): string {
  let hash = 0;
  for (const char of name) hash = (hash * 31 + char.charCodeAt(0)) % 997;
  return `av-${hash % 5}`;
}
</script>

<template>
  <li class="task" :class="{ done }">
    <button
      type="button"
      class="check"
      :aria-pressed="done"
      :aria-label="done ? `Снять отметку: ${task.title}` : `Отметить выполненной: ${task.title}`"
      @click="emit('toggle')"
    >
      <IconCheckSmall />
    </button>
    <div class="task-body">
      <div class="task-text">{{ task.title }}</div>
      <div v-if="task.assignee || task.deadline" class="pills">
        <span v-if="task.assignee" class="pill">
          <span class="avatar" :class="avatarClass(task.assignee)">{{ initials(task.assignee) }}</span>
          {{ task.assignee }}
        </span>
        <span v-if="task.deadline" class="pill due">
          <IconCalendar />
          {{ task.deadline }}
        </span>
      </div>
    </div>
  </li>
</template>
