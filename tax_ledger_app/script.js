lucide.createIcons();

function escapeHtml(text) {
    if (!text) return '';
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.toString().replace(/[&<>"']/g, function (m) { return map[m]; });
}

// Theme Toggle Logic
const themeToggle = document.getElementById('theme-toggle');
const body = document.body;

function updateThemeIcon(mode) {
    if (!themeToggle) return;
    const darkIcon = themeToggle.querySelector('.dark-icon');
    const lightIcon = themeToggle.querySelector('.light-icon');
    const themeText = themeToggle.querySelector('.theme-text');

    if (mode === 'dark') {
        darkIcon.style.display = 'none';
        lightIcon.style.display = 'block';
        themeText.innerText = 'Light Mode';
    } else {
        lightIcon.style.display = 'none';
        darkIcon.style.display = 'block';
        themeText.innerText = 'Dark Mode';
    }
}

if (themeToggle) {
    themeToggle.addEventListener('click', (e) => {
        e.preventDefault();
        const currentTheme = body.getAttribute('data-theme');
        let newMode = 'light';
        if (!currentTheme || currentTheme === 'light') {
            body.setAttribute('data-theme', 'dark');
            newMode = 'dark';
        } else {
            body.setAttribute('data-theme', 'light');
            newMode = 'light';
        }
        updateThemeIcon(newMode);
    });
}


// Tab Switching Logic with smooth animations
const navItems = document.querySelectorAll('.nav-links .nav-item[data-target]');
const views = document.querySelectorAll('.view');

navItems.forEach(item => {
    item.addEventListener('click', () => {
        if (item.classList.contains('active')) return;

        const targetId = item.getAttribute('data-target');

        // Remove active class from nav
        navItems.forEach(nav => nav.classList.remove('active'));
        item.classList.add('active');

        // Hide all views with animation
        views.forEach(view => {
            if (view.id !== targetId && view.classList.contains('active')) {
                view.classList.remove('active');
                // Wait for CSS transition before display: none
                setTimeout(() => {
                    if (!view.classList.contains('active')) {
                        view.style.display = 'none';
                    }
                }, 400); // 0.4s to match new CSS transition
            }
        });

        // Show target view
        const targetView = document.getElementById(targetId);

        // Slight delay out of fade-out to give a smooth cross-fade effect
        setTimeout(() => {
            targetView.style.display = 'block';
            void targetView.offsetWidth; // Trigger reflow
            targetView.classList.add('active');
        }, 100);
    });
});

// Drag and drop zone interactions
const dropZone = document.getElementById('drop-zone');
if (dropZone) {
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.add('dragover'), false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.remove('dragover'), false);
    });

    dropZone.addEventListener('drop', async (e) => {
        let dt = e.dataTransfer;
        let files = dt.files;
        if (files.length === 0) return;

        console.log("Files dropped:", files);

        // Simple UI feedback animation
        const title = dropZone.querySelector('.upload-title');
        const ogText = title.innerHTML;
        const iconDiv = dropZone.querySelector('.upload-icon');
        const ogIconHTML = iconDiv.innerHTML;

        iconDiv.innerHTML = '<i data-lucide="loader-circle" class="spin"></i>';
        lucide.createIcons();
        title.innerHTML = `<strong>Processing ${files.length} file(s)...</strong>`;
        dropZone.style.borderColor = "var(--success)";
        dropZone.style.background = "var(--success-bg)";

        for (let i = 0; i < files.length; i++) {
            const file = files[i];
            const formData = new FormData();
            formData.append("file", file);

            try {
                const response = await fetch('/api/upload', {
                    method: 'POST',
                    body: formData
                });
                const result = await response.json();
                console.log("Upload result:", result);

                // Refresh tables if successful
                if (result.status === "success") {
                    if (result.category.toLowerCase() === 'invoice') {
                        fetchInvoices();
                    } else if (result.category.toLowerCase() === 'bank statement') {
                        fetchBankStatements();
                    }
                }
            } catch (err) {
                console.error("Upload error:", err);
            }
        }

        setTimeout(() => {
            title.innerHTML = ogText;
            iconDiv.innerHTML = ogIconHTML;
            lucide.createIcons();
            dropZone.style.borderColor = "";
            dropZone.style.background = "";
        }, 2000);
    });

    // Handle file input selection (click to upload)
    const fileInput = document.getElementById('file-input');
    const clickUploadText = document.getElementById('click-upload-text');

    if (fileInput && clickUploadText) {
        // Trigger file dialogue on click
        dropZone.addEventListener('click', () => {
            fileInput.click();
        });

        // Prevent double trigger if clicking the bold text directly
        clickUploadText.addEventListener('click', (e) => {
            e.stopPropagation();
            fileInput.click();
        });

        fileInput.addEventListener('change', async (e) => {
            let files = e.target.files;
            if (files.length === 0) return;

            console.log("Files selected via click:", files);

            // Simple UI feedback animation
            const title = dropZone.querySelector('.upload-title');
            const ogText = title.innerHTML;
            const iconDiv = dropZone.querySelector('.upload-icon');
            const ogIconHTML = iconDiv.innerHTML;

            iconDiv.innerHTML = '<i data-lucide="loader-circle" class="spin"></i>';
            lucide.createIcons();
            title.innerHTML = `<strong>Processing ${files.length} file(s)...</strong>`;
            dropZone.style.borderColor = "var(--success)";
            dropZone.style.background = "var(--success-bg)";

            for (let i = 0; i < files.length; i++) {
                const file = files[i];
                const formData = new FormData();
                formData.append("file", file);

                try {
                    const response = await fetch('/api/upload', {
                        method: 'POST',
                        body: formData
                    });
                    const result = await response.json();
                    console.log("Upload result:", result);

                    // Refresh tables if successful
                    if (result.status === "success") {
                        if (result.category.toLowerCase() === 'invoice') {
                            fetchInvoices();
                        } else if (result.category.toLowerCase() === 'bank statement') {
                            fetchBankStatements();
                        }
                    }
                } catch (err) {
                    console.error("Upload error:", err);
                }
            }

            setTimeout(() => {
                title.innerHTML = ogText;
                iconDiv.innerHTML = ogIconHTML;
                lucide.createIcons();
                dropZone.style.borderColor = "";
                dropZone.style.background = "";
                // Reset input value so same file can be selected again
                fileInput.value = "";
            }, 2000);
        });
    }
}

// Data Fetching logic
let bankLedgerOptions = [];
let invoiceLedgerOptions = [];

async function loadLedgerOptions() {
    try {
        const bankRes = await fetch('/api/ledger/categories/bank-statements');
        if (bankRes.ok) {
            const data = await bankRes.json();
            if (data.ledgers && data.ledgers.length > 0) bankLedgerOptions = data.ledgers;
        }

        const invRes = await fetch('/api/ledger/categories/invoices');
        if (invRes.ok) {
            const data = await invRes.json();
            if (data.ledgers && data.ledgers.length > 0) invoiceLedgerOptions = data.ledgers;
        }
    } catch (err) {
        console.error("Failed to load options", err);
    }
}

function escapeHtml(unsafe) {
    if (!unsafe) return '';
    return unsafe.toString().replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#039;");
}

function getLedgerSelectHTML(category, description, currentVal = "Unassigned") {
    let optionsArr = category === 'bank-statements' ? bankLedgerOptions : invoiceLedgerOptions;

    // Provide some sensible fallbacks if DB returned 0 ledgers to get the user started
    if (!optionsArr || optionsArr.length === 0) {
        optionsArr = [
            "Sales/Revenue", "Cost of Goods Sold",
            "Office Supplies", "Bank Fees", "Utilities"
        ];
    }

    let finalOptions = new Set(["Unassigned"]);
    optionsArr.forEach(o => finalOptions.add(o));
    if (currentVal && currentVal !== "Unassigned") {
        finalOptions.add(currentVal);
    }

    let optionsHtml = Array.from(finalOptions).map(opt => `<option value="${escapeHtml(opt)}" ${opt === currentVal ? 'selected' : ''}>${escapeHtml(opt)}</option>`).join('');

    optionsHtml += `<option disabled>──────────</option>`;
    optionsHtml += `<option value="__CREATE_NEW__">+ Create New Ledger...</option>`;

    return `<select class="ledger-dropdown" data-category="${category}" data-desc="${escapeHtml(description)}" style="padding: 6px; border-radius: 6px; border: 1px solid var(--border-color); background: transparent; color: inherit; font-family: inherit; width: 100%; cursor: pointer;">
        ${optionsHtml}
    </select>`;
}

// Attach incremental learning to dropdown changes
document.addEventListener('change', async (e) => {
    if (e.target && e.target.classList.contains('ledger-dropdown')) {
        const select = e.target;
        const category = select.getAttribute('data-category');
        const desc = select.getAttribute('data-desc');
        let ledger = select.value;

        if (ledger === "__CREATE_NEW__") {
            const newLedger = prompt("Enter name for new Ledger category:");
            if (!newLedger || newLedger.trim() === "") {
                select.value = "Unassigned"; // Reset choice
                return;
            }
            ledger = newLedger.trim();

            // Add to global lists appropriately
            if (category === 'bank-statements' && !bankLedgerOptions.includes(ledger)) bankLedgerOptions.push(ledger);
            if (category === 'invoices' && !invoiceLedgerOptions.includes(ledger)) invoiceLedgerOptions.push(ledger);

            // Add as an option immediately inside the select dropdown so we don't lose value
            const newOpt = document.createElement("option");
            newOpt.value = ledger;
            newOpt.text = ledger;
            select.insertBefore(newOpt, select.querySelector('option[disabled]'));
            select.value = ledger;
        }

        if (ledger === "Unassigned") {
            select.closest('td').style.borderLeft = "";
            return;
        }

        try {
            const res = await fetch(`/api/ledger/learn/${category}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ description: desc, ledger: ledger })
            });
            console.log(`Learned: ${desc} -> ${ledger}`);

            // Visually show it was learned manually
            select.closest('td').style.borderLeft = "3px solid var(--primary)";
        } catch (err) {
            console.error("Incremental learning failed", err);
        }
    }
});

async function fetchBankStatements() {
    try {
        const response = await fetch('/api/data/bank-statements');
        if (!response.ok) return;
        const data = await response.json();
        const tbody = document.getElementById('bank-statements-tbody');
        if (!tbody) return;

        const emptyRow = document.getElementById('bank-empty-row');
        if (data.length > 0 && emptyRow) {
            emptyRow.style.display = 'none';
        }

        // Build rows from transactions
        tbody.innerHTML = '';
        let transactionsAdded = 0;

        data.forEach((parsedDoc, dIdx) => {
            const extractions = parsedDoc.extraction || {};
            const txns = extractions.Transactions || [];

            txns.forEach((txn, tIdx) => {
                const desc = (txn.description || '').toUpperCase();
                if (desc.includes("OPENING BALANCE") || desc.includes("CLOSING BALANCE")) {
                    return; // Skip these entries
                }
                transactionsAdded++;
                const tr = document.createElement('tr');
                const tDate = txn.transaction_date || txn.statement_date || '';
                tr.setAttribute('data-date', tDate);
                tr.setAttribute('data-doc-idx', dIdx);
                tr.setAttribute('data-txn-idx', tIdx);
                tr.innerHTML = `
                    <td style="text-align: center;"><input type="checkbox" class="row-checkbox"></td>
                    <td style="white-space: nowrap;">${tDate || '-'}</td>
                    <td data-field="party_name" data-value="${escapeHtml(txn.party_name || '')}">
                        <div class="party-container ${txn.representative_name ? 'needs-selection' : ''}" style="display: flex; flex-direction: column; gap: 4px;">
                            <div class="party-option selected" 
                                 style="padding: 6px 10px; border-radius: 6px; cursor: pointer; border: 1px solid transparent; font-size: 13px; background: #0284c7; color: #ffffff; display: flex; align-items: center; gap: 8px;"
                                 onclick="selectParty(event, this, '${escapeHtml(txn.party_name || '')}')">
                                <span class="select-dot" style="width: 8px; height: 8px; border-radius: 50%; background: #ffffff; flex-shrink: 0; border: 1px solid rgba(255,255,255,0.3);"></span>
                                <span style="font-weight: 600;">${txn.party_name || '-'}</span>
                            </div>
                            ${txn.representative_name ? `
                            <div class="party-option" 
                                 style="padding: 6px 10px; border-radius: 6px; cursor: pointer; border: 1px solid transparent; font-size: 13px; background: rgba(0,0,0,0.05); color: var(--text-main); display: flex; align-items: center; gap: 8px;"
                                 onclick="selectParty(event, this, '${escapeHtml(txn.representative_name)}')">
                                <span class="select-dot" style="width: 8px; height: 8px; border-radius: 50%; background: transparent; flex-shrink: 0; border: 1px solid rgba(0,0,0,0.1);"></span>
                                <span style="font-weight: 600;">${txn.representative_name}</span>
                            </div>` : ''}
                        </div>
                    </td>
                    <td>${txn.description || '-'}</td>
                    <td style="color:var(--error);">${txn.debit_amount || '-'}</td>
                    <td style="color:var(--success);">${txn.credit_amount || '-'}</td>
                    <td>${txn.balance_amount || '-'}</td>
                    <td>
                        ${getLedgerSelectHTML('bank-statements', txn.description || '')}
                    </td>
                `;
                tbody.appendChild(tr);
            });
        });

        const statsEl = document.querySelector('#bank-statements .footer-stats');
        if (statsEl) {
            statsEl.innerHTML = `Showing ${transactionsAdded} transactions <span class="dot credit"></span> Credit <span class="dot debit"></span> Debit`;
        }

        if (transactionsAdded === 0 && emptyRow) {
            tbody.appendChild(emptyRow);
            emptyRow.style.display = 'table-row';
        }

        lucide.createIcons();
        if (typeof applyFilters === "function") applyFilters();
    } catch (e) {
        console.error("Failed to fetch bank statements:", e);
    }
}

async function fetchInvoices() {
    try {
        const response = await fetch('/api/data/invoices');
        if (!response.ok) return;
        const data = await response.json();
        const tbody = document.getElementById('invoices-tbody');
        if (!tbody) return;

        const emptyRow = document.getElementById('invoice-empty-row');
        if (data.length > 0 && emptyRow) {
            emptyRow.style.display = 'none';
        }

        tbody.innerHTML = '';
        let transactionsAdded = 0;

        data.forEach((parsedDoc, dIdx) => {
            const extractions = parsedDoc.extraction || {};
            const txns = extractions.Transactions || [];

            txns.forEach((txn, tIdx) => {
                transactionsAdded++;
                const tr = document.createElement('tr');
                const tDate = txn.invoice_date || '';
                tr.setAttribute('data-date', tDate);
                tr.setAttribute('data-doc-idx', dIdx);
                tr.setAttribute('data-txn-idx', tIdx);
                tr.innerHTML = `
                    <td style="text-align: center;"><input type="checkbox" class="row-checkbox"></td>
                    <td data-field="reference_number">${txn.reference_number || '-'}</td>
                    <td data-field="date" style="white-space: nowrap;">${tDate || '-'}</td>
                    <td data-field="party_name" data-value="${escapeHtml(txn.party_name || '')}">
                        <div class="party-container ${txn.representative_name ? 'needs-selection' : ''}" style="display: flex; flex-direction: column; gap: 4px;">
                            <div class="party-option selected" 
                                 style="padding: 6px 10px; border-radius: 6px; cursor: pointer; border: 1px solid transparent; font-size: 13px; background: #0284c7; color: #ffffff; display: flex; align-items: center; gap: 8px;"
                                 onclick="selectParty(event, this, '${escapeHtml(txn.party_name || '')}')">
                                <span class="select-dot" style="width: 8px; height: 8px; border-radius: 50%; background: #ffffff; flex-shrink: 0; border: 1px solid rgba(255,255,255,0.3);"></span>
                                <span style="font-weight: 600;">${txn.party_name || '-'}</span>
                            </div>
                            ${txn.representative_name ? `
                            <div class="party-option" 
                                 style="padding: 6px 10px; border-radius: 6px; cursor: pointer; border: 1px solid transparent; font-size: 13px; background: rgba(0,0,0,0.05); color: var(--text-main); display: flex; align-items: center; gap: 8px;"
                                 onclick="selectParty(event, this, '${escapeHtml(txn.representative_name)}')">
                                <span class="select-dot" style="width: 8px; height: 8px; border-radius: 50%; background: transparent; flex-shrink: 0; border: 1px solid rgba(0,0,0,0.1);"></span>
                                <span style="font-weight: 600;">${txn.representative_name}</span>
                            </div>` : ''}
                        </div>
                    </td>
                    <td data-field="description">${txn.line_description || '-'}</td>
                    <td data-field="debit_amount" style="color:var(--error);">${txn.debit_amount ? (txn.debit_amount.toString().replace(/^-/, '')) : '-'}</td>
                    <td data-field="credit_amount" style="color:var(--success);">${txn.credit_amount ? (txn.credit_amount.toString().replace(/^-/, '')) : '-'}</td>
                    <td>
                        ${getLedgerSelectHTML('invoices', txn.line_description || txn.party_name || '')}
                    </td>
                `;
                tbody.appendChild(tr);
            });
        });

        const statsEl = document.querySelector('#invoices .footer-stats');
        if (statsEl) {
            statsEl.innerText = `Showing ${transactionsAdded} invoices`;
        }

        if (transactionsAdded === 0 && emptyRow) {
            tbody.appendChild(emptyRow);
            emptyRow.style.display = 'table-row';
        }

        lucide.createIcons();
        if (typeof applyFilters === "function") applyFilters();
    } catch (e) {
        console.error("Failed to fetch invoices:", e);
    }
}

// Initial fetch & Wire AI Actions
document.addEventListener('DOMContentLoaded', async () => {
    await loadLedgerOptions();
    fetchBankStatements();
    fetchInvoices();
    setupLedgerAIActions();
});

function setupLedgerAIActions() {
    // Helper to wire Historic Data uploads
    const wireHistoricUpload = (btnId, fileId, category) => {
        const btn = document.getElementById(btnId);
        const fileInput = document.getElementById(fileId);
        if (!btn || !fileInput) return;

        btn.addEventListener('click', () => fileInput.click());
        fileInput.addEventListener('change', async (e) => {
            const files = e.target.files;
            if (files.length === 0) return;

            const originalHTML = btn.innerHTML;
            btn.innerHTML = `<i data-lucide="loader-circle" class="spin"></i> Training...`;
            lucide.createIcons();

            const formData = new FormData();
            formData.append('file', files[0]);

            try {
                const res = await fetch(`/api/ledger/train/${category}`, {
                    method: 'POST',
                    body: formData
                });
                const data = await res.json();
                if (data.status === "success") {
                    alert(`${category} model successfully trained with historic data!`);
                } else {
                    alert(data.detail || "Training failed");
                }
            } catch (err) {
                console.error(err);
                alert("Error connecting to training endpoint.");
            }

            btn.innerHTML = originalHTML;
            lucide.createIcons();
            fileInput.value = '';
        });
    };

    wireHistoricUpload('btn-historic-bank', 'file-historic-bank', 'bank-statements');
    wireHistoricUpload('btn-historic-inv', 'file-historic-inv', 'invoices');

    // Helper to wire Preview Historic Data
    const wirePreview = (btnId, category) => {
        const btn = document.getElementById(btnId);
        if (!btn) return;
        btn.addEventListener('click', async () => {
            try {
                const res = await fetch(`/api/ledger/historic/${category}`);
                const data = await res.json();
                if (data.status === "success" && data.data && data.data.length > 0) {
                    let text = `Historical Memory (${data.data.length} records):\n\n`;
                    data.data.slice(0, 15).forEach(r => text += `- ${r.description} -> ${r.ledger}\n`);
                    if (data.data.length > 15) text += `\n...and ${data.data.length - 15} more.`;
                    alert(text);
                } else {
                    alert("No historic memory found for this category.");
                }
            } catch (err) {
                console.error(err);
                alert("Failed to load historical data.");
            }
        });
    };
    wirePreview('btn-preview-bank', 'bank-statements');
    wirePreview('btn-preview-inv', 'invoices');

    // Helper to wire Clear Historic Data
    const wireClear = (btnId, category) => {
        const btn = document.getElementById(btnId);
        if (!btn) return;
        btn.addEventListener('click', async () => {
            if (!confirm(`Are you sure you want to PURGE all AI learning and historical mapping for ${category}? This cannot be undone.`)) return;
            try {
                const res = await fetch(`/api/ledger/clear/${category}`, { method: 'POST' });
                const data = await res.json();
                if (data.status === "success") {
                    alert(`${category} history completely scrubbed and reset.`);
                } else {
                    alert("Failed to clear data.");
                }
            } catch (err) {
                console.error(err);
                alert("Error connecting to clear endpoint.");
            }
        });
    };
    wireClear('btn-clear-bank', 'bank-statements');
    wireClear('btn-clear-inv', 'invoices');

    // Helper to wire prediction execution
    const wirePredict = (btnId, category, tableBodyId) => {
        const btn = document.getElementById(btnId);
        if (!btn) return;

        btn.addEventListener('click', async () => {
            const tbody = document.getElementById(tableBodyId);
            if (!tbody) return;

            const selects = Array.from(tbody.querySelectorAll('.ledger-dropdown'));
            // Find inputs that are unassigned
            const unassigned = selects.filter(s => s.value === "Unassigned");
            if (unassigned.length === 0) {
                alert("All items already have an assigned ledger.");
                return;
            }

            const originalHTML = btn.innerHTML;
            btn.innerHTML = `<i data-lucide="loader-circle" class="spin"></i> Classifying...`;
            lucide.createIcons();

            const descriptions = unassigned.map(s => s.getAttribute('data-desc'));

            try {
                const res = await fetch(`/api/ledger/predict/${category}`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ descriptions: descriptions })
                });
                const data = await res.json();

                if (data.status === "success") {
                    let totalPredicted = 0;
                    data.predictions.forEach((pred, index) => {
                        if (pred.ledger) {
                            totalPredicted++;
                            const select = unassigned[index];

                            // Check if option exists in HTML, if not add it dynamically so it displays correctly
                            let optExists = Array.from(select.options).some(o => o.value === pred.ledger);
                            if (!optExists) {
                                const newOpt = document.createElement('option');
                                newOpt.value = pred.ledger;
                                newOpt.text = pred.ledger;
                                select.insertBefore(newOpt, select.querySelector('option[disabled]'));
                            }
                            select.value = pred.ledger;

                            // Highlight confident predictions visually
                            if (pred.confidence > 0.8) {
                                select.style.borderColor = "var(--success)";
                                select.style.backgroundColor = "var(--success-bg)";
                            } else {
                                select.style.borderColor = "var(--warning)";
                                select.style.backgroundColor = "var(--warning-bg)";
                            }
                        }
                    });

                    if (totalPredicted === 0) {
                        alert("The AI couldn't confidently predict any items automatically. Try selecting some ledgers manually first or uploading Historic Data to train it!");
                    } else {
                        console.log(`Successfully classified ${totalPredicted} items.`);
                    }
                }
            } catch (err) {
                console.error("Prediction failed:", err);
            }

            btn.innerHTML = originalHTML;
            lucide.createIcons();
        });
    };

    wirePredict('btn-run-bank', 'bank-statements', 'bank-statements-tbody');
    wirePredict('btn-run-inv', 'invoices', 'invoices-tbody');

    // Helper to wire Finalize
    const wireFinalize = (btnId, category, tableBodyId) => {
        const btn = document.getElementById(btnId);
        if (!btn) return;

        btn.addEventListener('click', async () => {
            const tbody = document.getElementById(tableBodyId);
            if (!tbody) return;

            const rows = tbody.querySelectorAll('tr:not([id*="empty-row"])');
            if (rows.length === 0) {
                alert("No transactions to finalize.");
                return;
            }

            const items = [];
            rows.forEach(row => {
                const select = row.querySelector('.ledger-dropdown');
                if (select) {
                    const desc = select.getAttribute('data-desc');
                    const ledger = select.value;
                    if (desc && ledger && ledger !== 'Unassigned') {
                        items.push({ description: desc, ledger: ledger });
                    }
                }
            });

            if (items.length === 0) {
                alert("Please assign at least one ledger before finalizing.");
                return;
            }

            const originalHTML = btn.innerHTML;
            btn.innerHTML = `<i data-lucide="loader-circle" class="spin"></i> Saving...`;
            lucide.createIcons();

            try {
                const res = await fetch(`/api/ledger/learn_batch/${category}`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ items: items })
                });
                const data = await res.json();

                if (data.status === "success") {
                    alert(`Successfully finalized and saved ${items.length} ledgers. These mappings will be remembered for future uploads.`);
                } else {
                    alert("Failed to finalize ledgers.");
                }
            } catch (err) {
                console.error("Finalize failed:", err);
                alert("Error connecting to finalize endpoint.");
            }

            btn.innerHTML = originalHTML;
            lucide.createIcons();
        });
    };

    wireFinalize('btn-finalize-bank', 'bank-statements', 'bank-statements-tbody');
    wireFinalize('btn-finalize-inv', 'invoices', 'invoices-tbody');
}

// Login Handling
const loginForm = document.getElementById('login-form');
const loginOverlay = document.getElementById('login-overlay');
const loginError = document.getElementById('login-error');

if (loginForm) {
    loginForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const email = document.getElementById('email').value;
        const pass = document.getElementById('password').value;

        if (email === 'admin@10xledger' && pass === '123') {
            // Success
            loginOverlay.style.opacity = '0';
            setTimeout(() => {
                loginOverlay.style.display = 'none';
                // Trigger reflow/re-init components if needed
                lucide.createIcons();
            }, 500);
        } else {
            // Error
            loginError.style.display = 'block';
            loginForm.classList.add('shake');
            setTimeout(() => {
                loginForm.classList.remove('shake');
            }, 400);
        }
    });
}

// Logout Handling
const btnLogout = document.getElementById('btn-logout');
if (btnLogout) {
    btnLogout.addEventListener('click', () => {
        // Show overlay again
        loginOverlay.style.display = 'flex';
        // Small delay to allow display:flex to apply before transition
        setTimeout(() => {
            loginOverlay.style.opacity = '1';
        }, 10);

        // Reset form
        document.getElementById('email').value = '';
        document.getElementById('password').value = '';
        loginError.style.display = 'none';
    });
}

// ----------------------------------------------------
// UI Logic: Filtering & Search
// ----------------------------------------------------
function applyFilters() {
    ['bank-statements', 'invoices'].forEach(category => {
        const searchInput = document.getElementById(category === 'bank-statements' ? 'bank-search' : 'inv-search');
        const partyInput = document.getElementById(category === 'bank-statements' ? 'bank-party-filter' : 'inv-party-filter');
        const dateFromInput = document.getElementById(category === 'bank-statements' ? 'bank-date-from' : 'inv-date-from');
        const dateToInput = document.getElementById(category === 'bank-statements' ? 'bank-date-to' : 'inv-date-to');
        const tbody = document.getElementById(`${category}-tbody`);
        if (!tbody || !searchInput) return;

        const searchText = (searchInput.value || '').toLowerCase();
        const partyText = (partyInput ? partyInput.value : '').toLowerCase();
        let fromDate = dateFromInput && dateFromInput.value ? new Date(dateFromInput.value) : null;
        let toDate = dateToInput && dateToInput.value ? new Date(dateToInput.value) : null;

        if (toDate) {
            toDate.setHours(23, 59, 59, 999);
        }

        const rows = tbody.querySelectorAll('tr:not([id*="empty-row"])');
        let visibleCount = 0;

        rows.forEach(row => {
            const rowText = row.innerText.toLowerCase();
            const matchesSearch = rowText.includes(searchText);

            let matchesParty = true;
            const partyCell = row.querySelector('td[data-field="party_name"]');
            if (partyCell) {
                const partyValue = (partyCell.getAttribute('data-value') || '').toLowerCase();
                if (partyText && !partyValue.includes(partyText)) matchesParty = false;
            }

            let matchesDate = true;
            const dateStr = row.getAttribute('data-date');
            if (dateStr && dateStr.length >= 7) {
                const rowDate = new Date(dateStr);
                if (!isNaN(rowDate)) {
                    if (fromDate && rowDate < fromDate) matchesDate = false;
                    if (toDate && rowDate > toDate) matchesDate = false;
                }
            }

            if (matchesSearch && matchesDate && matchesParty) {
                row.style.display = '';
                visibleCount++;
            } else {
                row.style.display = 'none';
            }
        });

        // Update stats
        const statsEl = document.querySelector(`#${category} .footer-stats`);
        if (statsEl) {
            statsEl.innerText = category === 'bank-statements'
                ? `Showing ${visibleCount} transactions`
                : `Showing ${visibleCount} invoices`;
        }
    });
}

function sortTransactions(category, colIndex) {
    const tbodyId = `${category}-tbody`;
    const tbody = document.getElementById(tbodyId);
    if (!tbody) return;

    const currentDir = tbody.getAttribute('data-sort-dir') || 'asc';
    const newDir = currentDir === 'asc' ? 'desc' : 'asc';
    tbody.setAttribute('data-sort-dir', newDir);

    const rows = Array.from(tbody.querySelectorAll('tr:not([id*="empty-row"])'));

    rows.sort((a, b) => {
        const valA = a.getAttribute('data-date') || '';
        const valB = b.getAttribute('data-date') || '';

        if (newDir === 'asc') {
            return valA.localeCompare(valB);
        } else {
            return valB.localeCompare(valA);
        }
    });

    rows.forEach(row => tbody.appendChild(row));
    console.log(`Sorted ${category} by date: ${newDir}`);
}
window.sortTransactions = sortTransactions;

['bank-search', 'bank-date-from', 'bank-date-to', 'bank-party-filter', 'inv-search', 'inv-date-from', 'inv-date-to', 'inv-party-filter'].forEach(id => {
    const el = document.getElementById(id);
    if (el) {
        el.addEventListener('input', applyFilters);
        el.addEventListener('change', applyFilters);
    }
});

// ----------------------------------------------------
// UI Logic: Export to JSON
// ----------------------------------------------------
function exportTableToJSON(category, btnId, tableBodyId) {
    const btn = document.getElementById(btnId);
    if (!btn) return;

    btn.addEventListener('click', () => {
        const tbody = document.getElementById(tableBodyId);
        if (!tbody) return;
        const rows = tbody.querySelectorAll('tr:not([id*="empty-row"])');
        const data = [];

        rows.forEach(row => {
            if (row.style.display === 'none') return; // Export only visible filtered rows
            const cells = row.querySelectorAll('td');
            const select = row.querySelector('.ledger-dropdown');
            const ledgerValue = select ? select.value : "Unassigned";

            if (category === 'bank-statements') {
                data.push({
                    "type": "Bank Statement",
                    "date": cells[1].innerText.trim(),
                    "description": cells[3].innerText.trim(),
                    "debit": cells[4].innerText.trim(),
                    "credit": cells[5].innerText.trim(),
                    "ledger": ledgerValue,
                    "party name": row.querySelector('td[data-field="party_name"]')?.getAttribute('data-value') || cells[2].innerText.trim()
                });
            } else {
                const partyCell = row.querySelector('td[data-field="party_name"]');
                const partyName = partyCell ? partyCell.getAttribute('data-value') : cells[3].innerText.trim();

                data.push({
                    "type": "Invoice",
                    "date": cells[2].innerText.trim(),
                    "description": cells[4].innerText.trim(),
                    "debit": cells[5].innerText.trim(),
                    "credit": cells[6].innerText.trim(),
                    "ledger": ledgerValue,
                    "party name": partyName
                });
            }
        });

        if (data.length === 0) {
            alert("No visible data to export!");
            return;
        }

        const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(data, null, 2));
        const downloadAnchorNode = document.createElement('a');
        downloadAnchorNode.setAttribute("href", dataStr);
        downloadAnchorNode.setAttribute("download", `${category}_export_${new Date().getTime()}.json`);
        document.body.appendChild(downloadAnchorNode); // required for firefox
        downloadAnchorNode.click();
        downloadAnchorNode.remove();
    });
}

exportTableToJSON('bank-statements', 'btn-export-bank', 'bank-statements-tbody');
exportTableToJSON('invoices', 'btn-export-inv', 'invoices-tbody');

// ----------------------------------------------------
// UI Logic: Clear Uploads
// ----------------------------------------------------
function wireClearUploads(category, btnId, fetchFn) {
    const btn = document.getElementById(btnId);
    if (!btn) return;
    btn.addEventListener('click', async () => {
        if (!confirm(`Are you sure you want to delete all uploaded ${category}? This cannot be undone.`)) return;
        try {
            const res = await fetch(`/api/data/clear/${category}`, { method: 'POST' });
            const data = await res.json();
            if (data.status === 'success') {
                alert(`Uploads for ${category} cleared.`);
                fetchFn(); // refresh table
            } else {
                alert('Failed to clear uploads.');
            }
        } catch (e) {
            console.error(e);
            alert('Error connecting to server.');
        }
    });
}
if (typeof fetchBankStatements === 'function') wireClearUploads('bank-statements', 'btn-clear-uploads-bank', fetchBankStatements);
if (typeof fetchInvoices === 'function') wireClearUploads('invoices', 'btn-clear-uploads-inv', fetchInvoices);

// ----------------------------------------------------
// UI Logic: Edit and Delete Entries
// ----------------------------------------------------

function wireEditAndDelete(category, btnEditId, btnSaveId, btnDeleteId, tbodyId, fetchFn) {
    const btnEdit = document.getElementById(btnEditId);
    const btnSave = document.getElementById(btnSaveId);
    const btnDelete = document.getElementById(btnDeleteId);
    const tbody = document.getElementById(tbodyId);

    if (!btnEdit || !btnSave || !btnDelete || !tbody) return;

    let isEditMode = false;

    // Toggle Edit Mode
    btnEdit.addEventListener('click', () => {
        isEditMode = !isEditMode;
        const rows = tbody.querySelectorAll('tr:not([id*="empty-row"])');

        if (isEditMode) {
            btnEdit.innerHTML = '<i data-lucide="x"></i> Cancel Edit';
            btnEdit.style.color = "var(--error)";
            btnEdit.style.borderColor = "var(--error)";
            btnSave.style.display = "inline-flex";

            rows.forEach(row => {
                const cells = row.querySelectorAll('td[data-field]');
                if (cells.length > 0) {
                    cells.forEach(cell => {
                        cell.setAttribute('contenteditable', 'true');
                        cell.style.border = "1px dashed #6b7280";
                        cell.style.padding = "4px";
                        cell.style.minWidth = "50px";
                        cell.setAttribute('data-original-val', cell.innerText.trim());
                    });
                } else {
                    // Fallback for bank statements lacking data-field
                    const tds = row.querySelectorAll('td');
                    [1, 2, 3, 4, 5].forEach(i => {
                        if (tds[i]) {
                            tds[i].setAttribute('contenteditable', 'true');
                            tds[i].style.border = "1px dashed #6b7280";
                            tds[i].style.padding = "4px";
                            tds[i].style.minWidth = "50px";
                            tds[i].setAttribute('data-original-val', tds[i].innerText.trim());

                            // Map index to field name
                            const fieldMap = { 1: 'date', 2: 'party_name', 3: 'description', 4: 'debit_amount', 5: 'credit_amount' };
                            tds[i].setAttribute('data-field', fieldMap[i]);
                        }
                    });
                }
            });
        } else {
            // Cancel Edit
            btnEdit.innerHTML = '<i data-lucide="edit-2"></i> Toggle Edit Mode';
            btnEdit.style.color = "var(--text-primary)";
            btnEdit.style.borderColor = "var(--border-color)";
            btnSave.style.display = "none";

            rows.forEach(row => {
                const cells = row.querySelectorAll('td[contenteditable="true"]');
                cells.forEach(cell => {
                    cell.removeAttribute('contenteditable');
                    cell.style.border = "";
                    cell.innerText = cell.getAttribute('data-original-val') || cell.innerText;
                });
            });
        }
        lucide.createIcons();
    });

    // Save Edits
    btnSave.addEventListener('click', async () => {
        const rows = tbody.querySelectorAll('tr:not([id*="empty-row"])');
        const updates = [];

        rows.forEach(row => {
            let hasChanges = false;
            const fields = {};
            const cells = row.querySelectorAll('td[contenteditable="true"]');

            cells.forEach(cell => {
                const fieldName = cell.getAttribute('data-field');
                const newVal = cell.innerText.trim();
                const oldVal = cell.getAttribute('data-original-val');

                if (newVal !== oldVal) {
                    hasChanges = true;
                }
                if (fieldName) {
                    fields[fieldName] = newVal;
                }
            });

            if (hasChanges) {
                updates.push({
                    doc_idx: parseInt(row.getAttribute('data-doc-idx')),
                    txn_idx: parseInt(row.getAttribute('data-txn-idx')),
                    fields: fields
                });
            }
        });

        if (updates.length === 0) {
            btnEdit.click(); // cancel edit mode
            return;
        }

        btnSave.innerHTML = '<i data-lucide="loader"></i> Saving...';
        btnSave.disabled = true;
        lucide.createIcons();

        try {
            const res = await fetch(`/api/data/update/${category}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(updates)
            });
            const data = await res.json();

            if (res.ok && data.status === 'success') {
                alert(`Successfully updated ${updates.length} entries.`);
                isEditMode = true; // force toggle off to reset
                btnEdit.click();
                fetchFn();
            } else {
                alert(`Error saving updates: ${data.detail || 'Unknown error'}`);
                btnEdit.click();
            }
        } catch (e) {
            console.error(e);
            alert("Error connecting to server.");
            btnEdit.click();
        } finally {
            btnSave.disabled = false;
            btnSave.innerHTML = '<i data-lucide="save"></i> Save Edits';
            lucide.createIcons();
        }
    });

    // Delete Selected
    btnDelete.addEventListener('click', async () => {
        const rows = tbody.querySelectorAll('tr:not([id*="empty-row"])');
        const deletes = [];

        rows.forEach(row => {
            if (row.style.display === 'none') return;
            const cbx = row.querySelector('.row-checkbox');
            if (cbx && cbx.checked) {
                deletes.push({
                    doc_idx: parseInt(row.getAttribute('data-doc-idx')),
                    txn_idx: parseInt(row.getAttribute('data-txn-idx'))
                });
            }
        });

        if (deletes.length === 0) {
            alert("No rows selected to delete!");
            return;
        }

        if (!confirm(`Are you sure you want to delete ${deletes.length} selected entries completely?`)) {
            return;
        }

        const originalText = btnDelete.innerHTML;
        btnDelete.innerHTML = '<i data-lucide="loader"></i> Deleting...';
        btnDelete.disabled = true;
        lucide.createIcons();

        try {
            const res = await fetch(`/api/data/delete/${category}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(deletes)
            });
            const data = await res.json();

            if (res.ok && data.status === 'success') {
                fetchFn();
                const selectAll = document.getElementById(category === 'invoices' ? 'inv-select-all' : 'bank-select-all');
                if (selectAll) selectAll.checked = false;
            } else {
                alert(`Error deleting entries: ${data.detail || 'Unknown error'}`);
            }
        } catch (e) {
            console.error(e);
            alert("Error connecting to server.");
        } finally {
            btnDelete.disabled = false;
            btnDelete.innerHTML = originalText;
            lucide.createIcons();
        }
    });
}

wireEditAndDelete('bank-statements', 'btn-edit-bank', 'btn-save-bank', 'btn-delete-bank', 'bank-statements-tbody', fetchBankStatements);
wireEditAndDelete('invoices', 'btn-edit-inv', 'btn-save-inv', 'btn-delete-inv', 'invoices-tbody', fetchInvoices);

// ----------------------------------------------------
// UI Logic: Checkboxes & Tally Integration
// ----------------------------------------------------

function wireSelectAll(selectAllId, tbodyId) {
    const selectAllCbx = document.getElementById(selectAllId);
    if (!selectAllCbx) return;

    selectAllCbx.addEventListener('change', (e) => {
        const tbody = document.getElementById(tbodyId);
        if (!tbody) return;
        const checkboxes = tbody.querySelectorAll('tr:not([id*="empty-row"]) .row-checkbox');
        checkboxes.forEach(cb => {
            if (cb.closest('tr').style.display !== 'none') {
                cb.checked = e.target.checked;
            }
        });
    });
}
wireSelectAll('bank-select-all', 'bank-statements-tbody');
wireSelectAll('inv-select-all', 'invoices-tbody');

function wirePushToTally(category, btnId, tbodyId) {
    const btn = document.getElementById(btnId);
    if (!btn) return;

    btn.addEventListener('click', async () => {
        const tbody = document.getElementById(tbodyId);
        if (!tbody) return;

        const rows = tbody.querySelectorAll('tr:not([id*="empty-row"])');
        const data = [];
        let totalChecked = 0;

        rows.forEach(row => {
            if (row.style.display === 'none') return;
            const cbx = row.querySelector('.row-checkbox');
            if (cbx && cbx.checked) {
                totalChecked++;
                const cells = row.querySelectorAll('td');
                const select = row.querySelector('.ledger-dropdown');
                const ledgerValue = select ? select.value : "Unassigned";

                if (category === 'bank-statements') {
                    data.push({
                        "type": "Bank Statement",
                        "date": cells[1].innerText.trim(),
                        "description": cells[3].innerText.trim(),
                        "debit": cells[4].innerText.trim(),
                        "credit": cells[5].innerText.trim(),
                        "ledger": ledgerValue,
                        "party name": row.querySelector('td[data-field="party_name"]')?.getAttribute('data-value') || cells[2].innerText.trim()
                    });
                } else {
                    const partyCell = row.querySelector('td[data-field="party_name"]');
                    const partyName = partyCell ? partyCell.getAttribute('data-value') : cells[3].innerText.trim();

                    data.push({
                        "type": "Invoice",
                        "date": cells[2].innerText.trim(),
                        "description": cells[4].innerText.trim(),
                        "debit": cells[5].innerText.trim(),
                        "credit": cells[6].innerText.trim(),
                        "ledger": ledgerValue,
                        "party name": partyName
                    });
                }
            }
        });

        if (data.length === 0) {
            alert("No rows selected to push to Tally!");
            return;
        }

        const originalText = btn.innerHTML;
        btn.innerHTML = '<i data-lucide="loader"></i> Pushing...';
        btn.disabled = true;
        lucide.createIcons();

        try {
            const res = await fetch('/api/tally/push', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ data: data })
            });
            const result = await res.json();

            if (res.ok && result.status === 'success') {
                alert(`Tally Push Complete!\nSuccessfully pushed: ${result.pushed}\nFailed: ${result.failed}\n\nCheck console for details.`);
                console.log("Tally Push Logs:", result.logs);
            } else {
                alert(`Error pushing to Tally: ${result.detail || result.message || 'Unknown error'}`);
            }
        } catch (e) {
            console.error(e);
            alert("Network error while pushing to Tally. Check connection.");
        } finally {
            btn.innerHTML = originalText;
            btn.disabled = false;
            lucide.createIcons();
        }
    });
}
wirePushToTally('bank-statements', 'btn-tally-bank', 'bank-statements-tbody');
wirePushToTally('invoices', 'btn-tally-inv', 'invoices-tbody');

// Tally Status Checker
async function checkTallyStatus() {
    try {
        const res = await fetch('/api/tally/status');
        const data = await res.json();
        const dot = document.getElementById('tally-dot');
        const text = document.getElementById('tally-text');

        if (dot && text) {
            if (data.status === 'success') { // if backend handles correctly
                if (data.connected) {
                    dot.style.background = 'var(--success)';
                    text.innerText = `Tally: Connected`;
                    text.style.color = 'var(--success)';
                } else {
                    dot.style.background = 'var(--error)';
                    text.innerText = `Tally: Disconnected`;
                    text.style.color = 'var(--error)';
                }
                text.title = data.url ? data.url : "";
            } else {
                dot.style.background = 'var(--error)';
                text.innerText = `Tally: Error`;
                text.style.color = 'var(--error)';
            }
        }
    } catch (e) {
        const dot = document.getElementById('tally-dot');
        const text = document.getElementById('tally-text');
        if (dot && text) {
            dot.style.background = 'var(--error)';
            text.innerText = `Tally: Error`;
            text.style.color = 'var(--error)';
        }
    }
}
// Helper to select party from options
function selectParty(event, el, value) {
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    const container = el.closest('.party-container');
    const td = el.closest('td');

    // Update selection classes and styles for all options in this container
    container.querySelectorAll('.party-option').forEach(opt => {
        opt.classList.remove('selected');
        // Unselected style
        opt.style.background = 'rgba(0,0,0,0.05)';
        opt.style.color = 'var(--text-main)';
        const dot = opt.querySelector('.select-dot');
        if (dot) {
            dot.style.background = 'transparent';
            dot.style.borderColor = 'rgba(0,0,0,0.1)';
        }
    });

    el.classList.add('selected');
    // Selected style
    el.style.background = '#0284c7';
    el.style.color = '#ffffff';
    const dot = el.querySelector('.select-dot');
    if (dot) {
        dot.style.background = '#ffffff';
        dot.style.borderColor = 'rgba(255,255,255,0.3)';
    }

    // Update cell value for extraction
    td.setAttribute('data-value', value);

    console.log(`Selected party: ${value}`);
}
window.selectParty = selectParty;

// Check initially and then every 10 seconds
checkTallyStatus();
setInterval(checkTallyStatus, 10000);
