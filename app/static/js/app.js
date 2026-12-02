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
      throw new Error(errorMessage(payload));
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
      window.location.reload();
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
      window.location.reload();
    }));
  }

  document.querySelectorAll("[data-toggle-class]").forEach(function (button) {
    button.addEventListener("click", handle(async function () {
      const id = button.getAttribute("data-toggle-class");
      const isActive = button.getAttribute("data-active") === "true";
      await callApi("PUT", "/api/classes/" + id, { is_active: !isActive });
      window.location.reload();
    }));
  });

  document.querySelectorAll("[data-delete-class]").forEach(function (button) {
    button.addEventListener("click", handle(async function () {
      const id = button.getAttribute("data-delete-class");
      if (!window.confirm("Hapus atau nonaktifkan kelas ini?")) return;
      const result = await callApi("DELETE", "/api/classes/" + id);
      window.location.reload();
      return result;
    }));
  });

  document.querySelectorAll("[data-delete-student]").forEach(function (button) {
    button.addEventListener("click", handle(async function () {
      const id = button.getAttribute("data-delete-student");
      if (!window.confirm("Hapus atau nonaktifkan siswa ini?")) return;
      await callApi("DELETE", "/api/students/" + id);
      window.location.reload();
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

      showMessage(
        "Tersimpan: " + result.saved + " (baru " + result.created +
        ", diperbarui " + result.updated + ").",
        "ok"
      );
      window.setTimeout(function () { window.location.reload(); }, 900);
    }));
  }

  const printButton = document.getElementById("print-report");
  if (printButton) {
    printButton.addEventListener("click", function () {
      window.print();
    });
  }
})();
