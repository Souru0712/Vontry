// One less and one more beside a typed quantity (forms.quantity_field): never below zero, and
// words that are not a number are left for the person to put right.
document.querySelectorAll(".qty .step").forEach(function (button) {
  const input = button.parentElement.querySelector("input");
  button.addEventListener("click", function () {
    const now = Number(input.value.trim() || 0);
    if (!Number.isFinite(now)) { input.focus(); return; }
    // Rounded only to drop what adding leaves behind (2.35 + 1), past the four places kept.
    input.value = String(Math.max(0, Math.round((now + Number(button.dataset.step)) * 1e6) / 1e6));
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });
  button.hidden = false;
});
