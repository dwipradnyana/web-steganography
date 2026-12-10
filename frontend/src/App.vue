<script setup lang="ts">
import SiteHeader from "./components/SiteHeader.vue";
</script>

<template>
  <div class="page">
    <div class="stripe" aria-hidden="true"></div>
    <SiteHeader />
    <main>
      <RouterView v-slot="{ Component }">
        <Transition name="screen" mode="out-in">
          <component :is="Component" />
        </Transition>
      </RouterView>
    </main>
    <footer>© 2024 I Nyoman Dwi Pradnyana Putra</footer>
    <div class="texture" aria-hidden="true"></div>
  </div>
</template>

<style scoped>
.page {
  position: relative;
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  padding: 0 32px;
  overflow: hidden;
}

.stripe {
  height: 14px;
  margin: 0 -32px;
  background: var(--airmail);
}

main,
footer {
  width: 100%;
  max-width: 1120px;
  margin: 0 auto;
}

main {
  flex: 1;
}

footer {
  padding: 64px 0 24px;
  color: var(--ink-soft);
  font-size: 15px;
}

.texture {
  position: absolute;
  inset: 0;
  z-index: 5;
  pointer-events: none;
  background: url("/paper-grain.svg"), url("/paper-mottle.svg");
  mix-blend-mode: multiply;
}

@media (max-width: 640px) {
  .page {
    padding: 0 16px;
  }

  .stripe {
    margin: 0 -16px;
  }
}
</style>
