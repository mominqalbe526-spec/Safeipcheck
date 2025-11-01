document.addEventListener('DOMContentLoaded', () => {
    // --- DOM Elements ---
    const startBtn = document.getElementById('start-monitor-btn');
    const statusText = document.getElementById('status-text');
    const progressBar = document.getElementById('progress-bar');
    const progressContainer = document.querySelector('.progress');
    const advisorSection = document.getElementById('advisor-section');
    const advisorList = document.getElementById('advisor-results-list'); 
    const stabilityScoreText = document.getElementById('stability-score-text');
    const stabilityLevel = document.getElementById('stability-level');
    const pdfBtn = document.getElementById('download-stability-pdf-btn'); 

    // --- Chart.js Instances ---
    let pingChart, speedChart, stabilityGauge;
    
    const MAX_CHART_POINTS = 10;

    // --- Socket.IO Connection ---
    const socket = io();

    socket.on('connect', () => {
        console.log('Connected to server with SID:', socket.id);
        statusText.textContent = 'Ready to start the test.';
    });

    socket.on('disconnect', () => {
        console.log('Disconnected from server.');
        statusText.textContent = 'Connection lost. Please refresh the page.';
        startBtn.disabled = true;
    });
    
    // --- Event Listeners ---
    startBtn.addEventListener('click', () => {
        // Reset UI and charts
        resetUI();
        // Signal server to start monitoring
        socket.emit('start_monitor');
        startBtn.disabled = true;
        startBtn.innerHTML = `<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Testing...`;
        progressContainer.classList.remove('d-none');
    });

    // --- Socket Event Handlers ---
    socket.on('monitor_update', (data) => {
        statusText.textContent = `Testing... Ping: ${data.ping}ms, Download: ${data.download} Mbps`;
        updateCharts(data);
        updateProgressBar(data.progress);
    });

    socket.on('monitor_finished', (finalData) => {
        statusText.textContent = 'Test complete! Analyzing app compatibility...';
        startBtn.disabled = false;
        startBtn.textContent = 'Run Test Again';
        progressContainer.classList.add('d-none');

        // Fetch advisor results
        fetchAdvisorResults(finalData); // finalData is {ping, download, upload}
    });
    
    socket.on('monitor_error', (data) => {
        console.error('Monitor Error:', data.error);
        statusText.innerHTML = `<span class="text-danger">An error occurred: ${data.error}</span>`;
        startBtn.disabled = false;
        startBtn.textContent = 'Try Again';
        progressContainer.classList.add('d-none');
    });

    // --- Core Functions ---
    
    function resetUI() {
        advisorSection.classList.add('d-none');
        pdfBtn.classList.add('d-none'); 
        advisorList.innerHTML = `
            <div class="text-center p-5">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Loading Advisor...</span>
                </div>
            </div>`;
        statusText.textContent = 'Starting test... Please wait.';
        stabilityScoreText.textContent = '--';
        stabilityLevel.textContent = 'Waiting for data...';
        initCharts(); // Re-initialize charts to clear old data
    }

    function updateProgressBar(progress) {
        progressBar.style.width = `${progress}%`;
        progressBar.textContent = `${progress}%`;
        progressBar.setAttribute('aria-valuenow', progress);
    }

    async function fetchAdvisorResults(finalData) {
        advisorSection.classList.remove('d-none');
        advisorSection.scrollIntoView({ behavior: 'smooth' });

        try {
            const response = await fetch('/advisor', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(finalData), // Sends {ping, download, upload}
            });
            
            const results = await response.json();
            if (!response.ok) {
                // Handle errors from the server (like missing session)
                throw new Error(results.error || 'Failed to fetch advisor results.');
            }
            displayAdvisorResults(results);
            pdfBtn.classList.remove('d-none'); 

        } catch (error) {
            console.error(error);
            advisorList.innerHTML = `<p class="text-danger text-center p-4">${error.message}</p>`;
        }
    }

    function displayAdvisorResults(results) {
        advisorList.innerHTML = ''; // Clear spinner
        
        const statusInfo = {
            "✅": { icon: "bi-check-circle-fill", color: "text-success" },
            "⚠️": { icon: "bi-exclamation-triangle-fill", color: "text-warning" },
            "❌": { icon: "bi-x-circle-fill", color: "text-danger" }
        };

        for (const appName in results) {
            const result = results[appName];
            const statusKey = result.status.split(' ')[0]; 
            const info = statusInfo[statusKey] || { icon: "bi-question-circle-fill", color: "text-muted" };

            const li = document.createElement('li');
            li.className = 'list-group-item d-flex align-items-start p-3'; 
            
            li.innerHTML = `
                <i class="bi ${info.icon} ${info.color} fs-3 me-3 mt-1"></i>
                <div class="me-auto">
                    <div class="fw-bold fs-5">${appName}</div>
                    <small class="text-body-secondary">${result.comment}</small>
                </div>
                <span class="badge ${info.color.replace('text-', 'bg-')} bg-opacity-10 ${info.color} fs-6 rounded-pill ms-2">${result.status}</span>
            `;
            advisorList.appendChild(li);
        }
    }

    function addDataToChart(chart, label, data) {
        chart.data.labels.push(label);
        if (chart.data.labels.length > MAX_CHART_POINTS) {
            chart.data.labels.shift();
        }

        chart.data.datasets.forEach((dataset, i) => {
            dataset.data.push(data[i]);
            if (dataset.data.length > MAX_CHART_POINTS) {
                dataset.data.shift();
            }
        });
        chart.update();
    }

    function updateCharts(data) {
        const timestamp = new Date().toLocaleTimeString().split(" ")[0];

        // Update Ping/Jitter chart
        addDataToChart(pingChart, timestamp, [data.ping, data.jitter]);

        // Update Speed chart
        addDataToChart(speedChart, timestamp, [data.download, data.upload]);

        // Update Stability Gauge
        const score = data.stability_score;
        stabilityScoreText.textContent = score;
        
        let levelText, scoreColor;
        const rootStyles = getComputedStyle(document.documentElement);
        
        if (score > 80) {
            levelText = "Stable 🟢";
            scoreColor = rootStyles.getPropertyValue('--bs-success').trim() || '#198754';
        } else if (score > 50) {
            levelText = "Moderate 🟡";
            scoreColor = rootStyles.getPropertyValue('--bs-warning').trim() || '#ffc107';
        } else {
            levelText = "Unstable 🔴";
            scoreColor = rootStyles.getPropertyValue('--bs-danger').trim() || '#dc3545';
        }
        stabilityLevel.textContent = levelText;
        stabilityScoreText.style.color = scoreColor;

        stabilityGauge.data.datasets[0].data = [score, 100 - score];
        stabilityGauge.data.datasets[0].backgroundColor[0] = scoreColor;
        stabilityGauge.data.datasets[0].backgroundColor[1] = rootStyles.getPropertyValue('--bs-tertiary-bg').trim();
        stabilityGauge.update();
    }

    function initCharts() {
        if (pingChart) pingChart.destroy();
        if (speedChart) speedChart.destroy();
        if (stabilityGauge) stabilityGauge.destroy();
        
        const rootStyles = getComputedStyle(document.documentElement);
        const gridColor = rootStyles.getPropertyValue('--bs-border-color-translucent').trim();
        const textColor = rootStyles.getPropertyValue('--bs-body-color').trim();

        const commonLineOptions = {
            responsive: true,
            maintainAspectRatio: false, // <-- MODIFIED: Allow chart to fill container
            scales: { 
                y: { 
                    beginAtZero: true,
                    grid: { color: gridColor },
                    ticks: { color: textColor }
                },
                x: {
                    grid: { display: false },
                    ticks: { color: textColor }
                }
            },
            plugins: {
                legend: { labels: { color: textColor } }
            },
            animation: { duration: 500 },
        };

        // Ping Chart
        const pingCtx = document.getElementById('pingChart').getContext('2d');
        pingChart = new Chart(pingCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    { label: 'Ping (ms)', data: [], borderColor: 'rgb(75, 192, 192)', tension: 0.1, fill: false },
                    { label: 'Jitter (ms)', data: [], borderColor: 'rgb(255, 159, 64)', tension: 0.1, fill: false }
                ]
            },
            options: commonLineOptions
        });

        // Speed Chart
        const speedCtx = document.getElementById('speedChart').getContext('2d');
        speedChart = new Chart(speedCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    { label: 'Download (Mbps)', data: [], borderColor: 'rgb(54, 162, 235)', tension: 0.1, fill: false },
                    { label: 'Upload (Mbps)', data: [], borderColor: 'rgb(255, 99, 132)', tension: 0.1, fill: false }
                ]
            },
            options: commonLineOptions
        });

        // Stability Gauge
        const gaugeCtx = document.getElementById('stabilityGauge').getContext('2d');
        stabilityGauge = new Chart(gaugeCtx, {
            type: 'doughnut',
            data: {
                datasets: [{
                    data: [0, 100],
                    backgroundColor: [rootStyles.getPropertyValue('--bs-secondary').trim(), rootStyles.getPropertyValue('--bs-tertiary-bg').trim()],
                    borderWidth: 0,
                    circumference: 180,
                    rotation: 270,
                }]
            },
            options: {
                responsive: true,
                plugins: { tooltip: { enabled: false }, legend: { display: false } },
                cutout: '75%',
            }
        });
    }

    // Initial chart setup
    initCharts();
});