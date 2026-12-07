const API_URL = "http://127.0.0.1:8001";
let isRegister = false;

const authCard = document.getElementById("authCard");
const tasksSection = document.getElementById("tasksSection");
const authForm = document.getElementById("authForm");
const authTitle = document.getElementById("authTitle");
const submitAuthBtn = document.getElementById("submitAuthBtn");
const toggleModeBtn = document.getElementById("toggleModeBtn");
const logoutBtn = document.getElementById("logoutBtn");
const authMsg = document.getElementById("authMsg");
const taskForm = document.getElementById("taskForm");
const taskList = document.getElementById("taskList");

const getToken = () => localStorage.getItem("token");
const setToken = (t) => localStorage.setItem("token", t);
const clearToken = () => localStorage.removeItem("token");

function syncUI() {
  const loggedIn = Boolean(getToken());
  authCard.classList.toggle("hidden", loggedIn);
  tasksSection.classList.toggle("hidden", !loggedIn);
  logoutBtn.classList.toggle("hidden", !loggedIn);
  if (loggedIn) loadTasks();
}

toggleModeBtn.addEventListener("click", () => {
  isRegister = !isRegister;
  authTitle.textContent = isRegister ? "Crear cuenta" : "Iniciar sesión";
  submitAuthBtn.textContent = isRegister ? "Registrarme" : "Entrar";
  toggleModeBtn.textContent = isRegister ? "Ya tengo cuenta" : "Crear cuenta";
  authMsg.textContent = "";
});

authForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  authMsg.textContent = "";
  const email = document.getElementById("email").value;
  const password = document.getElementById("password").value;
  const endpoint = isRegister ? "/auth/register" : "/auth/login";

  const res = await fetch(`${API_URL}${endpoint}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password })
  });
  const data = await res.json();

  if (!res.ok) {
    authMsg.textContent = data.detail || "Error en la operación";
    return;
  }

  if (isRegister) {
    isRegister = false;
    authTitle.textContent = "Iniciar sesión";
    submitAuthBtn.textContent = "Entrar";
    toggleModeBtn.textContent = "Crear cuenta";
    authMsg.style.color = "#4ade80";
    authMsg.textContent = "Cuenta creada. Ahora inicia sesión.";
  } else {
    setToken(data.access_token);
    syncUI();
  }
});

logoutBtn.addEventListener("click", () => {
  clearToken();
  syncUI();
});

async function loadTasks() {
  const res = await fetch(`${API_URL}/tasks`, {
    headers: { Authorization: `Bearer ${getToken()}` }
  });
  if (res.status === 401) {
    clearToken();
    syncUI();
    return;
  }
  const tasks = await res.json();
  taskList.innerHTML = "";
  tasks.forEach((t) => {
    const li = document.createElement("li");
    li.className = `task-item ${t.completed ? "done" : ""}`;
    li.innerHTML = `
      <div>
        <span class="task-title">${escapeHTML(t.title)}</span>
        <span class="task-desc">${escapeHTML(t.description || "")}</span>
      </div>
      <div class="task-actions">
        <button class="btn secondary" onclick="toggleTask(${t.id}, ${!t.completed})">
          ${t.completed ? "Reabrir" : "Completar"}
        </button>
        <button class="btn danger" onclick="deleteTask(${t.id})">Eliminar</button>
      </div>
    `;
    taskList.appendChild(li);
  });
}

taskForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const title = document.getElementById("taskTitle").value;
  const description = document.getElementById("taskDesc").value;
  await fetch(`${API_URL}/tasks`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${getToken()}`
    },
    body: JSON.stringify({ title, description })
  });
  taskForm.reset();
  loadTasks();
});

window.toggleTask = async (id, completed) => {
  await fetch(`${API_URL}/tasks/${id}`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${getToken()}`
    },
    body: JSON.stringify({ completed })
  });
  loadTasks();
};

window.deleteTask = async (id) => {
  await fetch(`${API_URL}/tasks/${id}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${getToken()}` }
  });
  loadTasks();
};

function escapeHTML(str) {
  return str.replace(/[&<>"']/g, (m) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[m]));
}

syncUI();