-- DriveFlex Prestige Vehicle Rental System - MySQL Schema
CREATE DATABASE IF NOT EXISTS driveflex_prestige CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE driveflex_prestige;

-- Users & KYC Table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    phone VARCHAR(30) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    dob DATE NULL,
    address TEXT NULL,
    role ENUM('customer', 'staff', 'admin') DEFAULT 'customer',
    membership_tier ENUM('Standard', 'Prestige Gold', 'Black Concierge') DEFAULT 'Prestige Gold',
    kyc_status ENUM('Pending', 'Verified', 'Rejected') DEFAULT 'Pending',
    dl_number VARCHAR(50) NULL,
    dl_expiry DATE NULL,
    dl_front_path VARCHAR(255) NULL,
    dl_back_path VARCHAR(255) NULL,
    id_proof_path VARCHAR(255) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Hubs / Locations Table
CREATE TABLE IF NOT EXISTS hubs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    city VARCHAR(80) NOT NULL,
    address VARCHAR(255) NOT NULL,
    open_hours VARCHAR(60) DEFAULT '08:00 AM - 10:00 PM',
    phone VARCHAR(30) DEFAULT '+91 800-555-3539'
);

-- Vehicles / Fleet Table
CREATE TABLE IF NOT EXISTS vehicles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    brand VARCHAR(60) NOT NULL,
    category ENUM('Supercars', 'Luxury SUVs', 'Grand Tourers', 'Ultra-Luxury Sedans', 'Chauffeur Elite', 'Sports Cars') NOT NULL,
    plate_number VARCHAR(30) NOT NULL UNIQUE,
    hub_id INT NOT NULL,
    daily_rate DECIMAL(10, 2) NOT NULL,
    security_deposit DECIMAL(10, 2) NOT NULL DEFAULT 25000.00,
    engine_spec VARCHAR(100) NOT NULL,
    horsepower INT NOT NULL,
    acceleration VARCHAR(40) NOT NULL,
    top_speed VARCHAR(40) NOT NULL,
    transmission VARCHAR(50) DEFAULT '8-Speed Automatic',
    fuel_type ENUM('Petrol', 'Hybrid', 'Electric', 'Diesel') DEFAULT 'Petrol',
    seating INT DEFAULT 4,
    mileage_limit_km INT DEFAULT 200,
    odometer_km INT DEFAULT 5000,
    utilization_pct INT DEFAULT 75,
    status ENUM('Available', 'On Trip', 'Maintenance', 'Retired') DEFAULT 'Available',
    rating DECIMAL(2, 1) DEFAULT 5.0,
    review_count INT DEFAULT 24,
    image_url VARCHAR(500) NOT NULL,
    interior_desc VARCHAR(150) DEFAULT 'Hand-stitched Merino Leather & Carbon Fibre',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (hub_id) REFERENCES hubs(id) ON DELETE CASCADE
);

-- Bookings / Reservations Table
CREATE TABLE IF NOT EXISTS bookings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_code VARCHAR(30) NOT NULL UNIQUE,
    user_id INT NOT NULL,
    vehicle_id INT NOT NULL,
    pickup_hub_id INT NOT NULL,
    dropoff_hub_id INT NOT NULL,
    pickup_datetime DATETIME NOT NULL,
    dropoff_datetime DATETIME NOT NULL,
    days INT NOT NULL,
    white_glove_delivery BOOLEAN DEFAULT FALSE,
    chauffeur_service BOOLEAN DEFAULT FALSE,
    zero_deductible_insurance BOOLEAN DEFAULT TRUE,
    promo_code VARCHAR(40) NULL,
    base_amount DECIMAL(10, 2) NOT NULL,
    addons_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    discount_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    tax_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    deposit_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    total_paid DECIMAL(10, 2) NOT NULL,
    payment_method VARCHAR(60) DEFAULT 'Card •••• 8820',
    status ENUM('Upcoming', 'Active', 'Completed', 'Cancelled') DEFAULT 'Upcoming',
    deposit_status ENUM('Hold Active', 'Refunded', 'Partially Deducted') DEFAULT 'Hold Active',
    payment_status ENUM('Pending','Paid','Refund Pending','Refunded','Failed') DEFAULT 'Pending',
    cancel_reason VARCHAR(500) NULL,
    updated_at TIMESTAMP NULL DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE,
    FOREIGN KEY (pickup_hub_id) REFERENCES hubs(id),
    FOREIGN KEY (dropoff_hub_id) REFERENCES hubs(id)
);

-- Handover & Return Inspections Table
CREATE TABLE IF NOT EXISTS inspections (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL UNIQUE,
    stage ENUM('Pickup', 'Return') DEFAULT 'Return',
    clean_condition BOOLEAN DEFAULT TRUE,
    tyres_verified BOOLEAN DEFAULT TRUE,
    diagnostics_clear BOOLEAN DEFAULT TRUE,
    accessories_present BOOLEAN DEFAULT TRUE,
    key_fobs_verified BOOLEAN DEFAULT TRUE,
    pickup_odometer INT NOT NULL,
    return_odometer INT NOT NULL,
    pickup_fuel_pct INT DEFAULT 100,
    return_fuel_pct INT DEFAULT 96,
    damage_notes TEXT NULL,
    late_fee DECIMAL(10, 2) DEFAULT 0.00,
    excess_mileage_fee DECIMAL(10, 2) DEFAULT 0.00,
    damage_fee DECIMAL(10, 2) DEFAULT 0.00,
    deposit_refunded DECIMAL(10, 2) DEFAULT 0.00,
    staff_signature VARCHAR(100) NULL,
    client_signature VARCHAR(100) NULL,
    completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE
);

-- Seed hubs before vehicles because each vehicle references a hub.
INSERT IGNORE INTO hubs (id, name, city, address, open_hours, phone) VALUES
(1, 'Mumbai Worli Prestige Lounge', 'Mumbai', 'Dr. Annie Besant Rd, Worli, Mumbai 400018', '07:00 AM - 11:00 PM', '+91 22 4000 8820'),
(2, 'Bengaluru UB City Flagship Hub', 'Bengaluru', '24 Vittal Mallya Rd, Ashok Nagar, Bengaluru 560001', '08:00 AM - 10:30 PM', '+91 80 4112 9900'),
(3, 'New Delhi Aerocity VIP Terminal', 'New Delhi', 'Hospitality District, Aerocity, New Delhi 110037', '24 Hours Concierge', '+91 11 4500 7711'),
(4, 'Chennai Boat Club Prestige Salon', 'Chennai', 'Boat Club Road, RA Puram, Chennai 600028', '08:00 AM - 10:00 PM', '+91 44 2435 6600');

-- Seed 19 Luxury & Exotic Vehicles. Daily rates are intentionally reduced.
INSERT IGNORE INTO vehicles (
    name, brand, category, plate_number, hub_id,
    daily_rate, security_deposit, engine_spec, horsepower,
    acceleration, top_speed, transmission, fuel_type,
    seating, mileage_limit_km, odometer_km, utilization_pct,
    status, rating, review_count, image_url, interior_desc
)
VALUES

('2025 Aston Martin Vantage', 'Aston Martin', 'Supercars',
 'MH-01-DF-0002', 1, 18000, 150000, '4.0L V8 Twin-Turbo', 656,
 '0-100 km/h in 3.5s', '325 km/h', '8-Speed Automatic', 'Petrol',
 2, 200, 2100, 78, 'Available', 5.0, 35,
 'https://images.unsplash.com/photo-1603584173870-7f23fdae1b7a?auto=format&fit=crop&w=1200&q=85',
 'Premium Black Leather with Carbon Fibre Trim'),

('2025 Rolls-Royce Ghost', 'Rolls-Royce', 'Ultra-Luxury Sedans',
 'MH-01-DF-0003', 1, 25000, 250000, '6.75L V12 Twin-Turbo', 563,
 '0-100 km/h in 4.8s', '250 km/h', '8-Speed Automatic', 'Petrol',
 5, 200, 3200, 82, 'Available', 5.0, 42,
 'https://images.unsplash.com/photo-1631295868223-63265b40d9e4?auto=format&fit=crop&w=1200&q=85',
 'Bespoke Cream Leather and Walnut Veneer'),

('2025 Ferrari 296 GTB', 'Ferrari', 'Supercars',
 'MH-01-DF-0004', 1, 22000, 200000, '3.0L V6 Hybrid Twin-Turbo', 819,
 '0-100 km/h in 2.9s', '330 km/h', '8-Speed DCT', 'Hybrid',
 2, 150, 1800, 85, 'Available', 5.0, 38,
 'https://images.unsplash.com/photo-1592198084033-aade902d1aae?auto=format&fit=crop&w=1200&q=85',
 'Rosso Leather and Racing Carbon Fibre'),

('2025 Lamborghini Huracan EVO', 'Lamborghini', 'Supercars',
 'MH-01-DF-0005', 1, 24000, 250000, '5.2L V10 Naturally Aspirated', 631,
 '0-100 km/h in 2.9s', '325 km/h', '7-Speed DCT', 'Petrol',
 2, 150, 1600, 89, 'Available', 5.0, 51,
 'https://images.unsplash.com/photo-1544829099-b9a0c07fad1a?auto=format&fit=crop&w=1200&q=85',
 'Nero Leather with Contrast Stitching'),

('2025 Porsche 911 Carrera GTS', 'Porsche', 'Supercars',
 'MH-01-DF-0006', 1, 16000, 125000, '3.6L Flat-6 Hybrid Turbo', 532,
 '0-100 km/h in 2.9s', '312 km/h', '8-Speed PDK', 'Hybrid',
 4, 200, 2500, 76, 'Available', 4.9, 46,
 'https://images.unsplash.com/photo-1503376780353-7e6692767b70?auto=format&fit=crop&w=1200&q=85',
 'Black Leather and Sport Chrono Interior'),

('2025 Bentley Flying Spur', 'Bentley', 'Ultra-Luxury Sedans',
 'KA-01-DF-0001', 2, 20000, 200000, '4.0L V8 Twin-Turbo', 542,
 '0-100 km/h in 4.1s', '318 km/h', '8-Speed Automatic', 'Petrol',
 5, 200, 3500, 74, 'Available', 4.9, 33,
 'https://images.unsplash.com/photo-1563720223185-11003d516935?auto=format&fit=crop&w=1200&q=85',
 'Diamond Quilted Leather and Piano Black Trim'),

('2025 Mercedes-Benz S-Class', 'Mercedes-Benz', 'Ultra-Luxury Sedans',
 'KA-01-DF-0002', 2, 12000, 90000, '3.0L Inline-6 Turbo', 375,
 '0-100 km/h in 5.1s', '250 km/h', '9-Speed Automatic', 'Petrol',
 5, 250, 4200, 70, 'Available', 4.9, 57,
 'https://images.unsplash.com/photo-1618843479313-40f8afb4b4d8?auto=format&fit=crop&w=1200&q=85',
 'Nappa Leather with Ambient Lighting'),

('2025 BMW 7 Series', 'BMW', 'Ultra-Luxury Sedans',
 'KA-01-DF-0003', 2, 11500, 85000, '3.0L Inline-6 Turbo', 375,
 '0-100 km/h in 5.4s', '250 km/h', '8-Speed Automatic', 'Petrol',
 5, 250, 3900, 72, 'Available', 4.8, 40,
 'https://images.unsplash.com/photo-1555215695-3004980ad54e?auto=format&fit=crop&w=1200&q=85',
 'Merino Leather and Executive Lounge Seating'),

('2025 Audi RS7 Sportback', 'Audi', 'Grand Tourers',
 'KA-01-DF-0004', 2, 13000, 100000, '4.0L V8 Twin-Turbo', 621,
 '0-100 km/h in 3.4s', '305 km/h', '8-Speed Automatic', 'Petrol',
 5, 200, 2800, 80, 'Available', 4.9, 44,
 'https://images.unsplash.com/photo-1606664515524-ed2f786a0bd6?auto=format&fit=crop&w=1200&q=85',
 'Valcona Leather with Carbon Fibre Details'),

('2025 Range Rover Autobiography', 'Land Rover', 'Luxury SUVs',
 'KA-01-DF-0005', 2, 14000, 120000, '4.4L V8 Twin-Turbo', 523,
 '0-100 km/h in 4.6s', '250 km/h', '8-Speed Automatic', 'Petrol',
 5, 250, 4700, 77, 'Available', 4.9, 49,
 'https://images.unsplash.com/photo-1519641471654-76ce0107ad1b?auto=format&fit=crop&w=1200&q=85',
 'Perforated Windsor Leather and Premium Wood'),

('2025 Mercedes-Benz G63 AMG', 'Mercedes-Benz', 'Luxury SUVs',
 'DL-01-DF-0001', 3, 17500, 150000, '4.0L V8 Twin-Turbo', 577,
 '0-100 km/h in 4.5s', '220 km/h', '9-Speed Automatic', 'Petrol',
 5, 200, 3100, 83, 'Available', 5.0, 61,
 'https://images.unsplash.com/photo-1519641471654-76ce0107ad1b?auto=format&fit=crop&w=1200&q=85',
 'Nappa Leather with AMG Carbon Trim'),

('2025 BMW X7', 'BMW', 'Luxury SUVs',
 'DL-01-DF-0002', 3, 10500, 80000, '3.0L Inline-6 Turbo', 375,
 '0-100 km/h in 5.8s', '250 km/h', '8-Speed Automatic', 'Petrol',
 7, 250, 5100, 68, 'Available', 4.8, 37,
 'https://images.unsplash.com/photo-1533473359331-0135ef1b58bf?auto=format&fit=crop&w=1200&q=85',
 'Sensafin Upholstery with Panoramic Roof'),

('2025 Porsche Cayenne', 'Porsche', 'Luxury SUVs',
 'DL-01-DF-0003', 3, 12500, 95000, '3.0L V6 Turbo', 348,
 '0-100 km/h in 5.7s', '248 km/h', '8-Speed Automatic', 'Petrol',
 5, 250, 3600, 73, 'Available', 4.9, 43,
 'https://images.unsplash.com/photo-1519641471654-76ce0107ad1b?auto=format&fit=crop&w=1200&q=85',
 'Black Leather with Sport Chrono Package'),

('2025 Toyota Land Cruiser', 'Toyota', 'Luxury SUVs',
 'DL-01-DF-0004', 3, 9000, 70000, '3.3L V6 Twin-Turbo Diesel', 304,
 '0-100 km/h in 7.0s', '210 km/h', '10-Speed Automatic', 'Diesel',
 7, 250, 6200, 65, 'Available', 4.8, 52,
 'https://images.unsplash.com/photo-1519689680058-324335c77eba?auto=format&fit=crop&w=1200&q=85',
 'Premium Leather with Spacious Three-Row Seating'),

('2025 McLaren Artura', 'McLaren', 'Supercars',
 'TN-01-DF-5001', 4, 22000, 220000, '3.0L V6 Hybrid Twin-Turbo', 690,
 '0-100 km/h in 3.0s', '330 km/h', '8-Speed DCT', 'Hybrid',
 2, 150, 1300, 87, 'Available', 5.0, 31,
 'https://images.unsplash.com/photo-1544829099-b9a0c07fad1a?auto=format&fit=crop&w=1200&q=85',
 'Alcantara Racing Interior with Carbon Fibre'),

('2025 Chevrolet Corvette Stingray', 'Chevrolet', 'Sports Cars',
 'TN-01-DF-5002', 4, 16000, 130000, '6.2L V8 Naturally Aspirated', 495,
 '0-100 km/h in 3.0s', '312 km/h', '8-Speed DCT', 'Petrol',
 2, 180, 2200, 79, 'Available', 4.9, 34,
 'https://images.unsplash.com/photo-1552519507-da3b142c6e3d?auto=format&fit=crop&w=1200&q=85',
 'GT2 Bucket Seats with Premium Leather'),

('2025 Jaguar F-Type R', 'Jaguar', 'Sports Cars',
 'TN-01-DF-5003', 4, 14000, 110000, '5.0L V8 Supercharged', 575,
 '0-100 km/h in 3.7s', '300 km/h', '8-Speed Automatic', 'Petrol',
 2, 180, 2900, 75, 'Available', 4.8, 28,
 'https://images.unsplash.com/photo-1503376780353-7e6692767b70?auto=format&fit=crop&w=1200&q=85',
 'Windsor Leather with Performance Seating'),

('2025 Maserati MC20', 'Maserati', 'Supercars',
 'TN-01-DF-5004', 4, 21000, 200000, '3.0L V6 Twin-Turbo', 621,
 '0-100 km/h in 2.9s', '325 km/h', '8-Speed DCT', 'Petrol',
 2, 150, 1700, 86, 'Available', 5.0, 26,
 'https://images.unsplash.com/photo-1592198084033-aade902d1aae?auto=format&fit=crop&w=1200&q=85',
 'Premium Leather and Carbon Fibre Cockpit'),

('2025 Lexus LS 500h', 'Lexus', 'Ultra-Luxury Sedans',
 'TN-01-DF-5005', 4, 13000, 95000, '3.5L V6 Hybrid', 354,
 '0-100 km/h in 5.4s', '250 km/h', 'Multi-Stage Hybrid', 'Hybrid',
 5, 250, 4100, 71, 'Available', 4.9, 30,
 'https://images.unsplash.com/photo-1555215695-3004980ad54e?auto=format&fit=crop&w=1200&q=85',
 'Hand-Finished Leather with Premium Wood Trim');

CREATE TABLE IF NOT EXISTS payments (
 id INT AUTO_INCREMENT PRIMARY KEY, booking_id INT NOT NULL, user_id INT NOT NULL,
 amount DECIMAL(12,2) NOT NULL, currency CHAR(3) DEFAULT 'INR', method VARCHAR(80),
 transaction_ref VARCHAR(100) UNIQUE, status ENUM('Pending','Success','Failed','Refund Pending','Refunded') DEFAULT 'Pending',
 paid_at DATETIME NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
 FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS refunds (
 id INT AUTO_INCREMENT PRIMARY KEY, booking_id INT NOT NULL, payment_id INT NULL, user_id INT NOT NULL,
 amount DECIMAL(12,2) NOT NULL, reason VARCHAR(500), status ENUM('Requested','Approved','Rejected','Processed') DEFAULT 'Requested',
 admin_note VARCHAR(500), created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, updated_at TIMESTAMP NULL,
 FOREIGN KEY(booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
 FOREIGN KEY(payment_id) REFERENCES payments(id) ON DELETE SET NULL,
 FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS favorites (
 user_id INT NOT NULL, vehicle_id INT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(user_id,vehicle_id), FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
 FOREIGN KEY(vehicle_id) REFERENCES vehicles(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS loyalty_transactions (
 id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, points INT NOT NULL,
 description VARCHAR(255) NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS support_tickets (
 id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, subject VARCHAR(180) NOT NULL,
 message TEXT NOT NULL, status ENUM('Open','In Progress','Resolved','Closed') DEFAULT 'Open',
 admin_reply TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, updated_at TIMESTAMP NULL,
 FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS notifications (
 id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, title VARCHAR(180) NOT NULL,
 message TEXT NOT NULL, is_read TINYINT(1) DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS damage_reports (
 id INT AUTO_INCREMENT PRIMARY KEY, booking_id INT NOT NULL, vehicle_id INT NOT NULL, reported_by INT NOT NULL,
 stage ENUM('Pickup','Return') NOT NULL, description TEXT NOT NULL, estimated_cost DECIMAL(12,2) DEFAULT 0,
 photo_url VARCHAR(500), created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
 FOREIGN KEY(vehicle_id) REFERENCES vehicles(id), FOREIGN KEY(reported_by) REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS damage_disputes (
 id INT AUTO_INCREMENT PRIMARY KEY, damage_report_id INT NOT NULL, user_id INT NOT NULL,
 reason TEXT NOT NULL, status ENUM('Open','Under Review','Accepted','Rejected') DEFAULT 'Open',
 admin_response TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(damage_report_id) REFERENCES damage_reports(id) ON DELETE CASCADE,
 FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS coupons (
 id INT AUTO_INCREMENT PRIMARY KEY, code VARCHAR(40) NOT NULL UNIQUE,
 discount_type ENUM('Percent','Fixed') DEFAULT 'Percent', discount_value DECIMAL(12,2) NOT NULL,
 valid_from DATE NULL, valid_until DATE NULL, max_uses INT NULL, used_count INT DEFAULT 0,
 is_active TINYINT(1) DEFAULT 1, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS vehicle_maintenance (
 id INT AUTO_INCREMENT PRIMARY KEY, vehicle_id INT NOT NULL, description VARCHAR(255) NOT NULL,
 start_date DATE NOT NULL, end_date DATE NULL,
 status ENUM('Scheduled','In Progress','Completed') DEFAULT 'Scheduled', cost DECIMAL(12,2) DEFAULT 0,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(vehicle_id) REFERENCES vehicles(id)
);
CREATE TABLE IF NOT EXISTS reviews (
 id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, vehicle_id INT NOT NULL, booking_id INT NULL,
 rating TINYINT NOT NULL, review_text TEXT, status ENUM('Pending','Published','Rejected') DEFAULT 'Pending',
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(user_id) REFERENCES users(id), FOREIGN KEY(vehicle_id) REFERENCES vehicles(id),
 FOREIGN KEY(booking_id) REFERENCES bookings(id)
);
CREATE TABLE IF NOT EXISTS staff_profiles (
 user_id INT PRIMARY KEY, department VARCHAR(100), active TINYINT(1) DEFAULT 1,
 FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX idx_booking_vehicle_dates_status ON bookings(vehicle_id,status,pickup_datetime,dropoff_datetime);

-- Demo payment ledger rows for the seeded sample bookings.
INSERT IGNORE INTO payments(booking_id,user_id,amount,currency,method,transaction_ref,status,paid_at) SELECT id,user_id,total_paid,'INR',payment_method,CONCAT('SEED-',booking_code),'Success',created_at FROM bookings;
UPDATE bookings SET payment_status='Paid' WHERE status IN ('Upcoming','Active','Completed');
