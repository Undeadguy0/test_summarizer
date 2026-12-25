/**
 * Состояние страницы «Конспект»: текст, фаза (пусто / загрузка / результат /
 * ошибка), прикреплённый файл, черновик в localStorage и запрос к серверу.
 */
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import {
  DRAFT_STORAGE_KEY,
  EXAMPLE_TRANSCRIPT,
  MAX_TEXT_CHARS,
  SUPPORTED_EXTENSIONS,
  type ApiErrorPayload,
  type SummarizeResponse,
  type Task,
} from "../types";

export type Phase = "empty" | "loading" | "result" | "error";
export type ErrorState = { code: string; message: string } | null;

export const DEFAULT_ERROR_MESSAGE =
  "Что-то пошло не так на сервере. Текст остался в поле — попробуйте ещё раз.";

const FRIENDLY_ERRORS: Record<string, string> = {
  empty_text: "Вставьте текст встречи или прикрепите файл .txt, .md, .srt, .vtt",
  text_too_long: "Текст слишком длинный. Разбейте встречу на части.",
  rate_limited: "Слишком много запросов подряд. Подождите минуту и попробуйте ещё раз.",
  provider_timeout: "Модель не ответила вовремя. Текст остался в поле — попробуйте ещё раз.",
  provider_no_credits:
    "Закончился лимит запросов к модели. Сервис временно недоступен — попробуйте позже.",
  provider_error: "Сервер не смог обработать транскрипт. Текст остался в поле — попробуйте ещё раз.",
  invalid_response: "Модель вернула ответ в неожиданном формате. Попробуйте ещё раз.",
  not_configured: "Сервер не настроен: не задан OPENROUTER_API_KEY.",
  network_error: "Нет связи с сервером. Проверьте интернет и попробуйте ещё раз.",
  bad_request: "Некорректный запрос. Попробуйте ещё раз.",
};

export function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} Б`;
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} КБ`;
  return `${(bytes / 1024 / 1024).toFixed(1).replace(".", ",")} МБ`;
}

export function countWords(text: string): number {
  const trimmed = text.trim();
  return trimmed ? trimmed.split(/\s+/).length : 0;
}

/**
 * Проверка ответа сервера: даже 200 может прийти с непредвиденным телом
 * (прокси, деплой, кеш). Без проверки клиент нарисовал бы пустой экран.
 */
export function parseResult(payload: unknown): SummarizeResponse | null {
  if (!payload || typeof payload !== "object") return null;
  const candidate = payload as Partial<SummarizeResponse>;
  if (typeof candidate.summary !== "string") return null;
  if (!Array.isArray(candidate.tasks) || !Array.isArray(candidate.highlights)) return null;

  const tasks = candidate.tasks
    .filter((task): task is Task => Boolean(task) && typeof task.title === "string")
    .map((task) => ({
      title: task.title,
      assignee: typeof task.assignee === "string" && task.assignee.trim() ? task.assignee : null,
      deadline: typeof task.deadline === "string" && task.deadline.trim() ? task.deadline : null,
    }));

  return {
    summary: candidate.summary,
    highlights: candidate.highlights.filter((item): item is string => typeof item === "string"),
    tasks,
    meta: candidate.meta ?? {
      model: "unknown",
      provider: "unknown",
      demo: false,
      durationMs: 0,
      usage: null,
      grounding: null,
    },
  };
}

export function useSummarizer() {
  const phase = ref<Phase>("empty");
  const text = ref("");
  const invalid = ref(false);
  const error = ref<ErrorState>(null);
  const result = ref<SummarizeResponse | null>(null);
  const file = ref<{ name: string; size: string } | null>(null);
  const doneTasks = ref<Set<number>>(new Set());
  const toast = ref<string | null>(null);

  let toastTimer: ReturnType<typeof setTimeout> | null = null;
  let draftTimer: ReturnType<typeof setTimeout> | null = null;
  let abortController: AbortController | null = null;

  function showToast(message: string) {
    toast.value = message;
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => (toast.value = null), 2600);
  }

  async function run() {
    if (phase.value === "loading") return;

    // Валидация пустого ввода — только на клиенте, запрос на сервер не уходит.
    if (text.value.trim().length === 0) {
      invalid.value = true;
      return false;
    }
    invalid.value = false;

    phase.value = "loading";
    error.value = null;

    const controller = new AbortController();
    abortController = controller;

    try {
      const response = await fetch("/api/summarize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: text.value }),
        signal: controller.signal,
      });

      const payload: unknown = await response.json().catch(() => null);

      if (!response.ok) {
        const apiError = payload as ApiErrorPayload | null;
        const code = apiError?.error?.code ?? "provider_error";
        const message = apiError?.error?.message ?? FRIENDLY_ERRORS[code] ?? DEFAULT_ERROR_MESSAGE;
        error.value = { code, message };
        phase.value = "error";
        return;
      }

      const parsed = parseResult(payload);
      if (!parsed) {
        error.value = {
          code: "invalid_response",
          message: "Сервер вернул ответ в неожиданном формате. Текст остался в поле — попробуйте ещё раз.",
        };
        phase.value = "error";
        return;
      }

      result.value = parsed;
      doneTasks.value = new Set();
      phase.value = "result";
    } catch (caught) {
      if (caught instanceof DOMException && caught.name === "AbortError") return;
      error.value = { code: "network_error", message: FRIENDLY_ERRORS.network_error };
      phase.value = "error";
    } finally {
      if (abortController === controller) abortController = null;
    }
    return true;
  }

  function reset() {
    abortController?.abort();
    phase.value = "empty";
    result.value = null;
    error.value = null;
    invalid.value = false;
    file.value = null;
    doneTasks.value = new Set();
    text.value = "";
    try {
      window.localStorage.removeItem(DRAFT_STORAGE_KEY);
    } catch {
      // Не критично.
    }
  }

  function insertExample() {
    text.value = EXAMPLE_TRANSCRIPT;
    file.value = null;
    invalid.value = false;
  }

  function setText(value: string) {
    text.value = value;
    if (value.trim()) invalid.value = false;
  }

  async function attachFile(incoming: File) {
    const dot = incoming.name.lastIndexOf(".");
    const extension = dot >= 0 ? incoming.name.slice(dot).toLowerCase() : "";
    if (!(SUPPORTED_EXTENSIONS as readonly string[]).includes(extension)) {
      showToast("Поддерживаются только .txt, .md, .srt и .vtt");
      return;
    }
    if (incoming.size > 2 * 1024 * 1024) {
      showToast("Файл слишком большой — максимум 2 МБ");
      return;
    }
    try {
      const content = await incoming.text();
      text.value = content.slice(0, MAX_TEXT_CHARS);
      file.value = { name: incoming.name, size: formatSize(incoming.size) };
      invalid.value = false;
    } catch {
      showToast("Не удалось прочитать файл");
    }
  }

  function removeFile() {
    file.value = null;
  }

  function toggleTask(index: number) {
    const next = new Set(doneTasks.value);
    if (next.has(index)) next.delete(index);
    else next.add(index);
    doneTasks.value = next;
  }

  // Черновик: восстанавливаем при открытии и сохраняем с задержкой.
  onMounted(() => {
    try {
      const saved = window.localStorage.getItem(DRAFT_STORAGE_KEY);
      if (saved) text.value = saved;
    } catch {
      // localStorage может быть недоступен (приватный режим).
    }
  });

  watch(text, (value) => {
    if (draftTimer) clearTimeout(draftTimer);
    draftTimer = setTimeout(() => {
      try {
        window.localStorage.setItem(DRAFT_STORAGE_KEY, value);
      } catch {
        // Сохранение черновика — вспомогательная функция.
      }
    }, 400);
  });

  onBeforeUnmount(() => {
    abortController?.abort();
    if (toastTimer) clearTimeout(toastTimer);
    if (draftTimer) clearTimeout(draftTimer);
  });

  const words = computed(() => countWords(text.value));
  const busy = computed(() => phase.value === "loading");
  const compact = computed(() => phase.value === "result" || phase.value === "loading");

  return {
    phase, text, invalid, error, result, file, doneTasks, toast,
    words, busy, compact,
    run, reset, insertExample, setText, attachFile, removeFile, toggleTask, showToast,
  };
}
