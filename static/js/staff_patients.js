(function () {
  "use strict";

  const { escapeHtml, apiRequest } = window.PicRx;

  const wrap = document.getElementById("patients-table-wrap");
  const form = document.getElementById("patient-search-form");
  const input = document.getElementById("patient-search-input");

  async function loadPatients(q) {
    try {
      const res = await apiRequest(`/api/staff/patients?q=${encodeURIComponent(q || "")}`);
      const list = res.patients || [];
      if (list.length === 0) {
        wrap.innerHTML = `<p style="color:var(--text-muted); margin:0;">No matching patients found.</p>`;
        return;
      }
      wrap.innerHTML = `
        <div style="overflow-x:auto;">
          <table class="status-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Name</th>
                <th>Phone</th>
                <th>Language</th>
                <th>Usual Doctor</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              ${list
                .map(
                  (p) => `
                <tr>
                  <td>#${p.id}</td>
                  <td><strong>${escapeHtml(p.name)}</strong></td>
                  <td>${escapeHtml(p.phone)}</td>
                  <td>${escapeHtml((p.language || "en").toUpperCase())}</td>
                  <td>
                    ${escapeHtml(p.doctor_name || "Unassigned")}
                    ${
                      p.doctor_name && p.doctor_available === 0
                        ? `<span class="badge badge-danger">Unavailable</span>`
                        : ""
                    }
                  </td>
                  <td><a href="/staff/patients/${p.id}" class="btn btn-primary">Open Record</a></td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>`;
    } catch (err) {
      wrap.innerHTML = `<p style="color:var(--red);">${escapeHtml(err.message)}</p>`;
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    loadPatients(input.value.trim());
  });

  document.getElementById("patient-clear-btn").addEventListener("click", () => {
    input.value = "";
    loadPatients("");
  });

  loadPatients("");
})();
