/** Drag-and-drop файла на всё окно: следит за глубиной входа/выхода курсора. */
import { onBeforeUnmount, onMounted, ref } from "vue";

export function useFileDrop(onFile: (file: File) => void) {
  const dragging = ref(false);
  let depth = 0;

  function end() {
    depth = 0;
    dragging.value = false;
  }
  function onDragEnter(event: DragEvent) {
    event.preventDefault();
    depth += 1;
    dragging.value = true;
  }
  function onDragOver(event: DragEvent) {
    event.preventDefault();
  }
  function onDragLeave(event: DragEvent) {
    event.preventDefault();
    depth = Math.max(0, depth - 1);
    if (depth === 0) dragging.value = false;
  }
  function onDrop(event: DragEvent) {
    event.preventDefault();
    end();
    const file = event.dataTransfer?.files?.[0];
    if (file) onFile(file);
  }
  function onKeyDown(event: KeyboardEvent) {
    // Перетаскивание отменяют по Escape — снимаем оверлей.
    if (event.key === "Escape") end();
  }

  onMounted(() => {
    window.addEventListener("dragenter", onDragEnter);
    window.addEventListener("dragover", onDragOver);
    window.addEventListener("dragleave", onDragLeave);
    window.addEventListener("drop", onDrop);
    window.addEventListener("dragend", end);
    window.addEventListener("blur", end);
    window.addEventListener("keydown", onKeyDown);
  });
  onBeforeUnmount(() => {
    window.removeEventListener("dragenter", onDragEnter);
    window.removeEventListener("dragover", onDragOver);
    window.removeEventListener("dragleave", onDragLeave);
    window.removeEventListener("drop", onDrop);
    window.removeEventListener("dragend", end);
    window.removeEventListener("blur", end);
    window.removeEventListener("keydown", onKeyDown);
  });

  return { dragging };
}
