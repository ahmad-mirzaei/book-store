/* ثبت نظر، پرسش و پاسخ کتاب بدون رفرش صفحه */
(function () {
    function toggleReply() {
        const form = document.getElementById(this.dataset.target);
        if (!form) return;

        const hidden = form.classList.contains("d-none");
        document.querySelectorAll(".discussion-reply-form").forEach(item => item.classList.add("d-none"));

        if (hidden) {
            form.classList.remove("d-none");
            form.querySelector("textarea").focus();
        }
    }

    function showMessage(form, text, type) {
        let box = form.querySelector(".review-inline-message");

        if (!box) {
            box = document.createElement("span");
            box.className = "review-inline-message";
            box.setAttribute("role", "status");
            form.querySelector('button[type="submit"]').after(box);
        }

        box.textContent = text;
        box.dataset.type = type;
        box.hidden = false;

        clearTimeout(box.timer);
        box.timer = setTimeout(() => { box.hidden = true; }, 3000);
    }

    document.addEventListener("submit", async function (event) {
        const form = event.target;

        // فقط فرم‌هایی که متن نظر دارند
        if (!form.querySelector('textarea[name="comment"]')) return;

        event.preventDefault();
        if (form.dataset.sending) return;

        const button = form.querySelector('button[type="submit"]');
        form.dataset.sending = "true";
        button.disabled = true;

        try {
            const response = await fetch(form.getAttribute("action"), {
                method: "POST",
                body: new FormData(form),
                credentials: "same-origin"
            });

            if (!response.ok) throw new Error(response.status);

            // پیام سرور از صفحه‌ی برگشتی خوانده می‌شود
            const page = new DOMParser().parseFromString(await response.text(), "text/html");
            const alerts = page.querySelectorAll('div.alert[role="alert"]');
            const alert = alerts[alerts.length - 1];

            if (!alert) throw new Error("no message");

            const failed = alert.classList.contains("alert-danger");
            const text = alert.textContent.trim();
            showMessage(form, text, failed ? "error" : "success");

            if (!failed) {
                form.reset();

                // نظری که بدون تأیید منتشر شده فوراً نمایش داده می‌شود
                const list = document.querySelector(".reviews-list");
                const newList = page.querySelector(".reviews-list");

                // فقط وقتی تعداد نظرها زیاد شده باشد فهرست تازه می‌شود،
                // تا پیام داخل فرم پاسخ پاک نشود
                const count = root => root.querySelectorAll(".review-comment").length;

                if (list && newList && count(newList) > count(list)) {
                    list.innerHTML = newList.innerHTML;
                    list.querySelectorAll(".discussion-reply-toggle").forEach(item => {
                        item.addEventListener("click", toggleReply);
                    });

                    // فرم قبلی حذف شده است؛ پیام در فرم تازه نمایش داده شود
                    if (!form.isConnected) {
                        const fresh = document.getElementById(form.id);

                        if (fresh) {
                            fresh.classList.remove("d-none");
                            showMessage(fresh, text, "success");
                        }
                    }
                }
            }
        } catch (error) {
            showMessage(form, "ارسال انجام نشد. لطفاً دوباره تلاش کنید.", "error");
        } finally {
            delete form.dataset.sending;
            button.disabled = false;
        }
    });
})();