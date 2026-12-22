const day = document.querySelector("#day");
const rows = document.querySelector("#rows");
const start = document.querySelector("#start");
const now = new Date();
day.value = [now.getFullYear(), now.getMonth() + 1, now.getDate()]
  .map((part) => String(part).padStart(2, "0")).join("-");
let running = false;

async function loadList() {
  document.querySelector("#export").href = `/attendance.csv?day=${day.value}`;
  const list = await api(`/api/attendance?day=${day.value}`);
  rows.replaceChildren();
  list.forEach((p) => addRow(rows, [p.student_id, p.name, p.time]));
}

async function scan() {
  while (running) {
    try {
      const result = await api("/api/recognise", { method: "POST", body: await takePhoto() });
      if (result.status === "unknown") statusText.textContent = "Face not recognised.";
      else if (result.status === "marked") {
        statusText.textContent = `${result.name}: attendance marked.`;
        await loadList();
      } else statusText.textContent = `${result.name}: already marked today.`;
    } catch (error) {
      statusText.textContent = error.message;
    }
    await wait(800);
  }
}

start.addEventListener("click", async () => {
  if (running) {
    running = false;
    start.textContent = "Start";
    return;
  }
  try {
    await startCamera();
    running = true;
    start.textContent = "Stop";
    scan();
  } catch {
    statusText.textContent = "Could not open the camera. Check the browser permission.";
  }
});
day.addEventListener("change", loadList);
loadList();
