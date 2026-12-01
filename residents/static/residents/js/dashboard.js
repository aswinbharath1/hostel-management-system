
document.addEventListener('DOMContentLoaded', function () {

    const themeToggle = document.getElementById('themeToggle');
    const savedTheme = localStorage.getItem('hostelmate-theme');
    if (savedTheme === 'dark') document.body.classList.add('theme-dark');
    function refreshThemeButton() {
        if (!themeToggle) return;
        const dark = document.body.classList.contains('theme-dark');
        themeToggle.setAttribute('aria-pressed', String(dark));
        themeToggle.setAttribute('aria-label', dark ? 'Switch to light mode' : 'Switch to dark mode');
        themeToggle.title = dark ? 'Switch to light mode' : 'Switch to dark mode';
        themeToggle.innerHTML = dark ? '<i class="fa-solid fa-sun" aria-hidden="true"></i>' : '<i class="fa-solid fa-moon" aria-hidden="true"></i>';
    }
    refreshThemeButton();
    if (themeToggle) themeToggle.addEventListener('click', function () {
        const dark = document.body.classList.toggle('theme-dark');
        localStorage.setItem('hostelmate-theme', dark ? 'dark' : 'light');
        refreshThemeButton();
    });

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
