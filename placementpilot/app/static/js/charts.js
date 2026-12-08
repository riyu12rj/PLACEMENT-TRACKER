/*
 * charts.js - Draws the Chart.js charts on the dashboard and analytics pages.
 *
 * The server puts the numbers in <script id="chart-data">. This file reads
 * them and draws each chart only if its <canvas> exists on the current page.
 */
(function () {
  const dataElement = document.getElementById("chart-data");
  if (!dataElement || typeof Chart === "undefined") {
    return; // Nothing to draw, or Chart.js did not load
  }

  const data = JSON.parse(dataElement.textContent);

  const PURPLE = "#7c5cff";
  const NAVY = "#1e2a4a";
  const PALETTE = [
    "#7c5cff", "#1e2a4a", "#b9a8ff", "#94a3b8", "#16a34a",
    "#f59e0b", "#dc2626", "#0ea5e9", "#f472b6", "#64748b",
  ];

  function draw(canvasId, config) {
    const canvas = document.getElementById(canvasId);
    if (canvas) {
      new Chart(canvas, config);
    }
  }

  // Applications per month (line chart)
  draw("monthlyChart", {
    type: "line",
    data: {
      labels: data.chart.monthly.labels,
      datasets: [{
        label: "Applications",
        data: data.chart.monthly.values,
        borderColor: PURPLE,
        backgroundColor: "rgba(124, 92, 255, 0.15)",
        fill: true,
        tension: 0.35,
        pointRadius: 3,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
    },
  });

  // Application status distribution (doughnut)
  draw("statusChart", {
    type: "doughnut",
    data: {
      labels: data.chart.status.labels,
      datasets: [{
        data: data.chart.status.values,
        backgroundColor: PALETTE,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { position: "right", labels: { boxWidth: 12 } } },
    },
  });

  // Applications by job category (horizontal bar)
  draw("categoryChart", {
    type: "bar",
    data: {
      labels: data.chart.category.labels,
      datasets: [{
        label: "Applications",
        data: data.chart.category.values,
        backgroundColor: PURPLE,
        borderRadius: 6,
      }],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { x: { beginAtZero: true, ticks: { precision: 0 } } },
    },
  });

  // Interview funnel (column chart)
  draw("funnelChart", {
    type: "bar",
    data: {
      labels: data.chart.funnel.labels,
      datasets: [{
        label: "Count",
        data: data.chart.funnel.values,
        backgroundColor: [NAVY, PURPLE, "#16a34a"],
        borderRadius: 6,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
    },
  });
})();
