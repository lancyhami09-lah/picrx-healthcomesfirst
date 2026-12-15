(function () {
  "use strict";

  const { escapeHtml, apiRequest, showAlert, hideAlert, showToast, formatQuantityNumeral } = window.PicRx;

  const root = document.getElementById("record-root");
  const patientId = root.dataset.patientId;
  const coverBanner = document.getElementById("cover-banner");
  const alertEl = document.getElementById("record-alert");
  const settingsForm = document.getElementById("patient-slot-settings-form");

  // Modal elements
  const modal = document.getElementById("med-edit-modal");
  const modalForm = document.getElementById("med-edit-form");
  const modalErr = document.getElementById("med-modal-error");
  const ongoingChk = document.getElementById("edit-med-ongoing");
  const durationInput = document.getElementById("edit-med-duration");

  let medIndexById = new Map();

  function openEditModal(medId) {
    const m = medIndexById.get(Number(medId));
    if (!m) return;
    hideAlert(modalErr);
    document.getElementById("edit-med-id").value = m.id;
    document.getElementById("edit-med-name").value = m.name || "";
    document.getElementById("edit-med-form").value = m.form || "";
    document.getElementById("edit-med-morning").value = m.morning !== null && m.morning !== undefined ? m.morning : 0;
    document.getElementById("edit-med-afternoon").value = m.afternoon !== null && m.afternoon !== undefined ? m.afternoon : 0;
    document.getElementById("edit-med-night").value = m.night !== null && m.night !== undefined ? m.night : 0;
    document.getElementById("edit-med-food").value = m.food || "none";
    ongoingChk.checked = Boolean(m.ongoing);
    durationInput.value = m.duration_days || "";
    durationInput.disabled = ongoingChk.checked;
    document.getElementById("edit-med-notes").value = m.notes || "";
    modal.classList.remove("hidden");
  }

  function closeEditModal() {
    modal.classList.add("hidden");
  }

  ongoingChk.addEventListener("change", () => {
    durationInput.disabled = ongoingChk.checked;
    if (ongoingChk.checked) durationInput.value = "";
  });
  document.getElementById("med-modal-close").addEventListener("click", closeEditModal);
  document.getElementById("med-modal-cancel").addEventListener("click", closeEditModal);

  function renderMedsList(meds, targetEl, emptyMsg) {
    if (!meds || meds.length === 0) {
      targetEl.innerHTML = `<p style="color:var(--muted); margin:0;">${escapeHtml(emptyMsg)}</p>`;
      return;
    }
    targetEl.innerHTML = meds
      .map(
        (m) => `
      <div style="display:flex; align-items:center; gap:12px; padding:10px; border:1px solid var(--line); border-radius:12px; margin-bottom:10px; flex-wrap:wrap;">
        ${
          m.tablet_photo_path
            ? `<img src="/uploads/${escapeHtml(m.tablet_photo_path)}" alt="" style="width:54px;height:54px;border-radius:10px;object-fit:cover;" />`
            : ""
        }
        <div style="flex:1; min-width:180px;">
          <strong>${escapeHtml(m.name)}</strong> (${escapeHtml(m.form || "")})
          <div style="font-size:0.9rem; color:var(--muted);">
            M: ${escapeHtml(formatQuantityNumeral(m.morning))} |
            A: ${escapeHtml(formatQuantityNumeral(m.afternoon))} |
            N: ${escapeHtml(formatQuantityNumeral(m.night))} |
            Food: ${escapeHtml(m.food || "none")}
          </div>
          <div style="font-size:0.86rem; color:var(--mauve-deep); font-weight:700;">
            ${m.ongoing ? "Ongoing" : `Remaining: ${m.days_remaining ?? 0} day(s) (Ends ${escapeHtml(m.end_date || "-")})`}
            &middot; Dr: ${escapeHtml(m.doctor_name)}
          </div>
        </div>
        <button type="button" class="btn btn-secondary js-edit-med" data-med-id="${m.id}" style="min-height:38px; padding:6px 12px;">Edit</button>
      </div>`
      )
      .join("");
  }

  function renderFoodLogs(logs) {
    const el = document.getElementById("record-food-logs");
    if (!logs || logs.length === 0) {
      el.innerHTML = `<p style="color:var(--muted); margin:0;">No food checks logged yet.</p>`;
      return;
    }
    el.innerHTML = `
      <div style="overflow-x:auto;">
        <table class="status-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Slot</th>
              <th>Answer</th>
              <th>Attempts</th>
              <th>Answered At</th>
            </tr>
          </thead>
          <tbody>
            ${logs
              .map((fl) => {
                const badgeCls =
                  fl.answer === "yes"
                    ? "badge-published"
                    : fl.answer === "missed"
                    ? "badge-danger"
                    : "badge-unclear";
                return `
                <tr>
                  <td>${escapeHtml(fl.log_date)}</td>
                  <td style="text-transform:capitalize;"><strong>${escapeHtml(fl.slot)}</strong></td>
                  <td><span class="badge ${badgeCls}">${escapeHtml(fl.answer || "pending")}</span></td>
                  <td>${escapeHtml(fl.attempts ?? 0)}</td>
                  <td>${escapeHtml(fl.answered_at || "-")}</td>
                </tr>`;
              })
              .join("")}
          </tbody>
        </table>
      </div>`;
  }

  function renderEditLogs(logs) {
    const el = document.getElementById("record-edit-logs");
    if (!logs || logs.length === 0) {
      el.innerHTML = `<p style="color:var(--muted); margin:0;">No manual medicine edits recorded yet.</p>`;
      return;
    }
    el.innerHTML = `
      <div style="overflow-x:auto;">
        <table class="status-table">
          <thead>
            <tr>
              <th>When</th>
              <th>Staff</th>
              <th>Medicine</th>
              <th>Changes</th>
            </tr>
          </thead>
          <tbody>
            ${logs
              .map(
                (l) => `
              <tr>
                <td>${escapeHtml((l.edited_at || "").slice(0, 19))}</td>
                <td><strong>${escapeHtml(l.staff_name)}</strong></td>
                <td>${escapeHtml(l.medicine_name || `Med #${l.medicine_id}`)}</td>
                <td>${escapeHtml(l.changes_summary)}</td>
              </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>`;
  }

  async function loadRecord() {
    try {
      const data = await apiRequest(`/api/staff/patients/${patientId}`);
      const p = data.patient;
      medIndexById = new Map();

      (data.prescriptions || []).forEach((rx) => {
        (rx.medicines || []).forEach((m) => medIndexById.set(Number(m.id), m));
      });

      document.getElementById("record-title").textContent = `${p.name} (ID #${p.id})`;
      document.getElementById("record-subtitle").textContent = `Phone: ${p.phone} | Language: ${(p.language || "en").toUpperCase()}`;

      if (data.cover_banner) {
        coverBanner.textContent = data.cover_banner;
        coverBanner.classList.remove("hidden");
      } else {
        coverBanner.classList.add("hidden");
      }

      document.getElementById("record-profile").innerHTML = `
        <p style="margin:6px 0;"><strong>Name:</strong> ${escapeHtml(p.name)}</p>
        <p style="margin:6px 0;"><strong>Phone:</strong> ${escapeHtml(p.phone)}</p>
        <p style="margin:6px 0;"><strong>Language:</strong> ${escapeHtml((p.language || "en").toUpperCase())}</p>
        <p style="margin:6px 0;"><strong>Assigned Doctor:</strong> ${escapeHtml(p.doctor_name || "Unassigned")}
          ${p.doctor_name ? (p.doctor_available ? `<span class="badge badge-published">Available</span>` : `<span class="badge badge-danger">Unavailable</span>`) : ""}
        </p>
      `;

      document.getElementById("p-set-morning").value = p.morning_time || "07:00";
      document.getElementById("p-set-afternoon").value = p.afternoon_time || "12:00";
      document.getElementById("p-set-night").value = p.night_time || "19:00";
      document.getElementById("p-set-retry").value = p.food_retry_minutes ?? 10;

      document.getElementById("record-adherence").innerHTML = (data.adherence_7_days || [])
        .map(
          (d) => `
        <div class="chart-col">
          <div style="font-weight:800; font-size:0.88rem;">${d.rate}%</div>
          <div class="chart-bar-wrap"><div class="chart-bar-fill" style="height:${d.rate}%;"></div></div>
          <div style="font-size:0.78rem; color:var(--muted); text-align:center;">${escapeHtml(d.label)}<br/>${d.taken}/${d.expected}</div>
        </div>`
        )
        .join("");

      renderFoodLogs(data.food_logs);
      renderMedsList(data.current_medicines, document.getElementById("record-current-meds"), "No active medicines.");
      renderMedsList(data.past_medicines, document.getElementById("record-past-meds"), "No finished medicines.");
      renderEditLogs(data.edit_logs);

      const groupedEl = document.getElementById("record-grouped-rxs");
      const groups = data.grouped_prescriptions || [];
      if (groups.length === 0) {
        groupedEl.innerHTML = `<p style="color:var(--muted); margin:0;">No prescriptions uploaded yet.</p>`;
      } else {
        groupedEl.innerHTML = groups
          .map(
            (g) => `
          <div style="margin-bottom:18px;">
            <h3 style="margin-bottom:8px; color:var(--mauve-deep);">${escapeHtml(g.doctor_name)}</h3>
            ${(g.prescriptions || [])
              .map(
                (rx) => `
              <div style="border:2px solid ${rx.status === "unclear" ? "var(--red)" : "var(--line)"}; background:${rx.status === "unclear" ? "var(--red-soft)" : "#ffffff"}; border-radius:14px; padding:14px; margin-bottom:10px;">
                <div style="display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; margin-bottom:10px;">
                  <div>
                    <strong>Rx #${rx.id}</strong>
                    <span class="badge ${rx.status === "published" ? "badge-published" : "badge-unclear"}">${escapeHtml(rx.status)}</span>
                    <span style="color:var(--muted); font-size:0.9rem;">Uploaded ${escapeHtml((rx.created_at || "").slice(0, 16))}</span>
                  </div>
                  ${rx.ai_note ? `<span style="font-size:0.86rem; color:var(--red-dark); font-weight:700;">${escapeHtml(rx.ai_note)}</span>` : ""}
                </div>
                <div style="display:flex; gap:12px; flex-wrap:wrap; align-items:flex-start;">
                  ${
                    rx.image_path
                      ? `<img src="/uploads/${escapeHtml(rx.image_path)}" alt="Rx image" style="width:120px;height:120px;object-fit:cover;border-radius:10px;border:1px solid var(--line);" />`
                      : ""
                  }
                  ${(rx.tablet_photos || [])
                    .map(
                      (tp) =>
                        `<img src="/uploads/${escapeHtml(tp.image_path)}" alt="Tablet photo" style="width:90px;height:90px;object-fit:cover;border-radius:10px;border:2px solid var(--mauve);" />`
                    )
                    .join("")}
                  <div style="flex:1; min-width:220px; display:flex; flex-direction:column; gap:8px;">
                    ${(rx.medicines || [])
                      .map((m) => {
                        const unc = m.uncertain || [];
                        const uncBadge = unc.length
                          ? `<span class="badge badge-danger" style="margin-left:4px;">Flagged: ${escapeHtml(unc.join(", "))}</span>`
                          : "";
                        return `
                        <div style="display:flex; align-items:center; justify-content:space-between; gap:10px; background:#ffffff; padding:8px 10px; border-radius:10px; border:1px solid ${unc.length ? "var(--red)" : "var(--line)"}; flex-wrap:wrap;">
                          <div>
                            <strong>${escapeHtml(m.name || "Unnamed / Unclear")}</strong> (${escapeHtml(m.form || "-")})
                            &mdash; M:${escapeHtml(m.morning ?? "?")} A:${escapeHtml(m.afternoon ?? "?")} N:${escapeHtml(m.night ?? "?")}
                            &middot; Food: ${escapeHtml(m.food || "none")}
                            &middot; ${m.ongoing ? "Ongoing" : `${escapeHtml(m.duration_days ?? "?")}d`}
                            ${uncBadge}
                          </div>
                          <button type="button" class="btn btn-primary js-edit-med" data-med-id="${m.id}" style="min-height:36px; padding:5px 12px; font-size:0.9rem;">Edit</button>
                        </div>`;
                      })
                      .join("")}
                  </div>
                </div>
              </div>`
              )
              .join("")}
          </div>`
          )
          .join("");
      }

      document.querySelectorAll(".js-edit-med").forEach((btn) => {
        btn.addEventListener("click", () => openEditModal(btn.dataset.medId));
      });

      const visitsEl = document.getElementById("record-visits");
      const visits = data.visits || [];
      if (visits.length === 0) {
        visitsEl.innerHTML = `<p style="color:var(--muted); margin:0;">No recorded visits yet.</p>`;
      } else {
        visitsEl.innerHTML = visits
          .map(
            (v) => `
          <div style="padding:10px 0; border-bottom:1px solid var(--line);">
            <strong>${escapeHtml(v.visit_date)}</strong> &mdash;
            Doctor: ${escapeHtml(v.doctor_name || "Unassigned")} &middot;
            ${escapeHtml(v.notes || "")}
          </div>`
          )
          .join("");
      }
    } catch (err) {
      showAlert(alertEl, err.message, "danger");
    }
  }

  modalForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAlert(modalErr);
    const medId = document.getElementById("edit-med-id").value;
    const isOngoing = ongoingChk.checked;
    const durVal = isOngoing ? null : Number(durationInput.value);

    const payload = {
      name: document.getElementById("edit-med-name").value.trim(),
      form: document.getElementById("edit-med-form").value,
      morning: Number(document.getElementById("edit-med-morning").value),
      afternoon: Number(document.getElementById("edit-med-afternoon").value),
      night: Number(document.getElementById("edit-med-night").value),
      food: document.getElementById("edit-med-food").value,
      duration_days: durVal,
      ongoing: isOngoing,
      notes: document.getElementById("edit-med-notes").value.trim(),
    };

    try {
      const res = await apiRequest(`/api/staff/medicines/${medId}`, {
        method: "PUT",
        body: payload,
      });
      closeEditModal();
      showToast(
        res.auto_published
          ? "Medicine saved and schedule is published to the patient."
          : "Medicine saved (prescription remains unclear until all rows are complete).",
        res.auto_published ? "success" : "info"
      );
      await loadRecord();
    } catch (err) {
      showAlert(modalErr, err.message, "danger");
    }
  });

  settingsForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAlert(alertEl);
    try {
      await apiRequest(`/api/staff/patients/${patientId}/settings`, {
        method: "PUT",
        body: {
          morning_time: document.getElementById("p-set-morning").value,
          afternoon_time: document.getElementById("p-set-afternoon").value,
          night_time: document.getElementById("p-set-night").value,
          food_retry_minutes: Number(document.getElementById("p-set-retry").value),
        },
      });
      showToast("Patient slot times and retry interval saved.", "success");
    } catch (err) {
      showAlert(alertEl, err.message, "danger");
    }
  });

  loadRecord();
})();
