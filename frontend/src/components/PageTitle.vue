<script lang="ts">
let firstPage = true;
</script>

<script setup lang="ts">
import { onMounted, useTemplateRef } from "vue";

const title = useTemplateRef("title");

// A new screen replaces the old one in place, so tell screen readers about it.
onMounted(() => {
  if (!firstPage) title.value?.focus({ preventScroll: true });
  firstPage = false;
});
</script>

<template>
  <h1 ref="title" tabindex="-1"><slot /></h1>
</template>

<style scoped>
h1 {
  max-width: 900px;
  margin-top: 28px;
  font-size: clamp(36px, 10vw, 64px);
  font-weight: 800;
  line-height: 1.02;
  letter-spacing: -0.025em;
  text-wrap: balance;
}
</style>
