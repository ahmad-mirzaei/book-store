
document.addEventListener('DOMContentLoaded', function () {

    const banner = document.getElementById('cookieConsent');

    if (!banner) return;

    const settingsPanel = document.getElementById('cookieSettingsPanel');

    const settingsBtn = document.getElementById('cookieSettingsBtn');
    const rejectBtn = document.getElementById('cookieRejectBtn');
    const acceptBtn = document.getElementById('cookieAcceptBtn');
    const saveBtn = document.getElementById('saveCookieSettings');

    const functionalCheckbox = document.getElementById('functionalCookies');
    const analyticsCheckbox = document.getElementById('analyticsCookies');

    const STORAGE_KEY = 'cookieConsent';
    const CONSENT_VERSION = 1;

    // =========================================
    // دریافت رضایت ذخیره‌شده
    // =========================================

    function getConsent() {

        try {

            const storedConsent = localStorage.getItem(STORAGE_KEY);

            if (!storedConsent) return null;

            const consent = JSON.parse(storedConsent);

            if (
                !consent ||
                consent.version !== CONSENT_VERSION ||
                consent.necessary !== true ||
                typeof consent.functional !== 'boolean' ||
                typeof consent.analytics !== 'boolean'
            ) {
                return null;
            }

            return consent;

        } catch (error) {

            console.warn('Cookie consent could not be read.', error);

            return null;
        }
    }


    // =========================================
    // انتشار تغییر رضایت برای سایر اسکریپت‌ها
    // =========================================

    function applyConsent(consent) {

        window.dispatchEvent(
            new CustomEvent('cookieConsentChanged', {
                detail: consent
            })
        );
    }


    // =========================================
    // ذخیره تنظیمات
    // =========================================

    function saveConsent(functional, analytics) {

        const consent = {
            version: CONSENT_VERSION,
            necessary: true,
            functional: functional === true,
            analytics: analytics === true,
            savedAt: new Date().toISOString()
        };

        try {

            localStorage.setItem(
                STORAGE_KEY,
                JSON.stringify(consent)
            );

            applyConsent(consent);

            banner.classList.remove('show');

            if (settingsPanel) {
                settingsPanel.hidden = true;
            }

        } catch (error) {

            console.error('Cookie consent could not be saved.', error);

            alert(
                'ذخیره تنظیمات کوکی‌ها امکان‌پذیر نیست. لطفاً تنظیمات مرورگر خود را بررسی کنید.'
            );
        }
    }


    // =========================================
    // نمایش بنر
    // =========================================

    function showBanner() {
        banner.classList.add('show');
    }


    // =========================================
    // بازکردن تنظیمات
    // =========================================

    function openSettings() {

        if (!settingsPanel) return;

        const consent = getConsent();

        if (functionalCheckbox) {
            functionalCheckbox.checked =
                consent?.functional === true;
        }

        if (analyticsCheckbox) {
            analyticsCheckbox.checked =
                consent?.analytics === true;
        }

        settingsPanel.hidden = false;
    }


    // =========================================
    // دکمه تنظیمات
    // =========================================

    if (settingsBtn) {

        settingsBtn.addEventListener('click', function () {

            openSettings();

        });
    }


    // =========================================
    // رد کوکی‌های غیرضروری
    // =========================================

    if (rejectBtn) {

        rejectBtn.addEventListener('click', function () {

            saveConsent(false, false);

        });
    }


    // =========================================
    // پذیرش همه کوکی‌ها
    // =========================================

    if (acceptBtn) {

        acceptBtn.addEventListener('click', function () {

            saveConsent(true, true);

        });
    }


    // =========================================
    // ذخیره انتخاب کاربر
    // =========================================

    if (saveBtn) {

        saveBtn.addEventListener('click', function () {

            saveConsent(
                functionalCheckbox?.checked === true,
                analyticsCheckbox?.checked === true
            );

        });
    }


    // =========================================
    // بررسی رضایت هنگام بارگذاری صفحه
    // =========================================

    const existingConsent = getConsent();

    if (existingConsent) {

        applyConsent(existingConsent);

    } else {

        showBanner();

    }


    // =========================================
    // بازکردن مجدد تنظیمات از فوتر
    // =========================================

    document.querySelectorAll('[data-cookie-settings]').forEach(
        function (element) {

            element.addEventListener('click', function (event) {

                event.preventDefault();

                showBanner();

                openSettings();

            });

        }
    );

});
