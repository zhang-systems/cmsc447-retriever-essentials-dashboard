
let currentPreviewId = null;

const fileInput = document.getElementById("csvFile");
const previewButton = document.getElementById("previewUploadBtn");
const confirmButton = document.getElementById("confirmUploadBtn");
const message = document.getElementById("uploadMessage");
const summary = document.getElementById("uploadSummary");

function showMessage(text, isError = false) {
  message.textContent = text;
  message.style.color = isError ? "#b42318" : "#176b3a";
}

previewButton.addEventListener("click", async () => {
  const file = fileInput.files[0];

  if (!file) {
    showMessage("Please select a CSV file first.", true);
    return;
  }

  if (!file.name.toLowerCase().endsWith(".csv")) {
    showMessage("Please select a .csv file.", true);
    return;
  }

  const formData = new FormData();
  formData.append("file", file);

  previewButton.disabled = true;
  confirmButton.disabled = true;
  summary.hidden = true;
  currentPreviewId = null;
  showMessage("Validating CSV file...");

  try {
    const response = await fetch("/api/upload/preview", {
      method: "POST",
      body: formData,
      credentials: "same-origin"
    });

    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.message || "CSV validation failed.");
    }

    currentPreviewId = result.preview_id;

    document.getElementById("totalRows").textContent =
      result.total_rows;
    document.getElementById("validRows").textContent =
      result.valid_rows;
    document.getElementById("duplicateRows").textContent =
      result.duplicate_rows;
    document.getElementById("errorRows").textContent =
      result.error_rows;

    const table = document.getElementById("uploadPreviewTable");
    const thead = table.querySelector("thead");
    const tbody = table.querySelector("tbody");

    thead.replaceChildren();
    tbody.replaceChildren();

    const headers = result.headers || [];

    const headerRow = document.createElement("tr");

    [...headers, "Validation"].forEach(header => {
      const th = document.createElement("th");
      th.textContent = header;
      headerRow.appendChild(th);
    });

    thead.appendChild(headerRow);

    (result.preview || []).forEach(row => {
      const tr = document.createElement("tr");

      headers.forEach(header => {
        const td = document.createElement("td");
        td.textContent = String(row.data?.[header] ?? "");
        tr.appendChild(td);
      });

      const statusCell = document.createElement("td");
      statusCell.textContent = row.message || row.status || "";
      tr.appendChild(statusCell);

      tbody.appendChild(tr);
    });

    summary.hidden = false;

    const canImport =
      result.valid_rows > 0 &&
      result.error_rows === 0 &&
      Boolean(currentPreviewId);

    confirmButton.disabled = !canImport;

    showMessage(
      canImport
        ? "Preview ready. Review the data before confirming."
        : "Review the validation results. Import is disabled if errors remain."
    );
  } catch (error) {
    showMessage(error.message || "Could not validate the file.", true);
  } finally {
    previewButton.disabled = false;
  }
});

confirmButton.addEventListener("click", async () => {
  if (!currentPreviewId) {
    showMessage("Please validate the file again.", true);
    return;
  }

  confirmButton.disabled = true;
  showMessage("Importing records...");

  try {
    const response = await fetch("/api/upload/confirm", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      credentials: "same-origin",
      body: JSON.stringify({
        preview_id: currentPreviewId
      })
    });

    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.message || "Import failed.");
    }

    showMessage(result.message || "Import completed successfully.");
    currentPreviewId = null;
    fileInput.value = "";
    confirmButton.disabled = true;
  } catch (error) {
    showMessage(error.message || "Could not complete the import.", true);
    confirmButton.disabled = false;
  }
});
