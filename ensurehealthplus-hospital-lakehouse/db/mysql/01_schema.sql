-- MySQL 8 / MariaDB. Hospital management application, simplified.
-- The original style of this application has no foreign keys, which is why orphan rows can exist.
DROP DATABASE IF EXISTS ensurehealthplus;
CREATE DATABASE ensurehealthplus CHARACTER SET utf8mb4;
USE ensurehealthplus;

CREATE TABLE departments (department_id VARCHAR(10) PRIMARY KEY, department_name VARCHAR(60), updated_at DATETIME NOT NULL);
CREATE TABLE doctors (doctor_id VARCHAR(10) PRIMARY KEY, doctor_name VARCHAR(80), department_id VARCHAR(10), consultation_fee DECIMAL(10,2), daily_slots INT, updated_at DATETIME NOT NULL);
CREATE TABLE patients (patient_id VARCHAR(10) PRIMARY KEY, first_name VARCHAR(50), last_name VARCHAR(50), birth_date DATE, gender VARCHAR(10), phone VARCHAR(20), email VARCHAR(100), city VARCHAR(50), registered_on DATE, updated_at DATETIME NOT NULL);
CREATE TABLE appointments (appointment_id VARCHAR(10) PRIMARY KEY, patient_id VARCHAR(10), doctor_id VARCHAR(10), scheduled_at DATETIME, status VARCHAR(15), updated_at DATETIME NOT NULL);
CREATE TABLE lab_orders (lab_order_id VARCHAR(10) PRIMARY KEY, appointment_id VARCHAR(10), test_name VARCHAR(60), ordered_at DATETIME, reported_at DATETIME NULL, result_flag VARCHAR(10), updated_at DATETIME NOT NULL);
CREATE TABLE prescriptions (prescription_id VARCHAR(10) PRIMARY KEY, appointment_id VARCHAR(10), medicine_name VARCHAR(60), quantity INT, unit_price DECIMAL(10,2), updated_at DATETIME NOT NULL);
CREATE TABLE invoices (invoice_id VARCHAR(10) PRIMARY KEY, appointment_id VARCHAR(10), patient_id VARCHAR(10), invoice_date DATE, consultation_amount DECIMAL(10,2), lab_amount DECIMAL(10,2), pharmacy_amount DECIMAL(10,2), discount_amount DECIMAL(10,2), total_amount DECIMAL(10,2), status VARCHAR(10), updated_at DATETIME NOT NULL);
CREATE TABLE payments (payment_id VARCHAR(10) PRIMARY KEY, invoice_id VARCHAR(10), paid_at DATETIME, amount DECIMAL(10,2), method VARCHAR(15), status VARCHAR(10), updated_at DATETIME NOT NULL);
