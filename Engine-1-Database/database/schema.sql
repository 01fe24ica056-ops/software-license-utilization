-- ==========================================
-- SOFTWARE LICENSE UTILIZATION REPORTING SYSTEM
-- ENGINE 1: MYSQL DATABASE SCHEMA
-- ==========================================

-- ==========================================
-- 1. SOFTWARE PRODUCT TABLE
-- ==========================================
CREATE TABLE IF NOT EXISTS software_product (
    product_id INT AUTO_INCREMENT PRIMARY KEY,
    product_name VARCHAR(255) NOT NULL,
    vendor VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    version VARCHAR(100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==========================================
-- 2. SOFTWARE METADATA TABLE
-- ==========================================
CREATE TABLE IF NOT EXISTS software_metadata (
    product_id INT PRIMARY KEY,
    description TEXT,
    CONSTRAINT fk_software_metadata_product
        FOREIGN KEY (product_id)
        REFERENCES software_product(product_id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==========================================
-- 3. DEPARTMENT TABLE
-- ==========================================
CREATE TABLE IF NOT EXISTS department (
    department_id INT AUTO_INCREMENT PRIMARY KEY,
    department_name VARCHAR(255) NOT NULL UNIQUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==========================================
-- 4. EMPLOYEE TABLE
-- ==========================================
CREATE TABLE IF NOT EXISTS employee (
    employee_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE,
    department_id INT,
    CONSTRAINT fk_employee_department
        FOREIGN KEY (department_id)
        REFERENCES department(department_id)
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==========================================
-- 5. LICENSE TABLE
-- ==========================================
CREATE TABLE IF NOT EXISTS license (
    license_id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    purchased_qty INT NOT NULL,
    purchase_date DATE,
    expiry_date DATE NULL,
    cost DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    CONSTRAINT chk_license_purchased_qty CHECK (purchased_qty > 0),
    CONSTRAINT chk_license_cost CHECK (cost >= 0),
    CONSTRAINT chk_license_dates CHECK (
        expiry_date IS NULL
        OR purchase_date IS NULL
        OR expiry_date >= purchase_date
    ),
    CONSTRAINT fk_license_product
        FOREIGN KEY (product_id)
        REFERENCES software_product(product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==========================================
-- 6. LICENSE METADATA TABLE
-- ==========================================
CREATE TABLE IF NOT EXISTS license_metadata (
    license_id INT PRIMARY KEY,
    license_type VARCHAR(50) NOT NULL DEFAULT 'Multi User',
    license_reference VARCHAR(255),
    status VARCHAR(20) NOT NULL DEFAULT 'Active',
    CONSTRAINT chk_license_metadata_status
        CHECK (status IN ('Active', 'Expired', 'Pending')),
    CONSTRAINT fk_license_metadata_license
        FOREIGN KEY (license_id)
        REFERENCES license(license_id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==========================================
-- 7. LICENSE ASSIGNMENT TABLE
-- ==========================================
CREATE TABLE IF NOT EXISTS license_assignment (
    assignment_id INT AUTO_INCREMENT PRIMARY KEY,
    license_id INT NOT NULL,
    employee_id INT NULL,
    department_id INT NULL,
    quantity INT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Active',
    CONSTRAINT chk_assignment_quantity CHECK (quantity > 0),
    CONSTRAINT chk_assignment_status CHECK (status IN ('Active', 'Released')),
    CONSTRAINT chk_assignment_target CHECK (
        (employee_id IS NOT NULL AND department_id IS NULL)
        OR
        (employee_id IS NULL AND department_id IS NOT NULL)
    ),
    CONSTRAINT fk_assignment_license
        FOREIGN KEY (license_id)
        REFERENCES license(license_id),
    CONSTRAINT fk_assignment_employee
        FOREIGN KEY (employee_id)
        REFERENCES employee(employee_id),
    CONSTRAINT fk_assignment_department
        FOREIGN KEY (department_id)
        REFERENCES department(department_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==========================================
-- 8. USAGE RECORD TABLE
-- ==========================================
CREATE TABLE IF NOT EXISTS usage_record (
    usage_id INT AUTO_INCREMENT PRIMARY KEY,
    assignment_id INT NOT NULL,
    usage_count INT NOT NULL DEFAULT 0,
    licenses_used INT NOT NULL DEFAULT 0,
    reporting_period VARCHAR(20) NOT NULL,
    last_used DATE NULL,
    CONSTRAINT chk_usage_count CHECK (usage_count >= 0),
    CONSTRAINT chk_licenses_used CHECK (licenses_used >= 0),
    CONSTRAINT uq_usage_assignment_period UNIQUE (assignment_id, reporting_period),
    CONSTRAINT fk_usage_assignment
        FOREIGN KEY (assignment_id)
        REFERENCES license_assignment(assignment_id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==========================================
-- 9. SYSTEM USER TABLE
-- ==========================================
CREATE TABLE IF NOT EXISTS system_user (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(255) NULL,
    username VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL,
    department_id INT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_user_role CHECK (
        role IN (
            'Administrator',
            'License Manager',
            'Department Head',
            'Management'
        )
    ),
    CONSTRAINT fk_user_department
        FOREIGN KEY (department_id)
        REFERENCES department(department_id)
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ==========================================
-- TRIGGERS
-- ==========================================
DROP TRIGGER IF EXISTS prevent_over_allocation_insert;
DELIMITER $$
CREATE TRIGGER prevent_over_allocation_insert
BEFORE INSERT ON license_assignment
FOR EACH ROW
BEGIN
    DECLARE active_qty INT DEFAULT 0;
    DECLARE total_purchased INT DEFAULT 0;

    IF NEW.status = 'Active' THEN
        SELECT COALESCE(SUM(quantity), 0) INTO active_qty
        FROM license_assignment
        WHERE license_id = NEW.license_id
          AND status = 'Active';

        SELECT purchased_qty INTO total_purchased
        FROM license
        WHERE license_id = NEW.license_id;

        IF (active_qty + NEW.quantity) > total_purchased THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Not enough licenses available.';
        END IF;
    END IF;
END$$
DELIMITER ;

DROP TRIGGER IF EXISTS prevent_over_allocation_update;
DELIMITER $$
CREATE TRIGGER prevent_over_allocation_update
BEFORE UPDATE ON license_assignment
FOR EACH ROW
BEGIN
    DECLARE active_qty INT DEFAULT 0;
    DECLARE total_purchased INT DEFAULT 0;

    IF NEW.status = 'Active' THEN
        SELECT COALESCE(SUM(quantity), 0) INTO active_qty
        FROM license_assignment
        WHERE license_id = NEW.license_id
          AND status = 'Active'
          AND assignment_id <> OLD.assignment_id;

        SELECT purchased_qty INTO total_purchased
        FROM license
        WHERE license_id = NEW.license_id;

        IF (active_qty + NEW.quantity) > total_purchased THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Not enough licenses available.';
        END IF;
    END IF;
END$$
DELIMITER ;

DROP TRIGGER IF EXISTS prevent_purchase_quantity_reduction;
DELIMITER $$
CREATE TRIGGER prevent_purchase_quantity_reduction
BEFORE UPDATE ON license
FOR EACH ROW
BEGIN
    DECLARE active_qty INT DEFAULT 0;

    IF NEW.purchased_qty < OLD.purchased_qty THEN
        SELECT COALESCE(SUM(quantity), 0) INTO active_qty
        FROM license_assignment
        WHERE license_id = OLD.license_id
          AND status = 'Active';

        IF NEW.purchased_qty < active_qty THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Purchased quantity cannot be less than active allocations.';
        END IF;
    END IF;
END$$
DELIMITER ;

-- ==========================================
-- INDEXES FOR QUERY PERFORMANCE
-- ==========================================
CREATE INDEX idx_license_product ON license(product_id);
CREATE INDEX idx_assignment_license ON license_assignment(license_id);
CREATE INDEX idx_assignment_employee ON license_assignment(employee_id);
CREATE INDEX idx_assignment_department ON license_assignment(department_id);
CREATE INDEX idx_usage_assignment ON usage_record(assignment_id);
CREATE INDEX idx_user_department ON system_user(department_id);
