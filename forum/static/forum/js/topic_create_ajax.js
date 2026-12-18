
console.log("Topic AJAX: فایل بارگذاری شد");

document.addEventListener("DOMContentLoaded", function () {

    const form = document.getElementById("topic-create-form");
    if (!form) return;

    const button = form.querySelector('button[type="submit"]');
    const resultBox = document.getElementById("topic-create-result");
    const generalError = form.querySelector(".ajax-general-error");

    if (!button || !resultBox) return;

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

        if (generalError) {
            generalError.textContent = "";
            generalError.hidden = true;
        }

        resultBox.replaceChildren();
        resultBox.hidden = true;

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

                if (generalError) {
                    if (data.message) {
                        generalError.textContent = data.message;
                        generalError.hidden = false;
                    } else if (!hasFieldErrors) {
                        generalError.textContent =
                            "ثبت موضوع انجام نشد. لطفاً دوباره تلاش کنید.";
                        generalError.hidden = false;
                    }
                }

                return;
            }

            if (!data.topic_url) {
                throw new Error("آدرس موضوع در پاسخ سرور وجود ندارد.");
            }

            // ساختار پیام موفقیت
            const icon = document.createElement("div");
            icon.className = "topic-success-icon";
            icon.textContent = "✓";

            const heading = document.createElement("h4");
            heading.textContent = "موضوع شما با موفقیت ثبت شد.";

            const description = document.createElement("p");
            description.textContent = data.message ||
                "سؤال شما ثبت شد و پس از تأیید مدیر در انجمن نمایش داده می‌شود.";

            const link = document.createElement("a");
            link.href = data.topic_url;
            link.className = "topic-success-link";
            link.textContent = "مشاهده موضوع";

            resultBox.replaceChildren(icon, heading, description, link);

            resultBox.hidden = false;
            resultBox.style.removeProperty("display");

            form.hidden = true;

            const header = document.querySelector(".topic-create-header");
            if (header) {
                header.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });
            }

        } catch (error) {

            console.error("Topic AJAX Error:", error);

            if (generalError) {
                generalError.textContent =
                    "در ارتباط با سرور مشکلی رخ داد. لطفاً دوباره تلاش کنید.";
                generalError.hidden = false;
            }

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
