
document.addEventListener('DOMContentLoaded', function () {

    const themeToggle = document.getElementById('residentThemeToggle');
    const root = document.documentElement;

    function applyResidentTheme(theme) {
        root.setAttribute('data-theme', theme);
        localStorage.setItem('hostelmate-resident-theme', theme);
        if (themeToggle) {
            const icon = themeToggle.querySelector('i');
            const isDark = theme === 'dark';
            themeToggle.setAttribute('aria-label', isDark ? 'Switch to light mode' : 'Switch to dark mode');
            themeToggle.setAttribute('title', isDark ? 'Switch to light mode' : 'Switch to dark mode');
            if (icon) icon.className = isDark ? 'fa-solid fa-sun' : 'fa-solid fa-moon';
        }
    }

    applyResidentTheme(root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light');
    if (themeToggle) {
        themeToggle.addEventListener('click', function () {
            applyResidentTheme(root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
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
