/*
 * countdown.js - Shows the time left until each upcoming interview.
 *
 * Any element with data-countdown="YYYY-MM-DDTHH:MM" gets its text replaced
 * with something like "2 days 4 hrs 15 mins". It refreshes every 30 seconds.
 * The time is read in the viewer's local time zone, which is when the
 * interview was entered.
 */
(function () {
  const items = document.querySelectorAll("[data-countdown]");
  if (items.length === 0) {
    return;
  }

  function plural(value, word) {
    return value + " " + word + (value === 1 ? "" : "s");
  }

  function describe(msLeft) {
    if (msLeft <= 0) {
      return "Starting now or already passed";
    }
    const totalMinutes = Math.floor(msLeft / 60000);
    const days = Math.floor(totalMinutes / 1440);
    const hours = Math.floor((totalMinutes % 1440) / 60);
    const minutes = totalMinutes % 60;

    if (days > 0) {
      return plural(days, "day") + " " + plural(hours, "hr");
    }
    if (hours > 0) {
      return plural(hours, "hr") + " " + plural(minutes, "min");
    }
    return plural(minutes, "min") + " left";
  }

  function tick() {
    items.forEach((el) => {
      const target = new Date(el.dataset.countdown);
      if (isNaN(target.getTime())) {
        el.textContent = "Time not set";
        return;
      }
      el.textContent = describe(target.getTime() - Date.now());
    });
  }

  tick();
  setInterval(tick, 30000);
})();
