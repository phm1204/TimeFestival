from flask import Flask, render_template, request, redirect, url_for, jsonify, flash
import pandas as pd
import numpy as np
from flask_mysqldb import MySQL
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
import MySQLdb.cursors
import hashlib
import csv
import os
from collections import Counter

app = Flask(__name__)
app.secret_key = 'your_secret_key'

# MySQL 설정
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = '1204'
app.config['MYSQL_DB'] = 'festival_db'
mysql = MySQL(app)

# Flask-Login 설정
login_manager = LoginManager()
login_manager.init_app(app)

class User(UserMixin):
    def __init__(self, id, username, password_hash):
        self.id = id
        self.username = username
        self.password_hash = password_hash

    @staticmethod
    def get(user_id):
        cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cur.execute('SELECT * FROM users WHERE id = %s', (user_id,))
        user = cur.fetchone()
        if user:
            return User(user['id'], user['username'], user['password_hash'])
        return None

@login_manager.user_loader
def load_user(user_id):
    return User.get(user_id)

# 추천점수 산정 함수
# (방문객수 가중치 × 0.5) + (예산 가중치 × 0.3)
# 최대값: 10점
def calc_score(row):
    try:
        budget = float(str(row['예산(백만원) 합계']).replace(',', '').replace('미정', '0'))
    except:
        budget = 0
    try:
        visitors = float(str(row['방문객수(2023년) 합계']).replace(',', '').replace('미집계', '0').replace('미개최', '0').replace('-', '0'))
    except:
        visitors = 0
    # 정규화(간단히 log scale)
    budget_score = np.log1p(budget)
    visitors_score = np.log1p(visitors)
    score = visitors_score * 0.5 + budget_score * 0.3
    # 최대값 10점 제한
    return round(min(score, 10.0), 2)

@app.route('/')
def home():
    # 필터 파라미터 받기
    location_filter = request.args.get('location', '')
    category_filter = request.args.get('category', '')
    
    # 데이터 불러오기
    df = pd.read_csv('data/2024_data.csv', skiprows=1)
    # DB와 동일한 ID 생성 방식 사용 (2024 * 10000 + index)
    df = df.reset_index()
    df['id'] = df['index'].apply(lambda x: 2024 * 10000 + x)
    df = df.drop('index', axis=1)
    # 추천점수 계산
    df['추천점수'] = df.apply(calc_score, axis=1)
    
    # 필터링 적용
    if location_filter:
        df = df[df['시도명'] == location_filter]
    if category_filter:
        df = df[df['축제유형'] == category_filter]
    
    # 좋아요 상태 추가
    if current_user.is_authenticated:
        try:
            cur = mysql.connection.cursor()
            cur.execute('SELECT festival_id FROM favorites WHERE user_id = %s', (current_user.id,))
            favorite_ids = {row[0] for row in cur.fetchall()}
            df['is_favorite'] = df['id'].apply(lambda x: x in favorite_ids)
        except:
            df['is_favorite'] = False
    else:
        df['is_favorite'] = False
    
    # 고유한 지역 및 카테고리 목록 가져오기 (필터 옵션용)
    all_df = pd.read_csv('data/2024_data.csv', skiprows=1)
    locations = sorted(all_df['시도명'].dropna().unique().tolist())
    categories = sorted(all_df['축제유형'].dropna().unique().tolist())
    
    # 전체 축제 다 보여주기
    festivals = df.sort_values('추천점수', ascending=False).to_dict(orient='records')
    return render_template('index.html', festivals=festivals, title='축제 추천', 
                         locations=locations, categories=categories,
                         selected_location=location_filter, selected_category=category_filter)

@app.route('/festival/<int:festival_id>')
def festival_detail(festival_id):
    df = pd.read_csv('data/2024_data.csv', skiprows=1)
    # DB와 동일한 ID 생성 방식 사용
    df = df.reset_index()
    df['id'] = df['index'].apply(lambda x: 2024 * 10000 + x)
    df = df.drop('index', axis=1)
    # 추천점수 계산
    df['추천점수'] = df.apply(calc_score, axis=1)
    row = df[df['id'] == festival_id].iloc[0]
    return render_template('festival_detail.html', festival=row)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('사용자명과 비밀번호를 입력해주세요.', 'danger')
            return render_template('login.html')
        
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cur.execute('SELECT * FROM users WHERE username = %s AND password_hash = %s', (username, password_hash))
        user = cur.fetchone()
        
        if user:
            user_obj = User(user['id'], user['username'], user['password_hash'])
            login_user(user_obj)
            flash(f'환영합니다, {username}님!', 'success')
            return redirect(url_for('home'))
        else:
            flash('사용자명 또는 비밀번호가 올바르지 않습니다.', 'danger')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('사용자명과 비밀번호를 입력해주세요.', 'danger')
            return render_template('register.html')
        
        cur = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        
        # 중복 확인
        cur.execute('SELECT * FROM users WHERE username = %s', (username,))
        existing_user = cur.fetchone()
        if existing_user:
            flash('이미 존재하는 사용자명입니다.', 'danger')
            return render_template('register.html')
        
        # 회원가입
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        cur.execute('INSERT INTO users (username, password_hash) VALUES (%s, %s)', (username, password_hash))
        mysql.connection.commit()
        
        flash('회원가입이 완료되었습니다! 로그인해주세요.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/api/toggle-favorite/<int:festival_id>', methods=['POST'])
@login_required
def toggle_favorite(festival_id):
    try:
        create_tables()  # 테이블이 없으면 생성
    except Exception as e:
        print(f"Error creating tables: {e}")
    
    try:
        cur = mysql.connection.cursor()
        
        # 찜 상태 확인
        cur.execute('SELECT * FROM favorites WHERE user_id = %s AND festival_id = %s', 
                    (current_user.id, festival_id))
        exists = cur.fetchone()
        
        if exists:
            # 삭제
            cur.execute('DELETE FROM favorites WHERE user_id = %s AND festival_id = %s', 
                        (current_user.id, festival_id))
            mysql.connection.commit()
            return jsonify({'success': True, 'is_favorite': False})
        else:
            # 추가
            try:
                cur.execute('INSERT INTO favorites (user_id, festival_id) VALUES (%s, %s)', 
                            (current_user.id, festival_id))
                mysql.connection.commit()
                return jsonify({'success': True, 'is_favorite': True})
            except Exception as e:
                # 중복 키 에러나 외래 키 에러 처리
                mysql.connection.rollback()
                print(f"Error inserting favorite: {e}")
                # 이미 존재하는 경우 상태 확인
                cur.execute('SELECT * FROM favorites WHERE user_id = %s AND festival_id = %s', 
                            (current_user.id, festival_id))
                if cur.fetchone():
                    return jsonify({'success': True, 'is_favorite': True})
                else:
                    return jsonify({'success': False, 'error': str(e)}), 400
                    
    except Exception as e:
        print(f"Error in toggle_favorite: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/recommended')
@login_required
def recommended_festivals():
    # 필터 파라미터 받기
    location_filter = request.args.get('location', '')
    category_filter = request.args.get('category', '')
    
    try:
        create_tables()  # 테이블이 없으면 생성
    except:
        pass
    
    # 사용자의 찜 목록 가져오기
    cur = mysql.connection.cursor()
    try:
        cur.execute('SELECT festival_id FROM favorites WHERE user_id = %s', (current_user.id,))
        favorite_ids = [row[0] for row in cur.fetchall()]
    except:
        favorite_ids = []
    
    if not favorite_ids:
        flash('먼저 축제를 찜해주세요!', 'info')
        return redirect(url_for('home'))
    
    # 데이터 불러오기
    df = pd.read_csv('data/2024_data.csv', skiprows=1)
    # DB와 동일한 ID 생성 방식 사용
    df = df.reset_index()
    df['id'] = df['index'].apply(lambda x: 2024 * 10000 + x)
    df = df.drop('index', axis=1)
    
    # 찜한 축제들의 특성 분석
    favorite_df = df[df['id'].isin(favorite_ids)]
    
    # 사용자 선호도 추출
    preferred_types = favorite_df['축제유형'].value_counts().to_dict()
    preferred_locations = favorite_df['시도명'].value_counts().to_dict()
    
    # 기본 추천점수 계산
    df['기본점수'] = df.apply(calc_score, axis=1)
    df['is_favorite'] = df['id'].apply(lambda x: x in favorite_ids)
    
    # 추천 점수 계산
    def calc_recommendation_score(row):
        # 찜한 축제는 상단에 표시하기 위해 높은 점수 부여
        if row['id'] in favorite_ids:
            # 찜한 축제는 원래 점수 유지하되, 정렬을 위해 +10점 보너스
            return row['기본점수'] + 10.0
        
        score = row['기본점수']
        
        # 유형 선호도 보너스
        fest_type = row.get('축제유형', '')
        if fest_type in preferred_types:
            score += preferred_types[fest_type] * 0.3
        
        # 지역 선호도 보너스
        location = row.get('시도명', '')
        if location in preferred_locations:
            score += preferred_locations[location] * 0.2
        
        # 최대값 10점 제한
        return round(min(score, 10.0), 2)
    
    df['정렬점수'] = df.apply(calc_recommendation_score, axis=1)
    
    # 정렬점수 기준으로 정렬 (찜한 축제가 제일 상단에 표시)
    df = df.sort_values('정렬점수', ascending=False)
    
    # 표시할 추천점수 설정
    def set_display_score(row):
        if row['id'] in favorite_ids:
            return row['기본점수']  # 찜한 축제는 원래 점수 표시
        return row['정렬점수']  # 새 추천은 계산된 점수 표시
    
    df['추천점수'] = df.apply(set_display_score, axis=1)
    
    # 필터링 적용
    if location_filter:
        df = df[df['시도명'] == location_filter]
    if category_filter:
        df = df[df['축제유형'] == category_filter]
    
    # 고유한 지역 및 카테고리 목록 가져오기 (필터 옵션용)
    all_df = pd.read_csv('data/2024_data.csv', skiprows=1)
    locations = sorted(all_df['시도명'].dropna().unique().tolist())
    categories = sorted(all_df['축제유형'].dropna().unique().tolist())
    
    festivals = df.to_dict(orient='records')
    
    return render_template('index.html', festivals=festivals, title='맞춤 추천',
                         locations=locations, categories=categories,
                         selected_location=location_filter, selected_category=category_filter)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('로그아웃되었습니다.', 'success')
    return redirect(url_for('home'))

def create_tables():
    """데이터베이스 테이블 생성"""
    cur = mysql.connection.cursor()
    
    # users 테이블 생성
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    ''')
    
    # festivals 테이블 생성
    cur.execute('''
        CREATE TABLE IF NOT EXISTS festivals (
            id INT PRIMARY KEY,
            year INT NOT NULL,
            시도명 VARCHAR(50),
            축제명 VARCHAR(200),
            축제유형 VARCHAR(50),
            시작일_월 INT,
            시작일_일 INT,
            종료일_월 INT,
            종료일_일 INT,
            개최장소 VARCHAR(200),
            최초개최년도 VARCHAR(50),
            예산_백만원_합계 DECIMAL(15,2),
            방문객수_2023년_합계 VARCHAR(50),
            추천점수 DECIMAL(10,2) DEFAULT 0,
            INDEX idx_year (year),
            INDEX idx_type (축제유형),
            INDEX idx_location (시도명)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    ''')
    
    # favorites 테이블 생성
    try:
        # 테이블이 이미 존재하는지 확인
        cur.execute("SHOW TABLES LIKE 'favorites'")
        table_exists = cur.fetchone()
        
        if not table_exists:
            # 테이블 생성 (외래 키 포함)
            cur.execute('''
                CREATE TABLE favorites (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    festival_id INT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (festival_id) REFERENCES festivals(id) ON DELETE CASCADE,
                    UNIQUE KEY unique_user_festival (user_id, festival_id),
                    INDEX idx_user (user_id),
                    INDEX idx_festival (festival_id)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            ''')
        else:
            # 테이블이 존재하면 외래 키 추가 시도 (이미 있을 수 있음)
            try:
                cur.execute("SELECT CONSTRAINT_NAME FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'favorites' AND COLUMN_NAME = 'user_id' AND REFERENCED_TABLE_NAME IS NOT NULL")
                if not cur.fetchone():
                    cur.execute('ALTER TABLE favorites ADD FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE')
            except:
                pass
            
            try:
                cur.execute("SELECT CONSTRAINT_NAME FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'favorites' AND COLUMN_NAME = 'festival_id' AND REFERENCED_TABLE_NAME IS NOT NULL")
                if not cur.fetchone():
                    cur.execute('ALTER TABLE favorites ADD FOREIGN KEY (festival_id) REFERENCES festivals(id) ON DELETE CASCADE')
            except:
                pass
    except Exception as e:
        print(f"Favorites table creation error: {e}")
    
    mysql.connection.commit()

@app.route('/clear_favorites')
@login_required
def clear_favorites():
    """사용자의 찜 목록만 초기화"""
    try:
        cur = mysql.connection.cursor()
        cur.execute('DELETE FROM favorites WHERE user_id = %s', (current_user.id,))
        mysql.connection.commit()
        flash('내 축제 찜 목록이 초기화되었습니다.', 'success')
    except Exception as e:
        flash(f'초기화 중 오류가 발생했습니다: {str(e)}', 'danger')
        print(f"Clear favorites error: {e}")
        import traceback
        traceback.print_exc()
    
    return redirect(url_for('home'))

@app.route('/init_db')
@login_required
def init_db():
    """전체 데이터베이스 초기화 (축제 데이터 임포트)"""
    try:
        create_tables()
        
        # 기존 데이터 삭제 (선택사항 - 전체 초기화)
        cur = mysql.connection.cursor()
        cur.execute('DELETE FROM favorites')  # 외래키 때문에 먼저 삭제
        cur.execute('DELETE FROM festivals')
        mysql.connection.commit()
        
        # 데이터 임포트
        imported_count = import_festivals_to_db()
        
        # 추천점수 계산 및 업데이트
        update_recommendation_scores()
        
        flash(f'데이터베이스가 초기화되었습니다. ({imported_count}개의 축제 데이터를 임포트했습니다.)', 'success')
    except Exception as e:
        flash(f'초기화 중 오류가 발생했습니다: {str(e)}', 'danger')
        print(f"Init DB error: {e}")
        import traceback
        traceback.print_exc()
    
    return redirect(url_for('home'))

def clean_decimal(value):
    """DECIMAL 타입 필드 정제 함수"""
    if not value or value == '' or value == '미정' or value == '-':
        return None
    try:
        cleaned = str(value).replace(',', '').strip()
        return float(cleaned) if cleaned else None
    except:
        return None

def clean_int(value):
    """INT 타입 필드 정제 함수"""
    if not value or value == '' or value == '미정' or value == '-':
        return None
    try:
        return int(float(str(value).replace(',', '').strip()))
    except:
        return None

def clean_string(value):
    """문자열 필드 정제 함수"""
    if not value or value == '':
        return None
    return str(value).strip()

def import_festivals_to_db():
    """축제 데이터를 DB에 임포트"""
    # 테이블이 없으면 먼저 생성
    create_tables()
    cur = mysql.connection.cursor()
    years = [(2019, 'data/2019_data.csv'), (2024, 'data/2024_data.csv')]
    imported_count = 0
    
    for year, path in years:
        if not os.path.exists(path):
            print(f"파일을 찾을 수 없습니다: {path}")
            continue
        
        try:
            with open(path, encoding='utf-8') as f:
                reader = csv.DictReader(f)
                batch_data = []
                
                for i, row in enumerate(reader):
                    # id는 연도*10000 + i로 유니크하게 생성
                    fest_id = year * 10000 + i
                    
                    # 예산 처리
                    budget_str = row.get('예산(백만원) 합계', '')
                    budget_value = clean_decimal(budget_str)
                    
                    # 날짜 필드 처리
                    start_month = clean_int(row.get('시작일_월', ''))
                    start_day = clean_int(row.get('시작일_일', ''))
                    end_month = clean_int(row.get('종료일_월', ''))
                    end_day = clean_int(row.get('종료일_일', ''))
                    
                    # 데이터 준비
                    batch_data.append((
                        fest_id, year,
                        clean_string(row.get('시도명', '')), 
                        clean_string(row.get('축제명', '')), 
                        clean_string(row.get('축제유형', '')),
                        start_month, start_day, end_month, end_day,
                        clean_string(row.get('개최장소', '')), 
                        clean_string(row.get('최초\n개최년도(년)', '')),
                        budget_value, 
                        clean_string(row.get('방문객수(2023년) 합계', '')),
                        0.0 # 추천점수는 추후 업데이트
                    ))
                    
                    # 배치 단위로 삽입 (1000개씩)
                    if len(batch_data) >= 1000:
                        cur.executemany('''REPLACE INTO festivals (id, year, 시도명, 축제명, 축제유형, 시작일_월, 시작일_일, 종료일_월, 종료일_일, 개최장소, 최초개최년도, 예산_백만원_합계, 방문객수_2023년_합계, 추천점수) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)''', batch_data)
                        imported_count += len(batch_data)
                        batch_data = []
                        mysql.connection.commit()
                
                # 남은 데이터 삽입
                if batch_data:
                    cur.executemany('''REPLACE INTO festivals (id, year, 시도명, 축제명, 축제유형, 시작일_월, 시작일_일, 종료일_월, 종료일_일, 개최장소, 최초개최년도, 예산_백만원_합계, 방문객수_2023년_합계, 추천점수) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)''', batch_data)
                    imported_count += len(batch_data)
                    
        except Exception as e:
            print(f"파일 {path} 임포트 중 오류: {e}")
            import traceback
            traceback.print_exc()
            continue
    
    mysql.connection.commit()
    return imported_count

def update_recommendation_scores():
    """DB의 모든 축제에 대해 추천점수를 계산하여 업데이트"""
    try:
        cur = mysql.connection.cursor()
        
        # 모든 축제 데이터 가져오기
        cur.execute('SELECT id, 예산_백만원_합계, 방문객수_2023년_합계 FROM festivals')
        festivals = cur.fetchall()
        
        update_count = 0
        for fest in festivals:
            fest_id, budget, visitors = fest
            
            # 추천점수 계산
            try:
                budget_val = float(budget) if budget else 0
            except:
                budget_val = 0
            
            try:
                visitors_str = str(visitors) if visitors else '0'
                visitors_val = float(visitors_str.replace(',', '').replace('미집계', '0').replace('미개최', '0').replace('-', '0'))
            except:
                visitors_val = 0
            
            budget_score = np.log1p(budget_val)
            visitors_score = np.log1p(visitors_val)
            score = visitors_score * 0.5 + budget_score * 0.3
            score = round(min(score, 10.0), 2)
            
            # 업데이트
            cur.execute('UPDATE festivals SET 추천점수 = %s WHERE id = %s', (score, fest_id))
            update_count += 1
        
        mysql.connection.commit()
        print(f"추천점수를 {update_count}개 업데이트했습니다.")
    except Exception as e:
        print(f"추천점수 업데이트 중 오류: {e}")
        import traceback
        traceback.print_exc()

def import_festivals_to_db_with_context():
    with app.app_context():
        import_festivals_to_db()

if __name__ == '__main__':
    app.run(debug=True)
