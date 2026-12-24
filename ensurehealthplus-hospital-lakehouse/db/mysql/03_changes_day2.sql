-- Changes of the day before 2025-06-02
USE ensurehealthplus;
INSERT INTO patients (patient_id, first_name, last_name, birth_date, gender, phone, email, city, registered_on, updated_at) VALUES
('P00301', 'Meera', 'Das', '2015-03-21', 'Male', '5550073134', 'meera.p00301@example.com', 'Bengaluru', '2024-09-04', '2025-06-01 22:00:00'),
('P00302', 'John', 'Das', '2014-08-02', 'Female', '5550014706', 'john.p00302@example.com', 'Bengaluru', '2024-04-25', '2025-06-01 22:00:00'),
('P00303', 'Kavya', 'Nair', '2001-07-04', 'Male', '5550001412', 'kavya.p00303@example.com', 'Bengaluru', '2025-02-09', '2025-06-01 22:00:00'),
('P00304', 'Imran', 'Khan', '1984-10-31', 'Female', '5550043933', 'imran.p00304@example.com', 'Bengaluru', '2024-12-19', '2025-06-01 22:00:00'),
('P00305', 'Sara', 'Thomas', '1992-09-10', 'Male', '5550060063', 'sara.p00305@example.com', 'Mysuru', '2024-05-20', '2025-06-01 22:00:00'),
('P00306', 'Neha', 'Gowda', '2010-10-14', 'Female', '5550077608', 'neha.p00306@example.com', 'Bengaluru', '2024-11-06', '2025-06-01 22:00:00');
UPDATE patients SET phone = '5550030231', updated_at = '2025-06-01 22:00:00' WHERE patient_id = 'P00287';
UPDATE patients SET phone = '5550045605', updated_at = '2025-06-01 22:00:00' WHERE patient_id = 'P00181';
UPDATE patients SET phone = '5550020911', updated_at = '2025-06-01 22:00:00' WHERE patient_id = 'P00051';
UPDATE patients SET phone = '5550084880', updated_at = '2025-06-01 22:00:00' WHERE patient_id = 'P00046';
UPDATE patients SET phone = '5550054859', updated_at = '2025-06-01 22:00:00' WHERE patient_id = 'P00137';
UPDATE appointments SET status = 'NO_SHOW', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01001';
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01002';
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00466', 'A01002', 'Pantoprazole 40mg', 15, 7.00, '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00809', 'A01002', 'P00081', '2025-06-01', 400.00, 0.00, 105.00, 0.00, 505.00, 'PAID', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00674', 'I00809', '2025-06-01 12:30:00', 505.00, 'CASH', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01003';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00372', 'A01003', 'Lipid Profile', '2025-06-01 09:45:00', NULL, 'PENDING', '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00810', 'A01003', 'P00158', '2025-06-01', 500.00, 700.00, 0.00, 0.00, 1200.00, 'PAID', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00675', 'I00810', '2025-06-01 10:45:00', 1200.00, 'UPI', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01004';
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00811', 'A01004', 'P00299', '2025-06-01', 400.00, 0.00, 0.00, 0.00, 400.00, 'PARTIAL', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00676', 'I00811', '2025-06-01 15:15:00', 200.00, 'UPI', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01005';
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00467', 'A01005', 'Cetirizine 10mg', 15, 3.00, '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00812', 'A01005', 'P00021', '2025-06-01', 400.00, 0.00, 45.00, 0.00, 445.00, 'UNPAID', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'NO_SHOW', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01006';
UPDATE appointments SET status = 'NO_SHOW', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01007';
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01008';
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00468', 'A01008', 'Atorvastatin 10mg', 15, 6.00, '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00813', 'A01008', 'P00035', '2025-06-01', 500.00, 0.00, 90.00, 0.00, 590.00, 'UNPAID', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01009';
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00469', 'A01009', 'Pantoprazole 40mg', 10, 7.00, '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00814', 'A01009', 'P00197', '2025-06-01', 600.00, 0.00, 70.00, 0.00, 670.00, 'PAID', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00677', 'I00814', '2025-06-01 12:45:00', 670.00, 'UPI', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01010';
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00470', 'A01010', 'Amoxicillin 500mg', 10, 9.00, '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00815', 'A01010', 'P00073', '2025-06-01', 400.00, 0.00, 90.00, 0.00, 490.00, 'PAID', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00678', 'I00815', '2025-06-01 16:15:00', 490.00, 'CARD', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'CANCELLED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01011';
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01012';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00373', 'A01012', 'X-Ray', '2025-06-01 09:15:00', NULL, 'PENDING', '2025-06-01 22:00:00');
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00471', 'A01012', 'Cetirizine 10mg', 10, 3.00, '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00816', 'A01012', 'P00063', '2025-06-01', 800.00, 800.00, 30.00, 0.00, 1630.00, 'PAID', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00679', 'I00816', '2025-06-01 10:15:00', 1630.00, 'INSURANCE', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'CANCELLED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01013';
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01014';
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00817', 'A01014', 'P00061', '2025-06-01', 400.00, 0.00, 0.00, 40.00, 360.00, 'UNPAID', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'NO_SHOW', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01015';
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01016';
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00818', 'A01016', 'P00240', '2025-06-01', 1000.00, 0.00, 0.00, 0.00, 1000.00, 'PAID', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00680', 'I00818', '2025-06-01 11:45:00', 1000.00, 'INSURANCE', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01017';
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00472', 'A01017', 'Pantoprazole 40mg', 15, 7.00, '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00819', 'A01017', 'P00243', '2025-06-01', 500.00, 0.00, 105.00, 0.00, 605.00, 'UNPAID', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01018';
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00473', 'A01018', 'Atorvastatin 10mg', 10, 6.00, '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00820', 'A01018', 'P00226', '2025-06-01', 600.00, 0.00, 60.00, 66.00, 594.00, 'PAID', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00681', 'I00820', '2025-06-01 13:15:00', 594.00, 'CASH', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01019';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00374', 'A01019', 'Complete Blood Count', '2025-06-01 14:30:00', NULL, 'PENDING', '2025-06-01 22:00:00');
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00474', 'A01019', 'Cetirizine 10mg', 10, 3.00, '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00821', 'A01019', 'P00205', '2025-06-01', 800.00, 350.00, 30.00, 0.00, 1180.00, 'PARTIAL', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00682', 'I00821', '2025-06-01 15:30:00', 590.00, 'CASH', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01020';
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00475', 'A01020', 'Cetirizine 10mg', 10, 3.00, '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00822', 'A01020', 'P00299', '2025-06-01', 500.00, 0.00, 30.00, 0.00, 530.00, 'PAID', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00683', 'I00822', '2025-06-01 13:00:00', 530.00, 'UPI', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01021';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00375', 'A01021', 'Thyroid Panel', '2025-06-01 15:00:00', NULL, 'PENDING', '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00823', 'A01021', 'P00059', '2025-06-01', 1000.00, 600.00, 0.00, 160.00, 1440.00, 'PARTIAL', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00684', 'I00823', '2025-06-01 16:00:00', 720.00, 'CASH', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01022';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00376', 'A01022', 'X-Ray', '2025-06-01 15:00:00', NULL, 'PENDING', '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00824', 'A01022', 'P00084', '2025-06-01', 800.00, 800.00, 0.00, 0.00, 1600.00, 'PARTIAL', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00685', 'I00824', '2025-06-01 16:00:00', 800.00, 'CASH', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01023';
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00476', 'A01023', 'Amoxicillin 500mg', 30, 9.00, '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00825', 'A01023', 'P00138', '2025-06-01', 800.00, 0.00, 270.00, 0.00, 1070.00, 'PAID', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00686', 'I00825', '2025-06-01 16:30:00', 1070.00, 'CARD', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01024';
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00826', 'A01024', 'P00136', '2025-06-01', 400.00, 0.00, 0.00, 0.00, 400.00, 'PAID', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00687', 'I00826', '2025-06-01 11:00:00', 400.00, 'CASH', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01025';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00377', 'A01025', 'HbA1c', '2025-06-01 09:45:00', NULL, 'PENDING', '2025-06-01 22:00:00');
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00477', 'A01025', 'Atorvastatin 10mg', 30, 6.00, '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00827', 'A01025', 'P00157', '2025-06-01', 400.00, 450.00, 180.00, 103.00, 927.00, 'PAID', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00688', 'I00827', '2025-06-01 10:45:00', 927.00, 'UPI', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'NO_SHOW', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01026';
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01027';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00378', 'A01027', 'X-Ray', '2025-06-01 13:00:00', NULL, 'PENDING', '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00828', 'A01027', 'P00220', '2025-06-01', 400.00, 800.00, 0.00, 120.00, 1080.00, 'PAID', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00689', 'I00828', '2025-06-01 14:00:00', 1080.00, 'CARD', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01028';
INSERT INTO lab_orders (lab_order_id, appointment_id, test_name, ordered_at, reported_at, result_flag, updated_at) VALUES
('L00379', 'A01028', 'Complete Blood Count', '2025-06-01 10:45:00', NULL, 'PENDING', '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00829', 'A01028', 'P00100', '2025-06-01', 600.00, 350.00, 0.00, 0.00, 950.00, 'PAID', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00690', 'I00829', '2025-06-01 11:45:00', 950.00, 'CASH', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01029';
INSERT INTO prescriptions (prescription_id, appointment_id, medicine_name, quantity, unit_price, updated_at) VALUES
('R00478', 'A01029', 'Paracetamol 500mg', 10, 2.00, '2025-06-01 22:00:00');
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00830', 'A01029', 'P00087', '2025-06-01', 600.00, 0.00, 20.00, 0.00, 620.00, 'PAID', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00691', 'I00830', '2025-06-01 16:00:00', 620.00, 'UPI', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'NO_SHOW', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01030';
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01031';
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00831', 'A01031', 'P00109', '2025-06-01', 600.00, 0.00, 0.00, 0.00, 600.00, 'UNPAID', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'NO_SHOW', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01032';
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01033';
INSERT INTO invoices (invoice_id, appointment_id, patient_id, invoice_date, consultation_amount, lab_amount, pharmacy_amount, discount_amount, total_amount, status, updated_at) VALUES
('I00832', 'A01033', 'P00255', '2025-06-01', 600.00, 0.00, 0.00, 60.00, 540.00, 'PAID', '2025-06-01 22:00:00');
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00692', 'I00832', '2025-06-01 14:30:00', 540.00, 'INSURANCE', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE appointments SET status = 'NO_SHOW', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01034';
UPDATE appointments SET status = 'NO_SHOW', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01035';
UPDATE lab_orders SET reported_at = '2025-06-01 20:00:00', result_flag = 'ABNORMAL', updated_at = '2025-06-01 22:00:00' WHERE lab_order_id = 'L00011';
UPDATE lab_orders SET reported_at = '2025-06-01 18:00:00', result_flag = 'NORMAL', updated_at = '2025-06-01 22:00:00' WHERE lab_order_id = 'L00024';
UPDATE lab_orders SET reported_at = '2025-06-01 21:00:00', result_flag = 'NORMAL', updated_at = '2025-06-01 22:00:00' WHERE lab_order_id = 'L00085';
UPDATE lab_orders SET reported_at = '2025-06-01 17:00:00', result_flag = 'NORMAL', updated_at = '2025-06-01 22:00:00' WHERE lab_order_id = 'L00138';
UPDATE lab_orders SET reported_at = '2025-06-01 18:00:00', result_flag = 'NORMAL', updated_at = '2025-06-01 22:00:00' WHERE lab_order_id = 'L00156';
UPDATE lab_orders SET reported_at = '2025-06-01 18:00:00', result_flag = 'ABNORMAL', updated_at = '2025-06-01 22:00:00' WHERE lab_order_id = 'L00173';
UPDATE lab_orders SET reported_at = '2025-06-01 17:00:00', result_flag = 'ABNORMAL', updated_at = '2025-06-01 22:00:00' WHERE lab_order_id = 'L00217';
UPDATE lab_orders SET reported_at = '2025-06-01 17:00:00', result_flag = 'NORMAL', updated_at = '2025-06-01 22:00:00' WHERE lab_order_id = 'L00226';
UPDATE lab_orders SET reported_at = '2025-06-01 19:00:00', result_flag = 'ABNORMAL', updated_at = '2025-06-01 22:00:00' WHERE lab_order_id = 'L00237';
UPDATE lab_orders SET reported_at = '2025-06-01 18:00:00', result_flag = 'ABNORMAL', updated_at = '2025-06-01 22:00:00' WHERE lab_order_id = 'L00259';
UPDATE lab_orders SET reported_at = '2025-06-01 19:00:00', result_flag = 'NORMAL', updated_at = '2025-06-01 22:00:00' WHERE lab_order_id = 'L00279';
UPDATE lab_orders SET reported_at = '2025-06-01 17:00:00', result_flag = 'NORMAL', updated_at = '2025-06-01 22:00:00' WHERE lab_order_id = 'L00352';
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00693', 'I00621', '2025-06-01 22:00:00', 200.00, 'INSURANCE', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE invoices SET status = 'PAID', updated_at = '2025-06-01 22:00:00' WHERE invoice_id = 'I00621';
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00694', 'I00046', '2025-06-01 22:00:00', 2950.00, 'CASH', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE invoices SET status = 'PAID', updated_at = '2025-06-01 22:00:00' WHERE invoice_id = 'I00046';
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00695', 'I00673', '2025-06-01 22:00:00', 430.00, 'INSURANCE', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE invoices SET status = 'PAID', updated_at = '2025-06-01 22:00:00' WHERE invoice_id = 'I00673';
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00696', 'I00564', '2025-06-01 22:00:00', 2673.00, 'UPI', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE invoices SET status = 'PAID', updated_at = '2025-06-01 22:00:00' WHERE invoice_id = 'I00564';
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00697', 'I00132', '2025-06-01 22:00:00', 430.00, 'CARD', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE invoices SET status = 'PAID', updated_at = '2025-06-01 22:00:00' WHERE invoice_id = 'I00132';
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00698', 'I00218', '2025-06-01 22:00:00', 545.00, 'INSURANCE', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE invoices SET status = 'PAID', updated_at = '2025-06-01 22:00:00' WHERE invoice_id = 'I00218';
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00699', 'I00170', '2025-06-01 22:00:00', 580.50, 'CARD', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE invoices SET status = 'PAID', updated_at = '2025-06-01 22:00:00' WHERE invoice_id = 'I00170';
INSERT INTO payments (payment_id, invoice_id, paid_at, amount, method, status, updated_at) VALUES
('Y00700', 'I00703', '2025-06-01 22:00:00', 595.00, 'UPI', 'SUCCESS', '2025-06-01 22:00:00');
UPDATE invoices SET status = 'PAID', updated_at = '2025-06-01 22:00:00' WHERE invoice_id = 'I00703';
UPDATE patients SET phone = '5550012345', updated_at = '2025-06-01 22:00:00' WHERE patient_id = 'P00011';
UPDATE appointments SET status = 'COMPLETED', updated_at = '2025-06-01 22:00:00' WHERE appointment_id = 'A01108';
