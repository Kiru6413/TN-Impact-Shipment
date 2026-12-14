// Language support
const translations = {
    en: {
        // Already defined in HTML, this is fallback
    },
    ta: {
        dashboard: 'டாஷ்போர்டு',
        upload: 'பதிவேற்றம்',
        tracking: 'கண்காணிப்பு',
        total_shipments: 'மொத்த சரக்குகள்',
        pending_review: 'நிலுவையில்',
        compliance_warnings: 'எச்சரிக்கைகள்',
        cleared: 'அனுமதிக்கப்பட்டவை',
        upload_new: 'புதிய சரக்கு பதிவேற்றவும்',
        view_history: 'வரலாற்றைக் காண்க',
        audit_logs: 'கண்காணிப்புப் பதிவுகள்',
        logout: 'வெளியேறு',
        welcome: 'வரவேற்கிறோம்'
    },
    hi: {
        dashboard: 'डैशबोर्ड',
        upload: 'अपलोड',
        tracking: 'ट्रैकिंग',
        total_shipments: 'कुल शिपमेंट',
        pending_review: 'लंबित समीक्षा',
        compliance_warnings: 'चेतावनी',
        cleared: 'मंजूरी',
        upload_new: 'नया शिपमेंट अपलोड करें',
        view_history: 'इतिहास देखें',
        audit_logs: 'ऑडिट लॉग',
        logout: 'लॉग आउट',
        welcome: 'स्वागत है'
    }
};

let currentLanguage = localStorage.getItem('language') || 'en';

function setLanguage(lang) {
    currentLanguage = lang;
    localStorage.setItem('language', lang);
    
    // Update all elements with data-i18n attribute
    document.querySelectorAll('[data-i18n]').forEach(element => {
        const key = element.getAttribute('data-i18n');
        if (translations[lang] && translations[lang][key]) {
            if (element.tagName === 'INPUT' || element.tagName === 'TEXTAREA') {
                element.placeholder = translations[lang][key];
            } else {
                element.innerText = translations[lang][key];
            }
        }
    });
    
    // Update HTML lang attribute
    document.documentElement.lang = lang;
}

function t(key) {
    if (translations[currentLanguage] && translations[currentLanguage][key]) {
        return translations[currentLanguage][key];
    }
    return key; // Fallback to key if translation not found
}

// Language selector component
function createLanguageSelector() {
    const selector = document.createElement('select');
    selector.id = 'languageSelector';
    selector.style.cssText = `
        padding: 8px 15px;
        border: 2px solid #e2e8f0;
        border-radius: 8px;
        background: white;
        cursor: pointer;
        font-size: 14px;
        margin-right: 15px;
    `;
    
    selector.innerHTML = `
        <option value="en">🇬🇧 English</option>
        <option value="ta">🇮🇳 தமிழ்</option>
        <option value="hi">🇮🇳 हिन्दी</option>
        <option value="zh">🇨🇳 中文</option>
    `;
    
    selector.value = currentLanguage;
    
    selector.addEventListener('change', (e) => {
        setLanguage(e.target.value);
        // Reload page to apply translations
        location.reload();
    });
    
    return selector;
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    // Add language selector to header if not exists
    const header = document.querySelector('.header') || document.querySelector('.auth-container');
    if (header && !document.getElementById('languageSelector')) {
        const selector = createLanguageSelector();
        header.appendChild(selector);
    }
    
    // Apply saved language
    setLanguage(currentLanguage);
});