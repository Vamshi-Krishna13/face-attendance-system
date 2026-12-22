const PHOTOS = 20;
const form = document.querySelector("#form");
const rows = document.querySelector("#rows");

async function loadPeople() {
  const people = await api("/api/people");
  rows.replaceChildren();
  for (const person of people) {
    const row = addRow(rows, [person.student_id, person.name, person.samples]);
    const button = document.createElement("button");
    button.textContent = "Delete";
    button.addEventListener("click", async () => {
      if (!confirm(`Delete ${person.name}, their photos and attendance?`)) return;
      await api(`/api/people/${person.id}`, { method: "DELETE" });
      loadPeople();
    });
    row.insertCell().append(button);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = form.querySelector("button");
  button.disabled = true;
  let person;
  try {
    await startCamera();
    const { student_id, name } = Object.fromEntries(new FormData(form));
    person = await api("/api/people", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ student_id, name }),
    });
    let saved = 0;
    for (let attempt = 0; attempt < PHOTOS * 4 && saved < PHOTOS; attempt++) {
      try {
        saved = (await api(`/api/people/${person.id}/samples`, { method: "POST", body: await takePhoto() })).samples;
        statusText.textContent = `Photo ${saved} of ${PHOTOS} saved.`;
      } catch (error) {
        statusText.textContent = `${error.message}. Look at the camera.`;
      }
      await wait(250);
    }
    if (saved < PHOTOS) throw new Error("Not enough clear photos. Improve the lighting and try again");
    await api("/api/train", { method: "POST" });
    statusText.textContent = `${name} is registered.`;
    form.reset();
  } catch (error) {
    if (person) await api(`/api/people/${person.id}`, { method: "DELETE" }).catch(() => {});
    statusText.textContent = error.message;
  }
  button.disabled = false;
  loadPeople();
});
loadPeople();
