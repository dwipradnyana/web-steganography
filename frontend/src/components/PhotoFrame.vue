<script setup lang="ts">
defineProps<{ src: string; alt: string }>();
</script>

<template>
  <div class="frame"><img :src="src" :alt="alt" /><slot /></div>
</template>

<style scoped>
.frame {
  position: relative;
}

img {
  width: 100%;
  height: 360px;
  background: var(--writing);
  object-fit: cover;
}

@media (max-width: 640px) {
  img {
    height: 240px;
  }
}
</style>
