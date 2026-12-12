
document.addEventListener("DOMContentLoaded", function () {

    const actionsWrapper = document.querySelector(
        "#changelist-actions-wrapper"
    );

    const toolbar = document.querySelector("#toolbar");
    const filterButton = document.querySelector(".filter-open-button");
    const changelist = document.querySelector("#changelist");

    if (!actionsWrapper || !toolbar || !filterButton || !changelist) {
        return;
    }

    const container = actionsWrapper.parentElement;
    const toolsRow = toolbar.parentElement;

    if (!container || !toolsRow) return;

    // جلوگیری از اجرای دوباره
    if (container.dataset.customized === "true") return;
    container.dataset.customized = "true";

    // حذف کلاس‌های موقعیت قبلی
    container.classList.remove(
        "hidden",
        "fixed",
        "bottom-0",
        "end-0",
        "z-50"
    );

    // انتقال نوار عملیات به ردیف ابزارها
    toolsRow.insertBefore(container, filterButton);

    // کلاس اختصاصی طراحی
    container.classList.add("admin-bulk-actions");

    // کنترل نمایش بر اساس تعداد موارد انتخاب‌شده
    function updateActionsVisibility() {

        const selected = document.querySelectorAll(
            "input.action-select:checked"
        ).length;

        container.style.display = selected > 0 ? "flex" : "none";
    }

    // تشخیص انتخاب تکی و انتخاب همه
    document.addEventListener("change", function (event) {

        if (
            event.target.matches(
                'input.action-select, #action-toggle, .action-select-all'
            )
        ) {
            requestAnimationFrame(updateActionsVisibility);
        }

    });

    // تشخیص تغییر وضعیت checkboxها
    const observer = new MutationObserver(function () {
        updateActionsVisibility();
    });

    observer.observe(changelist, {
        subtree: true,
        attributes: true,
        attributeFilter: ["checked"]
    });

    // وضعیت اولیه
    updateActionsVisibility();

});
