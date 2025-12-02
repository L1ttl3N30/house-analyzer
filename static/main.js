// Minimal JS: fade out flash messages after a few seconds.
window.addEventListener("load", function () {
  var flashes = document.querySelectorAll(".flash");
  if (!flashes.length) {
    return;
  }
  setTimeout(function () {
    flashes.forEach(function (el) {
      el.classList.add("fade-out");
    });
  }, 3000);
});
