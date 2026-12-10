<script setup lang="ts">
import ChooseScreen from "../components/hide/ChooseScreen.vue";
import DoneScreen from "../components/hide/DoneScreen.vue";
import HidingScreen from "../components/hide/HidingScreen.vue";
import WriteScreen from "../components/hide/WriteScreen.vue";
import { useHide } from "../useHide";

const { screen } = useHide();
const screens = {
  choose: ChooseScreen,
  write: WriteScreen,
  hiding: HidingScreen,
  done: DoneScreen,
};
const toTop = () => window.scrollTo({ top: 0 });
</script>

<template>
  <div>
    <Transition name="screen" mode="out-in" @after-leave="toTop">
      <component :is="screens[screen]" />
    </Transition>
  </div>
</template>
