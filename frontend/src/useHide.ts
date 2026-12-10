import { computed, reactive, ref, watch } from "vue";
import { ApiError, getCapacity, hideMessage } from "./api";
import type { Hidden, Progress, Quality } from "./api";
import { usePhoto } from "./usePhoto";

// This state lives outside the component, so that a half-written message is
// still there after a visit to the Read page.
type Screen = "choose" | "write" | "hiding" | "done";

const screen = ref<Screen>("choose");
const photo = usePhoto();
const form = reactive({ message: "", password: "", quality: 80 as Quality });
const capacity = ref<number | null>(null);
const capacityFailed = ref(false);
const photoError = ref("");
const serverError = ref("");
const submitted = ref(false);
const progress = ref<Progress>({ step: 1, done: 0 });
const result = ref<Hidden | null>(null);
let capacityRequest: AbortController | undefined;
let hideRequest: AbortController | undefined;

const used = computed(() => new TextEncoder().encode(form.message).length);
const excess = computed(() =>
  capacity.value === null ? 0 : Math.max(used.value - capacity.value, 0),
);

/** Problems to fix before the message can be hidden, by field. */
const errors = computed(() => {
  const found: { message?: string; password?: string } = {};
  // A message that is too long is worth knowing about while typing.
  if (excess.value) found.message = `The message is ${number(excess.value)} characters too long`;
  else if (submitted.value && !form.message) found.message = "Write a message";
  if (submitted.value && !form.password) found.password = "Enter a password";
  return found;
});

export function number(value: number) {
  return value.toLocaleString("en");
}

async function checkCapacity() {
  capacityRequest?.abort();
  capacity.value = null;
  capacityFailed.value = false;
  if (!photo.file.value) return;
  const request = (capacityRequest = new AbortController());
  try {
    const bytes = await getCapacity(photo.file.value, form.quality, request.signal);
    if (!request.signal.aborted) capacity.value = bytes;
  } catch (error) {
    if (request.signal.aborted) return;
    if (error instanceof ApiError && error.field === "photo") {
      photoError.value = error.message;
      changePhoto();
    } else {
      // The limit stays unknown; the server checks the message later.
      capacityFailed.value = true;
    }
  }
}

watch(() => form.quality, checkCapacity);
watch(form, () => (serverError.value = ""));

function choosePhoto(file: File) {
  photoError.value = "";
  serverError.value = "";
  photo.set(file);
  screen.value = "write";
  checkCapacity();
}

function changePhoto() {
  capacityRequest?.abort();
  screen.value = "choose";
}

async function hide() {
  submitted.value = true;
  serverError.value = "";
  if (Object.keys(errors.value).length) return;
  const request = (hideRequest = new AbortController());
  progress.value = { step: 1, done: 0 };
  screen.value = "hiding";
  try {
    result.value = await hideMessage(
      { ...form, photo: photo.file.value! },
      (event) => (progress.value = event),
      request.signal,
    );
    screen.value = "done";
  } catch (error) {
    if (request.signal.aborted) return;
    serverError.value =
      error instanceof ApiError ? error.message : "The connection was lost. Please try again.";
    screen.value = "write";
  }
}

function cancel() {
  hideRequest?.abort();
  screen.value = "write";
}

function startOver() {
  Object.assign(form, { message: "", password: "" });
  submitted.value = false;
  screen.value = "choose";
}

export function useHide() {
  return {
    screen,
    photo,
    form,
    capacity,
    capacityFailed,
    photoError,
    serverError,
    progress,
    result,
    used,
    excess,
    errors,
    choosePhoto,
    changePhoto,
    hide,
    cancel,
    startOver,
  };
}
