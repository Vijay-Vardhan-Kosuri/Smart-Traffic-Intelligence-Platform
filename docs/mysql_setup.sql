-- Smart Traffic & Accident Intelligence Platform - MySQL 8.0 Setup Script
CREATE DATABASE IF NOT EXISTS smart_traffic_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

-- Replace password before executing in production
CREATE USER IF NOT EXISTS 'traffic_admin'@'localhost' IDENTIFIED BY 'ChangeMeStrongPassword2026!';
GRANT ALL PRIVILEGES ON smart_traffic_db.* TO 'traffic_admin'@'localhost';
FLUSH PRIVILEGES;
