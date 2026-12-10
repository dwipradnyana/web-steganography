<script setup lang="ts">
import { nextTick, onUnmounted, ref } from "vue";
import { ApiError, readMessage } from "../api";
import AirmailCard from "../components/AirmailCard.vue";
import FieldError from "../components/FieldError.vue";
import PageTitle from "../components/PageTitle.vue";
import PasswordField from "../components/PasswordField.vue";
import PhotoCard from "../components/PhotoCard.vue";
import PhotoFrame from "../components/PhotoFrame.vue";
import PhotoPicker from "../components/PhotoPicker.vue";
import StampIcon from "../components/StampIcon.vue";
import { usePhoto } from "../usePhoto";

const screen = ref<"open" | "revealed" | "missing">("open");
const photo = usePhoto();
const password = ref("");
const passwordError = ref("");
const error = ref("");
const busy = ref(false);
const message = ref("");
const copied = ref(false);
const toTop = () => window.scrollTo({ top: 0 });
onUnmounted(photo.clear);

async function choose(file: File) {
  error.value = "";
  photo.set(file);
  await nextTick();
  document.getElementById("password")?.focus({ preventScroll: true });
}

async function reveal() {
  if (busy.value || !photo.file.value) return;
  error.value = "";
  passwordError.value = password.value ? "" : "Enter the password.";
  if (passwordError.value) return;
  busy.value = true;
  try {
    message.value = await readMessage(photo.file.value, password.value);
    screen.value = "revealed";
  } catch (problem) {
    if (!(problem instanceof ApiError)) error.value = "Something went wrong. Please try again.";
    else if (problem.status === 404) screen.value = "missing";
    else error.value = problem.message;
  }
  busy.value = false;
}

function startOver() {
  photo.clear();
  password.value = "";
  screen.value = "open";
}

async function copy() {
  await navigator.clipboard.writeText(message.value);
  copied.value = true;
  setTimeout(() => (copied.value = false), 2000);
}
</script>

<template>
  <div>
    <Transition name="screen" mode="out-in" @after-leave="toTop">
      <div v-if="screen === 'open'" key="open">
        <PageTitle>Open a hidden message.</PageTitle>
        <p class="lead">Choose the photo you were sent, then enter the password you were given.</p>
        <form class="columns" novalidate @submit.prevent="reveal">
          <PhotoPicker
            v-if="!photo.file.value"
            accept=".jpg,.jpeg"
            title="Drop the photo here"
            hint="The JPG file, exactly as it was sent to you."
            @choose="choose"
          />
          <PhotoCard v-else aria-label="The photo you chose">
            <PhotoFrame :src="photo.url.value" alt="The photo you chose" />
            <div class="photo-info">
              <p>
                <strong>{{ photo.file.value.name }}</strong><br />Ready to open
              </p>
              <button type="button" class="button plain small" @click="photo.clear()">
                Choose another photo
              </button>
            </div>
          </PhotoCard>
          <AirmailCard aria-label="Password">
            <div class="unlock">
              <div class="fields">
                <PasswordField
                  v-model="password"
                  autocomplete="off"
                  hint="The sender should have told you this separately."
                  :error="passwordError"
                  @update:model-value="passwordError = ''"
                />
                <FieldError v-if="error">{{ error }}</FieldError>
                <button class="button" :aria-disabled="!photo.file.value || busy">
                  {{ busy ? "Opening…" : "Reveal message" }}
                </button>
              </div>
              <StampIcon class="stamp" :class="{ busy }" />
            </div>
          </AirmailCard>
        </form>
        <p class="aside">
          <strong>Use the file exactly as it was sent.</strong> A photo saved from a chat app has
          usually been shrunk, and the message may be gone.
        </p>
      </div>

      <div v-else-if="screen === 'revealed'" key="revealed">
        <PageTitle>Here is the message.</PageTitle>
        <p class="lead file">
          It was hidden in {{ photo.file.value?.name }}. Nothing was saved on our side.
        </p>
        <div class="columns">
          <PhotoCard class="found-photo" aria-label="The photo">
            <PhotoFrame :src="photo.url.value" alt="The photo the message came from" />
          </PhotoCard>
          <AirmailCard class="found" aria-label="The message">
            <div class="letter">
              <div class="writing">
                <h2>Message</h2>
                <p class="message" tabindex="0"><span>{{ message }}</span></p>
              </div>
              <div class="side">
                <StampIcon class="stamp" open />
                <button type="button" class="button" @click="copy">
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <path v-if="copied" d="M5 12.5l4.5 4.5L19 7" />
                    <template v-else>
                      <rect x="9" y="9" width="11" height="11" rx="2" />
                      <path d="M5 15V6a2 2 0 0 1 2-2h8" />
                    </template>
                  </svg>
                  <span aria-live="polite">{{ copied ? "Copied" : "Copy message" }}</span>
                </button>
                <button type="button" class="button plain" @click="startOver">
                  Open another photo
                </button>
              </div>
            </div>
          </AirmailCard>
        </div>
      </div>

      <div v-else key="missing">
        <PageTitle>No message found.</PageTitle>
        <p class="lead">Either the password is wrong, or this photo has no hidden message.</p>
        <div class="columns">
          <PhotoCard aria-label="The photo you chose">
            <PhotoFrame :src="photo.url.value" alt="The photo you chose">
              <div class="not-found stamped" aria-hidden="true">NOT FOUND</div>
            </PhotoFrame>
            <p class="file">
              <strong>{{ photo.file.value?.name }}</strong>
            </p>
          </PhotoCard>
          <AirmailCard aria-label="What to try">
            <h2>What to try</h2>
            <ol>
              <li>
                <span aria-hidden="true">1</span>
                <p><strong>Check the password for typos.</strong></p>
              </li>
              <li>
                <span aria-hidden="true">2</span>
                <p>
                  <strong>Use the original file.</strong> A photo saved from WhatsApp or Instagram
                  has been shrunk, and the message is gone.
                </p>
              </li>
              <li>
                <span aria-hidden="true">3</span>
                <p><strong>Ask the sender to send it again as a document.</strong></p>
              </li>
            </ol>
            <div class="actions">
              <button type="button" class="button" @click="screen = 'open'">Try again</button>
              <RouterLink to="/" class="button plain">Hide a message instead</RouterLink>
            </div>
          </AirmailCard>
        </div>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.photo-info {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.photo-info p,
.file {
  overflow-wrap: anywhere;
}

.unlock {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: 28px;
}

.fields {
  display: flex;
  flex: 1 1 240px;
  flex-direction: column;
  gap: 18px;
  min-width: 0;
}

.stamp {
  flex: none;
  width: 72px;
}

.stamp.busy {
  animation: nudge 0.7s ease-in-out infinite alternate;
}

@keyframes nudge {
  from {
    rotate: -4deg;
  }
  to {
    rotate: 4deg;
  }
}

.found-photo {
  flex-basis: 340px;
  padding-bottom: 16px;
}

.found {
  flex-basis: 560px;
}

.letter {
  display: flex;
  flex-wrap: wrap;
  gap: 28px;
}

.writing {
  flex: 1.5 1 240px;
  min-width: 0;
}

.writing h2 {
  margin-bottom: 12px;
  font-size: 17px;
  font-weight: 600;
}

.message {
  min-height: 214px;
  max-height: 60vh;
  overflow-y: auto;
  padding: 0 16px;
  border: 2px solid var(--ink);
  border-radius: 6px;
  background: repeating-linear-gradient(var(--writing) 0 41px, var(--rule) 41px 42px) local;
  font-family: var(--hand);
  font-size: 30px;
  line-height: 42px;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

/* The ink appears from left to right */
.message span {
  display: block;
  animation: write 0.9s 0.25s ease-out backwards;
}

@keyframes write {
  from {
    clip-path: inset(0 100% 0 0);
  }
  to {
    clip-path: inset(0);
  }
}

.side {
  display: flex;
  flex: 1 1 180px;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}

.side .stamp {
  align-self: flex-end;
  margin-bottom: auto;
}

.side .button {
  padding: 0 12px;
}

.button svg {
  flex: none;
  width: 20px;
  height: 20px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2.2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.not-found {
  position: absolute;
  top: 28px;
  right: 20px;
  padding: 6px 16px;
  border: 4px solid var(--error);
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.94);
  color: var(--error);
  font-size: 30px;
  font-weight: 800;
  line-height: 1.1;
  letter-spacing: 0.04em;
  rotate: -10deg;
}

ol {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin: 14px 0 24px;
}

li {
  display: flex;
  align-items: flex-start;
  gap: 14px;
}

li > span {
  display: grid;
  flex: none;
  place-items: center;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--ink);
  color: #fff;
  font-weight: 800;
}

li p {
  padding-top: 3px;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

@media (max-width: 640px) {
  .found-photo,
  .found {
    flex-basis: 100%;
  }
}
</style>
