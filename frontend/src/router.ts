import { createRouter, createWebHistory } from "vue-router";
import HideView from "./views/HideView.vue";
import ReadView from "./views/ReadView.vue";

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", component: HideView },
    { path: "/read", component: ReadView },
    { path: "/:rest(.*)*", redirect: "/" },
  ],
  scrollBehavior: () => ({ top: 0 }),
});
