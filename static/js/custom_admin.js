
document.addEventListener("DOMContentLoaded", function () {

    const actionsWrapper = document.querySelector(
        "#changelist-actions-wrapper"
    );

    const changelist = document.querySelector("#changelist");
    const changelistForm = document.querySelector("#changelist-form");
    const toolbar = document.querySelector("#toolbar");
    const filterButton = document.querySelector(".filter-open-button");

    if (!actionsWrapper || !changelist || !changelistForm || !toolbar) {
        return;
    }

    const container = actionsWrapper.parentElement;
    const toolsRow = toolbar.parentElement;

    if (!container || !toolsRow) return;

    if (container.dataset.customized === "true") return;
    container.dataset.customized = "true";

    // حفظ ارتباط کنترل‌های عملیات با فرم اصلی
    if (changelistForm.id) {
        container.querySelectorAll(
            "input, select, button, textarea"
        ).forEach(function (element) {
            element.setAttribute("form", changelistForm.id);
        });
    }

    // حذف موقعیت قبلی
    container.classList.remove(
        "hidden",
        "fixed",
        "bottom-0",
        "end-0",
        "z-50"
    );

    // قرار دادن عملیات بین جستجو و فیلتر
    if (filterButton && filterButton.parentElement === toolsRow) {
        toolsRow.insertBefore(container, filterButton);
    } else {
        toolsRow.insertBefore(container, toolbar.nextSibling);
    }

    // کلاس‌های اختصاصی
    toolsRow.classList.add("admin-tools-row");
    container.classList.add("admin-bulk-actions");

    // کنترل نمایش عملیات
    function updateActionsVisibility() {
        const selected = changelistForm.querySelectorAll(
            "input.action-select:checked"
        ).length;

        container.style.display = selected > 0 ? "flex" : "none";
    }

    // انتخاب تکی و انتخاب همه
    document.addEventListener("change", function (event) {
        if (
            event.target.matches(
                'input.action-select, #action-toggle, .action-select-all'
            )
        ) {
            requestAnimationFrame(updateActionsVisibility);
        }
    });

    // بررسی تغییرات checkboxها
    const observer = new MutationObserver(updateActionsVisibility);

    observer.observe(changelistForm, {
        subtree: true,
        attributes: true,
        attributeFilter: ["checked"]
    });

    updateActionsVisibility();
});
