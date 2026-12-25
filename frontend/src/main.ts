import { createApp } from "vue";
// Шрифты лежат в бандле (self-hosted), обращений к Google Fonts во время работы нет.
// Вариативные версии нужны ради веса 650 из макета.
import "@fontsource-variable/inter";
import "@fontsource-variable/jetbrains-mono";
import "./styles.css";
import App from "./App.vue";

createApp(App).mount("#app");
