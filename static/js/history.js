document.addEventListener('DOMContentLoaded', () => {

    const loader = document.getElementById('loader');
    const errorAlert = document.getElementById('error-alert');
    const errorMessage = document.getElementById('error-message');
    const speedChartCard = document.getElementById('speed-chart-card');
    const stabilityChartCard = document.getElementById('stability-chart-card');

    let speedChart = null;
    let stabilityChart = null;

    // --- Chart.js Global Config ---
    Chart.defaults.font.family = 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", "Noto Sans", "Liberation Sans", Arial, sans-serif, "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol", "Noto Color Emoji"';
    
    function getChartColors() {
        const rootStyles = getComputedStyle(document.documentElement);
        return {
            grid: rootStyles.getPropertyValue('--bs-border-color-translucent').trim(),
            text: rootStyles.getPropertyValue('--bs-body-color').trim(),
            download: 'rgb(54, 162, 235)',
            upload: 'rgb(255, 99, 132)',
            ping: 'rgb(75, 192, 192)',
            stability: 'rgb(255, 159, 64)',
        };
    }

    function createChartConfig(title) {
        const colors = getChartColors();
        return {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: {
                    type: 'time',
                    time: {
                        tooltipFormat: 'PPp', // 'Mar 1, 2025, 12:00:00 PM'
                        unit: 'day',
                        displayFormats: {
                            day: 'MMM d' // 'Mar 1'
                        }
                    },
                    grid: { color: colors.grid },
                    ticks: { color: colors.text }
                },
                y: {
                    beginAtZero: true,
                    grid: { color: colors.grid },
                    ticks: { color: colors.text },
                    title: {
                        display: true,
                        text: title,
                        color: colors.text
                    }
                }
            },
            plugins: {
                legend: { labels: { color: colors.text } }
            }
        };
    }
    
    function renderSpeedChart(speedData) {
        if (!speedData || speedData.length === 0) {
            speedChartCard.classList.add('d-none');
            return;
        }
        
        speedChartCard.classList.remove('d-none');
        const ctx = document.getElementById('speedHistoryChart').getContext('2d');
        const colors = getChartColors();
        
        if (speedChart) speedChart.destroy();
        
        speedChart = new Chart(ctx, {
            type: 'line',
            data: {
                datasets: [
                    {
                        label: 'Download (Mbps)',
                        data: speedData.map(d => ({ x: d.timestamp * 1000, y: d.download })),
                        borderColor: colors.download,
                        tension: 0.1
                    },
                    {
                        label: 'Upload (Mbps)',
                        data: speedData.map(d => ({ x: d.timestamp * 1000, y: d.upload })),
                        borderColor: colors.upload,
                        tension: 0.1
                    }
                ]
            },
            options: createChartConfig('Mbps')
        });
    }
    
    function renderStabilityChart(stabilityData) {
        if (!stabilityData || stabilityData.length === 0) {
            stabilityChartCard.classList.add('d-none');
            return;
        }

        stabilityChartCard.classList.remove('d-none');
        const ctx = document.getElementById('stabilityHistoryChart').getContext('2d');
        const colors = getChartColors();

        if (stabilityChart) stabilityChart.destroy();

        stabilityChart = new Chart(ctx, {
            type: 'line',
            data: {
                datasets: [
                    {
                        label: 'Avg. Ping (ms)',
                        data: stabilityData.map(d => ({ x: d.timestamp * 1000, y: d.avg_ping })),
                        borderColor: colors.ping,
                        tension: 0.1
                    },
                    {
                        label: 'Stability Score',
                        data: stabilityData.map(d => ({ x: d.timestamp * 1000, y: d.stability_score })),
                        borderColor: colors.stability,
                        tension: 0.1
                    }
                ]
            },
            options: createChartConfig('Value')
        });
    }

    async function loadHistoryData() {
        try {
            const response = await fetch('/history_data');
            if (!response.ok) {
                throw new Error('Could not fetch history from server.');
            }
            const data = await response.json();
            
            if (data.speed.length === 0 && data.stability.length === 0) {
                errorMessage.textContent = 'No history data found. Run some tests to populate this chart!';
                errorAlert.classList.remove('d-none');
                return;
            }
            
            renderSpeedChart(data.speed);
            renderStabilityChart(data.stability);

        } catch (error) {
            console.error(error);
            errorMessage.textContent = error.message;
            errorAlert.classList.remove('d-none');
        } finally {
            loader.classList.add('d-none');
        }
    }

    // Load data on page start
    loadHistoryData();
    
    // Re-draw charts when theme changes
    document.querySelectorAll('[data-bs-theme-value]').forEach(toggle => {
        toggle.addEventListener('click', ()_=> {
            // Give a small delay for theme to apply
            setTimeout(() => {
                loadHistoryData();
            }, 100);
        });
    });
});
