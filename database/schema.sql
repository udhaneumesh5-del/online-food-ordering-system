-- =====================================================
-- ONLINE FOOD ORDERING SYSTEM - COMPLETE DATABASE
-- =====================================================

CREATE DATABASE IF NOT EXISTS food_ordering;
USE food_ordering;

-- =====================================================
-- 1. USERS TABLE (with reset_token columns)
-- =====================================================
CREATE TABLE IF NOT EXISTS users (
    user_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    phone VARCHAR(15),
    role ENUM('customer', 'admin') DEFAULT 'customer',
    profile_image VARCHAR(255),
    is_blocked BOOLEAN DEFAULT FALSE,
    reset_token VARCHAR(255) NULL,
    reset_token_expiry DATETIME NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_email (email),
    INDEX idx_role (role),
    INDEX idx_reset_token (reset_token)
);

-- =====================================================
-- 2. CATEGORIES TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS categories (
    category_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL,
    description TEXT,
    image_url VARCHAR(255),
    display_order INT DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================
-- 3. ITEMS TABLE (stock columns added)
-- =====================================================
CREATE TABLE IF NOT EXISTS items (
    item_id INT PRIMARY KEY AUTO_INCREMENT,
    category_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    price DECIMAL(10,2) NOT NULL,
    discount_price DECIMAL(10,2),
    image_url VARCHAR(255),
    is_available BOOLEAN DEFAULT TRUE,
    stock_quantity INT DEFAULT 100,
    low_stock_threshold INT DEFAULT 10,
    is_veg BOOLEAN DEFAULT TRUE,
    preparation_time INT DEFAULT 15,
    calories INT,
    rating DECIMAL(3,2) DEFAULT 0,
    review_count INT DEFAULT 0,
    display_order INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES categories(category_id) ON DELETE CASCADE,
    INDEX idx_category (category_id),
    INDEX idx_price (price),
    INDEX idx_is_available (is_available)
);

-- =====================================================
-- 4. CART TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS cart (
    cart_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    item_id INT NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    special_instructions TEXT,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES items(item_id) ON DELETE CASCADE,
    INDEX idx_user (user_id),
    UNIQUE KEY unique_cart_item (user_id, item_id)
);

-- =====================================================
-- 5. ORDERS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS orders (
    order_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    order_number VARCHAR(20) UNIQUE,
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total_amount DECIMAL(10,2) NOT NULL,
    delivery_charge DECIMAL(10,2) DEFAULT 0,
    tax_amount DECIMAL(10,2) DEFAULT 0,
    discount_amount DECIMAL(10,2) DEFAULT 0,
    grand_total DECIMAL(10,2) NOT NULL,
    status ENUM('pending', 'confirmed', 'preparing', 'out_for_delivery', 'delivered', 'cancelled') DEFAULT 'pending',
    delivery_address TEXT NOT NULL,
    phone VARCHAR(15) NOT NULL,
    payment_method ENUM('cash', 'card', 'upi', 'online') DEFAULT 'cash',
    payment_status ENUM('pending', 'paid', 'failed') DEFAULT 'pending',
    coupon_code VARCHAR(50),
    special_instructions TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_user (user_id),
    INDEX idx_status (status),
    INDEX idx_order_date (order_date)
);

-- =====================================================
-- 6. ORDER_ITEMS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS order_items (
    order_item_id INT PRIMARY KEY AUTO_INCREMENT,
    order_id INT NOT NULL,
    item_id INT NOT NULL,
    quantity INT NOT NULL,
    price_at_time DECIMAL(10,2) NOT NULL,
    total_price DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES items(item_id),
    INDEX idx_order (order_id),
    INDEX idx_item (item_id)
);

-- =====================================================
-- 7. PAYMENTS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS payments (
    payment_id INT PRIMARY KEY AUTO_INCREMENT,
    order_id INT NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    payment_method ENUM('cash', 'card', 'upi', 'online') NOT NULL,
    payment_status ENUM('pending', 'paid', 'failed') DEFAULT 'pending',
    transaction_id VARCHAR(100) UNIQUE,
    payment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
    INDEX idx_order (order_id),
    INDEX idx_transaction_id (transaction_id)
);

-- =====================================================
-- 8. ADDRESSES TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS addresses (
    address_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    address_line1 VARCHAR(255) NOT NULL,
    address_line2 VARCHAR(255),
    city VARCHAR(50) NOT NULL,
    state VARCHAR(50) NOT NULL,
    pincode VARCHAR(10) NOT NULL,
    address_type ENUM('home', 'office', 'other') DEFAULT 'home',
    is_default BOOLEAN DEFAULT FALSE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_user (user_id),
    INDEX idx_is_default (is_default)
);

-- =====================================================
-- 9. COUPONS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS coupons (
    coupon_id INT PRIMARY KEY AUTO_INCREMENT,
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100),
    description TEXT,
    discount_type ENUM('percentage', 'fixed') DEFAULT 'percentage',
    discount_value DECIMAL(10,2) NOT NULL,
    min_order_amount DECIMAL(10,2) DEFAULT 0,
    max_discount_amount DECIMAL(10,2),
    valid_from DATE NOT NULL,
    valid_until DATE NOT NULL,
    usage_limit INT DEFAULT 1,
    used_count INT DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_code (code),
    INDEX idx_valid_dates (valid_from, valid_until)
);

-- =====================================================
-- 10. REVIEWS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS reviews (
    review_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    item_id INT NOT NULL,
    order_id INT,
    rating INT NOT NULL CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    is_verified_purchase BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES items(item_id) ON DELETE CASCADE,
    INDEX idx_item (item_id),
    INDEX idx_user (user_id),
    INDEX idx_rating (rating)
);

-- =====================================================
-- SAMPLE DATA
-- =====================================================

-- Admin User
INSERT INTO users (name, email, password, phone, role) VALUES 
('Admin User', 'admin@example.com', 'admin123', '9876543210', 'admin');

-- Sample Customers
INSERT INTO users (name, email, password, phone, role) VALUES 
('Rajesh Sharma', 'rajesh@example.com', 'password123', '9876543211', 'customer'),
('Priya Patel', 'priya@example.com', 'password123', '9876543212', 'customer');

-- Categories
INSERT INTO categories (name, description, display_order) VALUES
('Pizza', 'Delicious pizzas made with fresh ingredients', 1),
('Burger', 'Juicy burgers with premium patties', 2),
('Beverages', 'Refreshing cold drinks and beverages', 3),
('Desserts', 'Sweet treats to end your meal', 4);

-- Food Items
INSERT INTO items (category_id, name, description, price, stock_quantity) VALUES
(1, 'Margherita Pizza', 'Fresh mozzarella, tomato sauce, and basil', 299, 50),
(1, 'Pepperoni Pizza', 'Pepperoni, mozzarella, and tomato sauce', 399, 30),
(2, 'Classic Burger', 'Beef patty with lettuce, tomato, and cheese', 199, 40),
(2, 'Veg Burger', 'Veg patty with lettuce, tomato, and cheese', 149, 25),
(3, 'Coca Cola', 'Chilled 500ml bottle', 50, 100),
(3, 'Fresh Lime Soda', 'Sweet and sour fresh lime soda', 60, 80),
(4, 'Chocolate Brownie', 'Warm brownie with vanilla ice cream', 120, 20);

-- Coupons
INSERT INTO coupons (code, name, discount_type, discount_value, min_order_amount, valid_from, valid_until) VALUES
('WELCOME20', 'Welcome Discount', 'percentage', 20, 199, CURDATE(), DATE_ADD(CURDATE(), INTERVAL 30 DAY)),
('SAVE50', 'Save ₹50', 'fixed', 50, 399, CURDATE(), DATE_ADD(CURDATE(), INTERVAL 15 DAY));

-- =====================================================
-- VERIFICATION QUERIES (Run to check everything is created)
-- =====================================================
SELECT 'Database setup complete!' as Status;
SELECT COUNT(*) as Total_Users FROM users;
SELECT COUNT(*) as Total_Categories FROM categories;
SELECT COUNT(*) as Total_Items FROM items;
SELECT COUNT(*) as Total_Coupons FROM coupons;
SELECT COUNT(*) as Total_Tables FROM information_schema.tables WHERE table_schema = 'food_ordering';