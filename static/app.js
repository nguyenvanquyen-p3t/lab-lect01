// The same formatting rules also exist in server.py. The server stays authoritative.
function validateRegistration(data) {
  const errors = {};
  if (!/^[A-Za-z0-9_]{3,20}$/.test(data.username.trim())) {
    errors.username = "Tên đăng nhập: 3–20 ký tự, chỉ gồm chữ A–Z, a–z, số và _.";
  }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(data.email.trim())) {
    errors.email = "Email cần đúng dạng ten@example.com và không chứa khoảng trắng.";
  }
  const passwordLength = Array.from(data.password).length;
  if (passwordLength < 8 || passwordLength > 128) {
    errors.password = "Mật khẩu cần từ 8 đến 128 ký tự.";
  }
  return errors;
}

const form = document.querySelector("#register-form");
const summary = document.querySelector("#summary");
const results = { server: null, client: null };

function showResult(mode, message, errors, elapsed, requests, state) {
  const card = document.querySelector(`#${mode}-result`);
  card.dataset.state = state;
  card.querySelector(".status").textContent = message;
  card.querySelector(".elapsed").textContent = elapsed === null ? "—" : `${elapsed.toFixed(2)} ms`;
  card.querySelector(".requests").textContent = requests;
  const list = card.querySelector(".errors");
  list.replaceChildren();
  for (const error of Object.values(errors)) {
    const item = document.createElement("li");
    item.textContent = error;
    list.append(item);
  }
}

function updateSummary() {
  const { server, client } = results;
  if (!server || !client || server.key !== client.key) {
    summary.textContent = "Chạy cả hai cách với cùng dữ liệu để tính chênh lệch.";
    return;
  }
  const delta = server.elapsed - client.elapsed;
  if (client.requests === 0) {
    const percent = server.elapsed > 0 ? (delta / server.elapsed) * 100 : 0;
    summary.textContent = `Với cùng dữ liệu sai: client phản hồi nhanh hơn ${delta.toFixed(2)} ms ` +
      `(${percent.toFixed(1)}%), tránh 1 request đăng ký và một lần khứ hồi WAN.`;
  } else {
    summary.textContent = `Với cùng dữ liệu đúng: server ${server.elapsed.toFixed(2)} ms; ` +
      `client + server ${client.elapsed.toFixed(2)} ms; chênh lệch ${delta.toFixed(2)} ms. ` +
      "Cả hai đều gửi 1 request và phải chờ WAN; chênh lệch nhỏ có thể do dao động thời gian chạy.";
  }
}

async function run(mode, data) {
  const start = performance.now();
  const key = JSON.stringify(data);
  results[mode] = null;
  if (mode === "client") {
    const errors = validateRegistration(data);
    if (Object.keys(errors).length > 0) {
      const elapsed = performance.now() - start;
      results.client = { key, elapsed, requests: 0 };
      showResult(mode, "Client phát hiện lỗi ngay; không gửi đến server.", errors, elapsed, 0, "error");
      updateSummary();
      return;
    }
  }

  showResult(mode, "Đã gửi yêu cầu, đang chờ server…", {}, null, 1, "pending");
  try {
    const response = await fetch("/api/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
      signal: AbortSignal.timeout(10000),
    });
    const body = await response.json();
    if (response.status !== 201 && response.status !== 422) {
      throw new Error(body.message || `HTTP ${response.status}`);
    }
    const elapsed = performance.now() - start;
    results[mode] = { key, elapsed, requests: 1 };
    showResult(mode, body.message, body.errors, elapsed, 1, body.ok ? "success" : "error");
  } catch (error) {
    showResult(mode, "Không nhận được kết quả đăng ký.", {
      network: `Kiểm tra server hoặc kết nối mạng. ${error.message}`,
    }, performance.now() - start, 1, "error");
    // A network failure must not be used as a successful validation measurement.
  }
  updateSummary();
}

async function submit(modes) {
  const data = Object.fromEntries(new FormData(form));
  const buttons = document.querySelectorAll("button");
  const inputs = form.querySelectorAll("input");
  buttons.forEach(button => { button.disabled = true; });
  inputs.forEach(input => { input.readOnly = true; });
  summary.textContent = "Đang đo thời gian phản hồi…";
  try {
    // Launch both independently: local errors appear while the server is still waiting.
    await Promise.all(modes.map(mode => run(mode, data)));
  } finally {
    buttons.forEach(button => { button.disabled = false; });
    inputs.forEach(input => { input.readOnly = false; });
  }
}

function fillExample(valid) {
  form.elements.username.value = valid ? "nguyenvanan" : "a!";
  form.elements.email.value = valid ? "an@example.com" : "email-sai";
  form.elements.password.value = valid ? "demo12345" : "123";
  clearResults();
}

function clearResults() {
  results.server = null;
  results.client = null;
  for (const mode of ["server", "client"]) {
    showResult(mode, "Chưa chạy với dữ liệu hiện tại.", {}, null, "—", "idle");
  }
  summary.textContent = "Hai cách dùng chung dữ liệu và cùng một API để so sánh công bằng.";
}

form.addEventListener("submit", event => {
  event.preventDefault();
  submit(["server", "client"]);
});
document.querySelector("#server-only").addEventListener("click", () => submit(["server"]));
document.querySelector("#client-first").addEventListener("click", () => submit(["client"]));
document.querySelector("#invalid-example").addEventListener("click", () => fillExample(false));
document.querySelector("#valid-example").addEventListener("click", () => fillExample(true));
form.addEventListener("input", clearResults);

fetch("/api/config")
  .then(response => {
    if (!response.ok) throw new Error("Không đọc được cấu hình");
    return response.json();
  })
  .then(config => { document.querySelector("#delay").textContent = `${config.delay_ms} ms`; })
  .catch(() => { document.querySelector("#delay").textContent = "không đọc được; kiểm tra server"; });
