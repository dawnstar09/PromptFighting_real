document.addEventListener('DOMContentLoaded', () => {
    const path = window.location.pathname;
    if (path.startsWith('/create')) {
        initCreationPage();
    } else if (path.startsWith('/battle')) {
        initBattlePage();
    }
});

/* -------------------------------------------------------
   1. 캐릭터 생성 페이지 (/create)
--------------------------------------------------------- */
function initCreationPage() {
    const video = document.getElementById('webcam');
    const canvas = document.getElementById('canvas');
    const captureBtn = document.getElementById('capture-btn');
    const submitBtn = document.getElementById('submit-btn');
    const characterName = document.getElementById('character-name');
    const userPrompt = document.getElementById('user-prompt');
    const snapshot = document.getElementById('snapshot');
    const loadingSpinner = document.getElementById('loading-spinner');
    const faceAnalysisSection = document.getElementById('face-analysis-section');

    let capturedImageData = null;
    let isCaptured = false; // true면 "다시 촬영" 상태

    // 카메라 켜기
    if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
        navigator.mediaDevices.getUserMedia({ video: true })
            .then(stream => {
                video.srcObject = stream;
                video.play();
            })
            .catch(err => {
                console.error("웹캠 접근 불가:", err);
                alert("웹캠 접근이 허용되지 않았습니다.");
            });
    }

    captureBtn.addEventListener('click', async () => {
        if (isCaptured) {
            // 다시 촬영하기 → 카메라 화면 복귀
            isCaptured = false;
            capturedImageData = null;
            snapshot.classList.add('hidden');
            video.classList.remove('hidden');
            faceAnalysisSection.classList.add('hidden');
            captureBtn.textContent = '촬영하기';
            captureBtn.disabled = false;
            checkCanSubmit();
            return;
        }

        // 새로운 촬영
        const ctx = canvas.getContext('2d');
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        capturedImageData = canvas.toDataURL('image/jpeg');

        snapshot.src = capturedImageData;
        snapshot.classList.remove('hidden');
        video.classList.add('hidden');
        captureBtn.textContent = '분석 중...';
        captureBtn.disabled = true;

        isCaptured = true;
        
        // 얼굴 분석 요청
        await analyzeFace(capturedImageData);
        
        captureBtn.textContent = '다시 촬영';
        captureBtn.disabled = false;
        checkCanSubmit();
    });

    characterName.addEventListener('input', checkCanSubmit);
    userPrompt.addEventListener('input', checkCanSubmit);

    function checkCanSubmit() {
        submitBtn.disabled = !(capturedImageData && characterName.value.trim().length > 0 && userPrompt.value.trim().length > 0);
    }

    submitBtn.addEventListener('click', async () => {
        if (!capturedImageData || !characterName.value || !userPrompt.value) {
            alert("사진, 캐릭터 이름, 프롬프트를 모두 입력해주세요.");
            return;
        }

        submitBtn.disabled = true;
        loadingSpinner.classList.remove('hidden');

        try {
            const res = await fetch('/create-character', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    image_data: capturedImageData,
                    character_name: characterName.value,
                    user_prompt: userPrompt.value
                })
            });

            const data = await res.json();
            if (data.redirect_url) {
                window.location.href = data.redirect_url;
            }
        } catch (err) {
            alert('캐릭터 생성 실패: ' + err.message);
        } finally {
            submitBtn.disabled = false;
            loadingSpinner.classList.add('hidden');
        }
    });

    // 얼굴 분석 함수
    async function analyzeFace(imageData) {
        try {
            const res = await fetch('/analyze-face', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    image_data: imageData,
                    user_prompt: 'temp'  // 분석만 할 때는 임시 값
                })
            });

            const data = await res.json();
            if (data.success && data.face_analysis) {
                displayFaceAnalysis(data.face_analysis);
            }
        } catch (err) {
            console.error('얼굴 분석 실패:', err);
            // 분석 실패해도 계속 진행 가능
        }
    }

    // 얼굴 분석 결과 표시 함수
    function displayFaceAnalysis(analysis) {
        faceAnalysisSection.classList.remove('hidden');

        // 감정 매핑
        const emotionMap = {
            'happy': { emoji: '😊', name: '행복', color: 'bg-yellow-100 text-yellow-800' },
            'sad': { emoji: '😢', name: '슬픔', color: 'bg-blue-100 text-blue-800' },
            'angry': { emoji: '😠', name: '분노', color: 'bg-red-100 text-red-800' },
            'surprise': { emoji: '😲', name: '놀람', color: 'bg-purple-100 text-purple-800' },
            'fear': { emoji: '😨', name: '두려움', color: 'bg-indigo-100 text-indigo-800' },
            'disgust': { emoji: '😒', name: '혐오', color: 'bg-green-100 text-green-800' },
            'neutral': { emoji: '😐', name: '무표정', color: 'bg-gray-100 text-gray-800' }
        };

        // 주요 감정 표시
        const dominant = analysis.dominant_emotion;
        const emotionInfo = emotionMap[dominant] || emotionMap['neutral'];
        const dominantDiv = document.getElementById('dominant-emotion');
        dominantDiv.innerHTML = `
            <span class="px-4 py-2 rounded-lg ${emotionInfo.color} inline-block">
                ${emotionInfo.emoji} ${emotionInfo.name}
            </span>
        `;

        // 감정 바 차트 (7가지 전체 표시)
        const emotionBars = document.getElementById('emotion-bars');
        emotionBars.innerHTML = '';
        
        const emotions = analysis.emotions;
        const allEmotions = ['happy', 'sad', 'angry', 'surprise', 'fear', 'disgust', 'neutral'];
        
        allEmotions.forEach(emotion => {
            const value = emotions[emotion] || 0;
            const info = emotionMap[emotion] || emotionMap['neutral'];
            const percentage = Math.round(value * 10) / 10; // 소수점 1자리
            const barWidth = Math.round(value);
            
            const barHtml = `
                <div class="flex items-center gap-2">
                    <div class="w-24 text-sm text-gray-700">${info.emoji} ${info.name}</div>
                    <div class="flex-1 bg-gray-200 rounded-full h-4 overflow-hidden">
                        <div class="h-full ${info.color.split(' ')[0]} transition-all duration-500" 
                             style="width: ${barWidth}%"></div>
                    </div>
                    <div class="w-16 text-sm text-gray-600 text-right font-mono">${percentage}%</div>
                </div>
            `;
            emotionBars.innerHTML += barHtml;
        });

        // 특성 표시
        const traitsDiv = document.getElementById('traits-display');
        traitsDiv.innerHTML = '';
        
        if (analysis.traits && analysis.traits.length > 0) {
            analysis.traits.slice(0, 8).forEach(trait => {
                const traitSpan = document.createElement('span');
                traitSpan.className = 'px-3 py-1 bg-indigo-50 text-indigo-700 rounded-full text-sm border border-indigo-200';
                traitSpan.textContent = trait;
                traitsDiv.appendChild(traitSpan);
            });
        }

        // 설명 표시
        const descDiv = document.getElementById('emotion-description');
        if (analysis.description) {
            descDiv.textContent = analysis.description;
        }

        // 스탯 상세 분석 표시
        if (analysis.stats) {
            const stats = analysis.stats;
            
            // HP 계산 과정
            const happyHp = (emotions.happy * 0.5).toFixed(1);
            const neutralHp = (emotions.neutral * 0.5).toFixed(1);
            document.getElementById('stat-hp').textContent = stats.hp;
            document.getElementById('calc-happy-hp').textContent = happyHp;
            document.getElementById('calc-neutral-hp').textContent = neutralHp;
            
            // Attack 계산 과정
            const angryAtk = (emotions.angry * 0.6).toFixed(1);
            const disgustAtk = (emotions.disgust * 0.4).toFixed(1);
            document.getElementById('stat-attack').textContent = stats.attack;
            document.getElementById('calc-angry-atk').textContent = angryAtk;
            document.getElementById('calc-disgust-atk').textContent = disgustAtk;
            
            // Defense 계산 과정
            const fearDef = (emotions.fear * 0.4).toFixed(1);
            const sadDef = (emotions.sad * 0.3).toFixed(1);
            const neutralDef = (emotions.neutral * 0.3).toFixed(1);
            document.getElementById('stat-defense').textContent = stats.defense;
            document.getElementById('calc-fear-def').textContent = fearDef;
            document.getElementById('calc-sad-def').textContent = sadDef;
            document.getElementById('calc-neutral-def').textContent = neutralDef;
            
            // Speed 계산 과정
            const surpriseSpd = (emotions.surprise * 0.6).toFixed(1);
            const happySpd = (emotions.happy * 0.4).toFixed(1);
            document.getElementById('stat-speed').textContent = stats.speed;
            document.getElementById('calc-surprise-spd').textContent = surpriseSpd;
            document.getElementById('calc-happy-spd').textContent = happySpd;
        }

        // 원본 감정 데이터 표시
        const rawDataDiv = document.getElementById('raw-emotion-data');
        rawDataDiv.innerHTML = '';
        
        allEmotions.forEach(emotion => {
            const value = emotions[emotion] || 0;
            const info = emotionMap[emotion];
            const line = document.createElement('div');
            line.className = 'flex justify-between';
            line.innerHTML = `
                <span>${info.emoji} ${emotion}:</span>
                <span class="font-bold">${value.toFixed(2)}%</span>
            `;
            rawDataDiv.appendChild(line);
        });
        
        // 스탯 정보 추가
        if (analysis.stats) {
            const statLine = document.createElement('div');
            statLine.className = 'mt-2 pt-2 border-t border-gray-300';
            statLine.innerHTML = `
                <div class="font-bold mb-1">계산된 스탯:</div>
                <div class="grid grid-cols-2 gap-2">
                    <div>HP: ${analysis.stats.hp}</div>
                    <div>Attack: ${analysis.stats.attack}</div>
                    <div>Defense: ${analysis.stats.defense}</div>
                    <div>Speed: ${analysis.stats.speed}</div>
                </div>
            `;
            rawDataDiv.appendChild(statLine);
        }
    }
}

/* -------------------------------------------------------
   2. 전투 페이지 (/battle)
--------------------------------------------------------- */
function initBattlePage() {

    /* 요소 가져오기 */
    const actionButtons = document.querySelectorAll('.action-btn');
    const itemButton = document.querySelector('.item-btn');

    const playerHpBar = document.getElementById('player-hp-bar');
    const playerHpText = document.getElementById('player-hp-text');
    const opponentHpBar = document.getElementById('opponent-hp-bar');
    const opponentHpText = document.getElementById('opponent-hp-text');

    const playerSprite = document.getElementById('player-sprite');
    const opponentSprite = document.getElementById('opponent-sprite');

    const critFlash = document.getElementById('crit-flash');

    const commandPanel = document.getElementById('command-panel');
    const logPanel = document.getElementById('log-panel');
    const logBox = document.getElementById('battle-log-box');
    const logText = document.getElementById('battle-log-text');
    const nextBtn = document.getElementById('battle-next-btn');

    const gameOverModal = document.getElementById('game-over-modal');
    const winnerText = document.getElementById('winner-text');

    /* 상태 변수 */
    let pendingSentences = [];
    let currentSentenceIndex = 0;
    let pendingResult = null;

    let isLocked = false;          // 애니메이션 중 클릭 금지
    let isTurnProcessing = false;  // API 호출 중
    let sentenceCooldown = false;  // 연속 클릭 방지
    let itemUsed = false;

    const LOCK = () => (isLocked = true);
    const UNLOCK = () => (isLocked = false);

    /* HP 최초 설정 */
    initHPBars();

    /* 버튼 이벤트 등록 */
    initEventListeners();

    function initHPBars() {
        const [pc, pm] = parseHP(playerHpText.textContent);
        const [oc, om] = parseHP(opponentHpText.textContent);

        updateHPBar('player', pc, pm);
        updateHPBar('opponent', oc, om);
    }

    function parseHP(text) {
        const [cur, max] = text.split('/').map(v => parseInt(v.trim()));
        return [cur, max];
    }

    function initEventListeners() {
        actionButtons.forEach(btn => {
            btn.addEventListener('click', () => {
                if (isLocked || isTurnProcessing) return;

                const type = btn.dataset.type;
                const idx = parseInt(btn.dataset.index);
                const attr = btn.dataset.attr || null;

                if (type === 'item' && itemUsed) return;

                takeTurn(type, idx, attr, btn);
            });
        });

        logBox.addEventListener('click', tryNextSentence);
        nextBtn.addEventListener('click', tryNextSentence);
    }

    function tryNextSentence() {
        if (isLocked || sentenceCooldown) return;
        if (!pendingSentences.length) return;

        handleNextSentence();
    }

    /* --------------------------
       1턴 처리
    --------------------------- */
    async function takeTurn(type, index, attr, button) {
        isTurnProcessing = true;
        LOCK();

        showLogPanel();
        logText.textContent = "전투 계산 중...";

        // 스킬 파동 연출
        if (type === 'skill') {
            createSkillRing(button.dataset.attr, playerSprite);
        }

        try {
            const res = await fetch('/turn', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    action_type: type,
                    action_index: index
                })
            });

            const data = await res.json();
            pendingResult = data;

            await processTurnResult(data, type);

        } catch (err) {
            pendingSentences = ["오류 발생: " + err.message];
            currentSentenceIndex = 0;
            logText.textContent = pendingSentences[0];
        }

        isTurnProcessing = false;
    }

    /* --------------------------
       1턴 결과 처리 및 애니메이션
    --------------------------- */
    async function processTurnResult(result, actionType) {
        LOCK();

        // 스피드에 따른 공격 순서 결정
        const playerAttacksFirst = result.player_attacks_first !== undefined ? result.player_attacks_first : true;

        // 나레이션 준비
        let narr = result.narration_sentences;
        if (!Array.isArray(narr)) {
            if (typeof narr === 'string') narr = [narr];
            else narr = ["전투가 계속됩니다."];
        }
        pendingSentences = narr.filter(v => v.trim().length > 0);
        if (!pendingSentences.length) {
            pendingSentences = ["전투가 계속됩니다."];
        }

        // pendingResult 저장
        pendingResult = result;

        if (actionType === 'item') itemUsed = true;

        // 첫 번째 공격자의 공격 → 데미지 → HP 업데이트 → 텍스트
        if (playerAttacksFirst) {
            // 플레이어가 먼저 공격 (or 회복)
            if (result.is_item_used) {
                // 아이템 사용 시 회복 표시
                showDamagePopup(playerSprite, result.opponent_damage, false, true);
                updateHPBar('player', result.after_first_attack_player_hp, result.player_max_hp);
                updateHPBar('opponent', result.after_first_attack_opponent_hp, result.opponent_max_hp);
                await new Promise(resolve => setTimeout(resolve, 800));
            } else if (result.opponent_damage > 0) {
                // 공격 모션
                triggerAttackAnimation(playerSprite, true);
                await new Promise(resolve => setTimeout(resolve, 400));
                // 피격 효과 + HP 업데이트
                triggerHitAnimation(opponentSprite);
                showDamagePopup(opponentSprite, result.opponent_damage, result.opponent_critical);
                updateHPBar('player', result.after_first_attack_player_hp, result.player_max_hp);
                updateHPBar('opponent', result.after_first_attack_opponent_hp, result.opponent_max_hp);
                if (result.opponent_critical) {
                    triggerCriticalFlash();
                }
                await new Promise(resolve => setTimeout(resolve, 600));
            }
        } else {
            // 상대방이 먼저 공격
            if (result.player_damage > 0) {
                // 공격 모션
                triggerAttackAnimation(opponentSprite, false);
                await new Promise(resolve => setTimeout(resolve, 400));
                // 피격 효과 + HP 업데이트
                triggerHitAnimation(playerSprite);
                showDamagePopup(playerSprite, result.player_damage, result.player_critical);
                updateHPBar('player', result.after_first_attack_player_hp, result.player_max_hp);
                updateHPBar('opponent', result.after_first_attack_opponent_hp, result.opponent_max_hp);
                if (result.player_critical) {
                    triggerCriticalFlash();
                }
                await new Promise(resolve => setTimeout(resolve, 600));
            }
        }

        // 상대가 사용한 스킬 로그
        if (result.opponent_skill_used) {
            console.log(`상대 스킬 사용: ${result.opponent_skill_used.name} (${result.opponent_skill_used.attr})`);
        }

        // 첫 공격으로 게임 종료 시 바로 결과 표시
        if (result.first_attack_ko) {
            await new Promise(resolve => setTimeout(resolve, 1500));
            showGameOver(result.winner);
            UNLOCK();
            return;
        }

        // 로그 패널 표시 + 첫 번째 텍스트
        currentSentenceIndex = 0;
        showLogPanel();
        logText.textContent = pendingSentences[0];
        await new Promise(resolve => setTimeout(resolve, 1500));

        // 두 번째 공격 실행
        await handleSecondAttack(result);

        // 두 번째 텍스트 표시
        if (pendingSentences.length > 1) {
            logText.textContent = pendingSentences[1];
        }

        // 게임이 끝나지 않았으면 턴 종료
        await new Promise(resolve => setTimeout(resolve, 1500));
        endOfTurn();
    }

    /* --------------------------
       내레이션 설정
    --------------------------- */
    function setupNarration(result) {
        let narr = result.narration_sentences;

        if (!Array.isArray(narr)) {
            if (typeof narr === 'string') narr = [narr];
            else narr = ["전투가 계속됩니다."];
        }

        pendingSentences = narr.filter(v => v.trim().length > 0);
        if (!pendingSentences.length)
            pendingSentences = ["전투가 계속됩니다."];

        currentSentenceIndex = 0;
        logText.textContent = pendingSentences[0];
    }

    /* --------------------------
       두 번째 공격 실행 (자동)
    --------------------------- */
    async function handleSecondAttack(result) {
        const playerAttacksFirst = result.player_attacks_first !== undefined ? result.player_attacks_first : true;

        // 두 번째 공격자의 공격
        if (playerAttacksFirst) {
            // 상대방이 반격
            if (result.player_damage > 0) {
                // 공격 모션
                triggerAttackAnimation(opponentSprite, false);
                await new Promise(resolve => setTimeout(resolve, 400));
                // 피격 효과 + HP 업데이트
                triggerHitAnimation(playerSprite);
                showDamagePopup(playerSprite, result.player_damage, result.player_critical);
                updateHPBar('player', result.player_hp, result.player_max_hp);
                updateHPBar('opponent', result.opponent_hp, result.opponent_max_hp);
                if (result.player_critical) {
                    triggerCriticalFlash();
                }
                await new Promise(resolve => setTimeout(resolve, 600));
            }
        } else {
            // 플레이어가 반격
            if (result.is_item_used) {
                // 아이템 사용 시 회복 표시
                showDamagePopup(playerSprite, result.opponent_damage, false, true);
                updateHPBar('player', result.player_hp, result.player_max_hp);
                updateHPBar('opponent', result.opponent_hp, result.opponent_max_hp);
                await new Promise(resolve => setTimeout(resolve, 600));
            } else if (result.opponent_damage > 0) {
                // 공격 모션
                triggerAttackAnimation(playerSprite, true);
                await new Promise(resolve => setTimeout(resolve, 400));
                // 피격 효과 + HP 업데이트
                triggerHitAnimation(opponentSprite);
                showDamagePopup(opponentSprite, result.opponent_damage, result.opponent_critical);
                updateHPBar('player', result.player_hp, result.player_max_hp);
                updateHPBar('opponent', result.opponent_hp, result.opponent_max_hp);
                if (result.opponent_critical) {
                    triggerCriticalFlash();
                }
                await new Promise(resolve => setTimeout(resolve, 600));
            }
        }
    }

    /* --------------------------
       내레이션 수동 진행
    --------------------------- */
    async function handleNextSentence() {
        currentSentenceIndex++;

        // 첫 번째 넥스트: 두 번째 공격 실행
        if (currentSentenceIndex === 1 && pendingResult) {
            LOCK();
            sentenceCooldown = true;

            const result = pendingResult;
            
            // 첫 공격으로 게임 종료된 경우 바로 게임 오버
            if (result.first_attack_ko) {
                endOfTurn();
                UNLOCK();
                return;
            }
            
            const playerAttacksFirst = result.player_attacks_first !== undefined ? result.player_attacks_first : true;

            // 두 번째 공격자의 공격
            if (playerAttacksFirst) {
                // 상대방이 반격
                if (result.player_damage > 0) {
                    // 공격 모션
                    triggerAttackAnimation(opponentSprite, false);
                    await new Promise(resolve => setTimeout(resolve, 400));
                    // 피격 효과 (항상 흔들림)
                    triggerHitAnimation(playerSprite);
                    showDamagePopup(playerSprite, result.player_damage, result.player_critical);
                    if (result.player_critical) {
                        triggerCriticalFlash();
                    }
                    await new Promise(resolve => setTimeout(resolve, 400));
                }
            } else {
                // 플레이어가 반격
                if (result.opponent_damage > 0) {
                    // 공격 모션
                    triggerAttackAnimation(playerSprite, true);
                    await new Promise(resolve => setTimeout(resolve, 400));
                    // 피격 효과 (항상 흔들림)
                    triggerHitAnimation(opponentSprite);
                    showDamagePopup(opponentSprite, result.opponent_damage, result.opponent_critical);
                    if (result.opponent_critical) {
                        triggerCriticalFlash();
                    }
                    await new Promise(resolve => setTimeout(resolve, 400));
                }
            }

            // HP 바 업데이트 (최종 HP)
            updateHPBar('player', result.player_hp, result.player_max_hp);
            updateHPBar('opponent', result.opponent_hp, result.opponent_max_hp);
            await new Promise(resolve => setTimeout(resolve, 300));

            // 두 번째 텍스트 표시
            if (currentSentenceIndex < pendingSentences.length) {
                logText.textContent = pendingSentences[currentSentenceIndex];
            }

            setTimeout(() => {
                sentenceCooldown = false;
                UNLOCK();
            }, 150);
            return;
        }

        // 그 다음 넥스트: 남은 텍스트 표시 또는 턴 종료
        if (currentSentenceIndex < pendingSentences.length) {
            sentenceCooldown = true;
            logText.textContent = pendingSentences[currentSentenceIndex];
            setTimeout(() => (sentenceCooldown = false), 150);
            return;
        }

        endOfTurn();
    }

    /* --------------------------
       턴 종료 처리
    --------------------------- */
    function endOfTurn() {
        const result = pendingResult;
        pendingSentences = [];
        pendingResult = null;

        if (result && result.game_over) {
            showGameOver(result.winner);
            return;
        }

        hideLogPanel();
        updateItemState();
        UNLOCK();
    }

    /* --------------------------
       HP 바 업데이트 + 위험 상태 연출
    --------------------------- */
    function updateHPBar(target, hp, maxHp) {
        const bar = target === 'player' ? playerHpBar : opponentHpBar;
        const text = target === 'player' ? playerHpText : opponentHpText;
        const sprite = target === 'player' ? playerSprite : opponentSprite;

        const pct = (hp / maxHp) * 100;
        bar.style.width = pct + "%";
        text.textContent = `${hp} / ${maxHp}`;

        // 색 변경
        if (pct > 50) bar.className = "hp-bar-inner h-3 bg-green-400";
        else if (pct > 20) bar.className = "hp-bar-inner h-3 bg-yellow-400";
        else bar.className = "hp-bar-inner h-3 bg-red-500";

        // 30% 이하 경고 연출
        if (pct <= 30) sprite.classList.add("danger-state");
        else sprite.classList.remove("danger-state");
    }

    /* --------------------------
       데미지 팝업
    --------------------------- */
    function showDamagePopup(targetSprite, dmg, isCritical = false, isHeal = false) {
        const pop = document.createElement('div');
        pop.className = 'damage-popup';

        if (isHeal) {
            pop.textContent = '+' + dmg;
            pop.style.color = '#4ade80';
            pop.style.fontSize = '1.8rem';
            pop.style.textShadow = '0 2px 0 #000, 0 0 14px #22c55e';
        } else if (isCritical) {
            pop.textContent = 'CRITICAL! ' + dmg;
            pop.style.color = '#fde047';
            pop.style.fontSize = '1.5rem';
            pop.style.textShadow = '0 2px 0 #000, 0 0 14px #eab308, 0 0 28px #ca8a04';
        } else {
            pop.textContent = dmg;
        }

        targetSprite.appendChild(pop);
        setTimeout(() => pop.remove(), 850);
    }

    /* --------------------------
       크리티컬 플래시 효과
    --------------------------- */
    function triggerCriticalFlash() {
        critFlash.classList.remove('hidden');
        critFlash.classList.remove('crit-effect');
        void critFlash.offsetWidth;
        critFlash.classList.add('crit-effect');
        triggerScreenShake();
    }

    /* --------------------------
       스킬 파동 (속성별 색)
    --------------------------- */
    function createSkillRing(attr, sprite) {
        const colorMap = {
            fire:     "#ff5533",
            water:    "#3399ff",
            grass:    "#33dd66",
            ice:      "#66ffee",
            electric: "#ffdd00",
            psychic:  "#ff55aa",
            fighting: "#cc4400",
            dark:     "#6644bb",
            fairy:    "#ff99cc",
            normal:   "#bbbbbb",
            light:    "#ffff88",
            punch:    "#ff8833"
        };

        const color = colorMap[attr] || "#ffffff";

        // 두 개 링을 시차(180ms)를 두고 생성
        [0, 180].forEach(delay => {
            const ring = document.createElement('div');
            ring.className = 'skill-ring';
            ring.style.background = color;
            ring.style.animationDelay = delay + 'ms';
            sprite.appendChild(ring);
            setTimeout(() => ring.remove(), 750 + delay);
        });
    }

    /* --------------------------
       화면 흔들림
    --------------------------- */
    function triggerScreenShake() {
        const scene = document.querySelector('.battle-scene');
        if (!scene) return;
        scene.classList.remove('scene-shake');
        void scene.offsetWidth;
        scene.classList.add('scene-shake');
        setTimeout(() => scene.classList.remove('scene-shake'), 400);
    }

    /* --------------------------
       피격 효과 (흰색 깜빡임 + 밀림 + 화면흔들)
    --------------------------- */
    function triggerHitAnimation(sprite) {
        const img = sprite.querySelector('img');
        const isOpponent = sprite === opponentSprite;
        const recoilClass = isOpponent ? 'hit-recoil-right' : 'hit-recoil-left';

        // 흰색 깜빡임 (포켓몬 HG/SS 스타일)
        if (img) {
            img.classList.remove('hit-blink');
            void img.offsetWidth;
            img.classList.add('hit-blink');
            setTimeout(() => img.classList.remove('hit-blink'), 500);
        }

        // 뒤로 밀림
        sprite.classList.remove(recoilClass);
        void sprite.offsetWidth;
        sprite.classList.add(recoilClass);
        setTimeout(() => sprite.classList.remove(recoilClass), 460);

        // 화면 흔들림
        triggerScreenShake();
    }

    /* --------------------------
       공격 모션
    --------------------------- */
    function triggerAttackAnimation(sprite, isPlayer) {
        const animClass = isPlayer ? "attack-right" : "attack-left";
        sprite.classList.remove(animClass);
        void sprite.offsetWidth;
        sprite.classList.add(animClass);
    }

    /* --------------------------
       아이템 사용 후 비활성화
    --------------------------- */
    function updateItemState() {
        if (!itemUsed || !itemButton) return;
        itemButton.disabled = true;
        itemButton.classList.add("opacity-50", "cursor-not-allowed", "grayscale");
    }

    /* --------------------------
       UI 표시 제어
    --------------------------- */
    function showLogPanel() {
        commandPanel.classList.add("hidden");
        logPanel.classList.remove("hidden");
    }

    function hideLogPanel() {
        logPanel.classList.add("hidden");
        commandPanel.classList.remove("hidden");
    }

    /* --------------------------
       게임 오버
    --------------------------- */
    function showGameOver(winner) {
        // 플레이어 승리 시 승리 메시지와 포획 버튼 표시
        if (winner === "player") {
            let txt = "🏆 승리! 🏆";
            winnerText.textContent = txt;
            winnerText.className = "text-4xl font-bold mb-6 text-green-600";
            
            // 포획 버튼 표시
            const captureButton = document.getElementById("capture-button");
            if (captureButton) {
                captureButton.classList.remove("hidden");
            }
            
            gameOverModal.classList.remove("hidden");
            gameOverModal.classList.add("flex");
            return;
        }

        // 패배 시 바로 게임 오버 모달
        let txt = "패배했습니다...";
        winnerText.textContent = txt;
        winnerText.className = "text-4xl font-bold mb-6 text-red-600";

        gameOverModal.classList.remove("hidden");
        gameOverModal.classList.add("flex");
    }

    /* --------------------------
       포획 화면
    --------------------------- */
    function showCaptureScreen() {
        const captureScreen = document.getElementById("capture-screen");
        const capturePokemonImg = document.getElementById("capture-pokemon-img");
        const opponentImg = document.querySelector("#opponent-sprite img");
        
        // 상대 포켓몬 이미지 설정
        capturePokemonImg.src = opponentImg.src;
        capturePokemonImg.alt = opponentImg.alt;
        
        // 배틀 씬에 포획 모드 클래스 추가 (캐릭터들 숨김)
        const battleContainer = document.querySelector(".battle-container");
        if (battleContainer) {
            battleContainer.classList.add("capture-active");
        }
        
        // 포획 화면 표시
        captureScreen.classList.remove("hidden");
        
        // 스페이스바 이벤트 리스너
        const handleSpace = (e) => {
            if (e.code === "Space") {
                e.preventDefault();
                document.removeEventListener("keydown", handleSpace);
                // SPACE 누른 후 화면 확대 시작
                if (battleContainer) {
                    battleContainer.classList.add("capture-zooming");
                }
                throwPokeball();
            }
        };
        
        document.addEventListener("keydown", handleSpace);
    }

    async function throwPokeball() {
        const pokeball = document.getElementById("pokeball");
        const capturePokemon = document.getElementById("capture-pokemon");
        const captureInstruction = document.querySelector(".capture-instruction");
        
        // 안내 메시지 숨기기
        captureInstruction.style.display = "none";
        
        // 몬스터볼 표시 및 던지기 (회전 많이!)
        pokeball.classList.remove("hidden");
        pokeball.classList.add("ball-throw");
        
        // 1.5초 후 포켓몬 흡수
        await new Promise(resolve => setTimeout(resolve, 1500));
        capturePokemon.classList.add("pokemon-captured");
        
        // 0.8초 후 흡수 완료, 볼 확대!
        await new Promise(resolve => setTimeout(resolve, 800));
        pokeball.classList.remove("ball-throw");
        pokeball.classList.add("ball-enlarge");
        
        // 0.3초 확대 애니메이션 대기
        await new Promise(resolve => setTimeout(resolve, 300));
        pokeball.classList.remove("ball-enlarge");
        
        // 잠깐 멈춤 후 첫 번째 흔들림 - 띠링!
        await new Promise(resolve => setTimeout(resolve, 200));
        pokeball.classList.add("ball-shake");
        await new Promise(resolve => setTimeout(resolve, 800));
        pokeball.classList.remove("ball-shake");
        
        // 긴장감! 좀 더 긴 멈춤
        await new Promise(resolve => setTimeout(resolve, 400));
        
        // 두 번째 흔들림 - 띠링!
        pokeball.classList.add("ball-shake");
        await new Promise(resolve => setTimeout(resolve, 800));
        pokeball.classList.remove("ball-shake");
        
        // 더 긴장되는 멈춤...
        await new Promise(resolve => setTimeout(resolve, 500));
        
        // 세 번째 흔들림 - 띠링!
        pokeball.classList.add("ball-shake");
        await new Promise(resolve => setTimeout(resolve, 800));
        pokeball.classList.remove("ball-shake");
        
        // 마지막 숨죽이는 순간...
        await new Promise(resolve => setTimeout(resolve, 600));
        
        // 성공 이펙트 - 착!
        pokeball.classList.add("ball-success");
        await new Promise(resolve => setTimeout(resolve, 400));
        
        showCaptureSuccess();
    }

    function showCaptureSuccess() {
        const captureScreen = document.getElementById("capture-screen");
        captureScreen.classList.add("hidden");
        
        // 캐릭터 다시 보이게 & 확대 효과 제거
        const battleContainer = document.querySelector(".battle-container");
        if (battleContainer) {
            battleContainer.classList.remove("capture-active");
            battleContainer.classList.remove("capture-zooming");
        }
        
        // 포획한 포켓몬을 localStorage에 저장
        saveCapturedPokemon();
        
        // 승리 모달 표시
        let txt = "🎉 승리! 포켓몬을 잡았다! 🎉";
        winnerText.textContent = txt;
        winnerText.className = "text-4xl font-bold mb-6 text-green-600";
        
        // 포획 버튼 숨기고 도감 보기 버튼 표시
        const captureButton = document.getElementById("capture-button");
        if (captureButton) {
            captureButton.classList.add("hidden");
        }
        
        const pokedexButton = document.getElementById("pokedex-button");
        if (pokedexButton) {
            pokedexButton.classList.remove("hidden");
        }

        gameOverModal.classList.remove("hidden");
        gameOverModal.classList.add("flex");
    }
    
    // 포획한 포켓몬을 localStorage에 저장
    function saveCapturedPokemon() {
        try {
            const opponentData = window.opponentData;
            if (!opponentData) return;
            
            // 기존 포획 목록 가져오기
            const captured = JSON.parse(localStorage.getItem('capturedPokemon') || '[]');
            
            // 현재 날짜/시간
            const now = new Date();
            const capturedDate = now.toLocaleString('ko-KR');
            
            // 포켓몬 정보 추가
            captured.push({
                name: opponentData.name,
                portrait: opponentData.portrait,
                hp: opponentData.max_hp,
                max_hp: opponentData.max_hp,
                attack: opponentData.attack,
                defense: opponentData.defense,
                speed: opponentData.speed,
                capturedDate: capturedDate
            });
            
            // localStorage에 저장
            localStorage.setItem('capturedPokemon', JSON.stringify(captured));
        } catch (error) {
            console.error('포켓몬 저장 실패:', error);
        }
    }
}
