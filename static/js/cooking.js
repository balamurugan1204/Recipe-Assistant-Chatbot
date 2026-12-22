/**
 * Recipe Assistant AI - Hands-Free Cooking Controller
 * Powers voice step narration, interactive step timers, and step transitions.
 */

class CookingAssistant {
    constructor(steps, recipeName) {
        this.steps = steps || [];
        this.recipeName = recipeName;
        this.currentStep = 0;
        this.timerInterval = null;
        this.timerSecondsLeft = 0;
        this.timerTotalSeconds = 0;
        this.isTimerRunning = false;
        this.autoSpeak = true;

        this.initDOM();
        this.updateUI();
    }

    initDOM() {
        this.stepCounter = document.getElementById('cookStepCounter');
        this.stepProgressBar = document.getElementById('cookProgressBar');
        this.stepText = document.getElementById('cookStepText');
        this.prevBtn = document.getElementById('cookPrevBtn');
        this.nextBtn = document.getElementById('cookNextBtn');
        this.speakBtn = document.getElementById('cookSpeakBtn');
        this.timerWidget = document.getElementById('cookTimerWidget');
        this.timerDisplay = document.getElementById('cookTimerDisplay');
        this.timerToggleBtn = document.getElementById('cookTimerToggleBtn');
        this.timerResetBtn = document.getElementById('cookTimerResetBtn');
        this.autoSpeakToggle = document.getElementById('autoSpeakToggle');

        if (this.prevBtn) this.prevBtn.addEventListener('click', () => this.prevStep());
        if (this.nextBtn) this.nextBtn.addEventListener('click', () => this.nextStep());
        if (this.speakBtn) this.speakBtn.addEventListener('click', () => this.speakCurrentStep());

        if (this.autoSpeakToggle) {
            this.autoSpeakToggle.addEventListener('change', (e) => {
                this.autoSpeak = e.target.checked;
            });
        }

        if (this.timerToggleBtn) {
            this.timerToggleBtn.addEventListener('click', () => this.toggleTimer());
        }
        if (this.timerResetBtn) {
            this.timerResetBtn.addEventListener('click', () => this.resetTimer());
        }

        // Keyboard navigation (Arrow keys, Space for repeat)
        document.addEventListener('keydown', (e) => {
            if (e.key === 'ArrowRight') this.nextStep();
            if (e.key === 'ArrowLeft') this.prevStep();
            if (e.key === ' ' && e.target.tagName !== 'INPUT' && e.target.tagName !== 'TEXTAREA') {
                e.preventDefault();
                this.speakCurrentStep();
            }
        });
    }

    updateUI() {
        if (!this.steps || this.steps.length === 0) {
            if (this.stepText) this.stepText.innerText = "No structured cooking steps found.";
            return;
        }

        const total = this.steps.length;
        const currentNum = this.currentStep + 1;
        const percent = Math.round((currentNum / total) * 100);

        if (this.stepCounter) {
            this.stepCounter.innerText = `Step ${currentNum} of ${total}`;
        }
        if (this.stepProgressBar) {
            this.stepProgressBar.style.width = `${percent}%`;
        }
        if (this.stepText) {
            this.stepText.innerText = this.steps[this.currentStep];
        }

        if (this.prevBtn) {
            this.prevBtn.disabled = this.currentStep === 0;
        }
        if (this.nextBtn) {
            if (this.currentStep === total - 1) {
                this.nextBtn.innerHTML = 'Finish Cooking 🎉';
                this.nextBtn.className = 'btn btn-success px-4 py-2 font-weight-bold rounded-pill';
            } else {
                this.nextBtn.innerHTML = 'Next Step <i class="fas fa-arrow-right ms-2"></i>';
                this.nextBtn.className = 'btn btn-primary-custom px-4 py-2 font-weight-bold rounded-pill';
            }
        }

        // Parse Step Timer
        this.checkForTimerInStep(this.steps[this.currentStep]);

        // Audio reading
        if (this.autoSpeak) {
            this.speakCurrentStep();
        }
    }

    nextStep() {
        if (this.currentStep < this.steps.length - 1) {
            this.currentStep++;
            this.stopTimer();
            this.updateUI();
        } else {
            this.showCompletionModal();
        }
    }

    prevStep() {
        if (this.currentStep > 0) {
            this.currentStep--;
            this.stopTimer();
            this.updateUI();
        }
    }

    speakCurrentStep() {
        if (!('speechSynthesis' in window)) return;
        window.speechSynthesis.cancel();

        const stepMsg = `Step ${this.currentStep + 1}: ${this.steps[this.currentStep]}`;
        const utterance = new SpeechSynthesisUtterance(stepMsg);
        utterance.rate = 0.95;
        window.speechSynthesis.speak(utterance);
    }

    checkForTimerInStep(stepText) {
        // Look for patterns like "10 minutes", "15 mins", "30 seconds", "1 hour"
        const minuteMatch = stepText.match(/(\d+(?:\.\d+)?)\s*(?:minutes?|mins?)\b/i);
        const secondMatch = stepText.match(/(\d+)\s*(?:seconds?|secs?)\b/i);
        const hourMatch = stepText.match(/(\d+(?:\.\d+)?)\s*(?:hours?|hrs?)\b/i);

        let totalSeconds = 0;
        if (minuteMatch) {
            totalSeconds = Math.round(parseFloat(minuteMatch[1]) * 60);
        } else if (secondMatch) {
            totalSeconds = parseInt(secondMatch[1]);
        } else if (hourMatch) {
            totalSeconds = Math.round(parseFloat(hourMatch[1]) * 3600);
        }

        if (totalSeconds > 0 && totalSeconds <= 7200) {
            this.timerTotalSeconds = totalSeconds;
            this.timerSecondsLeft = totalSeconds;
            if (this.timerWidget) this.timerWidget.style.display = 'block';
            this.renderTimerDisplay();
        } else {
            if (this.timerWidget) this.timerWidget.style.display = 'none';
            this.stopTimer();
        }
    }

    toggleTimer() {
        if (this.isTimerRunning) {
            this.stopTimer();
        } else {
            this.startTimer();
        }
    }

    startTimer() {
        if (this.timerSecondsLeft <= 0) return;
        this.isTimerRunning = true;
        if (this.timerToggleBtn) {
            this.timerToggleBtn.innerHTML = '<i class="fas fa-pause"></i> Pause';
            this.timerToggleBtn.classList.replace('btn-primary', 'btn-warning');
        }

        this.timerInterval = setInterval(() => {
            this.timerSecondsLeft--;
            this.renderTimerDisplay();

            if (this.timerSecondsLeft <= 0) {
                this.stopTimer();
                this.playChime();
                if ('speechSynthesis' in window) {
                    const u = new SpeechSynthesisUtterance("Timer finished! Your cooking step is complete.");
                    window.speechSynthesis.speak(u);
                }
            }
        }, 1000);
    }

    stopTimer() {
        this.isTimerRunning = false;
        clearInterval(this.timerInterval);
        if (this.timerToggleBtn) {
            this.timerToggleBtn.innerHTML = '<i class="fas fa-play"></i> Start';
            this.timerToggleBtn.classList.replace('btn-warning', 'btn-primary');
        }
    }

    resetTimer() {
        this.stopTimer();
        this.timerSecondsLeft = this.timerTotalSeconds;
        this.renderTimerDisplay();
    }

    renderTimerDisplay() {
        const mins = Math.floor(this.timerSecondsLeft / 60);
        const secs = this.timerSecondsLeft % 60;
        const formatted = `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
        if (this.timerDisplay) this.timerDisplay.innerText = formatted;
    }

    playChime() {
        try {
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.type = 'sine';
            osc.frequency.setValueAtTime(587.33, ctx.currentTime); // D5
            osc.frequency.setValueAtTime(880, ctx.currentTime + 0.2); // A5
            gain.gain.setValueAtTime(0.3, ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.8);
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.start();
            osc.stop(ctx.currentTime + 0.8);
        } catch (e) {
            console.log('Audio chime not supported');
        }
    }

    showCompletionModal() {
        if ('speechSynthesis' in window) {
            const u = new SpeechSynthesisUtterance(`Congratulations! You have completed cooking ${this.recipeName}. Bon Appétit!`);
            window.speechSynthesis.speak(u);
        }
        alert(`🎉 Delicious! You've completed cooking ${this.recipeName}. Enjoy your meal!`);
    }
}

