const API = "http://localhost:8000";
let currentUser = null;
let currentTicket = null;

function getCookie(name) {
  const m = document.cookie.match("(^|;)\\s*" + name + "\\s*=\\s*([^;]+)");
  return m ? decodeURIComponent(m.pop()) : "";
}

async function api(path, opts = {}) {
  const headers = opts.headers || {};
  if (opts.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (["POST", "PATCH", "PUT", "DELETE"].includes(opts.method || "GET")) {
    headers["X-CSRFToken"] = getCookie("csrftoken");
  }
  const res = await fetch(API + path, {
    credentials: "include",
    ...opts,
    headers,
  });
  let data = null;
  const text = await res.text();
  if (text) {
    try { data = JSON.parse(text); } catch { data = text; }
  }
  return { ok: res.ok, status: res.status, data };
}

function showError(elId, msg) {
  const el = document.getElementById(elId);
  if (el) el.textContent = msg || "";
}

function clearErrors() {
  document.querySelectorAll(".error").forEach((e) => (e.textContent = ""));
}

function setAuthUI() {
  const info = document.getElementById("user-info");
  const loginBtn = document.getElementById("login-btn");
  const logoutBtn = document.getElementById("logout-btn");
  const newBtn = document.getElementById("new-ticket-btn");

  if (currentUser) {
    info.textContent = `${currentUser.username} (${currentUser.role})`;
    loginBtn.hidden = true;
    logoutBtn.hidden = false;
    newBtn.hidden = false;
  } else {
    info.textContent = "Не вошли";
    loginBtn.hidden = false;
    logoutBtn.hidden = true;
    newBtn.hidden = true;
    document.getElementById("create-form").hidden = true;
  }
}

async function loadTickets() {
  clearErrors();
  const { ok, status, data } = await api("/api/tickets");
  const list = document.getElementById("tickets-list");
  list.innerHTML = "";

  if (!ok) {
    showError("global-error", `Не удалось загрузить (${status})`);
    return;
  }
  if (!Array.isArray(data) || data.length === 0) {
    const li = document.createElement("li");
    li.textContent = "Пока нет обращений. Создайте первое!";
    list.appendChild(li);
    return;
  }

  data.forEach((t) => {
    const li = document.createElement("li");

    const subject = document.createElement("span");
    subject.className = "ticket-subject";
    subject.textContent = t.subject;
    li.appendChild(subject);

    const status = document.createElement("span");
    status.className = "ticket-status" + (t.status === "closed" ? " closed" : "");
    status.textContent = t.status === "open" ? "Открыт" : "Закрыт";
    li.appendChild(status);

    const openBtn = document.createElement("button");
    openBtn.className = "secondary";
    openBtn.textContent = "Открыть";
    openBtn.onclick = () => openDetail(t.id);
    li.appendChild(openBtn);

    if (currentUser) {
      const delBtn = document.createElement("button");
      delBtn.className = "danger";
      delBtn.textContent = "Удалить";
      delBtn.onclick = () => deleteTicket(t.id);
      li.appendChild(delBtn);
    }

    list.appendChild(li);
  });
}

async function deleteTicket(id) {
  if (!confirm("Удалить обращение?")) return;
  clearErrors();
  const { ok, status } = await api(`/api/tickets/${id}`, { method: "DELETE" });
  if (ok) {
    loadTickets();
  } else if (status === 403) {
    showError("global-error", "Нельзя удалить чужое обращение");
  } else if (status === 404) {
    showError("global-error", "Обращение не найдено");
  } else if (status === 401) {
    showError("global-error", "Войдите, чтобы удалять");
  } else {
    showError("global-error", `Ошибка удаления (${status})`);
  }
}

async function openDetail(id) {
  clearErrors();
  const { ok, status, data } = await api(`/api/tickets/${id}`);
  if (!ok) {
    showError("global-error", status === 404 ? "Обращение не найдено" : `Ошибка (${status})`);
    return;
  }
  currentTicket = data;

  document.getElementById("tickets-section").hidden = true;
  document.getElementById("detail-section").hidden = false;

  document.getElementById("detail-title").textContent = data.subject;
  document.getElementById("detail-desc").textContent = data.description || "—";
  document.getElementById("detail-status").textContent =
    data.status === "open" ? "Статус: открыт" : "Статус: закрыт";

  const editForm = document.getElementById("edit-form");
  const replyForm = document.getElementById("reply-form");
  if (currentUser) {
    editForm.hidden = false;
    editForm.subject.value = data.subject;
    editForm.description.value = data.description || "";
    editForm.status.value = data.status;
    replyForm.hidden = false;
  } else {
    editForm.hidden = true;
    replyForm.hidden = true;
  }

  loadReplies(id);
}

async function loadReplies(ticketId) {
  const list = document.getElementById("replies-list");
  list.innerHTML = "";
  const { ok, status, data } = await api(`/api/tickets/${ticketId}/replies`);
  if (!ok) {
    const li = document.createElement("li");
    li.textContent = `Не удалось загрузить ответы (${status})`;
    list.appendChild(li);
    return;
  }
  if (!data.length) {
    const li = document.createElement("li");
    li.textContent = "Ответов пока нет";
    list.appendChild(li);
    return;
  }
  data.forEach((r) => {
    const li = document.createElement("li");
    const author = document.createElement("strong");
    author.textContent = r.author + ": ";
    const text = document.createElement("span");
    text.textContent = r.text;
    li.appendChild(author);
    li.appendChild(text);
    list.appendChild(li);
  });
}

document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  clearErrors();
  const fd = new FormData(e.target);
  const { ok, status } = await api("/auth/session", {
    method: "POST",
    body: JSON.stringify({
      username: fd.get("username"),
      password: fd.get("password"),
    }),
  });
  if (!ok) {
    showError("login-error", status === 401 ? "Неверный логин или пароль" : `Ошибка (${status})`);
    return;
  }
  await checkMe();
  document.getElementById("login-section").hidden = true;
  loadTickets();
});

document.getElementById("logout-btn").addEventListener("click", async () => {
  await api("/auth/session/logout", { method: "POST" });
  currentUser = null;
  setAuthUI();
  document.getElementById("detail-section").hidden = true;
  document.getElementById("tickets-section").hidden = false;
  loadTickets();
});

document.getElementById("login-btn").addEventListener("click", () => {
  document.getElementById("login-section").hidden = false;
});

document.getElementById("new-ticket-btn").addEventListener("click", () => {
  const form = document.getElementById("create-form");
  form.hidden = !form.hidden;
});

document.getElementById("create-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  clearErrors();
  const fd = new FormData(e.target);
  const body = {
    subject: fd.get("subject"),
    description: fd.get("description") || "",
    status: fd.get("status") || "open",
  };
  const { ok, status, data } = await api("/api/tickets", {
    method: "POST",
    body: JSON.stringify(body),
  });
  if (!ok) {
    if (status === 400 && data && data.error) {
      showError("create-error", `Проверьте поле «${data.field}»: ${data.error}`);
    } else if (status === 401) {
      showError("create-error", "Войдите, чтобы создавать обращения");
    } else {
      showError("create-error", `Ошибка (${status})`);
    }
    return;
  }
  e.target.reset();
  document.getElementById("create-form").hidden = true;
  loadTickets();
});

document.getElementById("edit-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  clearErrors();
  const fd = new FormData(e.target);
  const body = {
    subject: fd.get("subject"),
    description: fd.get("description") || "",
    status: fd.get("status"),
  };
  const { ok, status, data } = await api(`/api/tickets/${currentTicket.id}`, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
  if (!ok) {
    if (status === 400 && data && data.error) {
      showError("edit-error", `Проверьте поле «${data.field}»: ${data.error}`);
    } else if (status === 403) {
      showError("edit-error", "Нельзя изменить чужое обращение");
    } else if (status === 401) {
      showError("edit-error", "Войдите, чтобы редактировать");
    } else {
      showError("edit-error", `Ошибка (${status})`);
    }
    return;
  }
  openDetail(currentTicket.id);
});

document.getElementById("reply-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  clearErrors();
  const fd = new FormData(e.target);
  const { ok, status } = await api(`/api/tickets/${currentTicket.id}/replies`, {
    method: "POST",
    body: JSON.stringify({
      author: fd.get("author"),
      text: fd.get("text"),
    }),
  });
  if (!ok) {
    if (status === 409) {
      showError("reply-error", "Нельзя ответить на закрытое обращение");
    } else if (status === 400) {
      showError("reply-error", "Проверьте поля");
    } else if (status === 401) {
      showError("reply-error", "Войдите, чтобы отвечать");
    } else {
      showError("reply-error", `Ошибка (${status})`);
    }
    return;
  }
  e.target.reset();
  loadReplies(currentTicket.id);
});

document.getElementById("back-btn").addEventListener("click", () => {
  document.getElementById("detail-section").hidden = true;
  document.getElementById("tickets-section").hidden = false;
  loadTickets();
});

document.getElementById("refresh-btn").addEventListener("click", loadTickets);

async function checkMe() {
  const { ok, data } = await api("/auth/session/me");
  if (ok && data && data.authenticated) {
    currentUser = data;
  } else {
    currentUser = null;
  }
  setAuthUI();
}

(async function init() {
  await checkMe();
  await loadTickets();
})();