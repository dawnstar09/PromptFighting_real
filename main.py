# -*- coding: utf-8 -*-
"""
PromptFighting - AI 기반 캐릭터 배틀 게임
얼굴 감정 분석을 통한 캐릭터 생성 및 턴제 배틀 시스템
"""

import os
import uuid
import base64
import random
import cv2
import numpy as np
import json
from typing import Optional, Dict, List
from deepface import DeepFace
import tempfile

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from openai import OpenAI

load_dotenv()

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

os.makedirs("static/portraits", exist_ok=True)

face_cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
face_cascade = cv2.CascadeClassifier(face_cascade_path)

# ===========================================================
#   캐릭터 데이터 관리
# ===========================================================

CHAR_DB_PATH = "characters.json"


def load_characters():
    if not os.path.exists(CHAR_DB_PATH):
        return []
    try:
        with open(CHAR_DB_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []


def save_characters(chars):
    with open(CHAR_DB_PATH, "w", encoding="utf-8") as f:
        json.dump(chars, f, ensure_ascii=False, indent=2)


def add_or_update_character(c):
    chars = load_characters()
    for i, ch in enumerate(chars):
        if ch.get("id") == c.get("id"):
            chars[i] = c
            break
    else:
        chars.append(c)
    save_characters(chars)


def get_character_by_id(cid):
    for c in load_characters():
        if c.get("id") == cid:
            return c
    return None


# ===========================================================
#   전투용 전역 상태
# ===========================================================

current_player_id: Optional[str] = None
player_character = {}

default_opponent_template = {
    "name": "훈련용 봇",
    "user_prompt": "기본 테스트용 봇.",
    "hp": 100,
    "max_hp": 100,
    "attack": 15,
    "defense": 12,
    "speed": 10,
    "traits": ["균형잡힌", "훈련된"],
    "skills": [
        {"name": "기본 공격", "description": "평범하게 공격합니다.", "attr": "fighting"},
        {"name": "냉기 보호막", "description": "방어력 강화.", "attr": "ice"},
        {"name": "에너지 브레이크", "description": "강한 공격.", "attr": "electric"}
    ],
    "item": {"name": "작은 회복약", "description": "체력을 회복합니다."},
    "portrait_url": "https://via.placeholder.com/200"
}

opponent_character = default_opponent_template.copy()
player_item_used = False
current_battle_bg = "battlebg1.jpg"


# ===========================================================
#   요청 모델
# ===========================================================

class AnalyzeRequest(BaseModel):
    image_data: str
    user_prompt: str = "temp"  # 분석만 할 때는 임시 값

class CreateRequest(BaseModel):
    image_data: str
    character_name: str
    user_prompt: str


class TurnRequest(BaseModel):
    action_type: str
    action_index: int


# ===========================================================
#   얼굴 분석 with DeepFace
# ===========================================================

# ===========================================================
#   얼굴 분석 with DeepFace
# ===========================================================

def analyze_face_with_deepface(image_bytes: bytes) -> Dict:
    """
    DeepFace를 사용하여 얼굴 감정 분석 및 특성 추출
    Returns: {
        'emotions': dict,  # 7가지 감정 점수
        'dominant_emotion': str,
        'traits': list,  # 추출된 특성들
        'stats': dict  # HP, Attack 등
    }
    """
    try:
        # 임시 파일로 저장 (DeepFace는 파일 경로 필요)
        with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as tmp:
            tmp.write(image_bytes)
            tmp_path = tmp.name
        
        # DeepFace로 감정 분석
        analysis = DeepFace.analyze(
            img_path=tmp_path,
            actions=['emotion'],
            enforce_detection=False,
            detector_backend='opencv'
        )
        
        # 결과가 리스트인 경우 첫 번째 얼굴 사용
        if isinstance(analysis, list):
            analysis = analysis[0]
        
        emotions = analysis['emotion']
        # numpy float32를 일반 float로 변환
        emotions = {k: float(v) for k, v in emotions.items()}
        dominant = analysis['dominant_emotion']
        
        # 임시 파일 삭제
        os.unlink(tmp_path)
        
        # 감정 기반 스탯 계산
        stats = calculate_stats_from_emotions(emotions)
        
        # 특성 추출 (4-16가지)
        traits = extract_traits_from_emotions(emotions, dominant)
        
        return {
            'emotions': emotions,
            'dominant_emotion': dominant,
            'traits': traits,
            'stats': stats,
            'description': generate_emotion_description(emotions, dominant)
        }
        
    except Exception as e:
        print(f"DeepFace 분석 실패: {e}")
        # 폴백: 기본값 반환
        return {
            'emotions': {'neutral': 100.0},
            'dominant_emotion': 'neutral',
            'traits': ['신비로운', '균형잡힌'],
            'stats': {'hp': 100, 'attack': 15, 'defense': 12, 'speed': 10},
            'description': '얼굴 감지 실패. 신비로운 분위기.'
        }


def calculate_stats_from_emotions(emotions: Dict[str, float]) -> Dict[str, int]:
    """
    감정 값을 기반으로 포켓몬 스타일 스탯 계산
    
    감정-스탯 매핑:
    - HP: happy + neutral (긍정적 안정감)
    - Attack: angry + disgust (공격성)
    - Defense: fear + sad (방어적 자세)
    - Speed: surprise + happy (민첩성)
    """
    # 감정 값 정규화 (0-100 범위)
    happy = emotions.get('happy', 0)
    sad = emotions.get('sad', 0)
    angry = emotions.get('angry', 0)
    surprise = emotions.get('surprise', 0)
    fear = emotions.get('fear', 0)
    disgust = emotions.get('disgust', 0)
    neutral = emotions.get('neutral', 0)
    
    # HP: 70-150 범위
    hp_base = (happy * 0.5 + neutral * 0.5) / 100
    hp = int(70 + hp_base * 80)
    
    # Attack: 10-25 범위
    attack_base = (angry * 0.6 + disgust * 0.4) / 100
    attack = int(10 + attack_base * 15)
    
    # Defense: 8-20 범위
    defense_base = (fear * 0.4 + sad * 0.3 + neutral * 0.3) / 100
    defense = int(8 + defense_base * 12)
    
    # Speed: 8-20 범위
    speed_base = (surprise * 0.6 + happy * 0.4) / 100
    speed = int(8 + speed_base * 12)
    
    return {
        'hp': max(70, min(150, hp)),
        'attack': max(10, min(25, attack)),
        'defense': max(8, min(20, defense)),
        'speed': max(8, min(20, speed))
    }


def extract_traits_from_emotions(emotions: Dict[str, float], dominant: str) -> List[str]:
    """
    감정 분석 결과로부터 캐릭터 특성 추출 (4-16가지)
    """
    traits = []
    
    # 주요 감정 기반 특성
    emotion_traits = {
        'happy': ['쾌활한', '밝은', '긍정적인', '에너지 넘치는'],
        'sad': ['우울한', '사색적인', '조용한', '내성적인'],
        'angry': ['격렬한', '열정적인', '단호한', '강인한'],
        'surprise': ['민첩한', '호기심 많은', '변화무쌍한', '예측불가능한'],
        'fear': ['신중한', '방어적인', '조심스러운', '경계하는'],
        'disgust': ['까다로운', '비판적인', '독립적인', '강한 신념의'],
        'neutral': ['균형잡힌', '냉철한', '침착한', '이성적인']
    }
    
    # 주요 감정의 특성 추가
    if dominant in emotion_traits:
        traits.extend(emotion_traits[dominant][:2])
    
    # 높은 값을 가진 다른 감정들의 특성 추가
    sorted_emotions = sorted(emotions.items(), key=lambda x: x[1], reverse=True)
    for emotion, value in sorted_emotions[1:4]:  # 2-4위 감정
        if value > 15 and emotion in emotion_traits:  # 15% 이상만
            traits.append(emotion_traits[emotion][0])
    
    # 복합 특성 (감정 조합)
    if emotions.get('happy', 0) > 30 and emotions.get('surprise', 0) > 20:
        traits.append('모험을 즐기는')
    if emotions.get('angry', 0) > 25 and emotions.get('fear', 0) < 10:
        traits.append('두려움 없는')
    if emotions.get('neutral', 0) > 40:
        traits.append('전략적인')
    if emotions.get('sad', 0) > 30 and emotions.get('neutral', 0) > 20:
        traits.append('깊이 있는')
    
    # 최소 4개, 최대 16개 유지
    if len(traits) < 4:
        traits.extend(['특별한', '독특한', '카리스마 있는', '신비로운'][:4-len(traits)])
    elif len(traits) > 16:
        traits = traits[:16]
    
    return traits


def generate_emotion_description(emotions: Dict[str, float], dominant: str) -> str:
    """
    감정 분석 결과를 자연어로 설명
    """
    descriptions = {
        'happy': '행복하고 밝은 에너지가 느껴지는 얼굴',
        'sad': '차분하고 사색적인 분위기를 풍기는 얼굴',
        'angry': '강렬하고 열정적인 기운이 느껴지는 얼굴',
        'surprise': '생동감 넘치고 예측불가능한 매력의 얼굴',
        'fear': '신중하고 방어적인 느낌을 주는 얼굴',
        'disgust': '강한 개성과 신념이 느껴지는 얼굴',
        'neutral': '균형잡히고 냉철한 인상을 주는 얼굴'
    }
    
    return descriptions.get(dominant, '독특한 매력을 지닌 얼굴')


# ===========================================================
#   캐릭터 생성 프롬프트
# ===========================================================

SKILL_ATTRIBUTES = ["fire", "water", "grass", "ice", "electric", "psychic", "fighting", "dark", "fairy", "normal", "light", "punch"]

def get_character_gen_prompt(user_prompt: str, face_analysis: Dict) -> str:
    """
    DeepFace 감정 분석 결과를 활용한 포켓몬 스타일 캐릭터 생성
    """
    dominant = face_analysis['dominant_emotion']
    stats = face_analysis['stats']
    
    # 감정별 포켓몬 타입 추천
    emotion_to_types = {
        'happy': ['fairy', 'electric', 'psychic'],
        'sad': ['water', 'psychic', 'dark'],
        'angry': ['fire', 'fighting', 'punch'],
        'surprise': ['electric', 'psychic', 'fairy'],
        'fear': ['dark', 'psychic', 'ice'],
        'disgust': ['dark', 'fighting', 'normal'],
        'neutral': ['normal', 'psychic', 'fighting']
    }
    
    recommended_types = emotion_to_types.get(dominant, ['normal', 'psychic', 'fighting'])

    return f"""
다음 사용자의 자기소개를 읽고 RPG 캐릭터 기술 3개와 아이템 1개를 만드세요.

[자기소개]
{user_prompt}

---

기술 이름을 만들기 전에 반드시 다음 순서로 생각하세요:

STEP 1. 자기소개에서 핵심 단어/특징 3~5개를 뽑는다.
  예) "세상을 씹어먹는 래퍼" → 래퍼, 씹어먹다, 비트, 라임, 마이크

STEP 2. 그 단어들을 직접 기술 이름에 넣거나 변형한다.
  예) → "비트 씹어먹기", "라임 폭격", "마이크 드롭 킥"

STEP 3. 기술 이름에 자기소개의 단어/뉘앙스가 없으면 다시 만든다.
  → "전격 서프라이즈", "반짝임의 요정" 같은 이름은 절대 금지 (자기소개와 무관)

---

[추가 예시]
"열심히 공부하는 학생" → "벼락치기 폭발", "시험지 난도질", "수면 부채 분노"
"요리 잘하는 사람" → "불 조절 실패", "간 좀 볼게요", "비법 소스 투척"
"운동 좋아하는 사람" → "오버트레이닝", "단백질 과다", "헬창 돌진"
"긍정적이고 잘생긴 사람" → "존잘 오라", "행복 바이러스", "반짝반짝 어퍼컷"

---

[타입 선택용 감정 분석 - 이름에는 사용 금지]
주요 감정: {dominant} / 추천 타입: {', '.join(recommended_types)}
전체 타입: {recommended_types + ['fire', 'water', 'grass', 'ice', 'electric', 'psychic', 'fighting', 'dark', 'fairy', 'normal', 'light', 'punch']}

[스탯]
HP: {stats['hp']}, Attack: {stats['attack']}, Defense: {stats['defense']}, Speed: {stats['speed']}

---

조건:
- 'name' 필드 제외 (캐릭터명은 별도 입력)
- 모든 텍스트 한국어
- 기술 설명은 발동 모션/효과를 자기소개와 연결해서 생생하게
- 아이템도 자기소개 기반으로

JSON만 출력. 반드시 "thinking" 필드를 먼저 채운 뒤 나머지를 작성:

{{
  "thinking": "자기소개에서 뽑은 핵심 단어: [단어1, 단어2, 단어3]. 이 단어로 만들 기술 이름 후보: [후보1, 후보2, 후보3, 후보4, 후보5]. (**예시: 분노의 수험생 - '벼락치기 폭발', '시험지 난도질', '수면 부채 분노') 최종 선택: ...",
  "hp": {stats['hp']},
  "max_hp": {stats['hp']},
  "attack": {stats['attack']},
  "skills": [
    {{"name": "기술명", "description": "기술 설명", "attr": "타입"}},
    {{"name": "기술명", "description": "기술 설명", "attr": "타입"}},
    {{"name": "기술명", "description": "기술 설명", "attr": "타입"}}
  ],
  "item": {{"name": "아이템명", "description": "아이템 효과"}}
}}
"""


# ===========================================================
#   전투 프롬프트 생성 (포켓몬 스타일)
# ===========================================================

def get_battle_turn_prompt(p, o, player_action_desc, opp_action_desc, player_damage, opponent_damage, player_crit, opp_crit, player_attacks_first, is_player_healing):
    """
    포켓몬 배틀처럼 생동감 있고 빠른 템포의 전투 묘사 생성
    데미지는 이미 계산되어 전달됨
    player_attacks_first: 플레이어가 먼저 공격하는지 여부
    is_player_healing: 플레이어가 회복 아이템을 사용했는지 여부
    """
    # 캐릭터 특성 추출 (있다면)
    player_traits = p.get('traits', [])
    opp_traits = o.get('traits', [])
    
    player_stats = {
        'attack': p.get('attack', 15),
        'defense': p.get('defense', 12),
        'speed': p.get('speed', 10),
        'hp': p.get('hp', 100),
        'max_hp': p.get('max_hp', 100)
    }
    
    opp_stats = {
        'attack': o.get('attack', 15),
        'defense': o.get('defense', 12),
        'speed': o.get('speed', 10),
        'hp': o.get('hp', 100),
        'max_hp': o.get('max_hp', 100)
    }
    
    # HP 비율 계산
    player_hp_percent = (player_stats['hp'] / player_stats['max_hp']) * 100
    opp_hp_percent = (opp_stats['hp'] / opp_stats['max_hp']) * 100

    return f"""
포켓몬 스타일의 RPG 배틀 장면을 생성합니다.
두 캐릭터가 각자의 기술을 사용하여 전투를 펼칩니다.

[{'**먼저 공격: ' + p['name'] + '**' if player_attacks_first else '나중 공격: ' + p['name']}]
- 스탯: 공격력 {player_stats['attack']} | 방어력 {player_stats['defense']} | 속도 {player_stats['speed']}
- **현재 HP: {player_stats['hp']}/{player_stats['max_hp']} ({player_hp_percent:.0f}%)**
- 특성: {', '.join(player_traits[:3]) if player_traits else '없음'}
- 행동: {player_action_desc}
- {'회복량: ' + str(opponent_damage) if is_player_healing else '가한 데미지: ' + str(opponent_damage) + ('(크리티컬!)' if opp_crit else '')}

[{'**먼저 공격: ' + o['name'] + '**' if not player_attacks_first else '나중 공격: ' + o['name']}]
- 스탯: 공격력 {opp_stats['attack']} | 방어력 {opp_stats['defense']} | 속도 {opp_stats['speed']}
- **현재 HP: {opp_stats['hp']}/{opp_stats['max_hp']} ({opp_hp_percent:.0f}%)**
- 특성: {', '.join(opp_traits[:3]) if opp_traits else '없음'}
- 행동: {opp_action_desc}
- 가한 데미지: {player_damage}{'(크리티컬!)' if player_crit else ''}

[배틀 나레이션 요구사항]
**반드시 모든 나레이션을 한국어로 작성하세요.**

1. **narration_sentences**: 2-3개의 짧고 강렬한 **한국어** 문장 배열
   - 포켓몬 애니메이션처럼 생동감 있게
   - **반드시 속도가 빠른 캐릭터가 먼저 공격하는 순서로 묘사**
   - 첫 번째 문장: 먼저 공격하는 캐릭터의 기술 발동 (한국어)
   - 두 번째 문장: 나중에 공격하는 캐릭터의 기술 발동 또는 반격 (한국어)
   - 세 번째 문장 (선택적): 결과 요약 (한국어)
   - **기술 이름을 한국어로 번역하거나 한국어 표현 사용**
   - 빠른 템포로 진행 (불필요한 설명 최소화)
   - 크리티컬 히트가 있다면 특별히 강조
   - 예시: "{p['name'] if player_attacks_first else o['name']}의 강력한 일격!", "급소에 명중했다!", "치명타가 작렬한다!"

2. **전투 역학**:
   - 속도가 빠른 캐릭터가 먼저 공격하는 것처럼 묘사
   - **현재 HP를 고려하여, HP가 더 높은 캐릭터가 우세하다는 느낌으로 묘사**
   - 특성을 전투에 자연스럽게 녹여내기
   - 양측 모두 피해를 입지만, 더 강한 공격이 우세하게
   - 데미지 크기에 따라 표현 강도 조절
   - **{'플레이어가 회복 아이템을 사용했습니다. 치유/회복 관련 표현을 사용하세요.' if is_player_healing else '플레이어가 공격 스킬을 사용했습니다. 공격/데미지 표현만 사용하세요.'}**

**중요**: 데미지는 이미 계산되어 제공되었으므로, 나레이션만 생성하면 됩니다.

**JSON 출력 형식:**

{{
  "narration_sentences": [
    "문장1 (먼저 공격하는 캐릭터의 기술 발동)", 
    "문장2 (나중에 공격하는 캐릭터의 기술 발동)",
    "문장3 (결과) - 선택적"
  ]
}}
"""


# ===========================================================
#   데미지 계산 함수
# ===========================================================

def calculate_damage(attacker: Dict, defender: Dict, skill: Dict) -> int:
    """
    스탯 기반 데미지 계산
    
    Parameters:
    - attacker: 공격자 캐릭터 정보 (attack, speed 스탯 포함)
    - defender: 방어자 캐릭터 정보 (defense 스탯 포함)  
    - skill: 사용한 스킬 정보 (attr 속성 포함)
    
    Returns:
    - 계산된 기본 데미지 (방어력 적용 전)
    """
    # 기본 공격력
    base_attack = attacker.get('attack', 15)
    
    # 속도 보너스 (속도가 높을수록 추가 데미지)
    attacker_speed = attacker.get('speed', 10)
    defender_speed = defender.get('speed', 10)
    speed_diff = attacker_speed - defender_speed
    
    # 속도 차이가 5 이상이면 보너스 (최대 20%)
    speed_bonus = 0
    if speed_diff >= 5:
        speed_bonus = min(0.2, (speed_diff - 4) * 0.05)
    
    # 기본 데미지 = 공격력 * (1.0 ~ 1.3) 랜덤 배율
    random_multiplier = random.uniform(1.0, 1.3)
    base_damage = base_attack * random_multiplier
    
    # 속도 보너스 적용
    base_damage = base_damage * (1 + speed_bonus)
    
    # 크리티컬 판정 (5% 확률)
    is_critical = random.random() < 0.05
    if is_critical:
        base_damage *= 1.5
    
    # 속성 효과 (간단한 보너스/패널티, 10% 이내)
    skill_attr = skill.get('attr', 'normal')
    # 여기에 속성 상성 로직을 추가할 수 있음
    # 예시: 특정 속성 조합에 따라 ±10%
    
    # 최종 데미지 범위 제한
    damage = int(base_damage)
    
    return damage, is_critical


# ===========================================================
#   라우팅
# ===========================================================

@app.get("/", response_class=HTMLResponse)
async def root(req: Request):
    response = templates.TemplateResponse(
        "index.html", 
        {"request": req},
        media_type="text/html; charset=utf-8"
    )
    return response


@app.get("/create", response_class=HTMLResponse)
async def create_page(req: Request):
    response = templates.TemplateResponse(
        "create.html", 
        {"request": req},
        media_type="text/html; charset=utf-8"
    )
    return response


@app.post("/analyze-face")
async def analyze_face(data: AnalyzeRequest):
    """
    얼굴 분석만 수행하는 엔드포인트
    """
    try:
        # 이미지 디코딩
        image_str = data.image_data.split(",")[1]
        image_bytes = base64.b64decode(image_str)

        # DeepFace로 얼굴 분석
        face_analysis = analyze_face_with_deepface(image_bytes)

        # JSON 직렬화를 위해 모든 값을 Python 네이티브 타입으로 변환
        return JSONResponse({
            "success": True,
            "face_analysis": {
                "dominant_emotion": str(face_analysis['dominant_emotion']),
                "emotions": {k: float(v) for k, v in face_analysis['emotions'].items()},
                "traits": [str(t) for t in face_analysis['traits']],
                "description": str(face_analysis.get('description', '')),
                "stats": {k: int(v) for k, v in face_analysis['stats'].items()}
            }
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse(status_code=500, content={"success": False, "message": str(e)})


@app.post("/create-character")
async def create_character(data: CreateRequest):
    global current_player_id, player_character

    try:
        # 이미지 디코딩
        image_str = data.image_data.split(",")[1]
        image_bytes = base64.b64decode(image_str)

        # DeepFace로 얼굴 분석
        face_analysis = analyze_face_with_deepface(image_bytes)

        # 이미지 저장
        fname = f"{uuid.uuid4()}.jpg"
        fpath = os.path.join("static/portraits", fname)
        with open(fpath, "wb") as f:
            f.write(image_bytes)

        portrait_url = f"/static/portraits/{fname}"

        # 캐릭터 생성 프롬프트 요청 (이름 제외)
        prompt = get_character_gen_prompt(data.user_prompt, face_analysis)

        comp = client.chat.completions.create(
            model="gpt-4o",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": "You are a Korean RPG character creator. Output JSON only. Do NOT include 'name' field. The JSON must start with a 'thinking' field where you first extract 3-5 keywords from the user's self-description, brainstorm skill name candidates using those exact keywords, then pick the best ones. Skill names MUST contain words or concepts from the self-description. Never use generic fantasy names like '파동', '방패', '요정', '빛의' unless they appear in the self-description. All text in Korean."},
                {"role": "user", "content": prompt}
            ]
        )

        char_data = json.loads(comp.choices[0].message.content)
        char_data.pop("thinking", None)  # reasoning field 제거

        # 사용자가 입력한 이름 사용
        char_data["name"] = data.character_name

        # 감정 분석 기반 스탯 적용
        stats = face_analysis['stats']
        
        cid = str(uuid.uuid4())

        # 속성(attr)이 없으면 랜덤 할당 (안전장치)
        for s in char_data["skills"]:
            if "attr" not in s:
                s["attr"] = random.choice(SKILL_ATTRIBUTES)

        # 캐릭터 데이터 업데이트 (JSON 직렬화를 위해 모든 값을 Python 네이티브 타입으로 변환)
        char_data.update({
            "id": cid,
            "hp": int(stats['hp']),
            "max_hp": int(stats['hp']),
            "attack": int(stats['attack']),
            "defense": int(stats.get('defense', 12)),
            "speed": int(stats.get('speed', 10)),
            "user_prompt": data.user_prompt,
            "portrait_url": portrait_url,
            "dominant_emotion": str(face_analysis['dominant_emotion']),
            "traits": [str(t) for t in face_analysis['traits']],
            "emotions": {k: float(v) for k, v in face_analysis['emotions'].items()}
        })

        player_character = char_data
        current_player_id = cid

        add_or_update_character(char_data)

        return JSONResponse({
            "redirect_url": "/characters",
            "face_analysis": {
                "dominant_emotion": str(face_analysis['dominant_emotion']),
                "emotions": {k: float(v) for k, v in face_analysis['emotions'].items()},
                "traits": [str(t) for t in face_analysis['traits']],
                "description": str(face_analysis.get('description', ''))
            }
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse(status_code=500, content={"message": str(e)})


@app.get("/characters", response_class=HTMLResponse)
async def char_list(req: Request):
    chars = load_characters()
    response = templates.TemplateResponse(
        "characters.html",
        {"request": req, "characters": chars, "current_player_id": current_player_id},
        media_type="text/html; charset=utf-8"
    )
    return response
    response.charset = "utf-8"
    return response


@app.post("/set-player/{cid}")
async def set_player(cid: str):
    global player_character, current_player_id
    c = get_character_by_id(cid)
    if c:
        current_player_id = cid
        player_character = c
    return RedirectResponse("/characters", status_code=303)


@app.post("/delete-character/{cid}")
async def delete_char(cid: str):
    global current_player_id, player_character
    chars = load_characters()
    chars = [c for c in chars if c["id"] != cid]
    save_characters(chars)

    if current_player_id == cid:
        current_player_id = None
        player_character = {}

    return RedirectResponse("/characters", status_code=303)


@app.get("/battle", response_class=HTMLResponse)
async def battle(req: Request, mode: Optional[str] = None, opponent_id: Optional[str] = None):
    global player_character, opponent_character, current_player_id, player_item_used, current_battle_bg

    # 배경 이미지 리스트
    battle_bgs = [
        "battlebg1.jpg",
        "battlebg2.jpg",
        "battlebg3.jpg",
        "battlebg4.jpg",
        "battlebg5.jpg",
        "battlebg6.jpg",
        "battlebg7.jpg",
        "battlebg8.jpg"
    ]

    # 랜덤 배경 1개 선택
    selected_bg = random.choice(battle_bgs)
    current_battle_bg = selected_bg

    chars = load_characters()

    player = None
    if current_player_id:
        player = get_character_by_id(current_player_id)
    if not player and chars:
        player = chars[-1]
        current_player_id = player["id"]

    if not player:
        return RedirectResponse("/create")

    # opponent 선택
    others = [c for c in chars if c["id"] != player["id"]]
    
    # mode가 'select'이고 opponent_id가 제공된 경우, 해당 캐릭터를 선택
    if mode == "select" and opponent_id:
        opponent = get_character_by_id(opponent_id)
        if not opponent or opponent["id"] == player["id"]:
            # 유효하지 않은 상대면 무작위 선택으로 대체
            if others:
                opponent = random.choice(others)
            else:
                opponent = default_opponent_template.copy()
    else:
        # mode가 'random'이거나 아무 파라미터가 없으면 무작위 선택
        if others:
            opponent = random.choice(others)
        else:
            opponent = default_opponent_template.copy()

    # HP 초기화
    player["hp"] = player["max_hp"]
    opponent["hp"] = opponent["max_hp"]
    
    # 기존 캐릭터에 defense/speed가 없으면 기본값 설정
    if "defense" not in player:
        player["defense"] = 12
    if "speed" not in player:
        player["speed"] = 10
    if "defense" not in opponent:
        opponent["defense"] = 12
    if "speed" not in opponent:
        opponent["speed"] = 10
    if "traits" not in player:
        player["traits"] = []
    if "traits" not in opponent:
        opponent["traits"] = []

    player_character = player
    opponent_character = opponent
    player_item_used = False

    response = templates.TemplateResponse(
        "battle.html",
        {
            "request": req,
            "player": player_character,
            "opponent": opponent_character,
            "background": selected_bg
        },
        media_type="text/html; charset=utf-8"
    )
    return response


@app.get("/capture", response_class=HTMLResponse)
async def capture(req: Request):
    """포켓몬 포획 화면 페이지"""
    global opponent_character, current_battle_bg
    
    return templates.TemplateResponse(
        "capture.html",
        {
            "request": req,
            "opponent": opponent_character,
            "background": current_battle_bg
        },
        media_type="text/html; charset=utf-8"
    )


@app.post("/turn")
async def turn(data: TurnRequest):
    global player_character, opponent_character, player_item_used

    try:
        # 스피드 비교하여 공격 순서 결정
        player_speed = player_character.get('speed', 10)
        opponent_speed = opponent_character.get('speed', 10)
        
        # 스피드가 같으면 50/50 확률
        if player_speed > opponent_speed:
            player_attacks_first = True
        elif player_speed < opponent_speed:
            player_attacks_first = False
        else:
            player_attacks_first = random.choice([True, False])
        
        # 플레이어 행동 설정
        player_skill = None
        if data.action_type == "skill":
            player_skill = player_character["skills"][data.action_index]
            player_action_desc = f"{player_skill['name']}({player_skill['attr']}) 사용: {player_skill['description']}"
        else:
            it = player_character["item"]
            player_action_desc = f"아이템 '{it['name']}' 사용: {it['description']}"

        # 상대 행동 랜덤 (스킬 4개 중 랜덤)
        opponent_skill_index = random.randint(0, len(opponent_character["skills"]) - 1)
        opponent_skill = opponent_character["skills"][opponent_skill_index]
        opp_action_desc = f"{opponent_skill['name']}({opponent_skill['attr']}) 사용: {opponent_skill['description']}"

        # 스탯 기반 데미지 계산
        if player_skill:
            # 플레이어가 스킬 사용
            opponent_base_damage, opp_is_crit = calculate_damage(player_character, opponent_character, player_skill)
            player_heal_amount = 0  # 스킬 사용 시 회복 없음
        else:
            # 아이템 사용 시 회복 (공격력 기반으로 회복량 계산)
            # 가상의 스킬로 데미지를 계산하여 회복량으로 사용
            virtual_skill = {"attr": "normal", "name": "회복"}
            heal_amount, opp_is_crit = calculate_damage(player_character, opponent_character, virtual_skill)
            opponent_base_damage = 0  # 상대에게 데미지 없음
            player_heal_amount = heal_amount  # 플레이어가 회복
        
        # 상대가 항상 스킬 사용
        player_base_damage, player_is_crit = calculate_damage(opponent_character, player_character, opponent_skill)
        
        # 방어력 적용
        player_def = player_character.get('defense', 12)
        opp_def = opponent_character.get('defense', 12)
        
        # 방어력에 따른 데미지 감소 (방어력 1당 2% 감소, 최대 40%)
        p_dmg_reduction = min(0.4, player_def * 0.02)
        o_dmg_reduction = min(0.4, opp_def * 0.02)
        
        player_final_damage = int(player_base_damage * (1 - p_dmg_reduction))
        opponent_final_damage = int(opponent_base_damage * (1 - o_dmg_reduction))

        # AI 전투 나레이션 생성 (데미지는 이미 계산됨, 공격 순서 포함)
        is_player_healing = (player_skill is None)  # 아이템 사용 시 회복
        prompt = get_battle_turn_prompt(
            player_character, 
            opponent_character,
            player_action_desc, 
            opp_action_desc,
            player_final_damage,
            opponent_final_damage if player_skill else player_heal_amount,
            player_is_crit,
            opp_is_crit,
            player_attacks_first,
            is_player_healing
        )

        comp = client.chat.completions.create(
            model="gpt-4o",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": "You are a Korean Pokemon battle narrator. Always write narration_sentences in Korean language. Output JSON with narration_sentences array only. All text in narration_sentences must be in Korean."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8
        )

        j = json.loads(comp.choices[0].message.content)

        # HP 업데이트 (배율 조정)
        # 현재 HP 백업
        original_player_hp = player_character["hp"]
        original_opponent_hp = opponent_character["hp"]
        
        # 먼저 공격한 후의 중간 HP 계산
        if player_attacks_first:
            # 플레이어가 먼저 행동
            if player_skill:
                # 스킬 사용: 상대에게 데미지
                after_first_attack_player_hp = original_player_hp
                after_first_attack_opponent_hp = max(0, original_opponent_hp - opponent_final_damage * 3)
            else:
                # 아이템 사용: 플레이어 회복
                heal_final = int(player_heal_amount * 3)
                after_first_attack_player_hp = min(player_character["max_hp"], original_player_hp + heal_final)
                after_first_attack_opponent_hp = original_opponent_hp
        else:
            # 상대방이 먼저 공격
            after_first_attack_player_hp = max(0, original_player_hp - player_final_damage * 2)
            after_first_attack_opponent_hp = original_opponent_hp
        
        # 첫 번째 공격으로 게임 종료 체크
        first_attack_ko = (after_first_attack_player_hp <= 0 or after_first_attack_opponent_hp <= 0)
        
        # 최종 HP (둘 다 행동한 후) - 첫 공격으로 끝나지 않은 경우만
        if not first_attack_ko:
            if player_skill:
                # 플레이어가 스킬 사용: 상대에게 데미지, 플레이어는 상대 공격 받음
                opponent_character["hp"] = max(0, original_opponent_hp - opponent_final_damage * 3)
                player_character["hp"] = max(0, original_player_hp - player_final_damage * 2)
            else:
                # 플레이어가 아이템 사용: 회복하고 상대 공격도 받음
                heal_final = int(player_heal_amount * 3)
                player_character["hp"] = max(0, min(player_character["max_hp"], original_player_hp + heal_final) - player_final_damage * 2)
                # 아이템 사용 시 상대에게 데미지 없음
                opponent_character["hp"] = original_opponent_hp
        else:
            # 첫 공격으로 끝난 경우 중간 HP를 최종 HP로
            player_character["hp"] = after_first_attack_player_hp
            opponent_character["hp"] = after_first_attack_opponent_hp

        # 게임 오버 판정
        game_over = False
        winner = None

        if player_character["hp"] <= 0 and opponent_character["hp"] <= 0:
            game_over = True
            winner = "draw"
        elif player_character["hp"] <= 0:
            game_over = True
            winner = "opponent"
        elif opponent_character["hp"] <= 0:
            game_over = True
            winner = "player"

        return {
            "narration_sentences": j.get("narration_sentences", []),
            "player_hp": player_character["hp"],
            "opponent_hp": opponent_character["hp"],
            "after_first_attack_player_hp": after_first_attack_player_hp,
            "after_first_attack_opponent_hp": after_first_attack_opponent_hp,
            "player_max_hp": player_character["max_hp"],
            "opponent_max_hp": opponent_character["max_hp"],
            "player_damage": player_final_damage * 2,  # 실제 감소량 표시
            "opponent_damage": opponent_final_damage * 3 if player_skill else int(player_heal_amount * 3),  # 실제 감소/회복량 표시
            "player_critical": player_is_crit,
            "opponent_critical": opp_is_crit,
            "player_attacks_first": player_attacks_first,
            "is_item_used": not player_skill,  # 아이템 사용 여부
            "first_attack_ko": first_attack_ko,  # 첫 공격으로 게임 종료
            "opponent_skill_used": {
                "name": opponent_skill['name'],
                "attr": opponent_skill['attr'],
                "description": opponent_skill['description']
            },
            "game_over": game_over,
            "winner": winner
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse(status_code=500, content={"message": str(e)})


# ===========================================================
#   실행
# ===========================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
