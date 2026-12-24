-- Changes of the day before 2025-06-03
USE ensurehealthplus;
INSERT INTO patients (patient_id, first_name, last_name, birth_date, gender, phone, email, city, registered_on, updated_at) VALUES
('P00307', 'Sara', 'Thomas', '1982-03-09', 'Male', '5550001031', 'sara.p00307@example.com', 'Mysuru', '2024-11-26', '2025-06-02 22:00:00'),
('P00308', 'Vikram', 'Gowda', '1995-11-14', 'Male', '5550019106', 'vikram.p00308@example.com', 'Mysuru', '2024-03-09', '2025-06-02 22:00:00'),
('P00309', 'Meera', 'Thomas', '1954-08-12', 'Female', '5550070900', 'meera.p00309@example.com', 'Mysuru', '2023-12-06', '2025-06-02 22:00:00'),
('P00310', 'John', 'Shetty', '2020-04-28', 'Male', '5550065510', 'john.p00310@example.com', 'Hubballi', '2024-04-23', '2025-06-02 22:00:00'),
('P00311', 'Imran', 'Rao', '1974-06-07', 'Male', '5550036762', 'imran.p00311@example.com', 'Bengaluru', '2024-04-02', '2025-06-02 22:00:00'),
('P00312', 'Arjun', 'Das', '1973-09-17', 'Male', '5550034577', 'arjun.p00312@example.com', 'Hubballi', '2024-12-29', '2025-06-02 22:00:00');
UPDATE patients SET phone = '5550024085', updated_at = '2025-06-02 22:00:00' WHERE patient_id = 'P00247';
UPDATE patients SET phone = '5550098612', updated_at = '2025-06-02 22:00:00' WHERE patient_id = 'P00046';
UPDATE patients SET phone = '5550063376', updated_at = '2025-06-02 22:00:00' WHERE patient_id = 'P00282';
UPDATE patients SET phone = '5550014275', updated_at = '2025-06-02 22:00:00' WHERE patient_id = 'P00070';
UPDATE patients SET phone = '5550013155', updated_at = '2025-06-02 22:00:00' WHERE patient_id = 'P00280';
UPDATE appointments SET status = 'CANCELLED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01036';
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01037';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00380', 'A01037', 'MRI', '2025-06-02 13:00:00', NULL, 'PENDING', '2025-06-02 22:00:00');
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00479', 'A01037', 'Amoxicillin 500mg', 15, 9.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00833', 'A01037', 'P00047', '2025-06-02', 400.00, 5500.00, 135.00, 0.00, 6035.00, 'PARTIAL', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00701', 'I00833', '2025-06-02 14:00:00', 3017.50, 'CARD', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01038';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00381', 'A01038', 'Complete Blood Count', '2025-06-02 16:45:00', '2025-06-02 20:04:52', 'ABNORMAL', '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00834', 'A01038', 'P00204', '2025-06-02', 800.00, 350.00, 0.00, 0.00, 1150.00, 'UNPAID', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01039';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00382', 'A01039', 'Thyroid Panel', '2025-06-02 13:45:00', '2025-06-02 16:41:08', 'NORMAL', '2025-06-02 22:00:00');
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00480', 'A01039', 'Cetirizine 10mg', 10, 3.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00835', 'A01039', 'P00251', '2025-06-02', 600.00, 600.00, 30.00, 0.00, 1230.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00702', 'I00835', '2025-06-02 14:45:00', 1230.00, 'UPI', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'CANCELLED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01040';
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01041';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00383', 'A01041', 'Complete Blood Count', '2025-06-02 10:00:00', NULL, 'PENDING', '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00836', 'A01041', 'P00291', '2025-06-02', 600.00, 350.00, 0.00, 0.00, 950.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00703', 'I00836', '2025-06-02 11:00:00', 950.00, 'INSURANCE', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01042';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00384', 'A01042', 'HbA1c', '2025-06-02 09:00:00', NULL, 'PENDING', '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00837', 'A01042', 'P00011', '2025-06-02', 400.00, 450.00, 0.00, 0.00, 850.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00704', 'I00837', '2025-06-02 10:00:00', 850.00, 'INSURANCE', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01043';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00385', 'A01043', 'Thyroid Panel', '2025-06-02 12:45:00', NULL, 'PENDING', '2025-06-02 22:00:00');
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00481', 'A01043', 'Metformin 500mg', 10, 4.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00838', 'A01043', 'P00003', '2025-06-02', 400.00, 600.00, 40.00, 0.00, 1040.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00705', 'I00838', '2025-06-02 13:45:00', 1040.00, 'INSURANCE', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01044';
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00839', 'A01044', 'P00163', '2025-06-02', 600.00, 0.00, 0.00, 60.00, 540.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00706', 'I00839', '2025-06-02 10:45:00', 540.00, 'CASH', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'CANCELLED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01045';
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01046';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00386', 'A01046', 'X-Ray', '2025-06-02 15:00:00', NULL, 'PENDING', '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00840', 'A01046', 'P00065', '2025-06-02', 1000.00, 800.00, 0.00, 180.00, 1620.00, 'UNPAID', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01047';
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00482', 'A01047', 'Atorvastatin 10mg', 15, 6.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00841', 'A01047', 'P00012', '2025-06-02', 500.00, 0.00, 90.00, 59.00, 531.00, 'PARTIAL', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00707', 'I00841', '2025-06-02 11:15:00', 265.50, 'UPI', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'NO_SHOW', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01048';
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01049';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00387', 'A01049', 'MRI', '2025-06-02 16:15:00', NULL, 'PENDING', '2025-06-02 22:00:00');
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00483', 'A01049', 'Paracetamol 500mg', 10, 2.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00842', 'A01049', 'P00267', '2025-06-02', 400.00, 5500.00, 20.00, 0.00, 5920.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00708', 'I00842', '2025-06-02 17:15:00', 5920.00, 'CARD', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01050';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00388', 'A01050', 'Lipid Profile', '2025-06-02 09:30:00', NULL, 'PENDING', '2025-06-02 22:00:00');
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00484', 'A01050', 'Paracetamol 500mg', 15, 2.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00843', 'A01050', 'P00036', '2025-06-02', 600.00, 700.00, 30.00, 0.00, 1330.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00709', 'I00843', '2025-06-02 10:30:00', 1330.00, 'CASH', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01051';
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00485', 'A01051', 'Paracetamol 500mg', 15, 2.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00844', 'A01051', 'P00204', '2025-06-02', 1000.00, 0.00, 30.00, 0.00, 1030.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00710', 'I00844', '2025-06-02 10:15:00', 1030.00, 'UPI', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'CANCELLED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01052';
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01053';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00389', 'A01053', 'Lipid Profile', '2025-06-02 15:15:00', NULL, 'PENDING', '2025-06-02 22:00:00');
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00486', 'A01053', 'Atorvastatin 10mg', 10, 6.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00845', 'A01053', 'P00012', '2025-06-02', 600.00, 700.00, 60.00, 0.00, 1360.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00711', 'I00845', '2025-06-02 16:15:00', 1360.00, 'UPI', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01054';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00390', 'A01054', 'Lipid Profile', '2025-06-02 11:00:00', NULL, 'PENDING', '2025-06-02 22:00:00');
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00487', 'A01054', 'Atorvastatin 10mg', 10, 6.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00846', 'A01054', 'P00061', '2025-06-02', 800.00, 700.00, 60.00, 0.00, 1560.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00712', 'I00846', '2025-06-02 12:00:00', 1560.00, 'INSURANCE', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01055';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00391', 'A01055', 'Lipid Profile', '2025-06-02 10:15:00', '2025-06-02 12:28:45', 'NORMAL', '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00847', 'A01055', 'P00221', '2025-06-02', 800.00, 700.00, 0.00, 0.00, 1500.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00713', 'I00847', '2025-06-02 11:15:00', 1500.00, 'CASH', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01056';
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00488', 'A01056', 'Atorvastatin 10mg', 10, 6.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00848', 'A01056', 'P00020', '2025-06-02', 600.00, 0.00, 60.00, 0.00, 660.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00714', 'I00848', '2025-06-02 11:30:00', 660.00, 'INSURANCE', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01057';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00392', 'A01057', 'Lipid Profile', '2025-06-02 09:30:00', '2025-06-02 13:54:19', 'ABNORMAL', '2025-06-02 22:00:00');
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00489', 'A01057', 'Paracetamol 500mg', 30, 2.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00849', 'A01057', 'P00130', '2025-06-02', 800.00, 700.00, 60.00, 156.00, 1404.00, 'PARTIAL', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00715', 'I00849', '2025-06-02 10:30:00', 702.00, 'INSURANCE', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01058';
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00490', 'A01058', 'Atorvastatin 10mg', 10, 6.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00850', 'A01058', 'P00210', '2025-06-02', 600.00, 0.00, 60.00, 0.00, 660.00, 'PARTIAL', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00716', 'I00850', '2025-06-02 11:30:00', 330.00, 'INSURANCE', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01059';
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00851', 'A01059', 'P00117', '2025-06-02', 600.00, 0.00, 0.00, 0.00, 600.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00717', 'I00851', '2025-06-02 12:15:00', 600.00, 'CARD', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01060';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00393', 'A01060', 'Lipid Profile', '2025-06-02 14:00:00', NULL, 'PENDING', '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00852', 'A01060', 'P00155', '2025-06-02', 800.00, 700.00, 0.00, 0.00, 1500.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00718', 'I00852', '2025-06-02 15:00:00', 1500.00, 'CARD', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01061';
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00853', 'A01061', 'P00164', '2025-06-02', 600.00, 0.00, 0.00, 0.00, 600.00, 'PARTIAL', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00719', 'I00853', '2025-06-02 17:15:00', 300.00, 'UPI', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01062';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00394', 'A01062', 'Lipid Profile', '2025-06-02 15:30:00', NULL, 'PENDING', '2025-06-02 22:00:00');
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00491', 'A01062', 'Cetirizine 10mg', 15, 3.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00854', 'A01062', 'P00085', '2025-06-02', 800.00, 700.00, 45.00, 154.50, 1390.50, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00720', 'I00854', '2025-06-02 16:30:00', 1390.50, 'CARD', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01063';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00395', 'A01063', 'Lipid Profile', '2025-06-02 14:15:00', '2025-06-02 19:22:25', 'NORMAL', '2025-06-02 22:00:00');
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00492', 'A01063', 'Cetirizine 10mg', 10, 3.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00855', 'A01063', 'P00241', '2025-06-02', 800.00, 700.00, 30.00, 153.00, 1377.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00721', 'I00855', '2025-06-02 15:15:00', 1377.00, 'INSURANCE', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01064';
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00493', 'A01064', 'Cetirizine 10mg', 15, 3.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00856', 'A01064', 'P00169', '2025-06-02', 400.00, 0.00, 45.00, 0.00, 445.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00722', 'I00856', '2025-06-02 12:00:00', 445.00, 'CARD', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01065';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00396', 'A01065', 'X-Ray', '2025-06-02 14:45:00', NULL, 'PENDING', '2025-06-02 22:00:00');
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00494', 'A01065', 'Pantoprazole 40mg', 10, 7.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00857', 'A01065', 'P00176', '2025-06-02', 500.00, 800.00, 70.00, 0.00, 1370.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00723', 'I00857', '2025-06-02 15:45:00', 1370.00, 'INSURANCE', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01066';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00397', 'A01066', 'HbA1c', '2025-06-02 14:00:00', NULL, 'PENDING', '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00858', 'A01066', 'P00080', '2025-06-02', 600.00, 450.00, 0.00, 105.00, 945.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00724', 'I00858', '2025-06-02 15:00:00', 945.00, 'CASH', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'NO_SHOW', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01067';
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01068';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00398', 'A01068', 'Lipid Profile', '2025-06-02 09:00:00', NULL, 'PENDING', '2025-06-02 22:00:00');
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00495', 'A01068', 'Metformin 500mg', 30, 4.00, '2025-06-02 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00859', 'A01068', 'P00176', '2025-06-02', 400.00, 700.00, 120.00, 0.00, 1220.00, 'UNPAID', '2025-06-02 22:00:00');
UPDATE appointments SET status = 'NO_SHOW', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01069';
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-02 22:00:00' WHERE appointment_id = 'A01070';
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00860', 'A01070', 'P00192', '2025-06-02', 800.00, 0.00, 0.00, 80.00, 720.00, 'PAID', '2025-06-02 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00725', 'I00860', '2025-06-02 14:45:00', 720.00, 'CARD', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE lab_orders SET reported_at = '2025-06-02 18:00:00', result_flag = 'ABNORMAL', updated_at = '2025-06-02 22:00:00' WHERE lab_order_id = 'L00372';
UPDATE lab_orders SET reported_at = '2025-06-02 17:00:00', result_flag = 'ABNORMAL', updated_at = '2025-06-02 22:00:00' WHERE lab_order_id = 'L00373';
UPDATE lab_orders SET reported_at = '2025-06-02 17:00:00', result_flag = 'NORMAL', updated_at = '2025-06-02 22:00:00' WHERE lab_order_id = 'L00374';
UPDATE lab_orders SET reported_at = '2025-06-02 18:00:00', result_flag = 'NORMAL', updated_at = '2025-06-02 22:00:00' WHERE lab_order_id = 'L00375';
UPDATE lab_orders SET reported_at = '2025-06-02 20:00:00', result_flag = 'ABNORMAL', updated_at = '2025-06-02 22:00:00' WHERE lab_order_id = 'L00376';
UPDATE lab_orders SET reported_at = '2025-06-02 20:00:00', result_flag = 'NORMAL', updated_at = '2025-06-02 22:00:00' WHERE lab_order_id = 'L00377';
UPDATE lab_orders SET reported_at = '2025-06-02 19:00:00', result_flag = 'ABNORMAL', updated_at = '2025-06-02 22:00:00' WHERE lab_order_id = 'L00378';
UPDATE lab_orders SET reported_at = '2025-06-02 18:00:00', result_flag = 'NORMAL', updated_at = '2025-06-02 22:00:00' WHERE lab_order_id = 'L00379';
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00726', 'I00408', '2025-06-02 22:00:00', 260.00, 'CARD', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE invoices SET status = 'PAID', updated_at = '2025-06-02 22:00:00' WHERE invoice_id = 'I00408';
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00727', 'I00779', '2025-06-02 22:00:00', 505.00, 'CARD', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE invoices SET status = 'PAID', updated_at = '2025-06-02 22:00:00' WHERE invoice_id = 'I00779';
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00728', 'I00355', '2025-06-02 22:00:00', 705.00, 'UPI', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE invoices SET status = 'PAID', updated_at = '2025-06-02 22:00:00' WHERE invoice_id = 'I00355';
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00729', 'I00150', '2025-06-02 22:00:00', 585.00, 'UPI', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE invoices SET status = 'PAID', updated_at = '2025-06-02 22:00:00' WHERE invoice_id = 'I00150';
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00730', 'I00311', '2025-06-02 22:00:00', 650.00, 'INSURANCE', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE invoices SET status = 'PAID', updated_at = '2025-06-02 22:00:00' WHERE invoice_id = 'I00311';
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00731', 'I00681', '2025-06-02 22:00:00', 515.00, 'CARD', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE invoices SET status = 'PAID', updated_at = '2025-06-02 22:00:00' WHERE invoice_id = 'I00681';
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00732', 'I00255', '2025-06-02 22:00:00', 345.00, 'UPI', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE invoices SET status = 'PAID', updated_at = '2025-06-02 22:00:00' WHERE invoice_id = 'I00255';
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00733', 'I00811', '2025-06-02 22:00:00', 200.00, 'INSURANCE', 'SUCCESS', '2025-06-02 22:00:00');
UPDATE invoices SET status = 'PAID', updated_at = '2025-06-02 22:00:00' WHERE invoice_id = 'I00811';
UPDATE payments SET status = 'REFUNDED', updated_at = '2025-06-02 22:00:00' WHERE payment_id = 'Y00673';
UPDATE invoices SET status = 'UNPAID', updated_at = '2025-06-02 22:00:00' WHERE invoice_id = 'I00065';
