// Shows what is typed in a password field, for as long as the person asks (forms.password_field).
document.querySelectorAll(".reveal > button").forEach(function (button) {
  const input = button.previousElementSibling;
  function show(on) {
    input.type = on ? "text" : "password";
    button.textContent = on ? "Hide" : "Show";
    button.setAttribute("aria-label", on ? "Hide password" : "Show password");
  }
  button.addEventListener("click", function () { show(input.type === "password"); });
  // Sent as a password again, so a browser offers to save it and never remembers it as text.
  input.form.addEventListener("submit", function () { show(false); });
  button.hidden = false;
});
