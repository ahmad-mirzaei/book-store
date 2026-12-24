/* بروزرسانی و حذف در سبد خرید بدون رفرش صفحه */
(function () {
    let timer;

    function showMessage(text, type) {
        const page = document.querySelector(".cart-page");
        let box = page.querySelector(".cart-inline-message");

        if (!box) {
            box = document.createElement("div");
            box.className = "cart-inline-message";
            box.setAttribute("role", "status");

            // بالای خلاصه‌ی خرید؛ اگر سبد خالی باشد بالای صفحه
            const summary = page.querySelector(".cart-summary");
            if (summary) summary.before(box);
            else page.prepend(box);
        }

        box.textContent = text;
        box.dataset.type = type;

        clearTimeout(timer);
        timer = setTimeout(() => box.remove(), 3000);
    }

    document.addEventListener("submit", async function (event) {
        const form = event.target;

        if (!form.closest(".cart-page")) return;

        event.preventDefault();

        const page = document.querySelector(".cart-page");
        if (page.dataset.sending) return;

        const removing = form.querySelector(".cart-remove-btn") !== null;
        page.dataset.sending = "true";
        page.setAttribute("aria-busy", "true");

        try {
            const response = await fetch(form.getAttribute("action"), {
                method: "POST",
                body: new FormData(form),
                credentials: "same-origin"
            });

            if (!response.ok) throw new Error(response.status);

            const doc = new DOMParser().parseFromString(await response.text(), "text/html");
            const newPage = doc.querySelector(".cart-page");
            if (!newPage) throw new Error("unexpected page");

            const alerts = doc.querySelectorAll('div.alert[role="alert"]');
            const alert = alerts[alerts.length - 1];

            page.innerHTML = newPage.innerHTML;

            // شمارنده‌ی سبد در هدر
            const count = document.querySelector(".cart-count");
            const newCount = doc.querySelector(".cart-count");
            if (count && newCount) count.textContent = newCount.textContent;

            if (alert) {
                const failed = alert.classList.contains("alert-danger");
                showMessage(alert.textContent.trim(), failed ? "error" : "success");
            } else if (removing) {
                showMessage("کتاب از سبد خرید حذف شد.", "success");
            }
        } catch (error) {
            showMessage("انجام نشد. لطفاً دوباره تلاش کنید.", "error");
        } finally {
            delete page.dataset.sending;
            page.removeAttribute("aria-busy");
        }
    });
})();