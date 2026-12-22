/**
 * Recipe Assistant AI - Main Frontend Script
 * Powers Floating AI Chef Drawer, Web Speech API (STT/TTS),
 * Trie Autocomplete, and Persistent AJAX Favorites.
 */

document.addEventListener('DOMContentLoaded', () => {
    initChatDrawer();
    initAutocomplete();
    initFavoriteButtons();
});

/* ==========================================================================
   Toast Notification System
   ========================================================================== */
function showToast(message, icon = 'fa-check-circle') {
    let toast = document.getElementById('appToast');
    if (!toast) {
        toast = document.createElement('div');
        toast.id = 'appToast';
        toast.className = 'toast-custom';
        document.body.appendChild(toast);
    }
    toast.innerHTML = `<i class="fas ${icon}"></i> <span>${message}</span>`;
    toast.classList.add('show');
    setTimeout(() => {
        toast.classList.remove('show');
    }, 3200);
}

/* ==========================================================================
   Persistent AJAX Favorites Toggle
   ========================================================================== */
function initFavoriteButtons() {
    document.querySelectorAll('.recipe-fav-btn').forEach(btn => {
        btn.addEventListener('click', async (e) => {
            e.preventDefault();
            e.stopPropagation();

            const recipeId = btn.dataset.recipeId;
            const recipeName = btn.dataset.recipeName || 'Recipe';

            try {
                const res = await fetch('/api/v1/favorites/toggle', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ recipe_id: parseInt(recipeId), recipe_name: recipeName })
                });
                const data = await res.json();

                if (data.status === 'success') {
                    if (data.is_favorite) {
                        btn.classList.add('active');
                        btn.innerHTML = '<i class="fas fa-heart"></i>';
                        showToast(`Saved "${recipeName}" to favorites!`, 'fa-heart text-danger');
                    } else {
                        btn.classList.remove('active');
                        btn.innerHTML = '<i class="far fa-heart"></i>';
                        showToast(`Removed "${recipeName}" from favorites`, 'fa-trash-alt');

                        // If on favorites page, remove card smoothly
                        const cardCol = btn.closest('.col-recipe');
                        if (cardCol && window.location.pathname.includes('favorite')) {
                            cardCol.style.opacity = '0';
                            cardCol.style.transform = 'scale(0.9)';
                            setTimeout(() => cardCol.remove(), 300);
                        }
                    }
                }
            } catch (err) {
                console.error('Favorite error:', err);
                showToast('Failed to update favorites', 'fa-exclamation-triangle');
            }
        });
    });
}

/* ==========================================================================
   Trie Prefix Autocomplete
   ========================================================================== */
function initAutocomplete() {
    const searchInputs = document.querySelectorAll('.autocomplete-input');

    searchInputs.forEach(input => {
        const parent = input.closest('.nav-search-container') || input.parentElement;
        let dropdown = parent.querySelector('.autocomplete-dropdown');

        if (!dropdown) {
            dropdown = document.createElement('div');
            dropdown.className = 'autocomplete-dropdown';
            parent.appendChild(dropdown);
        }

        let debounceTimer;
        input.addEventListener('input', () => {
            clearTimeout(debounceTimer);
            const query = input.value.trim();

            if (query.length < 2) {
                dropdown.style.display = 'none';
                dropdown.innerHTML = '';
                return;
            }

            debounceTimer = setTimeout(async () => {
                try {
                    const res = await fetch(`/api/v1/recipes/autocomplete?q=${encodeURIComponent(query)}&limit=6`);
                    const data = await res.json();

                    if (data.status === 'success' && data.matches.length > 0) {
                        dropdown.innerHTML = data.matches.map(m => `
                            <a href="/recipe/${m.id}" class="autocomplete-item">
                                <div>
                                    <strong>${escapeHtml(m.food_name)}</strong>
                                    <small class="text-muted d-block">${escapeHtml(m.category)} • ${m.cooking_time} mins</small>
                                </div>
                                <span class="badge bg-light text-dark">${m.calories || 0} kcal</span>
                            </a>
                        `).join('');
                        dropdown.style.display = 'block';
                    } else {
                        dropdown.style.display = 'none';
                    }
                } catch (e) {
                    console.error('Autocomplete error:', e);
                }
            }, 180);
        });

        // Close on click outside
        document.addEventListener('click', (e) => {
            if (!parent.contains(e.target)) {
                dropdown.style.display = 'none';
            }
        });
    });
}

/* ==========================================================================
   Floating AI Chef Chatbot Drawer & Web Speech API
   ========================================================================== */
function initChatDrawer() {
    const fab = document.getElementById('chatFab');
    const drawer = document.getElementById('chatDrawer');
    const closeBtn = document.getElementById('chatCloseBtn');
    const sendBtn = document.getElementById('chatSendBtn');
    const micBtn = document.getElementById('chatMicBtn');
    const input = document.getElementById('chatInput');
    const messages = document.getElementById('chatMessages');
    const suggestions = document.getElementById('chatSuggestions');
    const ttsToggle = document.getElementById('chatTtsToggle');

    if (!fab || !drawer) return;

    let voiceEnabled = true;
    let recognition = null;
    let isRecording = false;

    // Toggle Drawer
    fab.addEventListener('click', () => {
        drawer.classList.toggle('open');
        if (drawer.classList.contains('open')) {
            input.focus();
            if (messages.children.length === 0) {
                addBotMessage("👨‍🍳 **Welcome!** I am your AI Chef Assistant. Ask me anything about recipes, ingredients, substitutions, or cooking timers!");
            }
        }
    });

    if (closeBtn) {
        closeBtn.addEventListener('click', () => {
            drawer.classList.remove('open');
        });
    }

    // TTS Voice Toggle
    if (ttsToggle) {
        ttsToggle.addEventListener('click', () => {
            voiceEnabled = !voiceEnabled;
            ttsToggle.innerHTML = voiceEnabled ? '<i class="fas fa-volume-up"></i>' : '<i class="fas fa-volume-mute"></i>';
            ttsToggle.title = voiceEnabled ? 'Voice Responses Enabled' : 'Voice Muted';
            showToast(voiceEnabled ? 'Voice response enabled' : 'Voice response muted', voiceEnabled ? 'fa-volume-up' : 'fa-volume-mute');
        });
    }

    // Speech-to-Text Recognition Setup
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRecognition) {
        recognition = new SpeechRecognition();
        recognition.continuous = false;
        recognition.interimResults = false;
        recognition.lang = 'en-US';

        recognition.onstart = () => {
            isRecording = true;
            micBtn.classList.add('recording');
            micBtn.innerHTML = '<i class="fas fa-stop"></i>';
            showToast('Listening... Speak now 🎙️', 'fa-microphone');
        };

        recognition.onresult = (event) => {
            const transcript = event.results[0][0].transcript;
            input.value = transcript;
            handleSendMessage();
        };

        recognition.onerror = (event) => {
            console.error('Speech recognition error:', event.error);
            showToast('Speech recognition error. Please try typing.', 'fa-exclamation-circle');
            stopRecording();
        };

        recognition.onend = () => {
            stopRecording();
        };
    } else {
        if (micBtn) {
            micBtn.title = 'Speech recognition not supported in this browser';
        }
    }

    function stopRecording() {
        isRecording = false;
        if (micBtn) {
            micBtn.classList.remove('recording');
            micBtn.innerHTML = '<i class="fas fa-microphone"></i>';
        }
    }

    if (micBtn) {
        micBtn.addEventListener('click', () => {
            if (!recognition) {
                showToast('Voice input requires Chrome/Edge browser', 'fa-info-circle');
                return;
            }
            if (isRecording) {
                recognition.stop();
            } else {
                try {
                    recognition.start();
                } catch (e) {
                    console.warn(e);
                }
            }
        });
    }

    // Send Message Handler
    async function handleSendMessage() {
        const text = input.value.trim();
        if (!text) return;

        addUserMessage(text);
        input.value = '';

        // Typing indicator
        const typingEl = document.createElement('div');
        typingEl.className = 'chat-bubble bot typing';
        typingEl.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Chef is thinking...';
        messages.appendChild(typingEl);
        messages.scrollTop = messages.scrollHeight;

        try {
            const res = await fetch('/api/v1/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: text })
            });
            const data = await res.json();
            typingEl.remove();

            if (data.status === 'success' && data.response) {
                const botReply = data.response.reply || "I'm not sure, could you rephrase?";
                addBotMessage(botReply, data.response.recipe_card, data.response.recipes_list);

                // Update suggested prompt chips
                if (data.response.suggestions && suggestions) {
                    suggestions.innerHTML = data.response.suggestions.map(s => `
                        <span class="chat-chip" onclick="handleChipClick('${escapeHtml(s)}')">${escapeHtml(s)}</span>
                    `).join('');
                }

                // Voice playback if enabled
                if (voiceEnabled && 'speechSynthesis' in window) {
                    speakText(botReply.replace(/[*_#•]/g, '').slice(0, 180));
                }
            }
        } catch (err) {
            typingEl.remove();
            addBotMessage("⚠️ Oops, something went wrong connecting to the kitchen server.");
            console.error('Chat error:', err);
        }
    }

    if (sendBtn) sendBtn.addEventListener('click', handleSendMessage);
    if (input) {
        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                handleSendMessage();
            }
        });
    }

    window.handleChipClick = function(text) {
        input.value = text;
        handleSendMessage();
    };

    function addUserMessage(text) {
        const div = document.createElement('div');
        div.className = 'chat-bubble user';
        div.innerText = text;
        messages.appendChild(div);
        messages.scrollTop = messages.scrollHeight;
    }

    function addBotMessage(text, recipeCard = null, recipesList = null) {
        const div = document.createElement('div');
        div.className = 'chat-bubble bot';

        // Format basic markdown bold & linebreaks
        let formatted = escapeHtml(text)
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/\n/g, '<br>');

        div.innerHTML = `<div>${formatted}</div>`;

        // Embed structured recipe card if present
        if (recipeCard && recipeCard.food_name) {
            div.innerHTML += `
                <div class="chat-recipe-card mt-2">
                    <div class="d-flex justify-content-between align-items-start">
                        <div>
                            <h6 class="mb-1 font-weight-bold text-dark">${escapeHtml(recipeCard.food_name)}</h6>
                            <small class="text-muted">${escapeHtml(recipeCard.category)} • ⏱️ ${recipeCard.cooking_time}m • 🔥 ${recipeCard.calories} kcal</small>
                        </div>
                    </div>
                    <div class="d-flex gap-2 mt-2">
                        <a href="/recipe/${recipeCard.id}" class="btn btn-sm btn-outline-primary w-50" style="border-radius: 20px;">Details</a>
                        <a href="/recipe/${recipeCard.id}/cook" class="btn btn-sm btn-primary-custom w-50" style="border-radius: 20px; font-size: 0.8rem; padding: 4px 10px;">Cook Now</a>
                    </div>
                </div>
            `;
        }

        if (recipesList && recipesList.length > 0) {
            div.innerHTML += `<div class="mt-2 d-flex flex-column gap-1">` +
                recipesList.slice(0, 3).map(r => `
                    <a href="/recipe/${r.id}" class="text-decoration-none d-flex justify-content-between p-2 bg-light rounded text-dark" style="font-size: 0.82rem;">
                        <span>🍽️ ${escapeHtml(r.food_name)}</span>
                        <span class="text-muted">${r.cooking_time}m</span>
                    </a>
                `).join('') + `</div>`;
        }

        // Add speech playback icon for individual message
        const readBtn = document.createElement('button');
        readBtn.className = 'btn btn-link btn-sm text-muted p-0 mt-1 d-block';
        readBtn.style.fontSize = '0.75rem';
        readBtn.innerHTML = '<i class="fas fa-volume-up"></i> Read aloud';
        readBtn.onclick = () => speakText(text.replace(/[*_#•]/g, ''));
        div.appendChild(readBtn);

        messages.appendChild(div);
        messages.scrollTop = messages.scrollHeight;
    }

    function speakText(text) {
        if (!('speechSynthesis' in window)) return;
        window.speechSynthesis.cancel(); // cancel prior speech
        const cleanText = text.replace(/<[^>]*>?/gm, '').replace(/https?:\/\/\S+/g, '');
        const utterance = new SpeechSynthesisUtterance(cleanText);
        utterance.rate = 1.0;
        utterance.pitch = 1.0;
        window.speechSynthesis.speak(utterance);
    }
}

// Global escape HTML helper
function escapeHtml(str) {
    if (!str) return '';
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

