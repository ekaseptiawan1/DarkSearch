const form = document.querySelector("#search-form");
const input = document.querySelector("#query");
const statusText = document.querySelector("#status");
const results = document.querySelector("#results");
const clearButton = document.querySelector("#clear-button");
const surpriseButton = document.querySelector("#surprise-button");

input.addEventListener("input", () => {
  clearButton.hidden = input.value.length === 0;
});

clearButton.addEventListener("click", () => {
  input.value = "";
  clearButton.hidden = true;
  input.focus();
  results.replaceChildren();
  statusText.textContent = "Masukkan kata kunci untuk mulai mencari.";
});

surpriseButton.addEventListener("click", () => {
  input.value = "teknologi";
  clearButton.hidden = false;
  input.focus();
  statusText.textContent = 'Kata kunci contoh: "teknologi". Tekan DarkSearch untuk mencari.';
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const query = input.value.trim();
  results.replaceChildren();

  if (!query) {
    statusText.textContent = "Masukkan kata kunci pencarian terlebih dahulu.";
    input.focus();
    return;
  }

  statusText.textContent = "Menghubungkan ke layanan pencarian...";
  try {
    const response = await fetch(`/api/search?q=${encodeURIComponent(query)}`, {
      headers: { Accept: "application/json" }
    });
    if (!response.ok) throw new Error("Search API belum tersedia.");
    const data = await response.json();
    const items = Array.isArray(data.results) ? data.results : [];

    if (!items.length) {
      statusText.textContent = `Tidak ada hasil untuk "${query}".`;
      return;
    }

    statusText.textContent = `Hasil pencarian untuk "${query}"`;
    for (const item of items) {
      const article = document.createElement("article");
      article.className = "result-item";
      const heading = document.createElement("h2");
      const link = document.createElement("a");
      link.textContent = item.title || "Tanpa judul";
      if (typeof item.url === "string" && /^https?:\/\//i.test(item.url)) {
        link.href = item.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
      }
      heading.append(link);
      const description = document.createElement("p");
      description.textContent = item.snippet || "";
      article.append(heading, description);
      results.append(article);
    }
  } catch {
    statusText.textContent = "Tampilan siap. Backend mesin pencari belum dipasang; hasil akan muncul setelah Search API dan indeks pencarian dihubungkan.";
    const note = document.createElement("p");
    note.className = "empty-state";
    note.textContent = "DarkSearch saat ini adalah antarmuka website. Tahap berikutnya adalah membangun crawler yang mematuhi aturan situs, indeks, dan API pencarian sendiri.";
    results.append(note);
  }
});
