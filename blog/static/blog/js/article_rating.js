/* امتیاز دادن به مقاله بدون رفرش */
(function () {
    const form = document.querySelector(".article-rating-form");
    if (!form) return;

    const buttons = [...form.querySelectorAll("button")];
    const message = form.querySelector(".article-rating-message");
    let selected = Number(form.dataset.myRating);
    let timer;

    function paint(value) {
        buttons.forEach(button => {
            button.classList.toggle("on", Number(button.value) <= value);
            button.setAttribute("aria-pressed", String(Number(button.value) === selected));
        });
    }

    function showMessage(text, type) {
        clearTimeout(timer);
        message.textContent = text;
        message.dataset.type = type;
        message.hidden = false;
        timer = setTimeout(() => { message.hidden = true; }, 3000);
    }

    buttons.forEach(button => button.addEventListener("mouseenter", () => paint(Number(button.value))));
    form.addEventListener("mouseleave", () => paint(selected));

    form.addEventListener("submit", async function (event) {
        event.preventDefault();

        const data = new FormData(form);
        data.set("value", event.submitter.value);

        try {
            const response = await fetch(form.getAttribute("action"), {
                method: "POST",
                body: data,
                credentials: "same-origin"
            });
            const result = await response.json();

            showMessage(result.message, result.success ? "success" : "error");
            if (!result.success) return;

            selected = result.value;
            paint(selected);
            document.getElementById("rating-average").textContent = result.average;
            document.getElementById("rating-count").textContent = result.count;
            document.getElementById("rating-fill").style.width = result.percent + "%";
        } catch (error) {
            showMessage("ثبت امتیاز انجام نشد. دوباره تلاش کنید.", "error");
        }
    });

    paint(selected);
})();
