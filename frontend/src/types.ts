/** Типы контракта между клиентом (Vue) и сервером (FastAPI). */

export type Task = {
  title: string;
  assignee: string | null;
  deadline: string | null;
};

export type GroundingReport = {
  tasksIn: number;
  tasksKept: number;
  tasksDropped: number;
  assigneesDropped: number;
  deadlinesDropped: number;
  droppedTaskTitles: string[];
};

export type SummarizeMeta = {
  model: string;
  provider: string;
  demo: boolean;
  durationMs: number;
  usage: { promptTokens: number; completionTokens: number; totalTokens: number } | null;
  grounding: GroundingReport | null;
};

export type SummarizeResponse = {
  summary: string;
  highlights: string[];
  tasks: Task[];
  meta: SummarizeMeta;
};

export type ApiErrorPayload = {
  error: { code: string; message: string };
};

/** Транскрипт, который подставляет кнопка «Вставить пример» (пример из макета). */
export const EXAMPLE_TRANSCRIPT = [
  "[00:00:12] Анна: Коллеги, давайте синхронизируемся по спринту. Главное — релиз мобильного приложения.",
  "[00:01:05] Мария: Регрессия оплаты ещё не закрыта, предлагаю перенести релиз на 15 января.",
  "[00:03:40] Игорь: Согласен. Я обновлю документацию API под новые эндпоинты.",
  "[00:06:18] Анна: Мария, возьмёшь онбординг новых пользователей? Нужен черновик сценария до пятницы.",
  "[00:07:02] Мария: Да, подготовлю сценарий онбординга к 26 декабря.",
  "[00:09:30] Игорь: Ещё нужен нагрузочный тест стенда до 12 января, ответственного пока нет.",
  "[00:11:14] Анна: И давайте соберём список открытых вопросов для клиента.",
].join("\n");

export const SUPPORTED_EXTENSIONS = [".txt", ".md", ".srt", ".vtt"] as const;

/** Максимальная длина транскрипта (совпадает с серверным лимитом). */
export const MAX_TEXT_CHARS = 30_000;

/** Ключ, под которым черновик сохраняется между перезагрузками. */
export const DRAFT_STORAGE_KEY = "konspekt.draft.v1";
