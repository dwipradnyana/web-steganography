<script setup lang="ts">
defineProps<{ open?: boolean; postmark?: boolean; small?: boolean }>();
</script>

<template>
  <svg :viewBox="postmark ? '-98 0 194 112' : '0 0 96 112'" aria-hidden="true">
    <rect
      x="3"
      y="3"
      width="90"
      height="106"
      fill="#ff9d7a"
      stroke="#14213d"
      :stroke-width="small ? 5 : 3"
      :stroke-dasharray="small ? '9 7' : '5 4'"
    />
    <path class="shackle" :class="{ open }" d="M35 54V42a13 13 0 0 1 26 0v12" fill="none" stroke="#14213d" stroke-width="6" />
    <rect x="27" y="53" width="42" height="32" rx="4" fill="#14213d" />
    <circle cx="48" cy="69" r="5" fill="#ff9d7a" />
    <g v-if="postmark" fill="none" stroke="#14213d" stroke-width="2.5" opacity="0.8">
      <circle cx="-18" cy="70" r="34" />
      <circle cx="-18" cy="70" r="26" />
      <path d="M-98 52q8 -6 16 0t16 0t16 0" />
      <path d="M-98 68q8 -6 16 0t16 0t16 0" />
      <path d="M-98 84q8 -6 16 0t16 0t16 0" />
    </g>
  </svg>
</template>

<style scoped>
.shackle.open {
  transform: rotate(-24deg);
  transform-origin: 35px 54px;
  animation: unlock 0.4s 0.35s var(--ease) backwards;
}

@keyframes unlock {
  from {
    transform: rotate(0);
  }
}
</style>
