<script setup lang="ts">
// The front of the postcard: a photo taped to the page.
defineProps<{ tilt?: "left" | "right" }>();
</script>

<template>
  <section class="photo-card" :class="tilt ?? 'left'">
    <div class="tape" aria-hidden="true"></div>
    <slot />
  </section>
</template>

<style scoped>
.photo-card {
  --tilt: -2deg;
  position: relative;
  display: flex;
  flex: 1 1 400px;
  flex-direction: column;
  gap: 16px;
  min-width: 0;
  padding: 16px 16px 20px;
  background: #fff;
  box-shadow:
    0 2px 0 rgba(20, 33, 61, 0.18),
    0 22px 30px -14px rgba(20, 33, 61, 0.45);
  rotate: var(--tilt);
  animation: land 0.5s var(--ease) backwards;
}

.photo-card.right {
  --tilt: 1.5deg;
}

.tape {
  position: absolute;
  top: -14px;
  left: calc(50% - 56px);
  z-index: 1;
  width: 112px;
  height: 30px;
  background: repeating-linear-gradient(90deg, rgba(255, 157, 122, 0.9) 0 12px, rgba(255, 196, 174, 0.9) 12px 24px);
  box-shadow: 0 2px 4px rgba(20, 33, 61, 0.18);
  rotate: -3deg;
}

@keyframes land {
  from {
    opacity: 0;
    rotate: calc(var(--tilt) * 3);
    translate: 0 -18px;
  }
}

@media (max-width: 640px) {
  .photo-card {
    --tilt: -1deg;
    flex-basis: 100%;
  }

  .photo-card.right {
    --tilt: 1deg;
  }
}
</style>
