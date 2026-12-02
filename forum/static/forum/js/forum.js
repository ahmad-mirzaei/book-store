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
    const buttons = document.querySelectorAll("[data-reply-type]");
    const textField = document.getElementById("text-reply");
    const codeField = document.getElementById("code-reply");
    const replyTypeInput = document.getElementById("id_reply_type");

    buttons.forEach(function (button) {
        button.addEventListener("click", function () {
            const type = button.dataset.replyType;

            textField.classList.toggle("d-none", type !== "text");
            codeField.classList.toggle("d-none", type !== "code");

            if (replyTypeInput) {
                replyTypeInput.value = type;
            }

            buttons.forEach(function (item) {
                item.classList.toggle("active", item === button);
            });
        });
    });

});