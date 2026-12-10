<script setup lang="ts">
import { ref } from "vue";
import type { Hidden } from "../../api";

const { hidden } = defineProps<{ hidden: Hidden }>();

const views = {
  before: {
    tab: "Without message",
    src: hidden.measurements.before,
    text: "The same photo as a JPEG, with no message in it.",
  },
  after: { tab: "With message", src: hidden.photo, text: "The message is in this photo." },
  changes: {
    tab: "What changed",
    src: hidden.measurements.changes,
    text: `Every pixel the message changed, ${hidden.measurements.gain} times brighter than it really is. Black did not change.`,
  },
};
const view = ref<keyof typeof views>("changes");

const references = [
  { key: "message_only", title: "Message only" },
  { key: "original", title: "Original photo" },
] as const;
const methods = hidden.measurements.methods;
const decibels = (psnr: number | null) => (psnr === null ? "identical" : `${psnr.toFixed(2)} dB`);
</script>

<template>
  <section aria-labelledby="measurements">
    <h2 id="measurements">How much did the photo change?</h2>
    <div class="columns">
      <div class="half">
        <fieldset>
          <legend class="visually-hidden">Version of the photo to show</legend>
          <label v-for="(item, key) in views" :key="key">
            <input v-model="view" class="visually-hidden" type="radio" name="view" :value="key" />
            {{ item.tab }}
          </label>
        </fieldset>
        <figure>
          <div class="pictures">
            <img
              v-for="(item, key) in views"
              :key="key"
              :src="item.src"
              :alt="item.tab"
              :class="{ shown: key === view }"
              :aria-hidden="key !== view"
            />
          </div>
          <figcaption aria-live="polite">{{ views[view].text }}</figcaption>
        </figure>
      </div>

      <div class="half">
        <div class="table" tabindex="0" role="region" aria-label="Measurements">
          <table>
            <thead>
              <tr>
                <td></td>
                <th v-for="method in methods" :key="method.name" scope="col">{{ method.name }}</th>
              </tr>
            </thead>
            <tbody v-for="{ key, title } in references" :key="key">
              <tr>
                <th scope="row">{{ title }}, PSNR</th>
                <td v-for="method in methods" :key="method.name">
                  {{ decibels(method[key].psnr) }}
                </td>
              </tr>
              <tr>
                <th scope="row">{{ title }}, MSE</th>
                <td v-for="method in methods" :key="method.name">
                  {{ method[key].mse.toFixed(4) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p class="hint">
          A higher PSNR and a lower MSE mean less change. This app uses Simulated Annealing. Plain F3
          hides the same message without it.
        </p>
        <p class="hint">
          “Message only” compares with the same JPEG without a message, at quality
          {{ hidden.quality }}. “Original photo” also includes the loss from JPEG compression.
        </p>
      </div>
    </div>
  </section>
</template>

<style scoped>
section {
  margin-top: 72px;
  padding-top: 32px;
  border-top: 2px solid var(--ink);
}

h2 {
  margin-bottom: 24px;
  font-size: 32px;
  letter-spacing: -0.015em;
}

.columns {
  align-items: flex-start;
}

.half {
  flex: 1 1 400px;
  min-width: 0;
}

fieldset {
  display: flex;
  gap: 4px;
  min-width: 0;
  margin: 0;
  padding: 4px;
  border: 2px solid var(--ink);
  border-radius: 6px;
  background: #fff;
}

label {
  position: relative;
  display: grid;
  flex: 1;
  place-items: center;
  min-height: 44px;
  padding: 4px 8px;
  border-radius: 3px;
  font-weight: 600;
  line-height: 1.15;
  text-align: center;
  cursor: pointer;
  transition:
    background-color 0.2s,
    color 0.2s;
}

label:hover {
  background: #f0e4c8;
}

label:has(:checked) {
  background: var(--ink);
  color: #fff;
}

label:has(:focus-visible) {
  outline: 3px solid #1f3f99;
  outline-offset: 2px;
}

figure {
  margin-top: 12px;
  background: #fff;
}

.pictures {
  display: grid;
}

img {
  grid-area: 1 / 1;
  width: 100%;
  max-height: 440px;
  object-fit: contain;
  opacity: 0;
  transition: opacity 0.3s;
}

img.shown {
  opacity: 1;
}

figcaption {
  min-height: 70px;
  padding: 12px 16px;
  font-size: 15px;
}

.table {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

th,
td {
  padding: 11px 0 11px 16px;
  border-bottom: 1px solid #b9b29f;
  text-align: right;
}

tbody th {
  padding-left: 0;
  font-weight: 400;
  text-align: left;
}

thead th,
thead td {
  border-bottom: 2px solid var(--ink);
  font-weight: 600;
  line-height: 1.2;
  vertical-align: bottom;
}

td {
  white-space: nowrap;
}

.hint {
  margin-top: 14px;
}

@media (max-width: 640px) {
  .half {
    flex-basis: 100%;
  }

  h2 {
    font-size: 26px;
  }
}
</style>
