import { ref, shallowRef } from "vue";

/** A chosen file and a URL to show it. */
export function usePhoto() {
  const file = shallowRef<File | null>(null);
  const url = ref("");

  function clear() {
    URL.revokeObjectURL(url.value);
    file.value = null;
    url.value = "";
  }

  function set(photo: File) {
    clear();
    file.value = photo;
    url.value = URL.createObjectURL(photo);
  }

  return { file, url, set, clear };
}
