# 🎉 축제 추천 플랫폼

공공데이터를 활용한 맞춤형 축제 추천 시스템입니다. 사용자의 관심사에 맞는 축제를 추천하고, 찜 기능을 통해 개인화된 추천을 제공합니다.

## 📋 목차

- [주요 기능](#주요-기능)
- [기술 스택](#기술-스택)
- [설치 및 실행](#설치-및-실행)
- [프로젝트 구조](#프로젝트-구조)
- [데이터베이스 스키마](#데이터베이스-스키마)
- [주요 기능 설명](#주요-기능-설명)
- [추천 알고리즘](#추천-알고리즘)
- [환경 설정](#환경-설정)

## ✨ 주요 기능

### 1. 축제 추천
- 방문객수와 예산 기반 추천 점수 계산 (최대 10점)
- 지역 및 축제 유형별 필터링
- 추천 점수 기준 정렬

### 2. 맞춤 추천
- 사용자가 찜한 축제 기반 개인화 추천
- 찜한 축제는 상단에 우선 표시
- 선호하는 축제 유형 및 지역 분석 기반 추천

### 3. 찜 기능
- 축제 찜하기/취소하기
- 로그인 사용자 전용 기능
- 실시간 UI 업데이트 (페이지 리로드 없음)

### 4. 사용자 인증
- 회원가입 및 로그인 기능
- Flask-Login을 통한 세션 관리
- 비밀번호 해시 암호화

### 5. 축제 상세 정보
- 축제명, 위치, 일정, 예산, 방문객수 등 상세 정보 제공
- 추천 점수 표시

## 🛠 기술 스택

### Backend
- **Flask**: 웹 프레임워크
- **MySQL**: 데이터베이스 (사용자, 축제, 찜 정보 저장)
- **Flask-Login**: 사용자 인증 및 세션 관리
- **Flask-MySQLdb**: MySQL 연동

### Data Processing
- **Pandas**: 데이터 처리 및 분석
- **NumPy**: 수치 계산

### Frontend
- **Tailwind CSS**: 유틸리티 기반 CSS 프레임워크
- **Bootstrap Icons**: 아이콘 라이브러리
- **Jinja2**: 템플릿 엔진
- **JavaScript (Vanilla)**: 동적 UI 업데이트 (Fetch API)

## 🚀 설치 및 실행

### 1. 저장소 클론
```bash
git clone <repository-url>
cd "2025 공공데이터"
```

### 2. 가상 환경 생성 및 활성화
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. 의존성 설치
```bash
pip install -r requirements.txt
```

### 4. MySQL 데이터베이스 설정

#### 4-1. MySQL 설치 및 실행
MySQL이 설치되어 있어야 합니다. MySQL이 설치되지 않은 경우 [MySQL 공식 사이트](https://dev.mysql.com/downloads/mysql/)에서 다운로드하세요.

#### 4-2. 데이터베이스 생성
```sql
CREATE DATABASE IF NOT EXISTS festival_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

또는 `schema.sql` 파일을 실행:
```bash
mysql -u root -p < schema.sql
```

#### 4-3. MySQL 설정 수정
`app/main.py` 파일에서 MySQL 연결 정보를 수정하세요:
```python
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'your_password'  # 본인의 MySQL 비밀번호
app.config['MYSQL_DB'] = 'festival_db'
```

### 5. 데이터 초기화 (선택사항)
애플리케이션 실행 후 `/init_db` 경로로 접속하여 축제 데이터를 데이터베이스에 임포트할 수 있습니다.

### 6. 애플리케이션 실행
```bash
python app/main.py
```

서버가 실행되면 브라우저에서 `http://localhost:5000` 또는 `http://127.0.0.1:5000`으로 접속하세요.

## 📁 프로젝트 구조

```
2025 공공데이터/
├── app/
│   ├── main.py                 # Flask 애플리케이션 메인 파일
│   ├── static/
│   │   └── style.css          # 커스텀 스타일시트
│   └── templates/
│       ├── index.html         # 메인 페이지 (축제 목록)
│       ├── festival_detail.html  # 축제 상세 페이지
│       ├── login.html         # 로그인 페이지
│       └── register.html      # 회원가입 페이지
├── data/
│   ├── 2019_data.csv          # 2019년 축제 데이터
│   ├── 2024_data.csv          # 2024년 축제 데이터
│   └── 데이터_원본/           # 원본 데이터 파일
├── schema.sql                 # 데이터베이스 스키마
├── requirements.txt           # Python 의존성 패키지 목록
└── README.md                  # 프로젝트 설명서
```

## 🗄 데이터베이스 스키마

### users 테이블
- `id`: 사용자 ID (Primary Key, Auto Increment)
- `username`: 사용자명 (Unique)
- `password_hash`: 비밀번호 해시
- `created_at`: 계정 생성 일시

### festivals 테이블
- `id`: 축제 ID (Primary Key)
- `year`: 연도
- `시도명`: 시도명
- `축제명`: 축제명
- `축제유형`: 축제 유형
- `시작일_월`, `시작일_일`: 시작일
- `종료일_월`, `종료일_일`: 종료일
- `개최장소`: 개최 장소
- `최초개최년도`: 최초 개최 연도
- `예산_백만원_합계`: 예산 (백만원 단위)
- `방문객수_2023년_합계`: 2023년 방문객수
- `추천점수`: 계산된 추천 점수

### favorites 테이블
- `id`: 찜 ID (Primary Key, Auto Increment)
- `user_id`: 사용자 ID (Foreign Key → users.id)
- `festival_id`: 축제 ID (Foreign Key → festivals.id)
- `created_at`: 찜한 일시
- `UNIQUE KEY unique_user_festival`: (user_id, festival_id) 조합 유니크 제약

## 📖 주요 기능 설명

### 1. 홈 페이지 (/)
- 전체 축제 목록을 추천 점수 순으로 표시
- 지역 및 축제 유형 필터링 지원
- 로그인한 사용자의 경우 찜한 축제 표시
- 각 축제 카드 클릭 시 상세 페이지로 이동

### 2. 맞춤 추천 (/recommended)
- 로그인 필수 기능
- 사용자가 찜한 축제 기반 개인화 추천
- 찜한 축제는 최상단에 표시
- 선호하는 축제 유형 및 지역에 가중치 적용

### 3. 찜 기능 (/api/toggle-favorite/<festival_id>)
- POST 요청으로 찜 추가/제거
- 로그인 필수
- 실시간 UI 업데이트 (AJAX)

### 4. 축제 상세 페이지 (/festival/<festival_id>)
- 선택한 축제의 상세 정보 표시
- 축제명, 위치, 일정, 예산, 방문객수, 추천 점수 등

### 5. 사용자 인증
- `/login`: 로그인 페이지
- `/register`: 회원가입 페이지
- `/logout`: 로그아웃
- `/clear_favorites`: 내 찜 목록 초기화

### 6. 데이터베이스 초기화 (/init_db)
- CSV 파일에서 축제 데이터를 데이터베이스로 임포트
- 추천 점수 자동 계산 및 업데이트
- 배치 처리로 효율적인 데이터 삽입

## 🧮 추천 알고리즘

### 기본 추천 점수 계산 (calc_score)
```
기본 점수 = (방문객수 점수 × 0.5) + (예산 점수 × 0.3)

- 방문객수 점수 = log(1 + 방문객수)
- 예산 점수 = log(1 + 예산)
- 최대 점수: 10.0점
```

### 맞춤 추천 점수 계산 (calc_recommendation_score)
```
기본 점수 = calc_score()

유형 보너스 = 선호하는 유형의 찜 횟수 × 0.3
지역 보너스 = 선호하는 지역의 찜 횟수 × 0.2

최종 점수 = min(기본 점수 + 유형 보너스 + 지역 보너스, 10.0)

찜한 축제는 정렬을 위해 +10점 보너스를 부여하지만, 
실제 표시되는 점수는 원래 기본 점수를 사용합니다.
```

## ⚙️ 환경 설정

### MySQL 비밀번호 설정
`app/main.py` 파일의 다음 부분을 수정하세요:
```python
app.config['MYSQL_PASSWORD'] = 'your_password'  # 본인의 MySQL 비밀번호로 변경
```

### 시크릿 키 설정
프로덕션 환경에서는 반드시 시크릿 키를 변경하세요:
```python
app.secret_key = 'your_secret_key'  # 안전한 랜덤 문자열로 변경
```

### 데이터 파일 경로
현재는 `data/2024_data.csv` 파일을 사용합니다. 다른 데이터 파일을 사용하려면 `app/main.py`의 해당 경로를 수정하세요.

## 🎨 UI/UX 특징

- **네이비 블루 테마**: 세련된 네이비 블루 컬러 스킴
- **반응형 디자인**: 모바일, 태블릿, 데스크톱 지원
- **직관적인 필터링**: 지역 및 축제 유형 필터
- **실시간 피드백**: 찜 기능 클릭 시 즉시 UI 업데이트
- **깔끔한 카드 디자인**: 축제 정보를 명확하게 표시

## 📝 라이선스

이 프로젝트는 교육 및 학습 목적으로 제작되었습니다.

## 👥 개발자

공공데이터를 활용한 축제 추천 플랫폼 프로젝트

---

**문의사항이나 버그 리포트가 있으시면 이슈를 등록해주세요!** 🐛

#   T i m e F e s t i v a l  
 #   T i m e F e s t i v a l  
 