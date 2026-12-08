/*
 * confirm.js - Asks for confirmation before a form is submitted.
 *
 * Add data-confirm="Your question?" to any <form>. The browser shows the
 * question, and the form is sent only if the user clicks OK.
 * This replaces inline onsubmit handlers, which the Content Security Policy blocks.
 */
document.addEventListener("submit", function (event) {
  const message = event.target.getAttribute("data-confirm");
  if (message && !window.confirm(message)) {
    event.preventDefault();
  }
});
