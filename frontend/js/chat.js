const BASE_URL = "http://127.0.0.1:5000";

document.addEventListener('DOMContentLoaded', function() {
    // Check if user is logged in
    const userJson = localStorage.getItem("user");
    if (!userJson) {
        window.location.href = "login.html";
        return;
    }
    
    const user = JSON.parse(userJson);
    
    // Update welcome message
    document.getElementById("welcome").innerHTML = `Welcome ${user.name} (${user.role})`;
    
    // Load chat history
    loadChatHistory(user);
    
    // Add welcome message if no history
    addWelcomeMessage();
    
    // Setup enter key
    document.getElementById('chatInput').addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            sendMessage();
        }
    });
});

function addWelcomeMessage() {
    const messagesDiv = document.getElementById('chatMessages');
    
    // Only add if no messages
    if (messagesDiv.children.length === 0) {
        const welcomeMsg = createMessageElement(
            "bot", 
            "👋 Hello! I'm your AI Customs Assistant. How can I help you today?\n\nYou can ask me about:\n• 📦 HS Code classification\n• 💰 Duty estimates\n• 📄 Document requirements\n• 🚚 Shipment tracking\n• ⚠️ Compliance issues",
            new Date().toLocaleTimeString()
        );
        messagesDiv.appendChild(welcomeMsg);
        
        // Show initial suggestions
        showSuggestions([
            "What is HS code?",
            "How much duty for electronics?",
            "What documents needed?",
            "Track my shipment",
            "Restricted items list"
        ]);
    }
}

function createMessageElement(sender, text, time) {
    const div = document.createElement('div');
    div.className = `message ${sender}`;
    
    // Check if text contains confidence badge
    let displayText = text;
    let badgeHtml = '';
    
    // Simple formatting for bold text
    displayText = displayText.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    
    div.innerHTML = `
        <div class="message-content">
            ${displayText}
        </div>
        <div class="message-time">${time}</div>
    `;
    
    return div;
}

function addMessage(sender, text) {
    const messagesDiv = document.getElementById('chatMessages');
    const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    
    const messageEl = createMessageElement(sender, text, time);
    messagesDiv.appendChild(messageEl);
    
    // Scroll to bottom
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function showTypingIndicator() {
    const messagesDiv = document.getElementById('chatMessages');
    const indicator = document.createElement('div');
    indicator.className = 'message bot';
    indicator.id = 'typingIndicator';
    indicator.innerHTML = `
        <div class="typing-indicator">
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
        </div>
    `;
    messagesDiv.appendChild(indicator);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function removeTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) {
        indicator.remove();
    }
}

function showSuggestions(suggestionList) {
    const suggestionsDiv = document.getElementById('suggestions');
    suggestionsDiv.innerHTML = '';
    
    suggestionList.forEach(suggestion => {
        const chip = document.createElement('span');
        chip.className = 'suggestion-chip';
        chip.textContent = suggestion;
        chip.onclick = () => {
            document.getElementById('chatInput').value = suggestion;
            sendMessage();
        };
        suggestionsDiv.appendChild(chip);
    });
}

function sendMessage() {
    const input = document.getElementById('chatInput');
    const question = input.value.trim();
    const sendBtn = document.getElementById('sendBtn');
    
    if (!question) return;
    
    // Get user
    const userJson = localStorage.getItem("user");
    if (!userJson) {
        window.location.href = "login.html";
        return;
    }
    const user = JSON.parse(userJson);
    
    // Add user message to chat
    addMessage('user', question);
    
    // Clear input and disable
    input.value = '';
    sendBtn.disabled = true;
    
    // Show typing indicator
    showTypingIndicator();
    
    // Clear suggestions
    document.getElementById('suggestions').innerHTML = '';
    
    // Send to backend
    fetch(BASE_URL + "/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            question: question,
            email: user.email
        })
    })
    .then(res => res.json())
    .then(data => {
        // Remove typing indicator
        removeTypingIndicator();
        
        // Add bot response
        let responseText = data.answer;
        
        // Add confidence if available
        if (data.confidence) {
            responseText += `\n\n[Confidence: ${data.confidence}%]`;
        }
        
        // Add follow-up if available
        if (data.follow_up) {
            responseText += `\n\n💡 ${data.follow_up}`;
        }
        
        addMessage('bot', responseText);
        
        // Show suggestions
        if (data.suggestions && data.suggestions.length > 0) {
            showSuggestions(data.suggestions);
        } else {
            // Default suggestions
            showSuggestions([
                "What is HS code?",
                "How to calculate duty?",
                "Required documents",
                "Track shipment",
                "Compliance check"
            ]);
        }
        
        // Re-enable input
        sendBtn.disabled = false;
        input.focus();
    })
    .catch(err => {
        console.error("Chat error:", err);
        removeTypingIndicator();
        addMessage('bot', "Sorry, I'm having trouble connecting. Please try again.");
        sendBtn.disabled = false;
    });
}

function loadChatHistory(user) {
    fetch(BASE_URL + "/api/chat/history", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: user.email })
    })
    .then(res => res.json())
    .then(data => {
        const messagesDiv = document.getElementById('chatMessages');
        messagesDiv.innerHTML = ''; // Clear
        
        if (data.history && data.history.length > 0) {
            // Show last 5 messages
            const recentHistory = data.history.slice(-5);
            recentHistory.forEach(item => {
                addMessage('user', item.question);
                // Note: We don't store bot responses in history yet
            });
        }
        
        addWelcomeMessage();
    })
    .catch(err => console.error("Error loading history:", err));
}

function clearChat() {
    if (!confirm("Clear chat history?")) return;
    
    const userJson = localStorage.getItem("user");
    if (!userJson) return;
    
    const user = JSON.parse(userJson);
    
    fetch(BASE_URL + "/api/chat/clear", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: user.email })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            document.getElementById('chatMessages').innerHTML = '';
            addWelcomeMessage();
        }
    })
    .catch(err => console.error("Error clearing chat:", err));
}

function goBack() {
    window.location.href = "dashboard.html";
}