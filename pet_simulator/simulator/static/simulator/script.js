document.addEventListener('DOMContentLoaded', () => {
    const grid = document.querySelector('.simulator-grid');
    if (!grid) return;

    let petState = JSON.parse(document.getElementById('initial-pet-data').textContent);
    let isBusy = false;

    const petStage = document.getElementById('petStage');
    const petAvatar = document.getElementById('petAvatar');
    const speechBubble = document.getElementById('speechBubble');
    const particlesLayer = document.getElementById('particlesLayer');
    const feedbackToast = document.getElementById('feedbackToast');
    const activityLog = document.getElementById('activityLog');
    const sleepBtn = document.getElementById('sleepBtn');
    const sleepEmoji = document.getElementById('sleepEmoji');
    const sleepTitle = document.getElementById('sleepTitle');
    const reviveBtn = document.getElementById('reviveBtn');

    const ACTION_PARTICLES = {
        feed: ['🍖', '✨'],
        treat: ['🍪', '💛'],
        play: ['⚽', '⭐', '🎉'],
        heal: ['💊', '💚'],
        clean: ['🫧', '✨'],
        cuddle: ['❤️', '💛'],
        sleep: ['🌙', '💤'],
        wake: ['☀️', '✨'],
        revive: ['✨', '💚'],
    };

    const SPECIES_PALETTES = {
        cat: { body: '#f59e0b', belly: '#fef3c7', earInner: '#fda4af', nose: '#fb7185' },
        dog: { body: '#b47b48', belly: '#fde68a', earInner: '#7c4d2b', nose: '#1f2937' },
        fox: { body: '#ea580c', belly: '#fff7ed', earInner: '#431407', nose: '#111827' },
        dragon: { body: '#10b981', belly: '#d1fae5', earInner: '#f59e0b', nose: '#065f46' },
    };

    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === `${name}=`) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function renderPetSvg(pet) {
        const p = SPECIES_PALETTES[pet.species] || SPECIES_PALETTES.cat;
        const mood = pet.mood;

        let earsSvg = '';
        if (pet.species === 'dog') {
            earsSvg = `
                <ellipse cx="46" cy="76" rx="14" ry="26" transform="rotate(14 46 76)" fill="${p.earInner}"/>
                <ellipse cx="154" cy="76" rx="14" ry="26" transform="rotate(-14 154 76)" fill="${p.earInner}"/>
            `;
        } else if (pet.species === 'dragon') {
            earsSvg = `
                <polygon points="62,48 52,18 78,38" fill="${p.earInner}"/>
                <polygon points="138,48 148,18 122,38" fill="${p.earInner}"/>
                <polygon points="94,32 100,14 106,32" fill="${p.earInner}"/>
            `;
        } else {
            earsSvg = `
                <polygon points="54,60 44,20 82,42" fill="${p.body}"/>
                <polygon points="56,54 50,28 74,44" fill="${p.earInner}"/>
                <polygon points="146,60 156,20 118,42" fill="${p.body}"/>
                <polygon points="144,54 150,28 126,44" fill="${p.earInner}"/>
            `;
        }

        let tailSvg = '';
        if (pet.species === 'fox') {
            tailSvg = `<path d="M142,138 Q186,118 176,82 Q162,74 152,96 Q148,118 138,132 Z" fill="${p.body}"/>
                       <circle cx="173" cy="86" r="8" fill="${p.belly}"/>`;
        } else if (pet.species === 'dragon') {
            tailSvg = `<path d="M142,138 Q178,136 180,106" fill="none" stroke="${p.body}" stroke-width="10" stroke-linecap="round"/>
                       <polygon points="178,100 189,108 175,114" fill="${p.earInner}"/>`;
        } else {
            tailSvg = `<path d="M142,138 Q176,125 170,96" fill="none" stroke="${p.body}" stroke-width="11" stroke-linecap="round"/>`;
        }

        let eyesSvg = '';
        let mouthSvg = '';
        let extraSvg = '';

        if (mood === 'sleeping' || mood === 'tired') {
            eyesSvg = `
                <path d="M72,84 Q82,92 92,84" fill="none" stroke="#1f2937" stroke-width="3.5" stroke-linecap="round"/>
                <path d="M108,84 Q118,92 128,84" fill="none" stroke="#1f2937" stroke-width="3.5" stroke-linecap="round"/>
            `;
            mouthSvg = `<ellipse cx="100" cy="108" rx="5" ry="4" fill="#9f1239"/>`;
            if (mood === 'sleeping') {
                extraSvg = `<text x="148" y="42" font-size="18" font-weight="bold" fill="#93c5fd">Zzz</text>`;
            }
        } else if (mood === 'happy') {
            eyesSvg = `
                <path d="M72,86 Q82,74 92,86" fill="none" stroke="#1f2937" stroke-width="3.5" stroke-linecap="round"/>
                <path d="M108,86 Q118,74 128,86" fill="none" stroke="#1f2937" stroke-width="3.5" stroke-linecap="round"/>
                <circle cx="67" cy="96" r="6" fill="#fda4af" opacity="0.7"/>
                <circle cx="133" cy="96" r="6" fill="#fda4af" opacity="0.7"/>
            `;
            mouthSvg = `<path d="M89,103 Q100,115 111,103" fill="none" stroke="#1f2937" stroke-width="3" stroke-linecap="round"/>`;
        } else if (mood === 'sick' || mood === 'critical') {
            eyesSvg = `
                <path d="M74,78 L88,90 M88,78 L74,90" stroke="#1f2937" stroke-width="3" stroke-linecap="round"/>
                <path d="M112,78 L126,90 M126,78 L112,90" stroke="#1f2937" stroke-width="3" stroke-linecap="round"/>
            `;
            mouthSvg = `<path d="M90,110 Q100,101 110,110" fill="none" stroke="#1f2937" stroke-width="3" stroke-linecap="round"/>`;
            extraSvg = `<rect x="116" y="48" width="22" height="9" rx="3" transform="rotate(-18 116 48)" fill="#fef2f2" stroke="#ef4444" stroke-width="1.5"/>`;
        } else if (mood === 'hungry' || mood === 'sad') {
            eyesSvg = `
                <circle cx="82" cy="84" r="6.5" fill="#1f2937"/>
                <circle cx="84" cy="82" r="2.2" fill="#ffffff"/>
                <circle cx="118" cy="84" r="6.5" fill="#1f2937"/>
                <circle cx="120" cy="82" r="2.2" fill="#ffffff"/>
            `;
            mouthSvg = `<path d="M90,109 Q100,102 110,109" fill="none" stroke="#1f2937" stroke-width="3" stroke-linecap="round"/>`;
        } else {
            eyesSvg = `
                <circle cx="82" cy="84" r="6.5" fill="#1f2937"/>
                <circle cx="84" cy="82" r="2.2" fill="#ffffff"/>
                <circle cx="118" cy="84" r="6.5" fill="#1f2937"/>
                <circle cx="120" cy="82" r="2.2" fill="#ffffff"/>
            `;
            mouthSvg = `<path d="M92,104 Q100,111 108,104" fill="none" stroke="#1f2937" stroke-width="3" stroke-linecap="round"/>`;
        }

        if (mood === 'dirty') {
            extraSvg += `
                <circle cx="72" cy="134" r="5" fill="#78350f" opacity="0.55"/>
                <circle cx="126" cy="126" r="6" fill="#78350f" opacity="0.5"/>
                <circle cx="64" cy="64" r="4" fill="#78350f" opacity="0.45"/>
            `;
        }

        return `
            <svg viewBox="0 0 200 180" width="100%" height="100%" aria-hidden="true">
                ${tailSvg}
                <ellipse cx="100" cy="132" rx="46" ry="38" fill="${p.body}"/>
                <ellipse cx="100" cy="136" rx="28" ry="26" fill="${p.belly}"/>
                ${earsSvg}
                <circle cx="100" cy="84" r="46" fill="${p.body}"/>
                <ellipse cx="100" cy="98" rx="26" ry="18" fill="${p.belly}" opacity="0.75"/>
                ${eyesSvg}
                <polygon points="95,94 105,94 100,100" fill="${p.nose}"/>
                ${mouthSvg}
                <ellipse cx="74" cy="162" rx="13" ry="8" fill="${p.body}"/>
                <ellipse cx="126" cy="162" rx="13" ry="8" fill="${p.body}"/>
                ${extraSvg}
            </svg>
        `;
    }

    function updateStatBar(key, value) {
        const valEl = document.getElementById(`val-${key}`);
        const barEl = document.getElementById(`bar-${key}`);
        if (!valEl || !barEl) return;

        valEl.textContent = `${value}%`;
        barEl.style.width = `${value}%`;
        barEl.classList.remove('medium', 'low');
        if (value < 30) {
            barEl.classList.add('low');
        } else if (value < 60) {
            barEl.classList.add('medium');
        }
    }

    function renderLogs(logs) {
        if (!logs || logs.length === 0) {
            activityLog.innerHTML = '<li class="empty-log">Подій поки немає. Почни догляд!</li>';
            return;
        }
        activityLog.innerHTML = logs
            .map(
                (log) => `
                <li>
                    <span class="log-time">${escapeHtml(log.created_at)}</span>
                    <span class="log-badge">${escapeHtml(log.action_label)}</span>
                    <span class="log-msg">${escapeHtml(log.message)}</span>
                </li>`
            )
            .join('');
    }

    function renderPet(pet) {
        petState = pet;
        document.getElementById('petName').textContent = pet.name;
        document.getElementById('petSpecies').textContent = `${pet.species_emoji} ${pet.species_label}`;
        document.getElementById('petLevel').textContent = pet.level;
        document.getElementById('petXpText').textContent = `${pet.xp}/${pet.next_level_xp} XP`;
        document.getElementById('petXpFill').style.width = `${pet.xp_percent}%`;

        const moodBadge = document.getElementById('petMoodBadge');
        moodBadge.textContent = pet.mood_label;
        moodBadge.className = `mood-badge mood-${pet.mood}`;

        petStage.className = `pet-stage mood-bg-${pet.mood}`;
        speechBubble.textContent = pet.speech;
        petAvatar.className = `pet-avatar species-${pet.species} state-${pet.mood}`;
        petAvatar.innerHTML = renderPetSvg(pet);

        ['hunger', 'happiness', 'health', 'energy', 'cleanliness'].forEach((k) => {
            updateStatBar(k, pet[k]);
        });

        sleepEmoji.textContent = pet.is_sleeping ? '☀️' : '🌙';
        sleepTitle.textContent = pet.is_sleeping ? 'Розбудити' : 'Спати';

        if (pet.health === 0) {
            reviveBtn.classList.remove('hidden');
        } else {
            reviveBtn.classList.add('hidden');
        }

        renderLogs(pet.logs);
    }

    let toastTimer = null;
    function showToast(message, isError = false) {
        feedbackToast.textContent = message;
        feedbackToast.classList.toggle('error', isError);
        feedbackToast.classList.add('visible');
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => {
            feedbackToast.classList.remove('visible');
        }, 3500);
    }

    function spawnParticles(actionName) {
        const symbols = ACTION_PARTICLES[actionName] || ['✨'];
        for (let i = 0; i < 6; i++) {
            const span = document.createElement('span');
            span.className = 'particle';
            span.textContent = symbols[i % symbols.length];
            span.style.left = `${30 + Math.random() * 40}%`;
            span.style.top = `${45 + Math.random() * 20}%`;
            span.style.animationDelay = `${i * 0.06}s`;
            particlesLayer.appendChild(span);
            setTimeout(() => span.remove(), 1300);
        }
    }

    async function sendAction(actionName) {
        if (isBusy) return;
        isBusy = true;
        const buttons = document.querySelectorAll('.action-btn');
        buttons.forEach((b) => { b.disabled = true; });

        try {
            const response = await fetch(`/api/pet/${petState.id}/action/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('csrftoken'),
                },
                body: JSON.stringify({ action: actionName }),
            });
            const data = await response.json();
            if (data.pet) {
                renderPet(data.pet);
            }
            showToast(data.message || 'Готово!', !data.ok);

            if (data.ok) {
                const visualAction = actionName === 'sleep' ? (data.pet.is_sleeping ? 'sleep' : 'wake') : actionName;
                spawnParticles(visualAction);
                petAvatar.classList.remove('anim-bounce', 'anim-shake');
                void petAvatar.offsetWidth;
                petAvatar.classList.add(actionName === 'heal' ? 'anim-shake' : 'anim-bounce');
            }
        } catch (err) {
            console.error(err);
            showToast('Помилка зʼєднання із сервером.', true);
        } finally {
            isBusy = false;
            buttons.forEach((b) => { b.disabled = false; });
        }
    }

    document.querySelectorAll('.action-btn').forEach((btn) => {
        btn.addEventListener('click', () => {
            sendAction(btn.dataset.action);
        });
    });

    petAvatar.addEventListener('click', () => sendAction('cuddle'));
    petAvatar.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            sendAction('cuddle');
        }
    });

    // Періодична синхронізація стану у реальному часі кожні 30 секунд
    setInterval(async () => {
        if (isBusy) return;
        try {
            const res = await fetch(`/api/pet/${petState.id}/`);
            if (res.ok) {
                const data = await res.json();
                if (data.pet) renderPet(data.pet);
            }
        } catch (err) {
            console.debug('Sync skipped:', err);
        }
    }, 30000);

    // Модальне вікно створення нового улюбленця
    const adoptModal = document.getElementById('adoptModal');
    const openAdoptBtn = document.getElementById('openAdoptModal');
    const closeAdoptBtn = document.getElementById('closeAdoptModal');
    const cancelAdoptBtn = document.getElementById('cancelAdopt');
    const modalBackdrop = document.getElementById('modalBackdrop');
    const adoptForm = document.getElementById('adoptForm');
    const adoptError = document.getElementById('adoptError');

    function toggleModal(open) {
        adoptModal.classList.toggle('hidden', !open);
        if (open) {
            adoptError.classList.add('hidden');
            document.getElementById('newPetName').focus();
        }
    }

    openAdoptBtn?.addEventListener('click', () => toggleModal(true));
    closeAdoptBtn?.addEventListener('click', () => toggleModal(false));
    cancelAdoptBtn?.addEventListener('click', () => toggleModal(false));
    modalBackdrop?.addEventListener('click', () => toggleModal(false));

    adoptForm?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(adoptForm);
        const name = (formData.get('name') || '').toString().trim();
        const species = (formData.get('species') || 'cat').toString();

        try {
            const res = await fetch('/api/pets/create/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('csrftoken'),
                },
                body: JSON.stringify({ name, species }),
            });
            const data = await res.json();
            if (!res.ok || !data.ok) {
                adoptError.textContent = data.message || 'Не вдалося створити улюбленця.';
                adoptError.classList.remove('hidden');
                return;
            }
            window.location.href = `/?pet=${data.pet.id}`;
        } catch (err) {
            adoptError.textContent = 'Помилка мережі.';
            adoptError.classList.remove('hidden');
        }
    });

    // Початковий рендер SVG та стилів
    renderPet(petState);
});
