USE driveflex_prestige;

-- Additive migration for an existing DriveFlex database. Run once.
ALTER TABLE users MODIFY role ENUM('customer','staff','admin') DEFAULT 'customer';
ALTER TABLE bookings ADD COLUMN payment_status ENUM('Pending','Paid','Refund Pending','Refunded','Failed') DEFAULT 'Pending';
ALTER TABLE bookings ADD COLUMN cancel_reason VARCHAR(500) NULL;
ALTER TABLE bookings ADD COLUMN updated_at TIMESTAMP NULL DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP;

-- Reset only the two seeded demo accounts to the documented demo password.
UPDATE users SET password_hash='pbkdf2:sha256:600000$DriveFlexDemoSalt$24fd31fbe5090523e23259bb1a1668bb200b10059eb6b999c218e5751279a2d6' WHERE email IN ('member@driveflex.in','admin@driveflex.in');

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

