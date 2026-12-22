const main = document.querySelector("main");
const nav = document.querySelector("nav");
const message = document.querySelector("#message");
let token = sessionStorage.getItem("token");

const inr = (n) => "₹" + n.toLocaleString("en-IN");
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

async function request(url, body, method = body ? "POST" : "GET") {
  const res = await fetch(url, {
    method,
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: body && JSON.stringify(body),
  });
  if (res.ok) return res;
  if (res.status === 401 && url !== "/login") logout();
  const { detail } = await res.json();
  throw new Error(Array.isArray(detail)
    ? detail.map((d) => `${d.loc.at(-1)}: ${d.msg}`).join(", ")
    : detail);
}
const api = async (...args) => (await request(...args)).json();

const table = (heads, rows) => rows.length
  ? `<div class="scroll"><table><tr>${heads.map((h) => `<th>${h}</th>`).join("")}</tr>${rows.join("")}</table></div>`
  : "<p>Nothing here yet.</p>";
const row = (cells, cls = "") => `<tr class="${cls}">${cells.map((c) => `<td>${c}</td>`).join("")}</tr>`;

const run = (task) => {
  message.textContent = "";
  return task().catch((error) => (message.textContent = error.message));
};

function onSubmit(handler) {
  const form = main.querySelector("form");
  form.onsubmit = (event) => {
    event.preventDefault();
    run(() => handler(Object.fromEntries(new FormData(form))));
  };
}

function logout() {
  sessionStorage.removeItem("token");
  token = null;
  views.login();
}

const views = {
  login() {
    nav.hidden = true;
    main.innerHTML = `<h2>Staff log in</h2><form>
      <input name="username" placeholder="Username" required>
      <input name="password" type="password" placeholder="Password" required>
      <button>Log in</button></form>`;
    onSubmit(async (data) => {
      token = (await api("/login", data)).token;
      sessionStorage.setItem("token", token);
      await views.dashboard();
    });
  },

  async dashboard() {
    nav.hidden = false;
    const [members, loans] = await Promise.all([api("/api/members"), api("/api/loans")]);
    const total = loans.reduce((sum, l) => sum + l.outstanding, 0);
    main.innerHTML = `<h2>Dashboard</h2>
      <div class="stats">
        <div>Members<strong>${members.length}</strong></div>
        <div>Active loans<strong>${loans.filter((l) => l.status === "Active").length}</strong></div>
        <div>Total outstanding<strong>${inr(total)}</strong></div>
      </div>`;
  },

  async members() {
    const members = await api("/api/members");
    main.innerHTML = `<h2>Members</h2><form>
      <input name="name" placeholder="Name" required>
      <input name="emp_id" placeholder="Member ID" required>
      <input name="salary" type="number" min="1" placeholder="Monthly salary" required>
      <button>Add member</button></form>` +
      table(["Member ID", "Name", "Monthly salary"],
        members.map((m) => row([esc(m.emp_id), esc(m.name), inr(m.salary)])));
    onSubmit(async (data) => {
      await api("/api/members", { ...data, salary: Number(data.salary) });
      await views.members();
    });
  },

  async loans() {
    const [members, loans] = await Promise.all([api("/api/members"), api("/api/loans")]);
    const options = members.map((m) => `<option value="${m.id}">${esc(m.name)} (${esc(m.emp_id)})</option>`);
    main.innerHTML = `<h2>Loans</h2><form>
      <select name="member_id" required><option value="">Choose member</option>${options.join("")}</select>
      <input name="principal" type="number" min="1" placeholder="Principal" required>
      <input name="months" type="number" min="1" max="360" placeholder="Tenure in months" required>
      <button>Create loan</button></form>` +
      table(["Member", "Principal", "Tenure", "Outstanding", "Status", ""],
        loans.map((l) => row([esc(l.member_name), inr(l.principal), l.months, inr(l.outstanding),
          l.status, `<button data-loan="${l.id}">View schedule</button>`])));
    onSubmit(async (data) => {
      const loan = await api("/api/loans", {
        member_id: Number(data.member_id), principal: Number(data.principal), months: Number(data.months),
      });
      await views.detail(loan.id);
    });
  },

  async detail(id) {
    const loan = await api(`/api/loans/${id}`);
    main.innerHTML = `<h2>Loan for ${esc(loan.member_name)}</h2>
      <p>Outstanding principal: <strong>${inr(loan.outstanding)}</strong> (${loan.status})</p>
      ${loan.status === "Active" ? `<button data-pay="${loan.id}">Mark next EMI paid</button>` : ""}` +
      table(["No.", "Due date", "EMI", "Principal", "Interest", "Balance", "Paid"],
        loan.schedule.map((e) => row([e.number, e.due_date, inr(e.emi), inr(e.principal),
          inr(e.interest), inr(e.balance), e.paid ? "Yes" : "No"], e.paid ? "paid" : "")));
  },

  async report() {
    const rows = await api("/api/report");
    main.innerHTML = `<h2>Member-wise outstanding</h2><button id="export">Export to CSV</button>` +
      table(["Member ID", "Name", "Outstanding"],
        rows.map((r) => row([esc(r.emp_id), esc(r.name), inr(r.outstanding)])));
  },
};

async function downloadCsv() {
  const blob = await (await request("/api/report.csv")).blob();
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "outstanding.csv";
  link.click();
  URL.revokeObjectURL(link.href);
}

document.addEventListener("click", ({ target }) => {
  const { view, loan, pay } = target.dataset;
  if (view) {
    nav.querySelectorAll("button").forEach((b) => b.removeAttribute("aria-current"));
    target.setAttribute("aria-current", "page");
  }
  if (target.id === "logout") logout();
  else if (target.id === "export") run(downloadCsv);
  else if (view) run(() => views[view]());
  else if (loan) run(() => views.detail(loan));
  else if (pay) run(async () => {
    target.disabled = true;
    await api(`/api/loans/${pay}/pay`, null, "POST");
    await views.detail(pay);
  });
});

run(async () => (token ? views.dashboard() : views.login()));
