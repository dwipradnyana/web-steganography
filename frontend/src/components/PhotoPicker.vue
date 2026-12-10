<script setup lang="ts">
import { ref, useTemplateRef } from "vue";
import PhotoCard from "./PhotoCard.vue";

defineProps<{ accept: string; title: string; hint: string; error?: string }>();
const emit = defineEmits<{ choose: [photo: File] }>();

const input = useTemplateRef("input");
const dragging = ref(false);

function choose(files?: FileList | null) {
  dragging.value = false;
  if (files?.[0]) emit("choose", files[0]);
  input.value!.value = ""; // so that the same file can be chosen again
}
</script>

<template>
  <PhotoCard class="picker" :class="{ dragging }" aria-label="Choose a photo">
    <div
      class="drop"
      @click="input?.click()"
      @dragover.prevent="dragging = true"
      @dragleave="dragging = false"
      @drop.prevent="choose($event.dataTransfer?.files)"
    >
      <svg viewBox="0 0 64 64" aria-hidden="true">
        <rect x="6" y="10" width="52" height="44" rx="3" />
        <circle cx="22" cy="26" r="5" />
        <path d="M6 46l14-13 11 10 10-9 17 14" />
      </svg>
      <p class="title">{{ title }}</p>
      <p class="about">{{ hint }}</p>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <button type="button" class="button" @click.stop="input?.click()">Choose a photo</button>
      <input
        ref="input"
        type="file"
        :accept="accept"
        hidden
        @click.stop
        @change="choose(($event.target as HTMLInputElement).files)"
      />
    </div>
  </PhotoCard>
</template>

<style scoped>
.picker {
  flex-basis: 440px;
  padding: 16px;
  transition: scale 0.2s var(--ease);
}

.picker.dragging {
  scale: 1.02;
}

.drop {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 14px;
  min-height: 340px;
  padding: 32px;
  border: 3px dashed var(--ink);
  text-align: center;
  cursor: pointer;
  transition: background-color 0.2s;
}

.drop:hover,
.dragging .drop {
  background: var(--writing);
}

svg {
  width: 64px;
  height: 64px;
  fill: none;
  stroke: var(--ink);
  stroke-width: 3.5;
  stroke-linecap: round;
  stroke-linejoin: round;
  transition: translate 0.25s var(--ease);
}

.drop:hover svg,
.dragging svg {
  translate: 0 -4px;
}

.title {
  font-size: 26px;
  font-weight: 800;
  line-height: 1.15;
}

.about {
  max-width: 300px;
  color: var(--ink-soft);
}

.error {
  color: var(--error);
  font-weight: 600;
}

.button {
  margin-top: 6px;
}

@media (max-width: 640px) {
  .picker {
    flex-basis: 100%;
  }
}
</style>
