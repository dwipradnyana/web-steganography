<template>
  <p class="field-error">
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <circle cx="12" cy="12" r="10" />
      <path d="M12 7v6" />
      <path d="M12 16.5v.5" />
    </svg>
    <span><slot /></span>
  </p>
</template>

<style scoped>
.field-error {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-top: 8px;
  color: var(--error);
  font-size: 15px;
  font-weight: 600;
  animation: appear 0.2s ease-out;
}

svg {
  flex: none;
  width: 20px;
  height: 20px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2.2;
  stroke-linecap: round;
}

@keyframes appear {
  from {
    opacity: 0;
    translate: 0 -4px;
  }
}
</style>
