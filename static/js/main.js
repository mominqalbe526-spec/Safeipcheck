document.addEventListener('DOMContentLoaded', () => {

    const loader = document.getElementById('loader');
    const dashboard = document.getElementById('results-dashboard');
    const errorAlert = document.getElementById('error-alert');
    const errorMessage = document.getElementById('error-message');
    
    // New feature elements
    const portScanBtn = document.getElementById('start-port-scan');
    const portScanLoader = document.getElementById('port-scan-loader');
    const portScanResults = document.getElementById('port-scan-results');
    const webrtcResult = document.getElementById('privacy-webrtc');

    let riskGaugeChart = null;
    let ipMap = null; // Variable for Leaflet map

    async function fetchAnalysis() {
        try {
            const response = await fetch('/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });

            if (!response.ok) {
                const errData = await response.json();
                throw new Error(errData.error || `Server responded with status ${response.status}`);
            }

            const data = await response.json();

            if (data.error) {
                throw new Error(data.error);
            }
            displayResults(data);

        } catch (error) {
            console.error('Analysis failed:', error);
            showError(error.message);
        } finally {
            loader.classList.add('d-none');
        }
    }

    function showError(message) {
        errorMessage.textContent = message;
        errorAlert.classList.remove('d-none');
        dashboard.classList.add('d-none');
    }

    function displayResults(data) {
        // IP Info
        document.getElementById('ip-address').textContent = data.ip_info.ip || 'N/A';
        document.getElementById('ip-isp').textContent = data.ip_info.isp || 'N/A';
        document.getElementById('ip-org').textContent = data.ip_info.org || 'N/A';
        const location = [data.ip_info.city, data.ip_info.region, data.ip_info.country].filter(Boolean).join(', ');
        document.getElementById('ip-location').textContent = location || 'N/A';


        // Speed Test
        document.getElementById('speed-download').textContent = `${data.speed.download.toFixed(2)} Mbps`;
        document.getElementById('speed-upload').textContent = `${data.speed.upload.toFixed(2)} Mbps`;
        document.getElementById('speed-ping').textContent = `${data.speed.ping.toFixed(0)} ms`;

        // Security
        const vpn = data.vpn_proxy.vpn;
        const proxy = data.vpn_proxy.proxy;
        const tor = data.vpn_proxy.tor;
        const abuseScore = data.reputation.abuseConfidenceScore;

        document.getElementById('sec-vpn').innerHTML = formatSecurityBool(vpn);
        document.getElementById('sec-proxy').innerHTML = formatSecurityBool(proxy);
        document.getElementById('sec-tor').innerHTML = formatSecurityBool(tor);
        document.getElementById('sec-abuse').innerHTML = `${abuseScore} / 100 <span class="${abuseScore > 50 ? 'status-risk' : (abuseScore > 0 ? 'status-warn' : 'status-safe')}">(${abuseScore > 0 ? 'Reported' : 'Clean'})</span>`;

        // Risk Score & Level
        const riskScore = data.risk.score;
        const riskLevel = data.risk.level;
        document.getElementById('risk-score-text').textContent = riskScore;
        document.getElementById('risk-level').textContent = riskLevel;
        
        let riskColor = getRiskColor(riskLevel);
        document.getElementById('risk-level').style.color = riskColor;
        document.getElementById('risk-score-text').style.color = riskColor;

        // Recommendations
        const recList = document.getElementById('recommendations-list');
        recList.innerHTML = ''; // Clear list
        if (data.risk.recommendations.length > 0) {
            data.risk.recommendations.forEach(rec => {
                const li = document.createElement('li');
                li.className = 'd-flex align-items-center';
                li.innerHTML = getRecommendationHTML(rec, riskLevel);
                recList.appendChild(li);
            });
        }

        // Initialize Map
        const lat = data.ip_info.lat;
        const lon = data.ip_info.lon;
        if (lat && lon) {
            initMap(lat, lon, location);
        } else {
            document.getElementById('ip-map').innerHTML = '<div class="text-center p-5 text-muted">Geolocation data not available.</div>';
        }
        
        // --- NEW: Run Privacy Checks ---
        runWebRTCCheck(data.ip_info.ip);

        // Show dashboard
        dashboard.classList.remove('d-none');
        dashboard.classList.add('fade-in');
        
        // --- NEW: Animate gauge after dashboard is visible
        setTimeout(() => {
            createRiskGauge(riskScore, riskColor);
        }, 300); // Delay matches CSS animation
    }
    
    function getRiskColor(riskLevel) {
        const rootStyles = getComputedStyle(document.documentElement);
        if (riskLevel.includes('Risk')) return rootStyles.getPropertyValue('--bs-danger').trim() || '#dc3545';
        if (riskLevel.includes('Moderate')) return rootStyles.getPropertyValue('--bs-warning').trim() || '#ffc107';
        return rootStyles.getPropertyValue('--bs-success').trim() || '#198754';
    }

    function getRecommendationHTML(rec, riskLevel) {
        let iconClass = "bi-check-circle-fill text-success"; // Default safe
        if (riskLevel.includes('Risk')) {
            iconClass = "bi-exclamation-triangle-fill text-danger";
        } else if (riskLevel.includes('Moderate')) {
            iconClass = "bi-exclamation-triangle-fill text-warning";
        }
        return `<i class="bi ${iconClass} rec-icon me-2"></i> <span>${rec}</span>`;
    }

    function formatSecurityBool(value) {
        return value 
            ? '<span class="status-risk">Detected</span>' 
            : '<span class="status-safe">Not Detected</span>';
    }

    function createRiskGauge(score, color) {
        const ctx = document.getElementById('riskGauge').getContext('2d');
        const data = {
            datasets: [{
                data: [0, 100], // Start at 0
                backgroundColor: [color, getComputedStyle(document.documentElement).getPropertyValue('--bs-tertiary-bg').trim() || '#e9ecef'],
                borderWidth: 0,
                circumference: 180,
                rotation: 270,
            }]
        };

        if (riskGaugeChart) riskGaugeChart.destroy();

        riskGaugeChart = new Chart(ctx, {
            type: 'doughnut',
            data: data,
            options: {
                responsive: true,
                maintainAspectRatio: true,
                aspectRatio: 2,
                plugins: { tooltip: { enabled: false }, legend: { display: false } },
                cutout: '75%',
                animation: {
                    animateRotate: false,
                    animateScale: true,
                    duration: 1500 // Animation duration
                }
            }
        });
        
        // --- NEW: Animate the data change ---
        setTimeout(() => {
            riskGaugeChart.data.datasets[0].data = [score, 100 - score];
            riskGaugeChart.update();
        }, 100); // Short delay to ensure it animates
    }

    function initMap(lat, lon, location) {
        if (ipMap) ipMap.remove(); // Remove old map if it exists
        
        ipMap = L.map('ip-map').setView([lat, lon], 10);

        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 18,
            attribution: '© OpenStreetMap'
        }).addTo(ipMap);

        L.marker([lat, lon]).addTo(ipMap)
            .bindPopup(location || `Location: [${lat}, ${lon}]`)
            .openPopup();
            
        setTimeout(() => ipMap.invalidateSize(), 100);
    }
    
    // --- NEW: Port Scan Feature ---
    portScanBtn.addEventListener('click', async () => {
        portScanBtn.disabled = true;
        portScanBtn.innerHTML = `<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Scanning...`;
        portScanResults.innerHTML = '';
        portScanLoader.classList.remove('d-none');

        try {
            const response = await fetch('/scan_ports', { method: 'POST' });
            const results = await response.json();
            
            if (!response.ok) {
                throw new Error(results.error || 'Port scan failed to run.');
            }
            
            displayPortScanResults(results);

        } catch (error) {
            console.error('Port scan error:', error);
            portScanResults.innerHTML = `<p class="text-center text-danger p-3">${error.message}</p>`;
        } finally {
            portScanBtn.disabled = false;
            portScanBtn.innerHTML = '<i class="bi bi-search me-1"></i> Run Scan';
            portScanLoader.classList.add('d-none');
        }
    });

    function displayPortScanResults(results) {
        const list = document.createElement('ul');
        list.className = 'list-group list-group-flush port-scan-list';
        
        let openPorts = 0;
        
        results.forEach(item => {
            const li = document.createElement('li');
            li.className = 'list-group-item d-flex justify-content-between align-items-center';
            
            let statusBadge;
            if (item.status === 'Open') {
                openPorts++;
                statusBadge = `<span class="badge bg-danger rounded-pill">Open</span>`;
            } else {
                statusBadge = `<span class="badge bg-success-subtle text-success-emphasis rounded-pill">Closed</span>`;
            }
            
            li.innerHTML = `
                <span>
                    <strong class="me-2">${item.port}</strong>
                    <small class="text-body-secondary">${item.name}</small>
                </span>
                ${statusBadge}
            `;
            list.appendChild(li);
        });
        
        if (openPorts > 0) {
            const warning = document.createElement('p');
            warning.className = 'text-danger p-3 pb-0 small';
            warning.innerHTML = `<i class="bi bi-exclamation-triangle-fill me-1"></i><strong>Warning:</strong> You have ${openPorts} open port(s). This can be a security risk. Review your router's firewall settings.`;
            portScanResults.appendChild(warning);
        } else {
            const success = document.createElement('p');
            success.className = 'text-success p-3 pb-0 small';
            success.innerHTML = `<i class="bi bi-check-circle-fill me-1"></i><strong>Secure:</strong> No common ports are open.`;
            portScanResults.appendChild(success);
        }

        portScanResults.appendChild(list);
    }
    
    // --- NEW: WebRTC Leak Check ---
    // We pass the public IP to compare
    function runWebRTCCheck(publicIP) {
        let foundLeak = false;
        try {
            const pc = new (window.RTCPeerConnection || window.mozRTCPeerConnection || window.webkitRTCPeerConnection)({ iceServers: [] });
            const noop = () => {};
            pc.createDataChannel('');
            pc.createOffer(pc.setLocalDescription.bind(pc), noop);
            
            pc.onicecandidate = (ice) => {
                if (foundLeak) return; // We already found one
                
                if (ice && ice.candidate && ice.candidate.candidate) {
                    // Found a candidate!
                    const ipMatch = ice.candidate.candidate.match(/([0-9]{1,3}(\.[0-9]{1,3}){3}|[a-f0-9:]{1,4}(::[a-f0-9:]{1,4}){1,7})/);
                    if (ipMatch) {
                        const ip = ipMatch[0];
                        // A leak is any IP that is NOT our public IP
                        // This will catch local IPs (192.168.x.x)
                        // and potentially a real IP if behind a VPN
                        if (ip !== publicIP) {
                            foundLeak = true;
                            webrtcResult.innerHTML = `<span class="status-risk">Leak Detected!</span>`;
                            const recList = document.getElementById('recommendations-list');
                            const li = document.createElement('li');
                            li.className = 'd-flex align-items-center';
                            li.innerHTML = getRecommendationHTML('Your browser is leaking a local or real IP via WebRTC. Disable WebRTC in your browser settings for full privacy.', 'Moderate ⚠️');
                            recList.appendChild(li);
                        }
                    }
                }
            };
            
            // After 2 seconds, if we found nothing, it's good
            setTimeout(() => {
                if (!foundLeak) {
                     webrtcResult.innerHTML = `<span class="status-safe">Not Detected</span>`;
                }
            }, 2000);

        } catch (e) {
            console.error('WebRTC check failed:', e);
            webrtcResult.innerHTML = `<span class="text-muted">Test Failed</span>`;
        }
    }

    // Start analysis on page load
    fetchAnalysis();
});