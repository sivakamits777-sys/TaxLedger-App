const descInput = document.getElementById('description');
const ledgerInput = document.getElementById('ledger');
const matchBadge = document.getElementById('match-indicator');
const addBtn = document.getElementById('add-btn');
const recentList = document.getElementById('recent-list');

let debounceTimer;

// Real-time Prediction
descInput.addEventListener('input', (e) => {
    const description = e.target.value.trim();

    // Clear previous debounce
    clearTimeout(debounceTimer);

    // Reset UI state if empty
    if (!description) {
        ledgerInput.value = '';
        matchBadge.classList.remove('visible');
        return;
    }

    // Debounce API call (300ms)
    debounceTimer = setTimeout(async () => {
        try {
            const response = await fetch('/predict', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ description })
            });

            const data = await response.json();

            if (data.ledger && data.confidence > 0.0) { // Should adjust threshold if needed, but 0.0 covers any match
                ledgerInput.value = data.ledger;
                matchBadge.classList.add('visible');
                // You could also add a tooltip with the data.match source
            } else {
                // Don't clear if user has already typed something manually? 
                // For now, let's only clear if it was empty or auto-filled.
                // Simpler: Just clear match badge.
                matchBadge.classList.remove('visible');
            }
        } catch (error) {
            console.error('Prediction failed:', error);
        }
    }, 300);
});

// Remove badge if user manually changes ledger
ledgerInput.addEventListener('input', () => {
    matchBadge.classList.remove('visible');
});

// Add Entry
addBtn.addEventListener('click', async () => {
    const description = descInput.value.trim();
    const ledger = ledgerInput.value.trim();

    if (!description || !ledger) {
        alert("Please fill in both fields");
        return;
    }

    try {
        const response = await fetch('/add', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ description, ledger })
        });

        if (response.ok) {
            // Success animation or feedback
            addRecentItem(description, ledger);

            // Clear inputs
            descInput.value = '';
            ledgerInput.value = '';
            matchBadge.classList.remove('visible');
            descInput.focus();
        }
    } catch (error) {
        console.error('Add failed:', error);
        alert('Failed to save entry');
    }
});

// Recent List Logic
function addRecentItem(desc, cat) {
    const div = document.createElement('div');
    div.className = 'recent-item';
    div.innerHTML = `
        <span class="desc">${desc}</span>
        <span class="cat">${cat}</span>
    `;

    recentList.prepend(div);

    // Keep list short
    if (recentList.children.length > 10) {
        recentList.lastElementChild.remove();
    }
}

// Initial Load
async function loadRecent() {
    try {
        const response = await fetch('/recent');
        const data = await response.json();
        recentList.innerHTML = '';
        data.forEach(item => addRecentItem(item.description, item.ledger));
    } catch (e) {
        console.error("Failed to load recent items");
    }
}

loadRecent();
