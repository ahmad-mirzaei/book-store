
document.addEventListener("DOMContentLoaded", function () {

    // رنگ‌بندی کدهای پایتون
    if (window.hljs) {
        document.querySelectorAll(".python-code code").forEach(function (block) {
            hljs.highlightElement(block);
        });
    }

    // کپی کردن کد
    document.querySelectorAll(".copy-code").forEach(function (button) {
        button.addEventListener("click", async function () {
            const container = button.closest(".python-code");
            const code = container?.querySelector("code");

            if (!code) return;

            try {
                await navigator.clipboard.writeText(code.innerText);

                const oldText = button.innerText;
                button.innerText = "کپی شد";

                setTimeout(function () {
                    button.innerText = oldText;
                }, 1500);

            } catch (error) {
                button.innerText = "کپی ناموفق";
            }
        });
    });

    // انتخاب نوع پاسخ: متنی یا کد
    const replyButtons = document.querySelectorAll("[data-reply-type]");
    const textField = document.getElementById("text-reply");
    const codeField = document.getElementById("code-reply");
    const replyTypeInput = document.getElementById("id_reply_type");

    replyButtons.forEach(function (button) {
        button.addEventListener("click", function () {
            const type = button.dataset.replyType;

            if (textField) {
                textField.classList.toggle("d-none", type !== "text");
            }

            if (codeField) {
                codeField.classList.toggle("d-none", type !== "code");
            }

            if (replyTypeInput) {
                replyTypeInput.value = type;
            }

            replyButtons.forEach(function (item) {
                item.classList.toggle("active", item === button);
            });
        });
    });

    // ثبت رأی بدون بارگذاری مجدد صفحه
    const voteForms = document.querySelectorAll(".ajax-vote-form");

    voteForms.forEach(function (form) {

        form.addEventListener("submit", async function (event) {

            event.preventDefault();

            const submitButton = event.submitter;
            const formData = new FormData(form);

            if (submitButton && submitButton.name) {
                formData.set(submitButton.name, submitButton.value);
            }

            const panel = form.closest(".vote-panel");
            const scoreElement = panel?.querySelector("[data-vote-score]");
            const buttons = form.querySelectorAll("button");

            buttons.forEach(function (button) {
                button.disabled = true;
            });

            try {
                const response = await fetch(form.action, {
                    method: "POST",
                    body: formData,
                    headers: {
                        "X-Requested-With": "XMLHttpRequest"
                    }
                });

                const data = await response.json();

                if (!response.ok || !data.success) {
                    throw new Error(data.message || "ثبت رأی انجام نشد.");
                }

                // فقط به‌روزرسانی امتیاز
                if (scoreElement && data.score !== undefined) {
                    const score = Number(data.score);

                    scoreElement.textContent =
                        score > 0 ? `+${score}` : String(score);
                }

            } catch (error) {
                console.error("Vote error:", error);

            } finally {
                buttons.forEach(function (button) {
                    button.disabled = false;
                });
            }
        });
    });

});
