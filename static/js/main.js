function previewImage(input) {
  const preview = document.getElementById("image-preview");
  const placeholder = document.getElementById("placeholder");
  const file = input.files[0];

  preview.src = file ? URL.createObjectURL(file) : "";
  preview.classList.toggle("hidden", !file);
  placeholder.classList.toggle("hidden", Boolean(file));
}

// Large images take a while, so show that the form was sent.
function setBusy(form, busy) {
  const button = form.querySelector("button[data-busy]");
  if (!button) return;
  button.dataset.label ??= button.textContent;
  button.textContent = busy ? button.dataset.busy : button.dataset.label;
  button.disabled = busy;
}

document.querySelectorAll("form").forEach((form) => {
  form.addEventListener("submit", () => setBusy(form, true));
  // The back button can restore the page with the button still disabled.
  window.addEventListener("pageshow", () => setBusy(form, false));
});
