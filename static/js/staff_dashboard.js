(function () {
  "use strict";

  const { escapeHtml, apiRequest, showAlert } = window.PicRx;

  async function loadDashboard() {
    try {
      const data = await apiRequest("/api/staff/dashboard");
      const c = data.counts || {};
      document.getElementById("stat-patients").textContent = c.total_patients ?? 0;
      document.getElementById("stat-doctors").textContent = c.active_doctors ?? 0;
      document.getElementById("stat-missed").textContent = c.missed_today ?? 0;

      const listEl = document.getElementById("dash-recent-uploads");
      const uploads = data.recent_uploads || [];
      if (uploads.length === 0) {
        listEl.innerHTML = `<p style="color:var(--muted); margin:0;">No prescriptions uploaded yet.</p>`;
        return;
      }

      listEl.innerHTML = `
        <div style="overflow-x:auto;">
          <table class="status-table">
            <thead>
              <tr>
                <th>Rx</th>
                <th>Patient</th>
                <th>Doctor</th>
                <th>Status</th>
                <th>Uploaded</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              ${uploads
                .map((rx) => {
                  const pat = rx.patient || {};
                  const doc = rx.doctor || {};
                  const badgeCls = rx.status === "published" ? "badge-published" : "badge-unclear";
                  return `
                  <tr>
                    <td><strong>#${rx.id}</strong></td>
                    <td>${escapeHtml(pat.name || "Patient")} <span style="color:var(--muted);">(${escapeHtml(pat.phone || "")})</span></td>
                    <td>${escapeHtml(doc.name || "Unassigned")}</td>
                    <td><span class="badge ${badgeCls}">${escapeHtml(rx.status)}</span></td>
                    <td>${escapeHtml((rx.created_at || "").slice(0, 16))}</td>
                    <td style="text-align:right;">
                      <a href="/staff/patients/${pat.id || rx.patient_id}" class="btn btn-outline" style="min-height:38px; padding:6px 12px;">Open Record</a>
                    </td>
                  </tr>`;
                })
                .join("")}
            </tbody>
          </table>
        </div>`;
    } catch (err) {
      showAlert(document.getElementById("dash-alert"), err.message, "danger");
    }
  }

  loadDashboard();
})();
