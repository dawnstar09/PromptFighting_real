# 🔬 DeepFace 기술 문서 - 얼굴 인식의 수학적 원리

## 목차
1. [DeepFace 아키텍처](#deepface-아키텍처)
2. [얼굴 검출 과정](#얼굴-검출-과정)
3. [감정 분석 알고리즘](#감정-분석-알고리즘)
4. [스탯 매핑 수학](#스탯-매핑-수학)
5. [프롬프트 엔지니어링 전략](#프롬프트-엔지니어링-전략)

---

## DeepFace 아키텍처

### 전체 파이프라인

```
입력 이미지 (RGB)
    ↓
┌─────────────────────────┐
│  1. 얼굴 검출           │
│  (Face Detection)       │
│  - Haar Cascade         │
│  - MTCNN               │
│  - RetinaFace          │
└─────────────────────────┘
    ↓
┌─────────────────────────┐
│  2. 얼굴 정렬           │
│  (Face Alignment)       │
│  - 68개 랜드마크 검출   │
│  - 아핀 변환           │
└─────────────────────────┘
    ↓
┌─────────────────────────┐
│  3. 전처리              │
│  - 크기 조정 (224x224) │
│  - 정규화 (0-1 범위)   │
└─────────────────────────┘
    ↓
┌─────────────────────────┐
│  4. 특징 추출           │
│  (Feature Embedding)    │
│  - VGG-Face            │
│  - FaceNet             │
│  - ArcFace             │
│  출력: 512-2622차원 벡터│
└─────────────────────────┘
    ↓
┌─────────────────────────┐
│  5. 감정 분석           │
│  (Emotion Recognition)  │
│  - CNN 분류기          │
│  출력: 7차원 확률 벡터  │
└─────────────────────────┘
    ↓
결과: {happy: 0.45, sad: 0.08, ...}
```

---

## 얼굴 검출 과정

### 1. Haar Cascade (OpenCV)

**원리**: 이미지의 특징(edge, line)을 기반으로 얼굴 영역 탐지

```python
# 수학적 표현
I(x,y) = 입력 이미지의 (x,y) 픽셀값

Haar Feature = ∑(white region pixels) - ∑(black region pixels)

if Feature > threshold:
    얼굴 후보 영역
```

**장점**: 빠르고 경량 (실시간 처리 가능)
**단점**: 정확도가 낮고, 각도 변화에 민감

### 2. MTCNN (Multi-task Cascaded Convolutional Networks)

더 정밀한 3단계 딥러닝 검출기:

```
Stage 1 (P-Net): 후보 영역 제안
    ↓
Stage 2 (R-Net): 후보 정제
    ↓
Stage 3 (O-Net): 최종 경계 상자 + 5개 랜드마크
```

**출력**: 
- 경계 상자: (x, y, width, height)
- 랜드마크: 양쪽 눈, 코, 양쪽 입꼬리

---

## 감정 분석 알고리즘

### CNN 기반 감정 분류기

#### 입력층
- 크기: 48×48 또는 224×224 grayscale/RGB
- 정규화: [0, 1] 범위

#### 합성곱 층 (Convolutional Layers)

$$
\text{Conv Output}(i,j) = \sum_{m}\sum_{n} I(i+m, j+n) \times K(m,n) + b
$$

- **I**: 입력 이미지
- **K**: 커널 (필터)
- **b**: 편향

**활성화 함수 (ReLU)**:
$$
f(x) = \max(0, x)
$$

#### 풀링 층 (Pooling Layers)

**Max Pooling**:
$$
\text{Pool}(R) = \max_{(i,j) \in R} I(i,j)
$$

공간 크기 축소: 48×48 → 24×24 → 12×12 → ...

#### 완전 연결 층 (Fully Connected Layers)

$$
\mathbf{y} = W \cdot \mathbf{x} + \mathbf{b}
$$

#### 출력층 (Softmax)

$$
P(\text{emotion}_i) = \frac{e^{z_i}}{\sum_{j=1}^{7} e^{z_j}}
$$

- **결과**: 7개 감정의 확률 분포 (합 = 1.0)

### 예시 출력

```json
{
  "angry": 0.023,      // 2.3%
  "disgust": 0.001,    // 0.1%
  "fear": 0.008,       // 0.8%
  "happy": 0.651,      // 65.1% ← 주요 감정
  "sad": 0.012,        // 1.2%
  "surprise": 0.087,   // 8.7%
  "neutral": 0.218     // 21.8%
}
```

---

## 스탯 매핑 수학

### 1. 가중 평균 (Weighted Average)

일반 공식:

$$
\text{Stat} = \text{min} + \left(\frac{\sum_{i=1}^{n} w_i \times e_i}{100}\right) \times \text{range}
$$

- **min**: 최소값
- **range**: 최대값 - 최소값
- **w_i**: 감정 i의 가중치
- **e_i**: 감정 i의 확률 (0-100)

### 2. HP 계산 상세

$$
HP = 70 + \left(\frac{0.5 \times \text{happy} + 0.5 \times \text{neutral}}{100}\right) \times 80
$$

**단계별 계산**:

```python
# 입력
happy = 65.1
neutral = 21.8

# 가중합
weighted_sum = 0.5 * 65.1 + 0.5 * 21.8
              = 32.55 + 10.9
              = 43.45

# 정규화 (0-100 → 0-1)
normalized = 43.45 / 100 = 0.4345

# 범위 매핑 (0-80)
scaled = 0.4345 * 80 = 34.76

# 최종값 (70-150)
HP = 70 + 34.76 = 104.76 ≈ 105
```

### 3. Attack 계산 상세

$$
\text{Attack} = 10 + \left(\frac{0.6 \times \text{angry} + 0.4 \times \text{disgust}}{100}\right) \times 15
$$

**가중치 설명**:
- **angry (0.6)**: 분노가 공격성에 더 큰 영향
- **disgust (0.4)**: 혐오감도 공격성을 증가시키지만 덜 직접적

### 4. Defense 계산 (다중 감정)

$$
\text{Defense} = 8 + \left(\frac{0.4 \times \text{fear} + 0.3 \times \text{sad} + 0.3 \times \text{neutral}}{100}\right) \times 12
$$

**논리**:
- **fear**: 위협에 대한 방어 자세
- **sad**: 소극적이지만 보호적
- **neutral**: 안정적인 방어

### 5. Speed 계산

$$
\text{Speed} = 8 + \left(\frac{0.6 \times \text{surprise} + 0.4 \times \text{happy}}{100}\right) \times 12
$$

**논리**:
- **surprise**: 빠른 반응, 민첩성
- **happy**: 활발한 에너지

---

## 벡터 공간의 시각화

### 7차원 감정 공간

각 얼굴은 7차원 공간의 한 점으로 표현됩니다:

$$
\mathbf{E} = \begin{bmatrix}
e_{\text{angry}} \\
e_{\text{disgust}} \\
e_{\text{fear}} \\
e_{\text{happy}} \\
e_{\text{sad}} \\
e_{\text{surprise}} \\
e_{\text{neutral}}
\end{bmatrix}
$$

### 유클리드 거리 계산

두 캐릭터 간의 유사도:

$$
d(\mathbf{E_1}, \mathbf{E_2}) = \sqrt{\sum_{i=1}^{7}(e_{1i} - e_{2i})^2}
$$

**예시**:

```python
E1 = [2.3, 0.1, 0.8, 65.1, 1.2, 8.7, 21.8]  # 행복한 얼굴
E2 = [45.2, 5.3, 3.1, 8.9, 32.1, 2.4, 3.0]  # 화난 얼굴

distance = sqrt((2.3-45.2)² + (0.1-5.3)² + ... + (21.8-3.0)²)
         = sqrt(1840.41 + 27.04 + 5.29 + 3159.84 + 953.61 + 39.69 + 352.64)
         = sqrt(6378.52)
         = 79.87

# 거리가 크므로 매우 다른 캐릭터
```

### 코사인 유사도

방향성 기반 유사도 (크기 무시):

$$
\cos(\theta) = \frac{\mathbf{E_1} \cdot \mathbf{E_2}}{||\mathbf{E_1}|| \times ||\mathbf{E_2}||}
$$

$$
\mathbf{E_1} \cdot \mathbf{E_2} = \sum_{i=1}^{7} e_{1i} \times e_{2i}
$$

$$
||\mathbf{E}|| = \sqrt{\sum_{i=1}^{7} e_i^2}
$$

**결과 해석**:
- **1.0**: 완전히 같은 방향 (매우 유사)
- **0.0**: 직교 (무관)
- **-1.0**: 반대 방향 (정반대)

---

## 프롬프트 엔지니어링 전략

### 1. Chain-of-Thought (CoT) 프롬프트

AI가 단계적으로 사고하도록 유도:

```
1단계: 감정 분석 결과 해석
2단계: 특성에 맞는 스킬 이름 생성
3단계: 스킬 효과를 속성에 매핑
4단계: JSON 출력
```

### 2. Few-Shot Learning

예시를 제공하여 출력 형식 학습:

```
예시 1: 
입력: happy=70%, angry=5%
출력: {"name": "빛나는 용사", "skills": [...]}

예시 2:
입력: sad=60%, neutral=30%
출력: {"name": "고요한 현자", "skills": [...]}

실제 입력: happy=45%, surprise=20%
출력: ???
```

### 3. Constrained Generation

출력 제약 조건 명시:

```json
{
  "type": "object",
  "properties": {
    "name": {"type": "string", "maxLength": 20},
    "hp": {"type": "integer", "minimum": 70, "maximum": 150},
    "skills": {
      "type": "array",
      "minItems": 3,
      "maxItems": 3,
      "items": {
        "properties": {
          "name": {"type": "string"},
          "description": {"type": "string"},
          "attr": {"enum": ["fire", "water", ...]}
        }
      }
    }
  }
}
```

### 4. Temperature 조절

- **Temperature = 0.0**: 결정적, 일관된 출력
- **Temperature = 0.8**: 창의적, 다양한 출력 (배틀 나레이션에 사용)
- **Temperature = 1.5**: 매우 창의적, 예측 불가능

$$
P(w_i) = \frac{\exp(z_i / T)}{\sum_j \exp(z_j / T)}
$$

- **T**: Temperature
- **z_i**: 로짓 (모델 출력)

---

## 배틀 데미지 계산 알고리즘

### 기본 데미지 공식

$$
\text{Damage}_{\text{base}} = \text{Attacker}_{\text{attack}} \times \text{Multiplier}
$$

### 방어력 적용

$$
\text{Damage Reduction} = \min(0.4, \text{Defender}_{\text{defense}} \times 0.02)
$$

$$
\text{Damage}_{\text{final}} = \text{Damage}_{\text{base}} \times (1 - \text{Damage Reduction})
$$

**예시**:
```python
# 공격자 공격력: 20
# 방어자 방어력: 15

damage_base = 20 * 1.0 = 20

reduction = min(0.4, 15 * 0.02) = min(0.4, 0.3) = 0.3 (30% 감소)

damage_final = 20 * (1 - 0.3) = 20 * 0.7 = 14
```

### 속도 보정

속도가 빠른 캐릭터는 추가 데미지:

$$
\text{Speed Bonus} = \max(0, \frac{\text{Attacker}_{\text{speed}} - \text{Defender}_{\text{speed}}}{100})
$$

$$
\text{Damage} = \text{Damage}_{\text{final}} \times (1 + \text{Speed Bonus})
$$

### 크리티컬 히트 (5% 확률)

$$
P(\text{critical}) = 0.05
$$

$$
\text{Damage}_{\text{critical}} = \text{Damage}_{\text{final}} \times 1.5
$$

---

## 실전 예시: 전체 프로세스

### 입력 이미지

```
사용자 A가 웃는 얼굴로 사진 촬영
자기소개: "밝고 긍정적인 프로그래머입니다!"
```

### DeepFace 분석 결과

```json
{
  "dominant_emotion": "happy",
  "emotions": {
    "angry": 2.3,
    "disgust": 0.8,
    "fear": 1.2,
    "happy": 68.5,
    "sad": 3.1,
    "surprise": 12.4,
    "neutral": 11.7
  }
}
```

### 스탯 계산

```python
HP = 70 + ((68.5*0.5 + 11.7*0.5)/100) * 80
   = 70 + (40.1/100) * 80
   = 70 + 32.08
   = 102

Attack = 10 + ((2.3*0.6 + 0.8*0.4)/100) * 15
       = 10 + (1.7/100) * 15
       = 10 + 0.255
       = 10

Defense = 8 + ((1.2*0.4 + 3.1*0.3 + 11.7*0.3)/100) * 12
        = 8 + (4.92/100) * 12
        = 8 + 0.59
        = 9

Speed = 8 + ((12.4*0.6 + 68.5*0.4)/100) * 12
      = 8 + (34.84/100) * 12
      = 8 + 4.18
      = 12
```

### 특성 추출

```python
주요 감정 (happy): ["쾌활한", "밝은"]
부가 감정 (surprise 12.4%): ["호기심 많은"]
부가 감정 (neutral 11.7%): ["균형잡힌"]
복합 특성 (happy>30 AND surprise>20): ["모험을 즐기는"]

최종 특성: ["쾌활한", "밝은", "호기심 많은", "균형잡힌", "모험을 즐기는"]
```

### GPT 캐릭터 생성

**프롬프트 입력**:
```
주요 감정: happy (68.5%)
특성: 쾌활한, 밝은, 호기심 많은, 균형잡힌, 모험을 즐기는
스탯: HP=102, Attack=10, Defense=9, Speed=12
추천 타입: fairy, electric, psychic
```

**GPT 출력**:
```json
{
  "name": "빛의 탐험가",
  "hp": 102,
  "max_hp": 102,
  "attack": 10,
  "skills": [
    {
      "name": "반짝이는 희망",
      "description": "따뜻한 빛으로 적을 감싸며 기운을 북돋운다",
      "attr": "fairy"
    },
    {
      "name": "번개 스텝",
      "description": "빠르게 움직이며 전기 에너지를 방출한다",
      "attr": "electric"
    },
    {
      "name": "텔레파시 링크",
      "description": "정신적 연결로 상대의 움직임을 예측한다",
      "attr": "psychic"
    }
  ],
  "item": {
    "name": "행복의 사탕",
    "description": "먹으면 기분이 좋아지고 체력이 회복된다"
  }
}
```

---

## 성능 최적화

### 1. DeepFace 모델 선택

| 모델 | 정확도 | 속도 | 메모리 |
|------|--------|------|--------|
| VGG-Face | ★★★★☆ | ★★☆☆☆ | ★★☆☆☆ |
| FaceNet | ★★★★★ | ★★★☆☆ | ★★★☆☆ |
| OpenCV | ★★☆☆☆ | ★★★★★ | ★★★★★ |

**부스 운영 권장**: OpenCV (빠른 체험)

### 2. 캐싱 전략

```python
# 생성된 캐릭터 캐시
character_cache = {}

def get_or_create_character(face_hash):
    if face_hash in character_cache:
        return character_cache[face_hash]
    
    new_char = create_character(...)
    character_cache[face_hash] = new_char
    return new_char
```

### 3. 비동기 처리

```python
import asyncio

async def analyze_face_async(image):
    # GPU 작업을 별도 스레드에서 실행
    return await asyncio.to_thread(DeepFace.analyze, image)
```

---

## 디버깅 가이드

### 얼굴 검출 실패 시

**원인**:
1. 조명이 너무 어둡거나 밝음
2. 얼굴 각도가 너무 기울어짐
3. 이미지가 너무 작음

**해결책**:
```python
# enforce_detection=False로 시도
analysis = DeepFace.analyze(
    img_path,
    enforce_detection=False  # 얼굴 없어도 계속 진행
)
```

### 감정 분석이 이상한 경우

**체크리스트**:
- [ ] 이미지가 RGB인가? (BGR이면 변환 필요)
- [ ] 얼굴이 프레임 중앙에 있는가?
- [ ] 이미지 해상도가 충분한가? (최소 224×224)

---

## 확장 연구 주제

### 1. 다중 얼굴 배틀 로얄
- 여러 얼굴을 동시에 분석
- 팀 vs 팀 전투

### 2. 시간에 따른 감정 변화
- 비디오 스트림 분석
- 감정 그래프 시각화

### 3. 감정 전이 학습
- 특정 표정을 학습하여 스킬 해금
- "분노 표정 마스터" 업적 시스템

### 4. 멀티모달 분석
- 음성 + 얼굴 동시 분석
- "큰 소리로 외치면 공격력 증가"

---

## 참고 코드 스니펫

### 전체 분석 파이프라인

```python
import cv2
from deepface import DeepFace
import numpy as np

def full_analysis_pipeline(image_path):
    # 1. 이미지 로드
    img = cv2.imread(image_path)
    
    # 2. 얼굴 검출
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    )
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScales(gray, 1.1, 4)
    
    if len(faces) == 0:
        print("얼굴 검출 실패")
        return None
    
    # 3. DeepFace 감정 분석
    analysis = DeepFace.analyze(
        img_path=image_path,
        actions=['emotion'],
        enforce_detection=False
    )
    
    # 4. 스탯 계산
    emotions = analysis[0]['emotion']
    stats = calculate_stats_from_emotions(emotions)
    
    # 5. 특성 추출
    traits = extract_traits_from_emotions(
        emotions,
        analysis[0]['dominant_emotion']
    )
    
    return {
        'emotions': emotions,
        'stats': stats,
        'traits': traits
    }
```

---

**문서 버전**: 1.0  
**최종 수정**: 2026년 3월  
**작성자**: AI 교육 프로젝트 팀

---

이 문서는 학생들과 교육자들이 얼굴 인식 기술의 수학적 원리를 이해하는 데 도움을 주기 위해 작성되었습니다.
