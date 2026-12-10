<script setup lang="ts">
import { useHide } from "../../useHide";
import PhotoPicker from "../PhotoPicker.vue";
import HideIntro from "./HideIntro.vue";

const { photoError, choosePhoto } = useHide();
const steps = [
  { title: "Choose a photo", text: "Any ordinary photo works. It looks the same afterwards." },
  { title: "Write on the back", text: "Type your message and set a password." },
  {
    title: "Send it as a document",
    text: "WhatsApp and Instagram shrink photos, which destroys the message.",
  },
];
</script>

<template>
  <div>
    <HideIntro />
    <div class="columns">
      <PhotoPicker
        accept=".jpg,.jpeg,.png"
        title="Drop a photo here"
        hint="JPG or PNG. A bigger photo holds a longer message."
        :error="photoError"
        @choose="choosePhoto"
      />
      <section aria-label="How it works">
        <ol>
          <li v-for="(step, index) in steps" :key="step.title" :style="{ '--i': index }">
            <span class="number" aria-hidden="true">{{ index + 1 }}</span>
            <div>
              <h2>{{ step.title }}</h2>
              <p>{{ step.text }}</p>
            </div>
          </li>
        </ol>
      </section>
    </div>
  </div>
</template>

<style scoped>
section {
  flex: 1 1 420px;
  min-width: 0;
}

ol {
  display: flex;
  flex-direction: column;
  gap: 28px;
}

li {
  display: flex;
  align-items: flex-start;
  gap: 18px;
  animation: arrive 0.4s calc(0.12s + var(--i) * 0.08s) var(--ease) backwards;
}

li p {
  margin-top: 4px;
}

.number {
  display: grid;
  flex: none;
  place-items: center;
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: var(--ink);
  color: var(--paper);
  font-size: 20px;
  font-weight: 800;
}

@keyframes arrive {
  from {
    opacity: 0;
    translate: 0 8px;
  }
}

@media (max-width: 640px) {
  section {
    flex-basis: 100%;
  }
}
</style>
