
document.addEventListener("DOMContentLoaded", function () {

    const forms = document.querySelectorAll("[data-ajax-form]");

    forms.forEach(function (form) {

        form.addEventListener("submit", async function (event) {

            event.preventDefault();

            // جلوگیری از ارسال چندباره
            if (form.dataset.submitting === "true") {
                return;
            }

            const button = form.querySelector('button[type="submit"]');

            if (!button) return;

            const originalText = button.querySelector(".submit-text");

            const originalLabel = originalText
                ? originalText.textContent
                : button.textContent;

            const generalError = form.querySelector(".ajax-general-error");

            // پاک کردن خطاهای قبلی
            form.querySelectorAll(".ajax-field-errors").forEach(function (element) {
                element.replaceChildren();
            });

            if (generalError) {
                generalError.textContent = "";
                generalError.style.display = "none";
            }

            // وضعیت ارسال
            form.dataset.submitting = "true";
            button.disabled = true;

            if (originalText) {
                originalText.textContent = "در حال ارسال...";
            } else {
                button.textContent = "در حال ارسال...";
            }

            try {

                const response = await fetch(form.action || window.location.href, {
                    method: "POST",
                    body: new FormData(form),
                    headers: {
                        "X-Requested-With": "XMLHttpRequest",
                        "Accept": "application/json"
                    }
                });

                const contentType = response.headers.get("content-type") || "";

                if (!contentType.includes("application/json")) {
                    throw new Error("پاسخ سرور JSON نیست.");
                }

                const data = await response.json();

                // مدیریت خطاهای اعتبارسنجی
                if (!response.ok || !data.success) {

                    let hasFieldErrors = false;

                    if (data.errors) {

                        Object.entries(data.errors).forEach(function ([field, errors]) {

                            const errorContainer = form.querySelector(
                                `[data-error-for="${field}"]`
                            );

                            if (!errorContainer) return;

                            hasFieldErrors = true;

                            const errorList = Array.isArray(errors)
                                ? errors
                                : [errors];

                            errorList.forEach(function (error) {

                                const errorElement = document.createElement("div");

                                errorElement.className =
                                    form.dataset.ajaxForm === "create"
                                        ? "create-error"
                                        : "detail-error";

                                errorElement.textContent =
                                    typeof error === "string"
                                        ? error
                                        : error.message || String(error);

                                errorContainer.appendChild(errorElement);

                            });

                        });

                    }

                    // نمایش پیام عمومی فقط در صورت نبود خطای فیلد
                    if (generalError) {

                        if (!hasFieldErrors) {

                            generalError.textContent =
                                data.message ||
                                "درخواست انجام نشد. لطفاً دوباره تلاش کنید.";

                            generalError.style.display = "block";

                        } else {

                            generalError.textContent = "";
                            generalError.style.display = "none";

                        }

                    }

                    return;
                }

                // ثبت تیکت جدید
                if (form.dataset.ajaxForm === "create") {

                    const resultBox = document.getElementById(
                        "ticket-create-result"
                    );

                    if (!data.ticket_url) {
                        throw new Error("آدرس تیکت در پاسخ سرور وجود ندارد.");
                    }

                    form.hidden = true;

                    if (resultBox) {

                        resultBox.replaceChildren();
                        resultBox.hidden = false;

                        const heading = document.createElement("h3");
                        heading.textContent = "تیکت با موفقیت ثبت شد.";

                        const description = document.createElement("p");
                        description.textContent = data.message || "";

                        const link = document.createElement("a");
                        link.href = data.ticket_url;
                        link.className = "create-submit-btn";
                        link.textContent = "مشاهده تیکت";

                        resultBox.append(heading, description, link);

                    }

                    return;
                }

                // ارسال پاسخ در تیکت
                if (form.dataset.ajaxForm === "reply") {

                    const messageList = document.getElementById(
                        "detail-message-list"
                    );

                    const messageCount = document.getElementById(
                        "detail-message-count"
                    );

                    const statusElement = document.getElementById(
                        "ticket-status"
                    );

                    if (messageList && data.message_html) {

                        const emptyMessage = messageList.querySelector(
                            ".detail-empty"
                        );

                        if (emptyMessage) {
                            emptyMessage.remove();
                        }

                        messageList.insertAdjacentHTML(
                            "beforeend",
                            data.message_html
                        );

                        messageList.scrollTop = messageList.scrollHeight;

                    }

                    if (
                        messageCount &&
                        data.message_count !== undefined
                    ) {
                        messageCount.textContent = data.message_count + " پیام";
                    }

                    if (statusElement && data.status) {

                        statusElement.classList.forEach(function (className) {

                            if (className.startsWith("detail-status-")) {
                                statusElement.classList.remove(className);
                            }

                        });

                        statusElement.classList.add(
                            "detail-status-" + data.status
                        );

                        statusElement.textContent = data.status_display || "";

                    }

                    form.reset();
                }

            } catch (error) {

                console.error("Ticket AJAX Error:", error);

                if (generalError) {

                    generalError.textContent =
                        "در ارتباط با سرور یا دریافت پاسخ مشکلی رخ داد. لطفاً دوباره تلاش کنید.";

                    generalError.style.display = "block";

                }

            } finally {

                form.dataset.submitting = "false";
                button.disabled = false;

                if (originalText) {
                    originalText.textContent = originalLabel;
                } else {
                    button.textContent = originalLabel;
                }

            }

        });

    });

});
