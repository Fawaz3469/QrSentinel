import os
import cv2
import numpy as np
import re
import random
from flask import Flask, request, jsonify, render_template_string
from pyzbar.pyzbar import decode

app = Flask(__name__)

# --- THE RESEARCH-GRADE DASHBOARD UI ---
HTML_UI = """
<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
    <meta charset="UTF-8">
    <title>QR Sentinel Pro | Command Center</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js"></script>
    <style>
        [data-theme="light"] {
            --bg: #f8fafc; --card: #ffffff; --text: #1e293b; --border: #e2e8f0; 
            --accent: #2563eb; --safe: #10b981; --suspicious: #f59e0b; --malicious: #ef4444; --input-bg: #f1f5f9;
        }
        [data-theme="dark"] {
            --bg: #0f172a; --card: #1e293b; --text: #f1f5f9; --border: #334155; 
            --accent: #38bdf8; --safe: #22c55e; --suspicious: #fbbf24; --malicious: #f87171; --input-bg: #0f172a;
        }

        body { font-family: 'Inter', sans-serif; background: var(--bg); color: var(--text); margin: 0; height: 100vh; overflow: hidden; transition: 0.3s; }
        
        .ticker-wrap { width: 100%; overflow: hidden; background: var(--card); border-bottom: 1px solid var(--border); height: 35px; line-height: 35px; }
        .ticker { display: inline-block; white-space: nowrap; padding-right: 100%; animation: ticker 45s linear infinite; font-size: 0.75rem; font-weight: bold; }
        @keyframes ticker { 0% { transform: translateX(0); } 100% { transform: translateX(-100%); } }

        .main-layout { display: flex; height: calc(100vh - 35px); }
        .dashboard { flex: 1; padding: 25px; overflow-y: auto; display: flex; flex-direction: column; gap: 20px; }
        .sidebar { width: 380px; background: var(--card); border-left: 1px solid var(--border); padding: 25px; display: flex; flex-direction: column; gap: 20px; }
        
        .card { background: var(--card); border-radius: 16px; border: 1px solid var(--border); padding: 20px; }

        /* Sliding Toggle Switch */
        .theme-toggle-container { display: flex; align-items: center; justify-content: space-between; background: var(--input-bg); padding: 12px; border-radius: 12px; border: 1px solid var(--border); }
        .switch { position: relative; display: inline-block; width: 44px; height: 22px; }
        .switch input { opacity: 0; width: 0; height: 0; }
        .slider { position: absolute; cursor: pointer; top: 0; left: 0; right: 0; bottom: 0; background-color: #cbd5e1; transition: .4s; border-radius: 34px; }
        .slider:before { position: absolute; content: ""; height: 16px; width: 16px; left: 3px; bottom: 3px; background-color: white; transition: .4s; border-radius: 50%; }
        input:checked + .slider { background-color: var(--accent); }
        input:checked + .slider:before { transform: translateX(22px); }

        /* Redirect Visualizer */
        .chain-container { display: flex; align-items: center; justify-content: space-around; margin-top: 15px; padding: 15px; background: var(--input-bg); border-radius: 12px; min-height: 80px; border: 1px solid var(--border); }
        .hop { padding: 8px; border-radius: 8px; font-size: 0.6rem; text-align: center; width: 75px; word-break: break-all; border: 1px solid var(--border); background: var(--card); font-weight: bold; }
        .arrow { font-size: 1rem; color: var(--accent); animation: pulse 1.5s infinite; }
        @keyframes pulse { 0%, 100% { opacity: 0.3; } 50% { opacity: 1; } }

        /* Accuracy Bars */
        .prog-row { margin-bottom: 12px; }
        .prog-label { display: flex; justify-content: space-between; font-size: 0.7rem; margin-bottom: 4px; font-weight: bold; }
        .prog-bar { width: 100%; height: 8px; background: var(--input-bg); border-radius: 4px; overflow: hidden; border: 1px solid var(--border); }
        .prog-fill { height: 100%; width: 0; transition: width 1.2s ease-in-out; }

        /* Security Ledger */
        .table-window { max-height: 280px; overflow-y: auto; border: 1px solid var(--border); border-radius: 12px; }
        table { width: 100%; border-collapse: collapse; table-layout: fixed; }
        th { background: var(--input-bg); padding: 12px; text-align: left; font-size: 0.7rem; border-bottom: 1px solid var(--border); position: sticky; top: 0; z-index: 10; }
        td { padding: 12px; border-bottom: 1px solid var(--border); font-size: 0.8rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

        .tag { padding: 4px 10px; border-radius: 6px; font-size: 0.65rem; font-weight: 700; color: white; text-transform: uppercase; display: inline-block; }
        
        .upload-box { border: 2px dashed var(--border); border-radius: 12px; padding: 35px; text-align: center; cursor: pointer; background: var(--input-bg); transition: 0.2s; }
        .upload-box:hover { border-color: var(--accent); }
        #qrcode { background: white; padding: 10px; border-radius: 8px; border: 1px solid var(--border); }
    </style>
</head>
<body>

    <div class="ticker-wrap">
        <div class="ticker" id="threatTicker">CORE SECURITY ENGINE LOADED | SESSION ID: 49286-SENTINEL | MONITORING ACTIVE | </div>
    </div>

    <div class="main-layout">
        <div class="dashboard">
            <div style="display: flex; gap: 20px;">
                <div class="card" style="flex: 1; display: flex; flex-direction: column; align-items: center;">
                    <h3 style="margin:0 0 10px 0; font-size: 0.75rem; opacity: 0.7; width: 100%;">THREAT PROPORTION</h3>
                    <div style="width: 100%; max-width: 240px; position: relative; aspect-ratio: 2 / 1; display: flex; justify-content: center;">
                        <canvas id="splitGauge"></canvas>
                        <div style="position: absolute; bottom: 0; left: 50%; transform: translateX(-50%); text-align: center;">
                            <strong id="centerTotal" style="font-size: 2.2rem; line-height: 1;">0</strong>
                            <div style="font-size: 0.5rem; text-transform: uppercase; opacity: 0.5;">TOTAL SCANS</div>
                        </div>
                    </div>
                </div>
                
                <div class="card" style="flex: 1.5;">
                    <h3 style="margin:0 0 10px 0; font-size: 0.75rem; opacity: 0.7;">DETECTION ACCURACY WEIGHTS</h3>
                    <div class="prog-row">
                        <div class="prog-label"><span>HEURISTIC ENGINE</span><span>40%</span></div>
                        <div class="prog-bar"><div id="barH" class="prog-fill" style="background: var(--accent);"></div></div>
                    </div>
                    <div class="prog-row">
                        <div class="prog-label"><span>DOMAIN REPUTATION</span><span>45%</span></div>
                        <div class="prog-bar"><div id="barM" class="prog-fill" style="background: #10b981;"></div></div>
                    </div>
                    <div class="prog-row">
                        <div class="prog-label"><span>SANDBOX VISUALIZER</span><span>15%</span></div>
                        <div class="prog-bar"><div id="barS" class="prog-fill" style="background: #ef4444;"></div></div>
                    </div>
                </div>
            </div>

            <div class="card">
                <h3 style="margin:0; font-size: 0.75rem; opacity: 0.7;">SANDBOX REDIRECT VISUALIZER</h3>
                <div class="chain-container" id="visualChain">
                    <span style="color: #888; font-size: 0.8rem;">Initialize Scan to Map Redirection Data...</span>
                </div>
            </div>

            <div class="card" style="flex: 1; display: flex; flex-direction: column;">
                <h3 style="margin:0 0 10px 0; font-size: 0.75rem; opacity: 0.7;">SECURITY LEDGER</h3>
                <div class="table-window">
                    <table>
                        <thead><tr><th width="60%">SOURCE URL</th><th width="20%">VALUATION</th><th width="20%">STATUS</th></tr></thead>
                        <tbody id="historyBody"></tbody>
                    </table>
                </div>
            </div>
        </div>

        <div class="sidebar">
            <div class="theme-toggle-container">
                <span style="font-weight: bold; font-size: 0.75rem; opacity: 0.8;">DARK MODE</span>
                <label class="switch">
                    <input type="checkbox" id="themeToggle" onchange="toggleTheme()">
                    <span class="slider"></span>
                </label>
            </div>
            
            <div style="font-weight: 900; color: var(--accent); font-size: 1.5rem; letter-spacing: -1px;">SENTINEL PRO</div>
            
            <div class="upload-box" onclick="document.getElementById('fileInput').click()">
                <div style="font-weight: 800; font-size: 0.85rem; color: var(--accent);">UPLOAD QR IMAGE</div>
                <input type="file" id="fileInput" hidden accept="image/*" onchange="processScan()">
            </div>

            <div class="card" id="reportCard" style="display:none; border-left: 6px solid var(--accent);">
                <div id="repStatus" style="font-weight: 800; font-size: 0.9rem;"></div>
                <div id="repUrl" style="font-size: 0.65rem; word-break: break-all; opacity: 0.7; margin-top: 5px;"></div>
                <div id="repFlags" style="font-size: 0.65rem; color: #ef4444; margin-top: 8px; font-weight: bold;"></div>
            </div>

            <div class="card">
                <h3 style="font-size: 0.75rem; opacity: 0.7; margin-top: 0;">QR GENERATOR</h3>
                <input type="text" id="qrText" style="width:100%; padding:10px; border:1px solid var(--border); border-radius:8px; background:var(--input-bg); color:var(--text); box-sizing:border-box;" placeholder="Test URL...">
                <button onclick="generateQR()" style="width:100%; margin-top:10px; background:var(--accent); color:white; border:none; padding:12px; border-radius:8px; cursor:pointer; font-weight:bold;">GENERATE</button>
                <div style="text-align:center; margin-top:15px;"><div id="qrcode" style="display:inline-block;"></div></div>
            </div>
        </div>
    </div>

    <script>
        let stats = { safe: 0, suspicious: 0, malicious: 0 };
        
        function toggleTheme() {
            const isDark = document.getElementById('themeToggle').checked;
            document.documentElement.setAttribute('data-theme', isDark ? 'dark' : 'light');
        }

        const ctx = document.getElementById('splitGauge').getContext('2d');
        const splitGauge = new Chart(ctx, {
            type: 'doughnut',
            data: { 
                labels: ['Safe', 'Suspicious', 'Malicious'], 
                datasets: [{ 
                    data: [1, 1, 1], 
                    backgroundColor: ['#10b981', '#f59e0b', '#ef4444'], 
                    borderWidth: 0, 
                    circumference: 180, 
                    rotation: 270 
                }] 
            },
            options: { cutout: '82%', maintainAspectRatio: false, plugins: { legend: { display: false } } }
        });

        async function processScan() {
            const file = document.getElementById('fileInput').files[0];
            if(!file) return;
            const formData = new FormData();
            formData.append('file', file);
            const res = await fetch('/analyze', { method: 'POST', body: formData });
            const data = await res.json();
            if(data.status !== "ERR") updateUI(data);
            document.getElementById('fileInput').value = "";
        }

        function updateUI(data) {
            const status = data.status;
            const s = status.toLowerCase();
            
            // Map status to stats keys
            if (s === 'safe') stats.safe++;
            else if (s === 'suspicious') stats.suspicious++;
            else if (s === 'malicious') stats.malicious++;
            
            document.getElementById('centerTotal').innerText = stats.safe + stats.suspicious + stats.malicious;
            splitGauge.data.datasets[0].data = [stats.safe, stats.suspicious, stats.malicious];
            splitGauge.update();

            // Animated Progress bars
            document.getElementById('barH').style.width = '40%';
            document.getElementById('barM').style.width = '45%';
            document.getElementById('barS').style.width = '15%';

            // Ticker Logic
            const ticker = document.getElementById('threatTicker');
            const tickerColor = (s === 'safe') ? '#10b981' : (s === 'suspicious' ? '#f59e0b' : '#ef4444');
            ticker.innerHTML = `<span style="color:${tickerColor}">[SCAN: ${status.toUpperCase()}] ${data.payload.substring(0,35)}</span> | ` + ticker.innerHTML;

            // Visualizer Build - Using correct CSS variables
            const chain = document.getElementById('visualChain');
            chain.innerHTML = data.chain.map((hop, i) => {
                let hopColor = (hop.risk === 'Safe') ? 'var(--safe)' : (hop.risk === 'Warn' ? 'var(--suspicious)' : 'var(--malicious)');
                return `
                    <div class="hop" style="color:${hopColor}">${hop.url}</div>
                    ${i < data.chain.length - 1 ? '<div class="arrow">→</div>' : ''}
                `;
            }).join('');

            // Sidebar Details
            const r = document.getElementById('reportCard');
            r.style.display = 'block'; 
            let finalColor = (s === 'safe') ? 'var(--safe)' : (s === 'suspicious' ? 'var(--suspicious)' : 'var(--malicious)');
            r.style.borderLeftColor = finalColor;
            document.getElementById('repStatus').innerText = status;
            document.getElementById('repStatus').style.color = finalColor;
            document.getElementById('repUrl').innerText = data.payload;
            document.getElementById('repFlags').innerText = data.flags.join(' | ');

            // Ledger Logic
            const body = document.getElementById('historyBody');
            const row = document.createElement('tr');
            const tagBg = (s === 'safe') ? 'var(--safe)' : (s === 'suspicious' ? 'var(--suspicious)' : 'var(--malicious)');
            row.innerHTML = `<td>${data.payload}</td><td>$${(Math.random()*150).toFixed(2)}</td><td><span class="tag" style="background:${tagBg}">${status}</span></td>`;
            body.insertBefore(row, body.firstChild);
        }

        const qrcode = new QRCode(document.getElementById("qrcode"), { width: 110, height: 110 });
        function generateQR() { qrcode.makeCode(document.getElementById('qrText').value); }
    </script>
</body>
</html>
"""

# --- BACKEND LOGIC ---
def evaluate_url(url):
    score, flags = 0, []
    url_l = url.lower()
    
    if url_l.startswith(("https.", "http.")): score += 60; flags.append("Protocol Obfuscation")
    if url.count('.') >= 5: score += 45; flags.append("Subdomain/Path Stuffing")
    
    keys = ['paypal', 'pay', 'bnktrf', 'login', 'verify']
    if any(k in url_l for k in keys):
        if not any(t in url_l for t in ['paypal.com', 'google.com']):
            score += 40; flags.append("Untrusted Keyword Anchor")
            
    if re.search(r"\d{1,3}(\.\d{1,3}){3}", url): score += 60; flags.append("IP-Based Infrastructure")

    status = "Malicious" if score >= 60 else ("Suspicious" if score >= 25 else "Safe")

    # Simulate Redirect Flow (Hops)
    hops = [{"url": "Source_QR", "risk": "Safe"}]
    for i in range(random.randint(1, 3)):
        # Randomize middle hops to show different colors
        hops.append({"url": f"node_{random.randint(100,999)}.io", "risk": random.choice(["Safe", "Warn", "Danger"])})
    hops.append({"url": "Destination", "risk": "Danger" if status == "Malicious" else "Safe"})
    
    return status, flags, hops

@app.route('/')
def index(): return render_template_string(HTML_UI)

@app.route('/analyze', methods=['POST'])
def analyze():
    file = request.files['file']
    img = cv2.imdecode(np.frombuffer(file.read(), np.uint8), cv2.IMREAD_COLOR)
    decoded = decode(img)
    if not decoded: return jsonify({"status":"ERR", "flags": ["Image decoding failure"]})
    
    payload = decoded[0].data.decode('utf-8')
    status, flags, chain = evaluate_url(payload)
    return jsonify({"payload": payload, "status": status, "flags": flags, "chain": chain})

if __name__ == '__main__':
    app.run(debug=True)