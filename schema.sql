-- 축제 추천 플랫폼 데이터베이스 스키마

CREATE DATABASE IF NOT EXISTS festival_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE festival_db;

-- 사용자 테이블
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 축제 테이블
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
);

-- 찜(좋아요) 테이블
CREATE TABLE IF NOT EXISTS favorites (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    festival_id INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (festival_id) REFERENCES festivals(id) ON DELETE CASCADE,
    UNIQUE KEY unique_user_festival (user_id, festival_id),
    INDEX idx_user (user_id),
    INDEX idx_festival (festival_id)
);







