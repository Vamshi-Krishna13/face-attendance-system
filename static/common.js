const video = document.querySelector("#video");
const statusText = document.querySelector("#status");
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function api(url, options) {
  const response = await fetch(url, options);
  const body = response.status === 204 ? null : await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.error || "Something went wrong");
  return body;
}

async function startCamera() {
  if (video.srcObject) return;
  video.srcObject = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } });
  await video.play();
}

async function takePhoto() {
  const canvas = document.createElement("canvas");
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  canvas.getContext("2d").drawImage(video, 0, 0);
  const image = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.9));
  const form = new FormData();
  form.append("image", image, "frame.jpg");
  return form;
}

function addRow(table, values) {
  const row = table.insertRow();
  for (const value of values) row.insertCell().textContent = value;
  return row;
}
