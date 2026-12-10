
CREATE DATABASE IF NOT EXISTS studyos_db;

USE studyos_db;

-- =========================================
-- USER ACCOUNTS
-- =========================================

CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,

    username VARCHAR(50) NOT NULL UNIQUE,

    email VARCHAR(150) NOT NULL UNIQUE,

    password_hash VARCHAR(255) NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- =========================================
-- STUDY TASKS
-- =========================================

CREATE TABLE IF NOT EXISTS tasks (
    task_id INT AUTO_INCREMENT PRIMARY KEY,

    user_id INT NOT NULL,

    task_name VARCHAR(255) NOT NULL,

    subject VARCHAR(100) NOT NULL,

    difficulty ENUM('Easy', 'Medium', 'Hard') NOT NULL,

    estimated_time INT NOT NULL,

    deadline DATE DEFAULT NULL,

    completed BOOLEAN DEFAULT FALSE,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_tasks_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT chk_estimated_time
        CHECK (estimated_time > 0)
);

-- =========================================
-- DATABASE INDEXES
-- =========================================

CREATE INDEX idx_tasks_user
ON tasks(user_id);

CREATE INDEX idx_tasks_deadline
ON tasks(deadline);

CREATE INDEX idx_tasks_completed
ON tasks(completed);

-- =========================================
-- VERIFICATION
-- =========================================

SHOW TABLES;

DESCRIBE users;

DESCRIBE tasks;
