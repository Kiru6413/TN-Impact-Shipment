const BASE_URL = "http://127.0.0.1:5000";

document.addEventListener("DOMContentLoaded", () => {
    const user = JSON.parse(localStorage.getItem("user"));

    if (!user) {
        alert("Login required");
        window.location.href = "login.html";
        return;
    }

    // ❌ EXPERT cannot access upload page
    if (user.role === "EXPERT") {
        alert("Experts cannot upload shipments.");
        window.location.href = "dashboard.html";
        return;
    }
    
    // Update welcome message with role badge
    const roleDisplay = {
        'ADMIN': '⚙️ Admin',
        'SHIPPER': '📦 Shipper'
    };
    
    document.getElementById("welcome").innerHTML = 
        `Welcome <strong>${user.name}</strong> <span style="background: #3b82f6; color: white; padding: 4px 10px; border-radius: 20px; font-size: 12px;">${roleDisplay[user.role] || user.role}</span> - ${user.email}`;
    
    // Setup drag and drop for file upload
    setupDragAndDrop();
    
    // Display file names when selected
    setupFileInputs();
});

// ========== FILE INPUT HANDLING ==========
function setupFileInputs() {
    const invoiceInput = document.getElementById('invoice');
    const packingInput = document.getElementById('packing');
    
    if (invoiceInput) {
        invoiceInput.addEventListener('change', function(e) {
            const fileName = e.target.files[0]?.name || '';
            document.getElementById('invoice-name').innerText = fileName ? `📄 Selected: ${fileName}` : '';
        });
    }
    
    if (packingInput) {
        packingInput.addEventListener('change', function(e) {
            const fileName = e.target.files[0]?.name || '';
            document.getElementById('packing-name').innerText = fileName ? `📦 Selected: ${fileName}` : '';
        });
    }
}

// ========== DRAG AND DROP FUNCTIONS ==========
function setupDragAndDrop() {
    const dropZone = document.getElementById('dropZone');
    if (!dropZone) return;
    
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
    });
    
    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }
    
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, highlight, false);
    });
    
    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, unhighlight, false);
    });
    
    function highlight() {
        dropZone.classList.add('highlight');
    }
    
    function unhighlight() {
        dropZone.classList.remove('highlight');
    }
    
    dropZone.addEventListener('drop', handleDrop, false);
    
    // Click to open file selector
    dropZone.addEventListener('click', () => {
        document.getElementById('invoice').click();
    });
}

function handleDrop(e) {
    const dt = e.dataTransfer;
    const files = dt.files;
    
    if (files.length > 0) {
        const file = files[0];
        const fileName = file.name.toLowerCase();
        
        // Smart assignment based on filename
        if (fileName.includes('invoice') || fileName.includes('inv')) {
            document.getElementById('invoice').files = files;
            document.getElementById('invoice-name').innerText = `📄 Selected: ${file.name}`;
        } else if (fileName.includes('pack') || fileName.includes('packing')) {
            document.getElementById('packing').files = files;
            document.getElementById('packing-name').innerText = `📦 Selected: ${file.name}`;
        } else {
            // If can't determine, ask user to assign
            alert(`File "${file.name}" - please assign it using the buttons below`);
        }
    }
}

// ========== QR CODE DOWNLOAD FUNCTION ==========
function downloadQR(qrBase64, filename) {
    const link = document.createElement('a');
    link.href = qrBase64;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

// ========== MAIN UPLOAD FUNCTION ==========
function uploadFiles() {
    const user = JSON.parse(localStorage.getItem("user"));
    
    // Check if user can upload
    if (user.role !== "ADMIN" && user.role !== "SHIPPER") {
        alert("Upload not allowed for this role.");
        return;
    }
    
    const invoiceFile = document.getElementById('invoice').files[0];
    const packingFile = document.getElementById('packing').files[0];
    
    if (!invoiceFile && !packingFile) {
        alert("Please select at least one file to upload");
        return;
    }
    
    // Show loading state with animation
    const uploadBtn = document.querySelector('.upload-btn');
    const originalText = uploadBtn.innerText;
    uploadBtn.innerHTML = '⏳ <span class="spinner"></span> Processing...';
    uploadBtn.disabled = true;
    
    // Clear previous results
    const aiSection = document.getElementById('aiSuggestionSection');
    const downloadSection = document.getElementById('downloadSection');
    const resultDiv = document.getElementById('result');
    
    if (aiSection) aiSection.style.display = 'none';
    if (downloadSection) downloadSection.style.display = 'none';
    if (resultDiv) resultDiv.innerHTML = '<div class="loading-message">🔄 Processing your documents with AI...</div>';
    
    const formData = new FormData();
    formData.append("user_email", user.email);
    formData.append("user_name", user.name);
    
    if (invoiceFile) {
        formData.append("invoice", invoiceFile);
    }
    
    if (packingFile) {
        formData.append("packing", packingFile);
    }
    
    fetch(BASE_URL + "/api/upload", {
        method: "POST",
        body: formData
    })
    .then(async res => {
        if (!res.ok) {
            throw new Error(`HTTP error! status: ${res.status}`);
        }
        const text = await res.text();
        try {
            return JSON.parse(text);
        } catch (e) {
            console.error("Raw response:", text);
            throw new Error("Server returned invalid JSON: " + text.substring(0, 100));
        }
    })
    .then(data => {
        console.log("Upload response:", data);
        
        if (data.message && data.message !== "Files processed successfully") {
            alert(data.message);
        }
        
        if (data.extracted_data) {
            // Display extracted data
            displayExtractedData(data.extracted_data);
            
            // Show AI suggestion section with enhanced explanation
            displayAISuggestions(data.extracted_data);
            
            // Show download links
            displayDownloadLinks(data);
            
            // Save last shipment for approval
            localStorage.setItem("lastShipment", JSON.stringify(data.extracted_data));
            
            // Scroll to AI suggestions
            document.getElementById('aiSuggestionSection').scrollIntoView({ behavior: 'smooth' });
        }
        
        // Show QR code if available
        if (data.qr_code) {
            // Create QR display section if not exists
            if (!document.getElementById('uploadQR')) {
                const qrSection = document.createElement('div');
                qrSection.id = 'uploadQR';
                qrSection.className = 'qr-section';
                qrSection.innerHTML = `
                    <style>
                        .qr-section {
                            background: linear-gradient(135deg, #f0f9ff, #e6f0fa);
                            border-radius: 16px;
                            padding: 25px;
                            margin: 30px 0;
                            border: 2px solid #3b82f6;
                            animation: slideUp 0.5s ease;
                        }
                        .qr-title {
                            display: flex;
                            align-items: center;
                            gap: 12px;
                            margin-bottom: 20px;
                        }
                        .qr-title span {
                            font-size: 32px;
                        }
                        .qr-title h3 {
                            margin: 0;
                            color: #1e293b;
                            font-size: 20px;
                        }
                        .qr-info {
                            color: #475569;
                            font-size: 14px;
                            text-align: center;
                            margin: 10px 0;
                        }
                        .qr-actions {
                            display: flex;
                            gap: 15px;
                            justify-content: center;
                            margin-top: 20px;
                        }
                        .qr-action-btn {
                            padding: 10px 20px;
                            border-radius: 30px;
                            text-decoration: none;
                            font-weight: 600;
                            font-size: 14px;
                            transition: all 0.3s;
                            display: inline-flex;
                            align-items: center;
                            gap: 8px;
                        }
                        .qr-action-btn.download {
                            background: linear-gradient(135deg, #3b82f6, #2563eb);
                            color: white;
                            border: none;
                        }
                        .qr-action-btn:hover {
                            transform: translateY(-2px);
                            box-shadow: 0 8px 15px rgba(59, 130, 246, 0.3);
                        }
                    </style>
                    <div class="qr-title">
                        <span>📱</span>
                        <h3>Your Shipment QR Code</h3>
                    </div>
                    <img id="uploadQrImage" src="" alt="QR Code" style="max-width: 200px; margin: 15px auto; display: block; border-radius: 12px; box-shadow: 0 10px 20px rgba(0,0,0,0.1);">
                    <p id="uploadQrId" class="qr-info"></p>
                    <div class="qr-actions">
                        <a id="downloadUploadQr" href="#" class="qr-action-btn download" download>
                            <span>📥</span> Download QR
                        </a>
                    </div>
                `;
                
                // Insert after AI suggestion section
                const aiSection = document.getElementById('aiSuggestionSection');
                aiSection.parentNode.insertBefore(qrSection, aiSection.nextSibling);
            }
            
            // Update QR code
            document.getElementById('uploadQrImage').src = data.qr_code;
            document.getElementById('uploadQrId').innerHTML = `Shipment ID: <strong>${data.extracted_data.shipment_id}</strong>`;
            document.getElementById('downloadUploadQr').onclick = function(e) {
                e.preventDefault();
                downloadQR(data.qr_code, `qr_${data.extracted_data.shipment_id}.png`);
            };
            
            document.getElementById('uploadQR').style.display = 'block';
        }
        
        // Reset button
        uploadBtn.innerHTML = '🚀 Upload & Process';
        uploadBtn.disabled = false;
    })
    .catch(error => {
        console.error("Upload error:", error);
        if (resultDiv) resultDiv.innerHTML = `<div class="error-message">❌ Error: ${error.message}</div>`;
        uploadBtn.innerHTML = '🚀 Upload & Process';
        uploadBtn.disabled = false;
        alert("Upload failed: " + error.message);
    });
}

// ========== ENHANCED DISPLAY FUNCTIONS ==========
function displayExtractedData(data) {
    const resultDiv = document.getElementById('result');
    if (resultDiv) {
        // Format the JSON nicely
        const formattedJson = JSON.stringify(data, null, 2);
        resultDiv.innerHTML = `<pre class="json-display">${formattedJson}</pre>`;
    }
}

function displayAISuggestions(data) {
    const section = document.getElementById('aiSuggestionSection');
    if (!section) return;
    
    const hsCodeDisplay = document.getElementById('hsCodeDisplay');
    const confidenceDisplay = document.getElementById('confidenceDisplay');
    const confidenceBar = document.getElementById('confidenceBar');
    
    // Handle both string and object explanation formats
    let explanationData = data.hs_explanation;
    let summary = '';
    let actionItems = [];
    let supportingEvidence = [];
    
    if (typeof explanationData === 'object' && explanationData !== null) {
        // New structured format
        summary = explanationData.summary || 'No summary available';
        actionItems = explanationData.action_items || [];
        supportingEvidence = explanationData.supporting_evidence || [];
    } else {
        // Old string format - convert to structured
        summary = explanationData || 'No explanation available';
        actionItems = [
            "✓ Verify product details match HS code description",
            "✓ Check for any applicable trade agreements",
            "📋 Ensure all required documentation is complete"
        ];
        supportingEvidence = [
            `🔍 Based on: ${data.product_name || 'product'} description`,
            `📊 Confidence: ${data.hs_confidence || '0%'}`,
            "✓ AI keyword matching completed"
        ];
    }
    
    // Update basic info
    if (hsCodeDisplay) hsCodeDisplay.innerText = data.hs_code || 'N/A';
    if (confidenceDisplay) confidenceDisplay.innerText = data.hs_confidence || '0%';
    
    // Update confidence bar
    const confidenceValue = parseInt(data.hs_confidence) || 0;
    if (confidenceBar) confidenceBar.style.width = confidenceValue + '%';
    
    // Color based on confidence
    const confidenceColor = confidenceValue >= 80 ? '#059669' : 
                           confidenceValue >= 50 ? '#d97706' : '#dc2626';
    if (confidenceDisplay) confidenceDisplay.style.color = confidenceColor;
    if (confidenceBar) confidenceBar.style.background = `linear-gradient(90deg, ${confidenceColor}, ${confidenceColor}dd)`;
    
    // Build enhanced HTML for explanation
    const explanationHtml = `
        <div class="explanation-container">
            <!-- Summary Section -->
            <div class="explanation-summary" style="background: #f8fafc; padding: 15px; border-radius: 8px; margin-bottom: 20px;">
                <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 10px;">
                    <span style="font-size: 20px;">📝</span>
                    <h4 style="margin: 0; color: #1e293b;">AI Analysis Summary</h4>
                </div>
                <p style="margin: 0; color: #334155; line-height: 1.6; font-size: 15px;">
                    ${summary}
                </p>
            </div>
            
            <!-- Action Items Section -->
            <div class="action-items" style="background: #f0f9ff; padding: 15px; border-radius: 8px; margin-bottom: 20px; border-left: 4px solid #3b82f6;">
                <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 15px;">
                    <span style="font-size: 20px;">✅</span>
                    <h4 style="margin: 0; color: #1e293b;">Required Actions</h4>
                </div>
                <ul style="margin: 0; padding-left: 20px; color: #334155;">
                    ${actionItems.map(item => `<li style="margin: 8px 0; line-height: 1.5;">${item}</li>`).join('')}
                </ul>
            </div>
            
            <!-- Supporting Evidence Section -->
            <div class="supporting-evidence" style="background: #fff7ed; padding: 15px; border-radius: 8px; margin-bottom: 20px; border-left: 4px solid #f59e0b;">
                <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 15px;">
                    <span style="font-size: 20px;">📊</span>
                    <h4 style="margin: 0; color: #1e293b;">Supporting Evidence</h4>
                </div>
                <ul style="margin: 0; padding-left: 20px; color: #334155;">
                    ${supportingEvidence.map(item => `<li style="margin: 8px 0; line-height: 1.5;">${item}</li>`).join('')}
                </ul>
            </div>
            
            <!-- Expert Review Note for High Confidence -->
            ${confidenceValue >= 80 ? `
                <div class="expert-note" style="background: #dcfce7; padding: 12px; border-radius: 8px; margin-top: 15px; border-left: 4px solid #059669;">
                    <div style="display: flex; align-items: center; gap: 10px;">
                        <span style="font-size: 20px;">✅</span>
                        <div>
                            <strong style="color: #166534;">High Confidence Recommendation</strong>
                            <p style="margin: 5px 0 0 0; color: #166534; font-size: 14px;">
                                AI is highly confident. Quick verification recommended before approval.
                            </p>
                        </div>
                    </div>
                </div>
            ` : confidenceValue >= 50 ? `
                <div class="expert-note" style="background: #fef9c3; padding: 12px; border-radius: 8px; margin-top: 15px; border-left: 4px solid #d97706;">
                    <div style="display: flex; align-items: center; gap: 10px;">
                        <span style="font-size: 20px;">⚠️</span>
                        <div>
                            <strong style="color: #854d0e;">Medium Confidence - Review Required</strong>
                            <p style="margin: 5px 0 0 0; color: #854d0e; font-size: 14px;">
                                Please verify the HS code against product specifications.
                            </p>
                        </div>
                    </div>
                </div>
            ` : `
                <div class="expert-note" style="background: #fee2e2; padding: 12px; border-radius: 8px; margin-top: 15px; border-left: 4px solid #dc2626;">
                    <div style="display: flex; align-items: center; gap: 10px;">
                        <span style="font-size: 20px;">❗</span>
                        <div>
                            <strong style="color: #991b1b;">Low Confidence - Expert Review Mandatory</strong>
                            <p style="margin: 5px 0 0 0; color: #991b1b; font-size: 14px;">
                                Manual classification required. Please consult customs tariff book.
                            </p>
                        </div>
                    </div>
                </div>
            `}
        </div>
    `;
    
    // Update the explanation display
    const explanationDisplay = document.getElementById('explanationDisplay');
    if (explanationDisplay) {
        explanationDisplay.innerHTML = explanationHtml;
    }
    
    section.style.display = 'block';
}

function displayDownloadLinks(data) {
    const section = document.getElementById('downloadSection');
    if (!section) return;
    
    const baseUrl = BASE_URL + "/api/outputs/";
    
    // Reset all links
    const links = {
        excel: document.getElementById('excelLink'),
        pdf: document.getElementById('pdfLink'),
        invoice: document.getElementById('invoiceLink'),
        packing: document.getElementById('packingLink'),
        customs: document.getElementById('customsLink')
    };
    
    // Hide all first
    Object.values(links).forEach(link => {
        if (link) link.style.display = 'none';
    });
    
    // Show and set links based on what's available
    let anyLinkVisible = false;
    
    if (data.excel && links.excel) {
        links.excel.href = baseUrl + data.excel;
        links.excel.style.display = 'inline-block';
        links.excel.download = data.excel;
        anyLinkVisible = true;
    }
    
    if (data.pdf && links.pdf) {
        links.pdf.href = baseUrl + data.pdf;
        links.pdf.style.display = 'inline-block';
        links.pdf.download = data.pdf;
        anyLinkVisible = true;
    }
    
    if (data.documents) {
        if (data.documents.invoice && links.invoice) {
            links.invoice.href = baseUrl + data.documents.invoice;
            links.invoice.style.display = 'inline-block';
            links.invoice.download = data.documents.invoice;
            anyLinkVisible = true;
        }
        
        if (data.documents.packing_list && links.packing) {
            links.packing.href = baseUrl + data.documents.packing_list;
            links.packing.style.display = 'inline-block';
            links.packing.download = data.documents.packing_list;
            anyLinkVisible = true;
        }
        
        if (data.documents.customs_declaration && links.customs) {
            links.customs.href = baseUrl + data.documents.customs_declaration;
            links.customs.style.display = 'inline-block';
            links.customs.download = data.documents.customs_declaration;
            anyLinkVisible = true;
        }
    }
    
    if (anyLinkVisible) {
        section.style.display = 'block';
    }
}

// ========== NAVIGATION FUNCTIONS ==========
function goUpload() {
    const user = JSON.parse(localStorage.getItem("user"));
    
    if (user.role === "EXPERT") {
        alert("Experts cannot upload documents.");
        return;
    }
    
    window.location.href = "upload.html";
}

function viewHistory() {
    window.location.href = "dashboard.html";
}

function logout() {
    if (confirm("Are you sure you want to logout?")) {
        localStorage.clear();
        window.location.href = "login.html";
    }
}

function back() {
    window.location.href = "dashboard.html";
}

// ========== CAMERA FUNCTIONS ==========
let stream = null;

function openCamera() {
    const video = document.getElementById('camera');
    const controls = document.getElementById('cameraControls');
    
    // Check if browser supports camera
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        alert("Your browser doesn't support camera access");
        return;
    }
    
    // Request camera access
    navigator.mediaDevices.getUserMedia({ video: true })
        .then(function(videoStream) {
            stream = videoStream;
            video.srcObject = stream;
            video.classList.add('active');
            controls.style.display = 'flex';
            
            // Hide result if any
            document.getElementById('photoResult').innerHTML = '';
        })
        .catch(function(error) {
            console.error("Camera error:", error);
            alert("Could not access camera: " + error.message);
        });
}

function closeCamera() {
    const video = document.getElementById('camera');
    const controls = document.getElementById('cameraControls');
    
    if (stream) {
        stream.getTracks().forEach(track => track.stop());
        stream = null;
    }
    
    video.classList.remove('active');
    video.srcObject = null;
    controls.style.display = 'none';
}

function capturePhoto() {
    const video = document.getElementById('camera');
    const canvas = document.getElementById('photoCanvas');
    const photoResult = document.getElementById('photoResult');
    
    // Set canvas size to video dimensions
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    
    // Draw video frame to canvas
    const context = canvas.getContext('2d');
    context.drawImage(video, 0, 0, canvas.width, canvas.height);
    
    // Convert to blob for upload
    canvas.toBlob(function(blob) {
        // Show loading
        photoResult.innerHTML = `
            <div style="text-align: center; padding: 20px;">
                <div class="spinner-large"></div>
                <p style="color: #667eea;">🔍 AI analyzing product image...</p>
            </div>
        `;
        
        // Upload to server
        uploadPhotoForClassification(blob);
    }, 'image/jpeg', 0.9);
    
    // Optionally show preview
    const photoPreview = document.createElement('img');
    photoPreview.src = canvas.toDataURL('image/jpeg');
    photoPreview.className = 'photo-preview';
    
    // Close camera after capture
    closeCamera();
}

function uploadPhotoForClassification(imageBlob) {
    const user = JSON.parse(localStorage.getItem("user"));
    const formData = new FormData();
    
    // Create a file from blob
    const file = new File([imageBlob], "product_photo.jpg", { type: "image/jpeg" });
    formData.append("image", file);
    
    fetch(BASE_URL + "/api/classify-image", {
        method: "POST",
        body: formData
    })
    .then(res => res.json())
    .then(data => {
        if (data.error) {
            showPhotoError(data.error);
            return;
        }
        
        // Display result with style
        showPhotoResult(data);
        
        // Auto-fill product name in invoice (optional)
        suggestProductFromImage(data);
    })
    .catch(error => {
        console.error("Classification error:", error);
        showPhotoError("Failed to analyze image");
    });
}

function showPhotoResult(data) {
    const photoResult = document.getElementById('photoResult');
    
    // Confidence color
    const confidenceColor = data.color || '#667eea';
    
    photoResult.innerHTML = `
        <div style="background: linear-gradient(135deg, #f8fafc, #f1f5f9); 
                    border-radius: 16px; padding: 25px; margin-top: 20px;
                    border: 2px solid ${confidenceColor};">
            
            <div style="display: flex; align-items: center; gap: 15px; margin-bottom: 20px;">
                <span style="font-size: 32px;">📸</span>
                <h3 style="margin: 0; color: #1e293b;">AI Image Analysis Result</h3>
                <span style="background: ${confidenceColor}; color: white; 
                           padding: 4px 12px; border-radius: 30px; 
                           font-size: 12px; font-weight: 600;">
                    ${data.level} CONFIDENCE
                </span>
            </div>
            
            <div style="display: flex; gap: 30px; align-items: center; flex-wrap: wrap;">
                <div style="background: white; padding: 20px; border-radius: 12px; 
                            text-align: center; min-width: 150px;">
                    <div style="font-size: 14px; color: #64748b;">Suggested HS Code</div>
                    <div style="font-size: 42px; font-weight: 700; color: ${confidenceColor};">
                        ${data.hs_code}
                    </div>
                </div>
                
                <div style="flex: 1;">
                    <div style="margin-bottom: 15px;">
                        <div style="display: flex; justify-content: space-between; margin-bottom: 5px;">
                            <span style="font-size: 14px; color: #64748b;">Confidence</span>
                            <span style="font-weight: 600; color: ${confidenceColor};">
                                ${data.confidence_display}
                            </span>
                        </div>
                        <div style="height: 8px; background: #e2e8f0; border-radius: 6px; overflow: hidden;">
                            <div style="width: ${data.confidence}%; height: 100%; 
                                       background: ${confidenceColor}; border-radius: 6px;
                                       transition: width 0.5s ease;"></div>
                        </div>
                    </div>
                    
                    <p style="color: #334155; margin: 10px 0;">
                        <strong>Analysis:</strong> ${data.explanation}
                    </p>
                    
                    <p style="color: #64748b; font-size: 13px; margin: 5px 0;">
                        📐 Image: ${data.image_info?.width || 'N/A'} x ${data.image_info?.height || 'N/A'} pixels
                    </p>
                    
                    <button onclick="useImageResult('${data.hs_code}', ${data.confidence})" 
                            style="background: ${confidenceColor}; color: white; 
                                   border: none; padding: 10px 20px; 
                                   border-radius: 8px; cursor: pointer; margin-top: 15px;
                                   font-weight: 600;">
                        ✅ Use This HS Code
                    </button>
                </div>
            </div>
        </div>
    `;
}

function useImageResult(hsCode, confidence) {
    // Fill the AI suggestion section with this result
    document.getElementById('hsCodeDisplay').innerText = hsCode;
    document.getElementById('confidenceDisplay').innerText = confidence + '%';
    document.getElementById('confidenceBar').style.width = confidence + '%';
    
    // Show AI section
    document.getElementById('aiSuggestionSection').style.display = 'block';
    
    // Scroll to it
    document.getElementById('aiSuggestionSection').scrollIntoView({ behavior: 'smooth' });
    
    // Show success message
    alert(`✅ HS Code ${hsCode} set from image! Now upload invoice to complete.`);
}

function showPhotoError(message) {
    document.getElementById('photoResult').innerHTML = `
        <div style="background: #fee2e2; border-radius: 12px; padding: 20px; 
                    border-left: 5px solid #dc2626; margin-top: 20px;">
            <div style="display: flex; align-items: center; gap: 10px;">
                <span style="font-size: 24px;">❌</span>
                <div>
                    <strong style="color: #991b1b;">Analysis Failed</strong>
                    <p style="margin: 5px 0 0 0; color: #b91c1c;">${message}</p>
                </div>
            </div>
        </div>
    `;
}

function suggestProductFromImage(data) {
    // Optional: Auto-fill product name based on HS code
    const hsToProduct = {
        '8517': 'Electronic Device',
        '8471': 'Computer/Laptop',
        '6403': 'Footwear',
        '6109': 'Apparel',
        '9018': 'Medical Device',
        '9503': 'Toy'
    };
    
    const suggestedProduct = hsToProduct[data.hs_code] || 'Product from image';
    
    // You could add this to a hidden field or show suggestion
    console.log("Suggested product:", suggestedProduct);
}

// Make functions globally available
window.uploadFiles = uploadFiles;
window.back = back;
window.logout = logout;
window.viewHistory = viewHistory;
window.goUpload = goUpload;
window.openCamera = openCamera;
window.closeCamera = closeCamera;
window.capturePhoto = capturePhoto;
window.useImageResult = useImageResult;
window.downloadQR = downloadQR;