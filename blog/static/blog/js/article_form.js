/* ارسال فرم مقاله بدون رفرش صفحه */
(function () {
    const form = document.querySelector(".article-editor form");
    if (!form) return;

    const button = form.querySelector(".editor-submit");
    const message = document.createElement("div");
    message.className = "editor-inline-message";
    message.setAttribute("role", "status");
    message.hidden = true;
    button.before(message);

    // پیام خطاها از سرور می‌آید، نه از حباب مرورگر
    form.noValidate = true;
    let timer;

    function showMessage(text, type) {
        clearTimeout(timer);
        message.textContent = text;
        message.dataset.type = type;
        message.hidden = false;
        timer = setTimeout(() => { message.hidden = true; }, 3000);
    }

    function clearErrors() {
        form.querySelectorAll(".errorlist, .editor-alert").forEach(item => item.remove());
        form.querySelectorAll(".is-invalid").forEach(item => item.classList.remove("is-invalid"));
    }

    // با اصلاح هر فیلد، خطای همان فیلد پاک می‌شود
    form.addEventListener("input", function (event) {
        const box = event.target.closest(".editor-field");
        if (!box) return;
        event.target.classList.remove("is-invalid");
        box.querySelectorAll(".errorlist").forEach(item => item.remove());
    });

    form.addEventListener("submit", async function (event) {
        event.preventDefault();
        if (button.disabled) return;

        clearErrors();
        message.hidden = true;
        button.disabled = true;

        try {
            const response = await fetch(window.location.href, {
                method: "POST",
                body: new FormData(form),
                credentials: "same-origin"
            });

            if (response.status === 413) {
                showMessage("حجم فایل بیش از حد مجاز است.", "error");
                return;
            }
            if (!response.ok) throw new Error(response.status);

            const page = new DOMParser().parseFromString(await response.text(), "text/html");

            if (response.redirected) {
                const alerts = page.querySelectorAll('div.alert[role="alert"]');
                const alert = alerts[alerts.length - 1];

                // اگر پیامی نباشد (مثلاً نشست تمام شده)، ارسال موفق نبوده است
                if (!alert) throw new Error("no message");

                const failed = alert.classList.contains("alert-danger");
                showMessage(alert.textContent.trim(), failed ? "error" : "success");

                // فرم مقاله‌ی جدید خالی می‌شود؛ در ویرایش متن باقی می‌ماند
                if (!failed && window.location.pathname.endsWith("/write/")) {
                    form.reset();
                    form.querySelector('[name="excerpt"]').dispatchEvent(new Event("input", { bubbles: true }));
                    document.getElementById("cover-preview").hidden = true;
                }
                return;
            }

            // خطاهای اعتبارسنجی را کنار فیلدها قرار می‌دهیم
            let first = null;

            page.querySelectorAll(".article-editor .editor-field").forEach(serverBox => {
                const errors = serverBox.querySelector(".errorlist");
                const control = serverBox.querySelector("[name]");
                if (!errors || !control) return;

                const field = form.elements[control.getAttribute("name")];
                field.closest(".editor-field").appendChild(errors);
                field.classList.add("is-invalid");
                first = first || field;
            });

            // خطای کلی (مثل نداشتن نام) مقدم است
            const general = page.querySelector(".article-editor .errorlist.nonfield");

            showMessage(
                general ? general.textContent.trim() : "لطفاً خطاهای فرم را برطرف کنید.",
                "error"
            );
            if (first) first.focus();
        } catch (error) {
            showMessage("ارسال انجام نشد. لطفاً دوباره تلاش کنید.", "error");
        } finally {
            button.disabled = false;
        }
    });
})();
