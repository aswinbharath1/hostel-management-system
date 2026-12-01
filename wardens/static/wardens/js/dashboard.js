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

    // Responsive sidebar: desktop collapse, mobile drawer + overlay.
    const sidebar = document.getElementById('sidebar');
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebarOverlay = document.getElementById('sidebarOverlay');

    function closeMobileSidebar() {
        if (!sidebar) return;
        sidebar.classList.remove('mobile-open');
        if (sidebarOverlay) sidebarOverlay.classList.remove('is-visible');
        if (sidebarToggle) sidebarToggle.setAttribute('aria-expanded', 'false');
        document.body.classList.remove('sidebar-open');
    }

    function openMobileSidebar() {
        if (!sidebar) return;
        sidebar.classList.add('mobile-open');
        if (sidebarOverlay) sidebarOverlay.classList.add('is-visible');
        if (sidebarToggle) sidebarToggle.setAttribute('aria-expanded', 'true');
        document.body.classList.add('sidebar-open');
    }

    if (sidebar && sidebarToggle) {
        sidebarToggle.addEventListener('click', function () {
            if (window.innerWidth <= 768) {
                sidebar.classList.contains('mobile-open')
                    ? closeMobileSidebar()
                    : openMobileSidebar();
            } else {
                sidebar.classList.toggle('collapsed');
                sidebarToggle.setAttribute(
                    'aria-expanded',
                    sidebar.classList.contains('collapsed') ? 'false' : 'true'
                );
            }
        });

        if (sidebarOverlay) {
            sidebarOverlay.addEventListener('click', closeMobileSidebar);
        }

        sidebar.querySelectorAll('.sidebar-menu a').forEach(function (link) {
            link.addEventListener('click', function () {
                if (window.innerWidth <= 768) closeMobileSidebar();
            });
        });

        document.addEventListener('keydown', function (event) {
            if (event.key === 'Escape') closeMobileSidebar();
        });

        window.addEventListener('resize', function () {
            if (window.innerWidth > 768) closeMobileSidebar();
        });
    }


    // Bed Occupancy Chart
    const chartElement = document.getElementById('bed-occupancy-chart');
    const chartDataElement = document.getElementById('bed-occupancy-data');

    if (chartElement && chartDataElement && typeof ApexCharts !== 'undefined') {

        const chartData = JSON.parse(chartDataElement.textContent);

        const rootStyles = getComputedStyle(document.documentElement);

        const primaryColor = rootStyles.getPropertyValue('--slate-blue').trim() || '#505081';
        const secondaryColor = rootStyles.getPropertyValue('--cool-gray').trim() || '#8686AC';

        const options = {
            series: chartData.series,

            chart: {
                type: 'donut',
                height: 320,
                fontFamily: 'Arial, sans-serif'
            },

            labels: chartData.labels,

            colors: [primaryColor, secondaryColor],

            legend: {
                position: 'bottom'
            },

            dataLabels: {
                enabled: true,
                formatter: function (value) {
                    return value.toFixed(1) + '%';
                }
            },

            plotOptions: {
                pie: {
                    donut: {
                        size: '65%',
                        labels: {
                            show: true,
                            total: {
                                show: true,
                                label: 'Total Beds',
                                formatter: function (w) {
                                    return w.globals.seriesTotals.reduce(
                                        (a, b) => a + b, 0
                                    );
                                }
                            }
                        }
                    }
                }
            },

            noData: {
                text: 'No bed records available'
            },

            responsive: [{
                breakpoint: 480,
                options: {
                    chart: {
                        height: 280
                    },
                    legend: {
                        position: 'bottom'
                    }
                }
            }]
        };

        const chart = new ApexCharts(chartElement, options);
        chart.render();
    }

});
// Resident Categories Chart
const categoryElement = document.getElementById('resident-category-chart');
const categoryDataElement = document.getElementById('resident-category-data');

if (categoryElement && categoryDataElement && typeof ApexCharts !== 'undefined') {

    const categoryData = JSON.parse(categoryDataElement.textContent);

    const categoryChart = new ApexCharts(categoryElement, {
        series: categoryData.series,

        chart: {
            type: 'pie',
            height: 320
        },

        labels: categoryData.labels,

        colors: [
            '#272757', '#505081', '#8686AC',
            '#6366F1', '#A5B4FC', '#818CF8',
            '#4F46E5', '#C7D2FE', '#3730A3'
        ],

        legend: {
            position: 'bottom'
        },

        dataLabels: {
            enabled: true
        },

        noData: {
            text: 'No resident category data available'
        }
    });

    categoryChart.render();
}