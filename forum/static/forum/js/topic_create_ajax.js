console.log("Topic AJAX: فایل بارگذاری شد");

document.addEventListener("DOMContentLoaded", function () {

    const form = document.getElementById("topic-create-form");
    if (!form) return;

    const button = form.querySelector('button[type="submit"]');
    if (!button) return;

    // پیام بالای دکمه‌ها که بعد از ۳ ثانیه پنهان می‌شود
    const message = document.createElement("span");
    message.className = "topic-inline-message";
    message.setAttribute("role", "status");
    message.setAttribute("aria-live", "polite");
    message.hidden = true;
    const actions = form.querySelector(".topic-create-actions");
    actions.before(message);

    let messageTimer;

    function showMessage(text, type) {
        clearTimeout(messageTimer);
        message.textContent = text;
        message.dataset.type = type;
        message.hidden = false;
        messageTimer = setTimeout(function () {
            message.hidden = true;
        }, 3000);
    }

    form.addEventListener("submit", async function (event) {

        event.preventDefault();

        if (form.dataset.submitting === "true") return;

        const submitText = button.querySelector(".submit-text");
        const originalLabel = submitText
            ? submitText.textContent
            : button.textContent;

        form.querySelectorAll(".ajax-field-errors").forEach(element => {
            element.replaceChildren();
        });

        clearTimeout(messageTimer);
        message.hidden = true;

        // بررسی فیلدهای الزامی پیش از ارسال
        const required = [
            ["category", "لطفاً دسته‌بندی را انتخاب کنید."],
            ["title", "لطفاً عنوان موضوع را وارد کنید."]
        ];
        const missing = [];

        required.forEach(([name, text]) => {
            const field = form.elements[name];
            const empty = !field.value.trim();

            field.classList.toggle("is-invalid", empty);

            if (empty) {
                missing.push(field);
                const error = document.createElement("div");
                error.textContent = text;
                form.querySelector(`[data-error-for="${name}"]`).appendChild(error);
            }
        });

        if (missing.length) {
            showMessage(
                missing.length === required.length
                    ? "لطفاً دسته‌بندی و عنوان موضوع را مشخص کنید."
                    : form.querySelector(`[data-error-for="${missing[0].name}"]`).textContent,
                "error"
            );
            missing[0].focus();
            return;
        }

        // حداقل یکی از کد یا توضیحات لازم است
        const code = form.elements.code;
        const content = form.elements.content;

        if (!code.value.trim() && !content.value.trim()) {
            code.classList.add("is-invalid");
            content.classList.add("is-invalid");
            showMessage("لطفاً کد نمونه یا توضیحات سؤال را بنویسید.", "error");
            content.focus();
            return;
        }

        form.dataset.submitting = "true";
        button.disabled = true;

        if (submitText) {
            submitText.textContent = "در حال ثبت موضوع...";
        } else {
            button.textContent = "در حال ثبت موضوع...";
        }

        try {

            const response = await fetch(form.action || window.location.href, {
                method: "POST",
                body: new FormData(form),
                headers: {
                    "X-Requested-With": "XMLHttpRequest",
                    "Accept": "application/json"
                },
                credentials: "same-origin"
            });

            const contentType = response.headers.get("content-type") || "";

            if (!contentType.includes("application/json")) {
                throw new Error("پاسخ سرور JSON نیست.");
            }

            const data = await response.json();

            if (!response.ok || !data.success) {

                let hasFieldErrors = false;

                if (data.errors) {
                    Object.entries(data.errors).forEach(([field, errors]) => {

                        const errorContainer = form.querySelector(
                            `[data-error-for="${field}"]`
                        );

                        if (!errorContainer) return;

                        hasFieldErrors = true;

                        (Array.isArray(errors) ? errors : [errors]).forEach(error => {
                            const errorElement = document.createElement("div");
                            errorElement.textContent = error;
                            errorContainer.appendChild(errorElement);
                        });

                    });
                }

                showMessage(
                    data.message || (hasFieldErrors
                        ? "لطفاً خطاهای فرم را برطرف کنید."
                        : "ثبت موضوع انجام نشد. لطفاً دوباره تلاش کنید."),
                    "error"
                );

                return;
            }

            form.reset();
            showMessage(data.message || "موضوع شما ثبت شد.", "success");

        } catch (error) {

            console.error("Topic AJAX Error:", error);

            showMessage(
                "در ارتباط با سرور مشکلی رخ داد. لطفاً دوباره تلاش کنید.",
                "error"
            );

        } finally {

            form.dataset.submitting = "false";
            button.disabled = false;

            if (submitText) {
                submitText.textContent = originalLabel;
            } else {
                button.textContent = originalLabel;
            }

        }

    });

    // با پر کردن فیلد، خطای آن پاک می‌شود
    form.addEventListener("input", function (event) {
        const field = event.target;

        // با نوشتن در یکی از این دو، خطای هر دو پاک می‌شود
        if ((field.name === "code" || field.name === "content") && field.value.trim()) {
            form.elements.code.classList.remove("is-invalid");
            form.elements.content.classList.remove("is-invalid");
            return;
        }
        if (!field.classList.contains("is-invalid") || !field.value.trim()) return;

        field.classList.remove("is-invalid");
        form.querySelector(`[data-error-for="${field.name}"]`).replaceChildren();
    });

    // درج چهار فاصله با Tab در فیلد کد
    document.addEventListener("keydown", function (event) {

        const element = event.target;

        if (!(element instanceof HTMLTextAreaElement)) return;
        if (!element.matches("textarea.code-input")) return;
        if (event.key !== "Tab") return;

        event.preventDefault();

        element.setRangeText(
            "    ",
            element.selectionStart,
            element.selectionEnd,
            "end"
        );

    });

});