/**
 * Инлайновые SVG-иконки. Собраны в одном модуле, чтобы не плодить
 * по файлу на каждую маленькую иконку.
 */
import { defineComponent, h, type Component, type FunctionalComponent } from "vue";

type Child = [string, Record<string, string | number>];

function icon(
  name: string,
  size: number,
  children: Child[],
  extra: Record<string, string | number> = {},
): Component {
  const render: FunctionalComponent = () =>
    h(
      "svg",
      {
        width: size,
        height: size,
        viewBox: "0 0 24 24",
        fill: "none",
        stroke: "currentColor",
        "stroke-width": 1.8,
        "stroke-linecap": "round",
        "stroke-linejoin": "round",
        ...extra,
      },
      children.map(([tag, attrs]) => h(tag, attrs)),
    );
  // Функциональный компонент нельзя передавать первым аргументом defineComponent:
  // Vue примет его за объект опций. Поэтому оборачиваем его в setup().
  return defineComponent({ name, setup: () => render });
}

const WHITE = { stroke: "#fff" };

export const IconLogo = icon("IconLogo", 18, [
  ["path", { d: "M6 4.5h8.2L18.5 9v10.5a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1v-14a1 1 0 0 1 1-1Z", ...WHITE }],
  ["path", { d: "M14 4.8V9h4.2", ...WHITE }],
  ["path", { d: "M8.5 13h7M8.5 16.3h4.5", ...WHITE }],
]);

export const IconDoc = icon("IconDoc", 16, [
  ["path", { d: "M6 3.5h8L18.5 8v12.5h-13v-17Z" }],
  ["path", { d: "M8.5 12h7M8.5 15.5h5" }],
]);

export const IconList = icon("IconList", 16, [
  ["path", { d: "m4 7 1.6 1.6L8.5 5.5M11 7.2h9M4 16l1.6 1.6 2.9-3.1M11 16.2h9" }],
]);

export const IconCopy = icon("IconCopy", 14, [
  ["rect", { x: 8.5, y: 8.5, width: 11, height: 11, rx: 2.2 }],
  ["path", { d: "M15.5 8.5V6.2A1.7 1.7 0 0 0 13.8 4.5H6.2A1.7 1.7 0 0 0 4.5 6.2v7.6a1.7 1.7 0 0 0 1.7 1.7h2.3" }],
]);

export const IconCheck = icon("IconCheck", 14, [["path", { d: "m5 12.5 4.5 4.5L19 7.5" }]], { "stroke-width": 2.2 });

export const IconCheckSmall = icon("IconCheckSmall", 12, [["path", { d: "m5 12.5 4.5 4.5L19 7.5" }]], { "stroke-width": 2.4 });

export const IconCalendar = icon("IconCalendar", 13, [
  ["rect", { x: 4, y: 5.5, width: 16, height: 14.5, rx: 2.5 }],
  ["path", { d: "M4 10h16M8.5 3.5v3.5M15.5 3.5v3.5" }],
]);

export const IconFile = icon("IconFile", 15, [["path", { d: "M6 3.5h8L18.5 8v12.5h-13v-17Z" }]]);

export const IconX = icon("IconX", 13, [["path", { d: "M6.5 6.5l11 11M17.5 6.5l-11 11" }]], { "stroke-width": 2 });

export const IconSpark = icon(
  "IconSpark",
  17,
  [
    ["path", { d: "M12 3.5 13.8 9l5.7 1.8-5.7 1.8L12 18.3l-1.8-5.7L4.5 10.8 10.2 9 12 3.5Z" }],
    ["path", { d: "M18.5 16.5v4M16.5 18.5h4" }],
  ],
  { "stroke-width": 1.7 },
);

export const IconPlus = icon("IconPlus", 15, [["path", { d: "M12 5v14M5 12h14" }]], { "stroke-width": 2 });

export const IconArrow = icon("IconArrow", 16, [["path", { d: "M5 12h13M13 6.5l5.5 5.5-5.5 5.5" }]], { "stroke-width": 2 });

export const IconPaperclip = icon("IconPaperclip", 19, [
  ["path", { d: "M20.5 11.5 12.2 19.8a5 5 0 0 1-7.1-7.1l8.6-8.6a3.3 3.3 0 0 1 4.7 4.7l-8.5 8.5a1.7 1.7 0 0 1-2.4-2.4l7.8-7.8" }],
]);

export const IconInfo = icon(
  "IconInfo",
  15,
  [
    ["circle", { cx: 12, cy: 12, r: 9 }],
    ["path", { d: "M12 11v5.2M12 7.8v.2", "stroke-width": 1.9 }],
  ],
);

export const IconAlert = icon(
  "IconAlert",
  18,
  [
    ["path", { d: "M12 4 21 19.5H3L12 4Z" }],
    ["path", { d: "M12 10v4M12 16.8v.2", "stroke-width": 1.9 }],
  ],
);

export const IconRetry = icon("IconRetry", 15, [["path", { d: "M19.5 12a7.5 7.5 0 1 1-2.2-5.3M19.5 4.5v4h-4" }]], { "stroke-width": 1.9 });

export const IconUpload = icon(
  "IconUpload",
  30,
  [
    ["path", { d: "M12 15V4m0 0L7.5 8.5M12 4l4.5 4.5" }],
    ["path", { d: "M4.5 14.5v3.5a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2v-3.5" }],
  ],
  { "stroke-width": 1.9 },
);

export const IconEmptyDoc = icon(
  "IconEmptyDoc",
  32,
  [
    ["path", { d: "M6 3.5h8L18.5 8v12.5h-13v-17Z", stroke: "#5244DC", "stroke-width": 1.6, "stroke-linejoin": "round" }],
    ["path", { d: "M13.8 3.7V8h4.4", stroke: "#5244DC", "stroke-width": 1.6, "stroke-linejoin": "round" }],
    ["path", { d: "M8.5 12h7M8.5 15.5h4.5", stroke: "#8F88B8", "stroke-width": 1.8, "stroke-linecap": "round" }],
  ],
  { stroke: "none" },
);

/** Кружок с восклицательным знаком для сообщений валидации. */
export const IconWarnCircle = icon("IconWarnCircle", 15, [
  ["circle", { cx: 12, cy: 12, r: 9 }],
  ["path", { d: "M12 7.5v5.2M12 16.3v.2", "stroke-width": 1.9 }],
]);
