// The forms also work without this script; it adds the preview, the message
// limit, and errors that do not clear the chosen photo.

const bytes = (text) => new TextEncoder().encode(text).length;
const number = (value) => value.toLocaleString("en");

function showError(form, message) {
  const box = document.createElement("div");
  box.className = "error";
  box.setAttribute("role", "alert");
  const text = document.createElement("p");
  text.textContent = message;
  box.append(text);
  form.querySelector("[data-error-slot]").replaceChildren(box);
  box.scrollIntoView({ block: "nearest" });
}

function clearError(form) {
  form.querySelector("[data-error-slot]").replaceChildren();
}

function setUpPhoto(form) {
  const area = form.querySelector("[data-photo]");
  const input = area.querySelector("input");
  const preview = area.querySelector("[data-preview]");
  const name = form.querySelector("[data-photo-name]");

  const update = () => {
    const file = input.files[0];
    URL.revokeObjectURL(preview.src);
    preview.hidden = !file;
    preview.src = file ? URL.createObjectURL(file) : "";
    area.classList.toggle("has-photo", Boolean(file));
    name.textContent = file ? `${file.name}. Click the photo to choose another.` : "";
    clearError(form);
  };
  input.addEventListener("change", update);
  // The input covers the area, so the browser handles the drop itself.
  for (const type of ["dragenter", "dragover"])
    area.addEventListener(type, () => area.classList.add("is-over"));
  for (const type of ["dragleave", "drop"])
    area.addEventListener(type, () => area.classList.remove("is-over"));
  if (input.files.length) update();
}

function setUpMessage(form) {
  const text = form.querySelector("#message_text");
  if (!text) return;
  const photo = form.querySelector("#file");
  const quality = form.querySelector("#quality");
  const textFile = form.querySelector("#message");
  const size = form.querySelector("[data-message-size]");
  const hint = size.textContent;
  let capacity = null;
  let request;

  const show = () => {
    const used = bytes(text.value);
    const over = capacity !== null && used > capacity;
    size.classList.toggle("is-over-limit", over);
    if (capacity === null) size.textContent = used ? `${number(used)} bytes` : hint;
    else if (over)
      size.textContent = `Too long by about ${number(used - capacity)} bytes. Shorten it, raise the quality, or use a larger photo.`;
    else size.textContent = `${number(used)} of about ${number(capacity)} bytes`;
  };

  const check = async () => {
    request?.abort();
    request = new AbortController();
    const { signal } = request;
    capacity = null;
    show();
    if (!photo.files.length) return;
    size.textContent = "Checking how much this photo can hold...";
    const data = new FormData();
    data.append("file", photo.files[0]);
    data.append("quality", quality.value);
    try {
      const response = await fetch(form.dataset.capacityUrl, { method: "POST", body: data, signal });
      const result = await response.json();
      if (signal.aborted) return;
      if (result.error) showError(form, result.error);
      else capacity = result.capacity;
    } catch (error) {
      if (signal.aborted) return; // a newer check is running
    }
    show();
  };

  photo.addEventListener("change", check);
  quality.addEventListener("change", check);
  text.addEventListener("input", show);
  // Put the file's text in the message box, where it can be read and edited.
  textFile.addEventListener("change", async () => {
    const file = textFile.files[0];
    if (!file) return;
    try {
      text.value = new TextDecoder("utf-8", { fatal: true }).decode(await file.arrayBuffer());
      clearError(form);
    } catch {
      showError(form, "The message file must be UTF-8 text.");
    }
    textFile.value = "";
    show();
  });
  if (photo.files.length) check();
  else show();
}

function setUpPassword(form) {
  const button = form.querySelector("[data-show-password]");
  const input = form.querySelector("#password");
  button.hidden = false;
  button.addEventListener("click", () => {
    const visible = input.type === "text";
    input.type = visible ? "password" : "text";
    button.textContent = visible ? "Show password" : "Hide password";
  });
}

function setUpSubmit(form) {
  const button = form.querySelector("[data-busy]");
  const label = button.textContent;
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearError(form);
    button.disabled = true;
    button.textContent = button.dataset.busy;
    try {
      const response = await fetch(form.action, { method: "POST", body: new FormData(form) });
      const page = new DOMParser().parseFromString(await response.text(), "text/html");
      const error = page.querySelector("[role=alert]");
      const main = page.querySelector("main");
      if (error) showError(form, error.textContent.trim());
      else if (!response.ok || !main) showError(form, "Something went wrong. Please try again.");
      else {
        document.querySelector("main").replaceWith(main);
        setUp();
        window.scrollTo(0, 0);
        main.querySelector("h1").focus({ preventScroll: true });
      }
    } catch {
      showError(form, "The server could not be reached. Please try again.");
    }
    button.disabled = false;
    button.textContent = label;
  });
}

function setUpCopy(button) {
  if (!navigator.clipboard) return;
  button.hidden = false;
  button.addEventListener("click", async () => {
    await navigator.clipboard.writeText(document.getElementById(button.dataset.copy).value);
    button.textContent = "Copied";
    setTimeout(() => (button.textContent = "Copy message"), 2000);
  });
}

function setUp() {
  document.querySelectorAll("form").forEach((form) => {
    setUpPhoto(form);
    setUpMessage(form);
    setUpPassword(form);
    setUpSubmit(form);
  });
  document.querySelectorAll("[data-copy]").forEach(setUpCopy);
}

document.documentElement.classList.add("js");
setUp();
