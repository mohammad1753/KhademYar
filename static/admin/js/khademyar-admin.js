
(function () {
  "use strict";

  function csrfToken() {
    const input = document.querySelector('input[name="csrfmiddlewaretoken"]');
    if (input) return input.value;
    const match = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : "";
  }

  function postStatus(button) {
    const status = button.dataset.status;
    const url = button.dataset.url;
    if (!url || !status) return;

    let reason = "";
    if (status === "rejected") {
      const reasonInput = document.getElementById("ky-rejection-reason");
      if (reasonInput) {
        reason = reasonInput.value.trim();
      } else {
        const enteredReason = window.prompt("دلیل رد درخواست (اختیاری):", "");
        if (enteredReason === null) return;
        reason = enteredReason.trim();
      }
      if (!window.confirm("از رد این درخواست مطمئن هستید؟")) return;
    } else if (!window.confirm(status === "accepted" ? "این درخواست تأیید شود؟" : "وضعیت درخواست به «در حال بررسی» تغییر کند؟")) {
      return;
    }

    const form = document.createElement("form");
    form.method = "post";
    form.action = url;
    form.hidden = true;

    const fields = {
      csrfmiddlewaretoken: csrfToken(),
      status: status,
      rejection_reason: reason
    };
    Object.entries(fields).forEach(([name, value]) => {
      const input = document.createElement("input");
      input.type = "hidden";
      input.name = name;
      input.value = value;
      form.appendChild(input);
    });
    document.body.appendChild(form);
    form.submit();
  }

  document.addEventListener("click", function (event) {
    const button = event.target.closest(".ky-row-action");
    if (!button) return;
    event.preventDefault();
    postStatus(button);
  });
})();
