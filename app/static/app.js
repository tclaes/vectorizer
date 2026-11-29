const form = document.getElementById("form");
const fileInput = document.getElementById("file");
const drop = document.getElementById("drop");
const sizeSelect = document.getElementById("size");
const customFields = document.getElementById("custom");
const widthInput = document.getElementById("width");
const heightInput = document.getElementById("height");
const tolerance = document.getElementById("tolerance");
const vectorColors = document.getElementById("vectorColors");
const includeCmyk = document.getElementById("includeCmyk");
const submitButton = document.getElementById("submit");
const errorBox = document.getElementById("error");
const results = document.getElementById("results");
const pdfDownload = document.getElementById("pdfDownload");

function showError(message) {
  errorBox.textContent = message;
  errorBox.hidden = false;
  results.hidden = true;
}

function updateFileName() {
  const file = fileInput.files[0];
  drop.textContent = file ? `Selected: ${file.name}` : "Or drop an image here";
}

function sizeCm() {
  const preset = sizeSelect.value;
  if (preset === "source") return ["30", "30"];
  if (preset === "30x30") return ["30", "30"];
  if (preset === "a4") return ["21", "29.7"];
  if (preset === "a3") return ["29.7", "42"];
  return [widthInput.value, heightInput.value];
}

fileInput.addEventListener("change", updateFileName);

for (const event of ["dragenter", "dragover"]) {
  drop.addEventListener(event, (e) => {
    e.preventDefault();
    drop.classList.add("active");
  });
}
for (const event of ["dragleave", "drop"]) {
  drop.addEventListener(event, (e) => {
    e.preventDefault();
    drop.classList.remove("active");
  });
}
drop.addEventListener("drop", (e) => {
  fileInput.files = e.dataTransfer.files;
  updateFileName();
});

sizeSelect.addEventListener("change", () => {
  customFields.hidden = sizeSelect.value !== "custom";
});

tolerance.addEventListener("input", () => {
  document.getElementById("toleranceValue").value = tolerance.value;
});
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  errorBox.hidden = true;
  results.hidden = true;

  if (!fileInput.files.length) {
    showError("Choose an image first.");
    return;
  }

  const [widthCm, heightCm] = sizeCm();
  const body = new FormData();
  body.append("file", fileInput.files[0]);
  body.append("width_cm", widthCm);
  body.append("height_cm", heightCm);
  body.append("tolerance", tolerance.value);
  body.append("max_colors", vectorColors.value);
  body.append("use_source_size", sizeSelect.value === "source" ? "true" : "false");
  body.append("include_cmyk", includeCmyk.checked ? "true" : "false");

  submitButton.disabled = true;
  submitButton.textContent = "Working…";
  try {
    const response = await fetch("/api/vectorize", { method: "POST", body });
    const payload = await response.json();
    if (!response.ok) {
      const detail = payload.detail;
      throw new Error(typeof detail === "string" ? detail : "Could not vectorize this image.");
    }

    document.getElementById("svgPreview").src = payload.svg_url;
    document.getElementById("pngPreview").src = payload.png_url;
    document.getElementById("svgDownload").href = payload.svg_url;
    document.getElementById("pngDownload").href = payload.png_url;
    pdfDownload.href = payload.pdf_url || "#";
    pdfDownload.hidden = !payload.pdf_url;
    document.getElementById("metadata").textContent =
      `${payload.width_px} × ${payload.height_px} px at 300 DPI · ${payload.path_count} SVG paths`;
    results.hidden = false;
  } catch (error) {
    showError(error.message);
  } finally {
    submitButton.disabled = false;
    submitButton.textContent = "Vectorize";
  }
});
