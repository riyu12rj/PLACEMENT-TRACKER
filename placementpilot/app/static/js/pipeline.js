/*
 * pipeline.js - Kanban drag-and-drop for the application pipeline.
 *
 * Two ways to move a card:
 *   1. Drag it to another column (desktop mouse).
 *   2. Pick a status from the card's "Move to" menu (touch screens and keyboards).
 * Both save through the same endpoint, POST /pipeline/<id>/move.
 */
(function () {
  const board = document.getElementById("kanban");
  if (!board) {
    return; // Not on the pipeline page
  }

  const tokenMeta = document.querySelector('meta[name="csrf-token"]');
  const token = tokenMeta ? tokenMeta.getAttribute("content") : "";
  const notice = document.getElementById("kanban-status");
  let dragged = null;

  function columns() {
    return Array.from(board.querySelectorAll(".kanban-column"));
  }

  // Find the column that shows a given status (e.g. "Shortlisted" -> Assessment)
  function columnForStatus(status) {
    return columns().find((col) => col.dataset.statuses.split(",").includes(status));
  }

  function say(text, isError) {
    notice.textContent = text;
    notice.className = "small mb-2 " + (isError ? "text-danger" : "text-success");
  }

  // Keep the count badges correct and show "Drop applications here" in empty columns
  function refreshColumns() {
    columns().forEach((col) => {
      const list = col.querySelector(".kanban-list");
      const count = list.querySelectorAll(".kanban-card").length;
      col.querySelector(".column-count").textContent = count;

      let placeholder = list.querySelector(".empty-drop");
      if (count === 0 && !placeholder) {
        placeholder = document.createElement("p");
        placeholder.className = "small text-muted empty-drop mb-0";
        placeholder.textContent = "Drop applications here";
        list.appendChild(placeholder);
      } else if (count > 0 && placeholder) {
        placeholder.remove();
      }
    });
  }

  // Save the status on the server. Throws an error if the server refuses.
  async function saveStatus(appId, status) {
    const response = await fetch(`/pipeline/${appId}/move`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": token,
      },
      body: JSON.stringify({ status: status }),
      credentials: "same-origin",
    });
    if (!response.ok) {
      throw new Error("Could not save the change. Please refresh the page and try again.");
    }
    return response.json();
  }

  // Move the card to the right column after a successful save
  function placeCard(card, status) {
    const col = columnForStatus(status);
    if (!col) {
      return;
    }
    card.dataset.status = status;
    card.querySelector(".move-select").value = status;
    col.querySelector(".kanban-list").appendChild(card);
    refreshColumns();
  }

  async function moveCard(card, status) {
    const previous = card.dataset.status;
    if (previous === status) {
      return;
    }
    try {
      await saveStatus(card.dataset.id, status);
      placeCard(card, status);
      say("Saved: moved to " + status + ".", false);
    } catch (error) {
      // Put the menu back to the old value and show the problem
      card.querySelector(".move-select").value = previous;
      say(error.message, true);
    }
  }

  // ---- Drag and drop ----
  board.addEventListener("dragstart", (event) => {
    const card = event.target.closest(".kanban-card");
    if (!card) {
      return;
    }
    dragged = card;
    card.classList.add("dragging");
    event.dataTransfer.effectAllowed = "move";
    event.dataTransfer.setData("text/plain", card.dataset.id);
  });

  board.addEventListener("dragend", () => {
    if (dragged) {
      dragged.classList.remove("dragging");
    }
    dragged = null;
    columns().forEach((col) => col.classList.remove("drop-target"));
  });

  columns().forEach((col) => {
    col.addEventListener("dragover", (event) => {
      if (!dragged) {
        return;
      }
      event.preventDefault(); // Required so the browser allows dropping here
      col.classList.add("drop-target");
    });

    col.addEventListener("dragleave", (event) => {
      if (!col.contains(event.relatedTarget)) {
        col.classList.remove("drop-target");
      }
    });

    col.addEventListener("drop", (event) => {
      event.preventDefault();
      col.classList.remove("drop-target");
      if (!dragged) {
        return;
      }
      const card = dragged;
      dragged = null;

      // Dropping onto a column that already shows this status does nothing
      if (col.dataset.statuses.split(",").includes(card.dataset.status)) {
        return;
      }
      moveCard(card, col.dataset.target);
    });
  });

  // ---- "Move to" menu (touch and keyboard fallback) ----
  board.addEventListener("change", (event) => {
    const select = event.target.closest(".move-select");
    if (!select) {
      return;
    }
    const card = select.closest(".kanban-card");
    moveCard(card, select.value);
  });

  refreshColumns();
})();
