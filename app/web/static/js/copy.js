// Copies the field a button names. The button is hidden until here: without the script, or where the
// browser refuses the clipboard, the field is still there to select.
document.querySelectorAll("[data-copy]").forEach(function (button) {
  const field = document.getElementById(button.dataset.copy);
  button.addEventListener("click", function () {
    field.select();
    navigator.clipboard.writeText(field.value).then(function () { button.textContent = "Copied"; });
  });
  button.hidden = !navigator.clipboard;
});
