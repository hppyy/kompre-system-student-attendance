/* Interaksi halaman kelas dan siswa.
 *
 * Form dan tombol mengirim ke REST API lalu memuat ulang halaman, sehingga
 * seluruh validasi tetap berada di satu tempat: service di server.
 */

(function () {
  "use strict";

  const flash = document.getElementById("flash");

  function showMessage(message, kind) {
    if (!flash) return;
    flash.textContent = message;
    flash.className = "flash " + (kind === "ok" ? "is-ok" : "is-error");
    flash.hidden = false;
    flash.setAttribute("role", kind === "ok" ? "status" : "alert");
    flash.scrollIntoView({ block: "center", behavior: "smooth" });
  }

  function confirmAction(action, subject) {
    const dialog = document.getElementById("action-dialog");
    const labels = { delete: "Hapus", deactivate: "Nonaktifkan", activate: "Aktifkan" };
    const descriptions = {
      delete: "Penghapusan permanen hanya diperbolehkan tanpa riwayat absensi. Data yang dihapus tidak dapat dikembalikan.",
      deactivate: "Data dan riwayat tetap tersimpan. Data nonaktif tidak digunakan dalam roster aktif.",
      activate: "Data kembali aktif. Siswa hanya dapat diaktifkan jika kelasnya aktif."
    };
    dialog.className = "action-dialog action-" + action;
    document.getElementById("action-title").textContent = labels[action] + " " + subject + "?";
    document.getElementById("action-description").textContent = descriptions[action];
    if (action === "delete" && subject === "kelas") {
      document.getElementById("action-description").textContent = "Kelas dengan siswa aktif tidak dapat dihapus. Kelas yang memiliki riwayat absensi akan dinonaktifkan untuk menjaga riwayat; kelas tanpa referensi akan dihapus permanen.";
    }
    document.getElementById("action-confirm").textContent = labels[action];
    dialog.returnValue = "cancel";
    return new Promise(function (resolve) {
      dialog.addEventListener("close", function () {
        resolve(dialog.returnValue === "confirm");
      }, { once: true });
      dialog.showModal();
    });
  }

  function reloadWithMessage(message) {
    sessionStorage.setItem("attendance-message", message);
    window.location.reload();
  }

  const savedMessage = sessionStorage.getItem("attendance-message");
  if (savedMessage) {
    sessionStorage.removeItem("attendance-message");
    showMessage(savedMessage, "ok");
  }

  function errorMessage(payload) {
    if (payload && payload.error) {
      const fields = payload.error.fields || {};
      const details = Object.values(fields).join(" ");
      return details ? payload.error.message + " " + details : payload.error.message;
    }
    return "Terjadi kesalahan saat menghubungi server.";
  }

  async function callApi(method, path, body) {
    const options = { method: method, headers: { "Accept": "application/json" } };

    if (body !== undefined) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }

    const response = await fetch(path, options);
    const payload = await response.json().catch(function () { return null; });

    if (!response.ok) {
      throw new Error("HTTP " + response.status + " — " + errorMessage(payload));
    }

    return payload;
  }

  function formValues(form) {
    const data = {};
    new FormData(form).forEach(function (value, key) {
      data[key] = value === "" ? null : value;
    });
    return data;
  }

  function handle(work) {
    return function (event) {
      if (event) event.preventDefault();
      work().catch(function (error) {
        showMessage(error.message, "error");
      });
    };
  }

  const classForm = document.getElementById("class-form");
  if (classForm) {
    classForm.addEventListener("submit", handle(async function () {
      const data = formValues(classForm);
      await callApi("POST", "/api/classes", { class_name: data.class_name });
      classForm.reset();
      reloadWithMessage("Kelas berhasil ditambahkan. Form siap untuk kelas berikutnya.");
    }));
  }

  const studentForm = document.getElementById("student-form");
  if (studentForm) {
    studentForm.addEventListener("submit", handle(async function () {
      const data = formValues(studentForm);
      await callApi("POST", "/api/students", {
        nis: data.nis,
        full_name: data.full_name,
        gender: data.gender,
        class_id: data.class_id
      });
      studentForm.reset();
      reloadWithMessage("Siswa berhasil ditambahkan. Form siap untuk siswa berikutnya.");
    }));
  }

  document.querySelectorAll("[data-toggle-class]").forEach(function (button) {
    button.addEventListener("click", handle(async function () {
      const id = button.getAttribute("data-toggle-class");
      const isActive = button.getAttribute("data-active") === "true";
      if (!await confirmAction(isActive ? "deactivate" : "activate", "kelas")) return;
      await callApi("PUT", "/api/classes/" + id, { is_active: !isActive });
      reloadWithMessage(isActive ? "Kelas dinonaktifkan." : "Kelas diaktifkan.");
    }));
  });

  document.querySelectorAll("[data-delete-class]").forEach(function (button) {
    button.addEventListener("click", handle(async function () {
      const id = button.getAttribute("data-delete-class");
      if (!await confirmAction("delete", "kelas")) return;
      const result = await callApi("DELETE", "/api/classes/" + id);
      reloadWithMessage(result.deactivated ? "Kelas dinonaktifkan karena memiliki riwayat absensi; data tidak dihapus." : "Kelas dihapus.");
      return result;
    }));
  });

  document.querySelectorAll("[data-delete-student]").forEach(function (button) {
    button.addEventListener("click", handle(async function () {
      const id = button.getAttribute("data-delete-student");
      if (!await confirmAction("delete", "siswa")) return;
      await callApi("DELETE", "/api/students/" + id);
      reloadWithMessage("Siswa berhasil dihapus permanen.");
    }));
  });

  document.querySelectorAll("[data-toggle-student]").forEach(function (button) {
    button.addEventListener("click", handle(async function () {
      const active = button.getAttribute("data-active") === "true";
      if (!await confirmAction(active ? "deactivate" : "activate", "siswa")) return;
      await callApi("PUT", "/api/students/" + button.getAttribute("data-toggle-student"), { is_active: !active });
      reloadWithMessage(active ? "Siswa dinonaktifkan. Riwayat tetap tersimpan; centang Tampilkan nonaktif untuk melihatnya." : "Siswa diaktifkan kembali.");
    }));
  });

  const attendanceForm = document.getElementById("attendance-form");
  if (attendanceForm) {
    attendanceForm.addEventListener("submit", handle(async function () {
      const classId = attendanceForm.getAttribute("data-class-id");
      const attendanceDate = attendanceForm.getAttribute("data-date");
      const entries = [];

      attendanceForm
        .querySelectorAll("[data-student]")
        .forEach(function (input) {
          if (!input.checked) return;

          const studentId = input.getAttribute("data-student");
          const notesField = attendanceForm.querySelector(
            '[data-notes="' + studentId + '"]'
          );

          entries.push({
            student_id: Number(studentId),
            status: input.value,
            notes: notesField && notesField.value !== "" ? notesField.value : null
          });
        });

      if (entries.length === 0) {
        showMessage("Pilih status untuk minimal satu siswa.", "error");
        return;
      }

      const result = await callApi("POST", "/api/attendance/bulk", {
        class_id: Number(classId),
        attendance_date: attendanceDate,
        entries: entries
      });

      sessionStorage.setItem("attendance-message",
        "Tersimpan: " + result.saved + " (baru " + result.created +
        ", diperbarui " + result.updated + "). Pilih kelas dan tanggal untuk entri berikutnya."
      );
      window.location.assign(window.location.pathname);
    }));
  }

  const printButton = document.getElementById("print-report");
  if (printButton) {
    printButton.addEventListener("click", function () {
      window.print();
    });
  }
})();
