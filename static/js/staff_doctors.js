(function () {
  "use strict";

  const { escapeHtml, apiRequest, showAlert, hideAlert } = window.PicRx;

  const alertEl = document.getElementById("doctors-alert");
  const toastStack = document.getElementById("toast-stack");
  const createForm = document.getElementById("staff-create-form");
  const settingsForm = document.getElementById("hospital-settings-form");
  const hospNameInput = document.getElementById("set-hospital-name");
  const pharmPhoneInput = document.getElementById("set-pharmacy-phone");
  const listWrap = document.getElementById("staff-list-wrap");
  const logWrap = document.getElementById("access-log-wrap");

  // Edit Modal elements
  const editModal = document.getElementById("edit-staff-modal");
  const editForm = document.getElementById("staff-edit-form");
  const modalErrEl = document.getElementById("modal-edit-error");
  const mId = document.getElementById("m-staff-id");
  const mUsername = document.getElementById("m-username");
  const mPassword = document.getElementById("m-password");
  const mName = document.getElementById("m-name");
  const mRole = document.getElementById("m-role");
  const mSpecialty = document.getElementById("m-specialty");
  const mPhone = document.getElementById("m-phone");
  const mClinic = document.getElementById("m-clinic");
  const mAvailable = document.getElementById("m-available");

  function showToast(message, type) {
    if (!toastStack) return;
    const item = document.createElement("div");
    item.className = `toast-item toast-${type || "info"}`;
    item.textContent = message;
    toastStack.appendChild(item);
    setTimeout(() => item.remove(), 3500);
  }

  function openEditModal(item) {
    hideAlert(modalErrEl);
    mId.value = item.id;
    mUsername.value = item.username || "";
    mPassword.value = "";
    mName.value = item.name || "";
    mRole.value = item.role || "doctor";
    mSpecialty.value = item.specialty || "";
    mPhone.value = item.phone || "";
    mClinic.value = item.clinic || "";
    mAvailable.value = item.available ? "1" : "0";
    editModal.classList.remove("hidden");
  }

  function closeEditModal() {
    editModal.classList.add("hidden");
    hideAlert(modalErrEl);
  }

  document.getElementById("close-edit-modal-btn").addEventListener("click", closeEditModal);
  document.getElementById("cancel-edit-modal-btn").addEventListener("click", closeEditModal);
  editModal.addEventListener("click", (e) => {
    if (e.target === editModal) closeEditModal();
  });

  async function loadAll() {
    try {
      const data = await apiRequest("/api/staff/doctors");
      const staffList = data.staff || [];
      const settings = data.settings || {};
      const logs = data.access_log || [];

      hospNameInput.value = settings.hospital_name || "";
      pharmPhoneInput.value = settings.pharmacy_phone || "";

      listWrap.innerHTML = `
        <div style="overflow-x:auto;">
          <table class="status-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Username</th>
                <th>Role</th>
                <th>Specialty / Clinic</th>
                <th>Phone</th>
                <th>Availability</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              ${staffList
                .map(
                  (s) => `
                <tr>
                  <td><strong>${escapeHtml(s.name)}</strong></td>
                  <td>${escapeHtml(s.username)}</td>
                  <td><span class="badge badge-info">${escapeHtml(s.role)}</span></td>
                  <td>${escapeHtml(s.specialty || "-")} / ${escapeHtml(s.clinic || "-")}</td>
                  <td>${escapeHtml(s.phone || "-")}</td>
                  <td>
                    <button type="button" class="btn ${s.available ? "btn-success" : "btn-danger"} btn-toggle-avail" data-id="${s.id}" data-avail="${s.available ? 1 : 0}">
                      ${s.available ? "Available" : "Unavailable"}
                    </button>
                  </td>
                  <td style="display:flex; gap:8px;">
                    <button type="button" class="btn btn-outline btn-edit-staff" data-id="${s.id}">Edit</button>
                    <button type="button" class="btn btn-danger btn-del-staff" data-id="${s.id}" data-name="${escapeHtml(s.name)}">Delete</button>
                  </td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>`;

      listWrap.querySelectorAll(".btn-toggle-avail").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const nextAvail = btn.dataset.avail !== "1";
          try {
            await apiRequest(`/api/staff/${btn.dataset.id}`, {
              method: "PUT",
              body: { available: nextAvail },
            });
            showToast(`Availability updated to ${nextAvail ? "Available" : "Unavailable"}.`, "success");
            loadAll();
          } catch (err) {
            showToast(err.message, "danger");
          }
        });
      });

      listWrap.querySelectorAll(".btn-edit-staff").forEach((btn) => {
        btn.addEventListener("click", () => {
          const item = staffList.find((x) => x.id === Number(btn.dataset.id));
          if (item) openEditModal(item);
        });
      });

      listWrap.querySelectorAll(".btn-del-staff").forEach((btn) => {
        btn.addEventListener("click", async () => {
          hideAlert(alertEl);
          const targetName = btn.dataset.name || "this staff member";
          if (!window.confirm(`Are you sure you want to delete ${targetName}?`)) {
            return;
          }
          try {
            await apiRequest(`/api/staff/${btn.dataset.id}`, { method: "DELETE" });
            showToast("Staff account deleted.", "info");
            loadAll();
          } catch (err) {
            showAlert(alertEl, err.message, "danger");
            showToast(err.message, "danger");
          }
        });
      });

      if (logs.length === 0) {
        logWrap.innerHTML = `<p style="color:var(--text-muted); margin:0;">No cross-doctor cover accesses logged yet.</p>`;
      } else {
        logWrap.innerHTML = `
          <div style="overflow-x:auto;">
            <table class="status-table">
              <thead>
                <tr>
                  <th>Time</th>
                  <th>Viewing Doctor</th>
                  <th>Patient</th>
                  <th>Usual Doctor</th>
                  <th>Reason</th>
                </tr>
              </thead>
              <tbody>
                ${logs
                  .map(
                    (l) => `
                  <tr>
                    <td>${escapeHtml(l.accessed_at)}</td>
                    <td><strong>${escapeHtml(l.staff_name)}</strong></td>
                    <td>${escapeHtml(l.patient_name)} (${escapeHtml(l.patient_phone)})</td>
                    <td>${escapeHtml(l.usual_doctor_name || "-")}</td>
                    <td><span class="badge badge-pending">${escapeHtml(l.reason)}</span></td>
                  </tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>`;
      }
    } catch (err) {
      showAlert(alertEl, err.message, "danger");
    }
  }

  createForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAlert(alertEl);
    try {
      await apiRequest("/api/staff/doctors", {
        method: "POST",
        body: {
          username: document.getElementById("s-username").value.trim(),
          password: document.getElementById("s-password").value,
          name: document.getElementById("s-name").value.trim(),
          role: document.getElementById("s-role").value,
          specialty: document.getElementById("s-specialty").value.trim(),
          phone: document.getElementById("s-phone").value.trim(),
          clinic: document.getElementById("s-clinic").value.trim(),
          available: document.getElementById("s-available").value === "1",
        },
      });
      createForm.reset();
      showToast("Staff account created.", "success");
      loadAll();
    } catch (err) {
      showAlert(alertEl, err.message, "danger");
      showToast(err.message, "danger");
    }
  });

  editForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAlert(modalErrEl);
    const id = mId.value;
    try {
      await apiRequest(`/api/staff/${id}`, {
        method: "PUT",
        body: {
          username: mUsername.value.trim(),
          password: mPassword.value,
          name: mName.value.trim(),
          role: mRole.value,
          specialty: mSpecialty.value.trim(),
          phone: mPhone.value.trim(),
          clinic: mClinic.value.trim(),
          available: mAvailable.value === "1",
        },
      });
      closeEditModal();
      showToast("Staff details updated.", "success");
      loadAll();
    } catch (err) {
      showAlert(modalErrEl, err.message, "danger");
      showToast(err.message, "danger");
    }
  });

  settingsForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAlert(alertEl);
    try {
      await apiRequest("/api/staff/settings", {
        method: "PUT",
        body: {
          hospital_name: hospNameInput.value.trim(),
          pharmacy_phone: pharmPhoneInput.value.trim(),
        },
      });
      showToast("Hospital pharmacy phone & settings saved.", "success");
      showAlert(alertEl, "Hospital settings saved.", "success");
    } catch (err) {
      showAlert(alertEl, err.message, "danger");
      showToast(err.message, "danger");
    }
  });

  loadAll();
})();
