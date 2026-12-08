"use strict";
const form = document.getElementById("brief-form");
const output = document.getElementById("brief-output");
form.addEventListener("submit", event => {
  event.preventDefault();
  const project = form.elements.project.value.trim();
  const goal = form.elements.goal.value.trim();
  if (!project || !goal) {
    document.getElementById("form-status").textContent = "Enter a project name and a goal.";
    return;
  }
  const contact = form.elements.contact.value.trim();
  output.value = ["PROJECT BRIEF — DRAFT", "Project: " + project,
    "Type: " + form.elements.kind.value, "Goal: " + goal,
    "Preferred contact: " + (contact || "Not supplied"),
    "Open questions: scope, accessibility, data handling, delivery, support and budget.",
    "No request was sent. No price, delivery date or purchase has been agreed."].join("\n");
  document.getElementById("result").hidden = false;
  document.getElementById("form-status").textContent = "Draft created locally. Review it before sharing.";
  document.getElementById("copy-status").textContent = "";
});
document.getElementById("copy-brief").addEventListener("click", async () => {
  const status = document.getElementById("copy-status");
  try {
    if (!navigator.clipboard) throw new Error("Clipboard unavailable");
    await navigator.clipboard.writeText(output.value);
    status.textContent = "Copied. Share only with your chosen recipient.";
  } catch (_) {
    output.focus(); output.select();
    status.textContent = "Select the brief above and copy it using your keyboard or device menu.";
  }
});
