
document.addEventListener('DOMContentLoaded', function () {


    // Resident portal theme toggle (saved per browser).
    const themeToggle = document.getElementById('residentThemeToggle');
    const root = document.documentElement;
    const themeStorageKey = 'hostelmate-resident-theme';

    function applyResidentTheme(theme) {
        const isDark = theme === 'dark';

        if (isDark) {
            root.setAttribute('data-theme', 'dark');
        } else {
            root.removeAttribute('data-theme');
        }

        if (themeToggle) {
            const icon = themeToggle.querySelector('i');
            const label = isDark ? 'Switch to light mode' : 'Switch to dark mode';

            themeToggle.setAttribute('aria-label', label);
            themeToggle.setAttribute('title', label);
            themeToggle.setAttribute('aria-pressed', String(isDark));

            if (icon) {
                icon.classList.toggle('fa-moon', !isDark);
                icon.classList.toggle('fa-sun', isDark);
            }
        }
    }

    let savedTheme = 'light';
    try {
        savedTheme = localStorage.getItem(themeStorageKey) === 'dark' ? 'dark' : 'light';
    } catch (error) {
        // Storage may be disabled by the browser; use light mode by default.
    }
    applyResidentTheme(savedTheme);

    if (themeToggle) {
        themeToggle.addEventListener('click', function () {
            const nextTheme = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
            applyResidentTheme(nextTheme);

            try {
                localStorage.setItem(themeStorageKey, nextTheme);
            } catch (error) {
                // The selected theme remains active until the page is reloaded.
            }
        });
    }

    const sidebar = document.getElementById('sidebar');
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebarOverlay = document.getElementById('sidebarOverlay');

    if (!sidebar || !sidebarToggle) {
        return;
    }


    function openMobileSidebar() {
        sidebar.classList.add('active');

        if (sidebarOverlay) {
            sidebarOverlay.classList.add('active');
        }
    }


    function closeMobileSidebar() {
        sidebar.classList.remove('active');

        if (sidebarOverlay) {
            sidebarOverlay.classList.remove('active');
        }
    }


    sidebarToggle.addEventListener('click', function () {

        if (window.innerWidth <= 768) {

            // Mobile: Open or close sidebar
            if (sidebar.classList.contains('active')) {
                closeMobileSidebar();
            } else {
                openMobileSidebar();
            }

        } else {

            // Desktop: Collapse or expand sidebar
            sidebar.classList.toggle('collapsed');

        }

    });


    // Close sidebar when clicking the overlay
    if (sidebarOverlay) {
        sidebarOverlay.addEventListener('click', closeMobileSidebar);
    }


    // Close sidebar after selecting a navigation link on mobile
    sidebar.querySelectorAll(
        '.resident-sidebar-menu a:not(.resident-nav-disabled)'
    ).forEach(function (link) {

        link.addEventListener('click', function () {

            if (window.innerWidth <= 768) {
                closeMobileSidebar();
            }

        });

    });


    // Reset mobile sidebar state when resizing to desktop
    window.addEventListener('resize', function () {

        if (window.innerWidth > 768) {
            closeMobileSidebar();
        }

    });

});
