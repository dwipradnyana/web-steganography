<script setup lang="ts">
import { computed, nextTick, useTemplateRef } from "vue";
import { number, useHide } from "../../useHide";
import AirmailCard from "../AirmailCard.vue";
import FieldError from "../FieldError.vue";
import PasswordField from "../PasswordField.vue";
import PhotoCard from "../PhotoCard.vue";
import PhotoFrame from "../PhotoFrame.vue";
import StampIcon from "../StampIcon.vue";
import HideIntro from "./HideIntro.vue";

const { photo, form, capacity, capacityFailed, serverError, used, excess, errors, changePhoto, hide } =
  useHide();
const alertBox = useTemplateRef("alert");

const problems = computed(
  () => Object.entries(errors.value) as ["message" | "password", string][],
);
// Letters such as "é" and emoji need more room than one character.
const wide = computed(() => used.value > [...form.message].length);

async function submit() {
  hide();
  await nextTick();
  alertBox.value?.scrollIntoView({ block: "nearest" });
}

function goTo(id: string) {
  document.getElementById(id)?.focus();
}
</script>

<template>
  <div>
    <HideIntro />
    <div v-if="problems.length || serverError" ref="alert" class="alert" role="alert">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="12" r="10" />
        <path d="M12 7v6" />
        <path d="M12 16.5v.5" />
      </svg>
      <p v-if="serverError" class="alert-title">{{ serverError }}</p>
      <div v-else>
        <p class="alert-title">
          Fix {{ problems.length }} {{ problems.length === 1 ? "thing" : "things" }} before you hide
          this message
        </p>
        <ul>
          <li v-for="[field, text] in problems" :key="field">
            <a :href="`#${field}`" @click.prevent="goTo(field)">{{ text }}</a>
          </li>
        </ul>
      </div>
    </div>

    <form class="columns" novalidate @submit.prevent="submit">
      <PhotoCard aria-label="Front of the postcard">
        <PhotoFrame :src="photo.url.value" :alt="`Your photo: ${photo.file.value?.name}`" />
        <div class="photo-info">
          <p aria-live="polite">
            <strong>Front</strong><br />
            <template v-if="capacity !== null">Holds about {{ number(capacity) }} characters</template>
            <template v-else-if="capacityFailed">Ready to write on</template>
            <template v-else>Checking how much fits…</template>
          </p>
          <button type="button" class="button plain small" @click="changePhoto">Change photo</button>
        </div>
      </PhotoCard>

      <AirmailCard aria-label="Back of the postcard">
        <div class="back">
          <div class="writing">
            <label for="message" class="label">Message</label>
            <textarea
              id="message"
              v-model="form.message"
              rows="9"
              :aria-invalid="Boolean(errors.message)"
              aria-describedby="message-size"
            ></textarea>
            <div id="message-size">
              <FieldError v-if="excess">
                {{ number(used) }} of {{ number(capacity!) }} characters. Remove
                {{ number(excess) }} to continue.
              </FieldError>
              <FieldError v-else-if="errors.message">{{ errors.message }}.</FieldError>
              <p v-else class="hint">
                {{ number(used) }}
                <template v-if="capacity !== null">of {{ number(capacity) }}</template>
                characters
                <template v-if="wide"><br />Accents and emoji count as 2 to 4.</template>
              </p>
            </div>
          </div>

          <div class="sending">
            <StampIcon class="stamp" postmark />
            <PasswordField
              v-model="form.password"
              autocomplete="new-password"
              hint="The recipient needs this to open the message."
              :error="
                errors.password && 'Enter a password. The recipient needs it to open the message.'
              "
            />
            <details>
              <summary>Photo quality: {{ form.quality }}</summary>
              <label>
                <input v-model="form.quality" type="radio" name="quality" :value="80" />
                <span><strong>80</strong>. Fits longer messages</span>
              </label>
              <label>
                <input v-model="form.quality" type="radio" name="quality" :value="50" />
                <span><strong>50</strong>. Smallest file</span>
              </label>
            </details>
            <button class="button" :aria-disabled="problems.length > 0">Hide message</button>
          </div>
        </div>
      </AirmailCard>
    </form>
    <p class="aside">
      <strong>Send the result as a document.</strong> WhatsApp and Instagram shrink photos, which
      can break the message.
    </p>
  </div>
</template>

<style scoped>
.alert {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  max-width: 640px;
  margin: -12px 0 40px;
  padding: 16px 20px;
  border: 3px solid var(--error);
  border-radius: 6px;
  background: #fff;
  animation: alert 0.25s var(--ease);
}

.alert svg {
  flex: none;
  width: 26px;
  height: 26px;
  margin-top: 2px;
  fill: none;
  stroke: var(--error);
  stroke-width: 2.2;
  stroke-linecap: round;
}

.alert-title {
  font-size: 19px;
  font-weight: 800;
}

.alert ul {
  margin-top: 6px;
  padding-left: 20px;
  list-style: disc;
}

@keyframes alert {
  from {
    opacity: 0;
    translate: 0 -8px;
  }
}

.photo-info {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.back {
  display: flex;
  flex-wrap: wrap;
  gap: 28px;
}

.writing {
  display: flex;
  flex: 1.4 1 240px;
  flex-direction: column;
  min-width: 0;
}

textarea {
  flex: 1;
  width: 100%;
  min-height: 274px;
  padding: 0 14px;
  border: 2px solid var(--ink);
  border-radius: 6px;
  background: repeating-linear-gradient(var(--writing) 0 35px, var(--rule) 35px 36px) local;
  font-family: var(--hand);
  font-size: 24px;
  line-height: 36px;
  resize: none;
}

textarea[aria-invalid="true"] {
  border: 3px solid var(--error);
}

.sending {
  display: flex;
  flex: 1 1 190px;
  flex-direction: column;
  justify-content: flex-end;
  gap: 18px;
  min-width: 0;
}

.stamp {
  align-self: flex-end;
  width: 128px;
  max-width: 100%;
  margin-bottom: auto;
}

details {
  border-top: 2px solid var(--ink);
}

summary {
  min-height: 48px;
  font-weight: 600;
  line-height: 48px;
  cursor: pointer;
}

details label {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 44px;
  cursor: pointer;
}

details input {
  flex: none;
  width: 20px;
  height: 20px;
  margin: 0;
  accent-color: var(--ink);
}
</style>
