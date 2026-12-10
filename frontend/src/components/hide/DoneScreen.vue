<script setup lang="ts">
import { number, useHide } from "../../useHide";
import AirmailCard from "../AirmailCard.vue";
import PageTitle from "../PageTitle.vue";
import PhotoCard from "../PhotoCard.vue";
import PhotoFrame from "../PhotoFrame.vue";
import MeasurementsSection from "./MeasurementsSection.vue";

const { result, startOver } = useHide();
const hidden = result.value!;
const advice = [
  {
    title: "Send it as a document, not a photo.",
    text: "WhatsApp and Instagram shrink photos, and the message is lost.",
  },
  { title: "Share the password another way.", text: "Not in the same chat as the photo." },
  { title: "Keep the password safe.", text: "A forgotten password cannot be recovered." },
];
</script>

<template>
  <div>
    <PageTitle>Your message is hidden.</PageTitle>
    <p class="lead">Download the photo and send it. It looks the same as the original.</p>
    <div class="columns">
      <PhotoCard tilt="right" aria-label="The finished photo">
        <PhotoFrame :src="hidden.photo" alt="Your photo with the message in it">
          <svg class="seal stamped" viewBox="0 0 140 140" role="img" aria-label="Postmark: sealed">
            <circle cx="70" cy="70" r="66" fill="#14213d" opacity="0.92" />
            <circle cx="70" cy="70" r="56" fill="none" stroke="#f4ead5" stroke-width="3" />
            <text x="70" y="79" text-anchor="middle" font-weight="800" font-size="26" fill="#f4ead5">
              SEALED
            </text>
          </svg>
        </PhotoFrame>
        <p class="file">
          <strong>{{ hidden.filename }}</strong><br />
          {{ number(hidden.used) }} of about {{ number(hidden.capacity) }} characters used
        </p>
      </PhotoCard>

      <AirmailCard aria-label="Next steps">
        <div class="actions">
          <a :href="hidden.photo" :download="hidden.filename" class="button">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path class="arrow" d="M12 4v12M6 11l6 6 6-6" />
              <path d="M5 20h14" />
            </svg>
            Download photo
          </a>
          <button type="button" class="button plain" @click="startOver">Hide another message</button>
        </div>
        <h2>Before you send it</h2>
        <ul>
          <li v-for="{ title, text } in advice" :key="title">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7" /></svg>
            <span><strong>{{ title }}</strong> {{ text }}</span>
          </li>
        </ul>
        <p class="recipient">
          The recipient opens it on the <RouterLink to="/read">Read page</RouterLink>.
        </p>
      </AirmailCard>
    </div>
    <MeasurementsSection :hidden="hidden" />
  </div>
</template>

<style scoped>
.columns {
  gap: 56px;
}

.seal {
  position: absolute;
  top: 16px;
  right: 16px;
  width: 124px;
  height: 124px;
  rotate: -12deg;
}

.file {
  overflow-wrap: anywhere;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 24px;
}

.button svg,
li svg {
  flex: none;
  width: 22px;
  height: 22px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2.3;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.arrow {
  transition: translate 0.2s var(--ease);
}

.button:hover .arrow {
  translate: 0 2px;
}

ul {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin: 12px 0 24px;
}

li {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

li svg {
  margin-top: 2px;
}

.recipient {
  padding-top: 16px;
  border-top: 2px solid var(--ink);
}

@media (max-width: 640px) {
  .columns {
    gap: 36px;
  }

  .actions .button {
    width: 100%;
  }
}
</style>
