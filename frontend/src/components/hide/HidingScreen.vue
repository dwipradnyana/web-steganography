<script setup lang="ts">
import { computed } from "vue";
import { useHide } from "../../useHide";
import AirmailCard from "../AirmailCard.vue";
import PageTitle from "../PageTitle.vue";
import StampIcon from "../StampIcon.vue";

const { progress, cancel } = useHide();
const percent = computed(() => Math.round(progress.value.done * 100));
const steps = [
  "Read the photo",
  "Lock the message with your password",
  "Write the message into the photo",
  "Prepare your download",
];

function state(step: number) {
  if (step < progress.value.step) return "Done";
  return step === progress.value.step ? "Working" : "Next";
}
</script>

<template>
  <div>
    <PageTitle>Hiding your message…</PageTitle>
    <p class="lead">Keep this tab open. It usually takes a few seconds.</p>
    <AirmailCard class="card" aria-label="Progress">
      <div class="content">
        <StampIcon class="stamp" />
        <div class="progress" :style="{ '--done': `${percent}%` }">
          <div class="numbers">
            <span>Step {{ progress.step }} of 4</span><span>{{ percent }}%</span>
          </div>
          <div class="track">
            <svg class="plane" viewBox="-4 -14 40 40" aria-hidden="true">
              <path
                d="M0 8L32 -8L22 22L14 11Z"
                fill="#fff"
                stroke="#14213d"
                stroke-width="2.5"
                stroke-linejoin="round"
              />
              <path d="M14 11L32 -8" stroke="#14213d" stroke-width="2.5" />
            </svg>
            <div
              class="bar"
              role="progressbar"
              aria-label="Hiding the message"
              aria-valuemin="0"
              aria-valuemax="100"
              :aria-valuenow="percent"
            >
              <div class="fill"></div>
            </div>
          </div>
          <ul>
            <li v-for="(step, index) in steps" :key="step" :class="state(index + 1).toLowerCase()">
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <circle cx="12" cy="12" r="10" />
                <path class="half" d="M12 2a10 10 0 0 1 0 20z" />
                <path class="check" pathLength="1" d="M7 12.5l3.5 3.5L17 9" />
              </svg>
              <span class="step">{{ step }}</span>
              <span class="state">{{ state(index + 1) }}</span>
            </li>
          </ul>
        </div>
      </div>
    </AirmailCard>
    <button type="button" class="button plain small cancel" @click="cancel">Cancel</button>
  </div>
</template>

<style scoped>
.card {
  max-width: 820px;
}

.content {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 36px;
}

.stamp {
  flex: none;
  width: 84px;
}

.progress {
  flex: 1 1 260px;
  min-width: 0;
}

.numbers {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
  font-weight: 600;
}

.track {
  position: relative;
  padding-top: 34px;
}

.plane {
  position: absolute;
  top: -2px;
  left: clamp(0px, calc(var(--done) - 22px), calc(100% - 40px));
  width: 40px;
  height: 40px;
  transition: left 0.5s ease-out;
  animation: fly 1.6s ease-in-out infinite alternate;
}

.bar {
  height: 16px;
  overflow: hidden;
  border-radius: 8px;
  background: #dfe5f2;
}

.fill {
  width: var(--done);
  height: 100%;
  background: var(--ink);
  transition: width 0.5s ease-out;
}

@keyframes fly {
  from {
    translate: 0 1px;
    rotate: -2deg;
  }
  to {
    translate: 0 -4px;
    rotate: 3deg;
  }
}

ul {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin-top: 24px;
}

li {
  display: flex;
  align-items: center;
  gap: 12px;
  color: var(--ink-soft);
}

li.done,
li.working {
  color: var(--ink);
}

li.working .step {
  font-weight: 800;
}

li svg {
  flex: none;
  width: 26px;
  height: 26px;
  fill: none;
  stroke: #6c7690;
  stroke-width: 2.4;
}

li.done svg,
li.working svg {
  stroke: var(--ink);
}

li.working svg {
  animation: turn 1.4s linear infinite;
}

circle {
  transition: fill 0.2s;
}

li.done circle {
  fill: var(--ink);
}

li .half {
  display: none;
  fill: var(--ink);
  stroke: none;
}

li.working .half {
  display: block;
}

li .check {
  visibility: hidden;
  stroke: #fff;
  stroke-dasharray: 1;
  stroke-dashoffset: 1;
  stroke-linecap: round;
  stroke-linejoin: round;
  transition: stroke-dashoffset 0.25s 0.05s;
}

li.done .check {
  visibility: visible;
  stroke-dashoffset: 0;
}

@keyframes turn {
  to {
    rotate: 360deg;
  }
}

.step {
  flex: 1;
}

.state {
  font-size: 15px;
}

.cancel {
  margin-top: 28px;
  background: transparent;
}
</style>
