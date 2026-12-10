<script setup lang="ts">
import { ref } from "vue";
import FieldError from "./FieldError.vue";

defineProps<{ hint: string; error?: string; autocomplete: string }>();
const password = defineModel<string>({ required: true });
const visible = ref(false);
</script>

<template>
  <div>
    <label for="password" class="label">Password</label>
    <div class="field">
      <input
        id="password"
        v-model="password"
        class="input"
        :type="visible ? 'text' : 'password'"
        :autocomplete="autocomplete"
        :aria-invalid="Boolean(error)"
        aria-describedby="password-hint"
      />
      <button type="button" :aria-pressed="visible" aria-label="Show password" @click="visible = !visible">
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z" />
          <circle cx="12" cy="12" r="3" />
          <path class="slash" :class="{ visible }" pathLength="1" d="M4 20L20 4" />
        </svg>
      </button>
    </div>
    <div id="password-hint">
      <FieldError v-if="error">{{ error }}</FieldError>
      <p v-else class="hint">{{ hint }}</p>
    </div>
  </div>
</template>

<style scoped>
.field {
  position: relative;
}

.input {
  padding-right: 52px;
}

/* Edge has its own button for this */
.input::-ms-reveal {
  display: none;
}

button {
  position: absolute;
  inset: 2px 2px 2px auto;
  display: grid;
  place-items: center;
  width: 44px;
  border: 0;
  background: none;
  cursor: pointer;
}

svg {
  width: 22px;
  height: 22px;
  fill: none;
  stroke: var(--ink);
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.slash {
  stroke-dasharray: 1;
  stroke-dashoffset: 1;
  opacity: 0;
  transition:
    stroke-dashoffset 0.2s,
    opacity 0.1s;
}

.slash.visible {
  stroke-dashoffset: 0;
  opacity: 1;
}
</style>
