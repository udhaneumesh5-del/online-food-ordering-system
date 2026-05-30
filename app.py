from flask import Flask, render_template, request, redirect, url_for, session, jsonify, Response
import mysql.connector
import os
from functools import wraps
from datetime import datetime, timedelta
import csv
from io import StringIO
import random
import string

app = Flask(__name__)
app.secret_key = 'your-secret-key-12345'

# ---------------------- Database Connection ----------------------
def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='root',
        password='1234',
        database='food_ordering'
    )

# ---------------------- Decorators ----------------------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'admin':
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function

# ---------------------- Frontend Pages ----------------------
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/menu')
def menu():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM items WHERE is_available = 1 AND stock_quantity > 0")
    items = cursor.fetchall()
    cursor.execute("SELECT * FROM categories")
    categories = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('menu.html', items=items, categories=categories)

@app.route('/cart')
@login_required
def cart():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT c.cart_id, i.item_id, i.name, i.price, i.image_url, c.quantity, (i.price * c.quantity) as total
        FROM cart c
        JOIN items i ON c.item_id = i.item_id
        WHERE c.user_id = %s
    """, (session['user_id'],))
    cart_items = cursor.fetchall()
    
    cursor.execute("""
        SELECT COALESCE(SUM(i.price * c.quantity), 0) as total 
        FROM cart c 
        JOIN items i ON c.item_id = i.item_id 
        WHERE c.user_id = %s
    """, (session['user_id'],))
    result = cursor.fetchone()
    total_amount = result['total'] if result['total'] else 0
    
    cursor.close()
    conn.close()
    return render_template('cart.html', cart_items=cart_items, total_amount=total_amount)

@app.route('/checkout')
@login_required
def checkout():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT COALESCE(SUM(i.price * c.quantity), 0) as total 
        FROM cart c 
        JOIN items i ON c.item_id = i.item_id 
        WHERE c.user_id = %s
    """, (session['user_id'],))
    result = cursor.fetchone()
    total_amount = result['total'] if result['total'] else 0
    
    cursor.execute("SELECT * FROM coupons WHERE is_active = 1 AND valid_from <= CURDATE() AND valid_until >= CURDATE()")
    coupons = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    if total_amount == 0:
        return redirect(url_for('cart'))
    
    return render_template('checkout.html', total_amount=total_amount, coupons=coupons)

@app.route('/my-orders')
@login_required
def my_orders():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT * FROM orders 
        WHERE user_id = %s 
        ORDER BY order_date DESC
    """, (session['user_id'],))
    orders = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('my_orders.html', orders=orders)

@app.route('/order-confirmation/<int:order_id>')
@login_required
def order_confirmation(order_id):
    return render_template('order_confirmation.html', order_id=order_id)

@app.route('/track-order')
@login_required
def track_order():
    return render_template('track_order.html')

# ---------------------- Auth Routes ----------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s AND is_blocked = 0", (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if user and user['password'] == password:
            session['user_id'] = user['user_id']
            session['user_name'] = user['name']
            session['role'] = user['role']
            session['email'] = user['email']
            return redirect(url_for('home'))
        else:
            return render_template('login.html', error='Invalid email or password')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        phone = request.form.get('phone', '')
        
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO users (name, email, password, phone, role) 
                VALUES (%s, %s, %s, %s, 'customer')
            """, (name, email, password, phone))
            conn.commit()
            return redirect(url_for('login'))
        except mysql.connector.IntegrityError:
            return render_template('register.html', error='Email already exists')
        finally:
            cursor.close()
            conn.close()
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

# ---------------------- Forgot Password Routes ----------------------
@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        
        if user:
            # Generate random token
            token = ''.join(random.choices(string.ascii_letters + string.digits, k=50))
            expiry = datetime.now() + timedelta(hours=1)
            
            cursor.execute("UPDATE users SET reset_token = %s, reset_token_expiry = %s WHERE user_id = %s",
                          (token, expiry, user['user_id']))
            conn.commit()
            
            # Show reset link (Demo mode - copy link)
            reset_link = f"http://localhost:5000/reset-password/{token}"
            
            cursor.close()
            conn.close()
            
            return render_template('forgot_password.html', 
                                 message=f"✅ Password reset link: {reset_link}\n\n(Click the link to reset your password)")
        else:
            cursor.close()
            conn.close()
            return render_template('forgot_password.html', error="❌ Email not found!")
    
    return render_template('forgot_password.html')

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Check if token is valid
    cursor.execute("SELECT * FROM users WHERE reset_token = %s AND reset_token_expiry > NOW()", (token,))
    user = cursor.fetchone()
    
    if not user:
        cursor.close()
        conn.close()
        return render_template('reset_password.html', error="❌ Invalid or expired reset link!")
    
    if request.method == 'POST':
        new_password = request.form['new_password']
        confirm_password = request.form['confirm_password']
        
        if new_password != confirm_password:
            return render_template('reset_password.html', error="❌ Passwords do not match!")
        
        if len(new_password) < 4:
            return render_template('reset_password.html', error="❌ Password must be at least 4 characters!")
        
        # Update password and clear reset token
        cursor.execute("UPDATE users SET password = %s, reset_token = NULL, reset_token_expiry = NULL WHERE user_id = %s",
                      (new_password, user['user_id']))
        conn.commit()
        
        cursor.close()
        conn.close()
        
        return render_template('reset_password.html', message="✅ Password reset successfully! Please login.")
    
    cursor.close()
    conn.close()
    return render_template('reset_password.html')

# ---------------------- API Routes ----------------------
@app.route('/api/add-to-cart', methods=['POST'])
@login_required
def add_to_cart():
    data = request.get_json()
    item_id = data.get('item_id')
    quantity = data.get('quantity', 1)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT stock_quantity FROM items WHERE item_id = %s", (item_id,))
    stock = cursor.fetchone()
    
    if stock and stock[0] < quantity:
        return jsonify({'success': False, 'message': 'Not enough stock'})
    
    cursor.execute("SELECT * FROM cart WHERE user_id = %s AND item_id = %s", 
                   (session['user_id'], item_id))
    existing = cursor.fetchone()
    
    if existing:
        cursor.execute("""
            UPDATE cart SET quantity = quantity + %s 
            WHERE user_id = %s AND item_id = %s
        """, (quantity, session['user_id'], item_id))
    else:
        cursor.execute("""
            INSERT INTO cart (user_id, item_id, quantity) 
            VALUES (%s, %s, %s)
        """, (session['user_id'], item_id, quantity))
    
    conn.commit()
    cursor.close()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Item added to cart'})

@app.route('/api/update-cart', methods=['POST'])
@login_required
def update_cart():
    data = request.get_json()
    cart_id = data.get('cart_id')
    quantity = data.get('quantity')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if quantity <= 0:
        cursor.execute("DELETE FROM cart WHERE cart_id = %s AND user_id = %s", 
                      (cart_id, session['user_id']))
    else:
        cursor.execute("""
            UPDATE cart SET quantity = %s 
            WHERE cart_id = %s AND user_id = %s
        """, (quantity, cart_id, session['user_id']))
    
    conn.commit()
    cursor.close()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/api/remove-from-cart', methods=['POST'])
@login_required
def remove_from_cart():
    data = request.get_json()
    cart_id = data.get('cart_id')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM cart WHERE cart_id = %s AND user_id = %s", 
                  (cart_id, session['user_id']))
    conn.commit()
    cursor.close()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/api/cart-count')
@login_required
def cart_count():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT SUM(quantity) as total FROM cart WHERE user_id = %s", 
                  (session['user_id'],))
    result = cursor.fetchone()
    count = result[0] if result[0] else 0
    cursor.close()
    conn.close()
    return jsonify({'count': count})

@app.route('/api/place-order', methods=['POST'])
@login_required
def place_order():
    data = request.get_json()
    address = data.get('address')
    phone = data.get('phone')
    payment_method = data.get('payment_method', 'cash')
    coupon_code = data.get('coupon_code')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT c.item_id, c.quantity, i.price, i.name
        FROM cart c
        JOIN items i ON c.item_id = i.item_id
        WHERE c.user_id = %s
    """, (session['user_id'],))
    cart_items = cursor.fetchall()
    
    if not cart_items:
        return jsonify({'success': False, 'message': 'Cart is empty'})
    
    total = sum(item['price'] * item['quantity'] for item in cart_items)
    discount = 0
    
    if coupon_code:
        cursor.execute("""
            SELECT * FROM coupons 
            WHERE code = %s AND is_active = 1 
            AND valid_from <= CURDATE() AND valid_until >= CURDATE()
            AND used_count < usage_limit
        """, (coupon_code,))
        coupon = cursor.fetchone()
        
        if coupon and total >= coupon['min_order_amount']:
            if coupon['discount_type'] == 'percentage':
                discount = total * coupon['discount_value'] / 100
                if coupon['max_discount_amount']:
                    discount = min(discount, coupon['max_discount_amount'])
            else:
                discount = coupon['discount_value']
            
            cursor.execute("UPDATE coupons SET used_count = used_count + 1 WHERE coupon_id = %s", 
                          (coupon['coupon_id'],))
    
    grand_total = total - discount
    
    # Update stock
    for item in cart_items:
        cursor.execute("UPDATE items SET stock_quantity = stock_quantity - %s WHERE item_id = %s",
                      (item['quantity'], item['item_id']))
    
    cursor.execute("""
        INSERT INTO orders (user_id, total_amount, discount_amount, grand_total, delivery_address, phone, payment_method, coupon_code)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (session['user_id'], total, discount, grand_total, address, phone, payment_method, coupon_code))
    order_id = cursor.lastrowid
    
    for item in cart_items:
        cursor.execute("""
            INSERT INTO order_items (order_id, item_id, quantity, price_at_time, total_price)
            VALUES (%s, %s, %s, %s, %s)
        """, (order_id, item['item_id'], item['quantity'], item['price'], item['price'] * item['quantity']))
    
    cursor.execute("""
        INSERT INTO payments (order_id, amount, payment_method, payment_status)
        VALUES (%s, %s, %s, 'paid')
    """, (order_id, grand_total, payment_method))
    
    cursor.execute("DELETE FROM cart WHERE user_id = %s", (session['user_id'],))
    
    conn.commit()
    cursor.close()
    conn.close()
    
    return jsonify({'success': True, 'order_id': order_id})

@app.route('/api/track-order/<int:order_id>')
@login_required
def api_track_order(order_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT order_id, status, order_date, total_amount, delivery_address 
        FROM orders 
        WHERE order_id = %s AND user_id = %s
    """, (order_id, session['user_id']))
    order = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if order:
        return jsonify({
            'success': True,
            'status': order['status'],
            'order_date': order['order_date'].strftime('%Y-%m-%d %H:%M') if order['order_date'] else '',
            'total_amount': order['total_amount'],
            'delivery_address': order['delivery_address']
        })
    else:
        return jsonify({'success': False, 'message': 'Order not found'})

# ---------------------- Admin Routes ----------------------
@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("SELECT COUNT(*) as total FROM orders")
    total_orders = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM users WHERE role = 'customer'")
    total_customers = cursor.fetchone()['total']
    
    cursor.execute("SELECT COALESCE(SUM(grand_total), 0) as total FROM orders")
    total_sales = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM orders WHERE status = 'pending'")
    pending_orders = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as total FROM items WHERE stock_quantity <= low_stock_threshold")
    low_stock_count = cursor.fetchone()['total']
    
    cursor.execute("""
        SELECT o.*, u.name as customer_name 
        FROM orders o 
        JOIN users u ON o.user_id = u.user_id 
        ORDER BY o.order_date DESC 
        LIMIT 5
    """)
    recent_orders = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('admin/admin_dashboard.html', 
                          total_orders=total_orders,
                          total_customers=total_customers,
                          total_sales=total_sales,
                          pending_orders=pending_orders,
                          low_stock_count=low_stock_count,
                          recent_orders=recent_orders)

@app.route('/admin/manage-orders')
@admin_required
def admin_manage_orders():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT o.*, u.name as customer_name 
        FROM orders o 
        JOIN users u ON o.user_id = u.user_id 
        ORDER BY o.order_date DESC
    """)
    orders = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin/manage_orders.html', orders=orders)

@app.route('/admin/order-details/<int:order_id>')
@admin_required
def admin_order_details(order_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT o.*, u.name as customer_name, u.email, u.phone as user_phone
        FROM orders o
        JOIN users u ON o.user_id = u.user_id
        WHERE o.order_id = %s
    """, (order_id,))
    order = cursor.fetchone()
    
    cursor.execute("""
        SELECT oi.*, i.name
        FROM order_items oi
        JOIN items i ON oi.item_id = i.item_id
        WHERE oi.order_id = %s
    """, (order_id,))
    order_items = cursor.fetchall()
    
    cursor.execute("SELECT * FROM payments WHERE order_id = %s", (order_id,))
    payment = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    return render_template('admin/order_details.html', 
                          order=order, 
                          order_items=order_items,
                          payment=payment)

@app.route('/admin/update-order-status', methods=['POST'])
@admin_required
def update_order_status():
    data = request.get_json()
    order_id = data.get('order_id')
    status = data.get('status')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE orders SET status = %s WHERE order_id = %s", (status, order_id))
    conn.commit()
    cursor.close()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/admin/manage-menu')
@admin_required
def admin_manage_menu():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT i.*, c.name as category_name 
        FROM items i 
        JOIN categories c ON i.category_id = c.category_id
    """)
    items = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin/manage_menu.html', items=items)

@app.route('/admin/add-item', methods=['GET', 'POST'])
@admin_required
def admin_add_item():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM categories")
    categories = cursor.fetchall()
    cursor.close()
    
    if request.method == 'POST':
        name = request.form['name']
        category_id = request.form['category_id']
        description = request.form['description']
        price = request.form['price']
        stock_quantity = request.form.get('stock_quantity', 100)
        image_url = request.form.get('image_url', '')
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO items (name, category_id, description, price, stock_quantity, image_url)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (name, category_id, description, price, stock_quantity, image_url))
        conn.commit()
        cursor.close()
        conn.close()
        
        return redirect(url_for('admin_manage_menu'))
    
    return render_template('admin/add_item.html', categories=categories)

@app.route('/admin/update-stock', methods=['POST'])
@admin_required
def update_stock():
    data = request.get_json()
    item_id = data.get('item_id')
    stock_quantity = data.get('stock_quantity')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE items SET stock_quantity = %s WHERE item_id = %s", (stock_quantity, item_id))
    conn.commit()
    cursor.close()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/admin/delete-item/<int:item_id>', methods=['POST'])
@admin_required
def admin_delete_item(item_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM items WHERE item_id = %s", (item_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

# ---------------------- Admin User Management ----------------------
@app.route('/admin/manage-users')
@admin_required
def admin_manage_users():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE role = 'customer' ORDER BY created_at DESC")
    users = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin/manage_users.html', users=users)

@app.route('/admin/block-user/<int:user_id>', methods=['POST'])
@admin_required
def block_user(user_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_blocked = TRUE WHERE user_id = %s", (user_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/admin/unblock-user/<int:user_id>', methods=['POST'])
@admin_required
def unblock_user(user_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_blocked = FALSE WHERE user_id = %s", (user_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

@app.route('/admin/delete-user/<int:user_id>', methods=['POST'])
@admin_required
def admin_delete_user(user_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE user_id = %s AND role = 'customer'", (user_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

# ---------------------- Admin Coupon Management ----------------------
@app.route('/admin/manage-coupons')
@admin_required
def admin_manage_coupons():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM coupons ORDER BY created_at DESC")
    coupons = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin/manage_coupons.html', coupons=coupons)

@app.route('/admin/add-coupon', methods=['POST'])
@admin_required
def admin_add_coupon():
    code = request.form['code']
    name = request.form['name']
    discount_type = request.form['discount_type']
    discount_value = request.form['discount_value']
    min_order_amount = request.form.get('min_order_amount', 0)
    valid_from = request.form['valid_from']
    valid_until = request.form['valid_until']
    usage_limit = request.form.get('usage_limit', 1)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO coupons (code, name, discount_type, discount_value, min_order_amount, valid_from, valid_until, usage_limit)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (code, name, discount_type, discount_value, min_order_amount, valid_from, valid_until, usage_limit))
    conn.commit()
    cursor.close()
    conn.close()
    
    return redirect(url_for('admin_manage_coupons'))

@app.route('/admin/delete-coupon/<int:coupon_id>', methods=['POST'])
@admin_required
def admin_delete_coupon(coupon_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM coupons WHERE coupon_id = %s", (coupon_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True})

# ---------------------- Admin Low Stock & Reports ----------------------
@app.route('/admin/low-stock')
@admin_required
def admin_low_stock():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT i.*, c.name as category_name 
        FROM items i 
        JOIN categories c ON i.category_id = c.category_id
        WHERE i.stock_quantity <= i.low_stock_threshold
        ORDER BY i.stock_quantity ASC
    """)
    items = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin/low_stock.html', items=items)

@app.route('/admin/reports')
@admin_required
def admin_reports():
    return render_template('admin/reports.html')

@app.route('/admin/export-orders-csv')
@admin_required
def export_orders_csv():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT o.order_id, o.order_date, u.name as customer_name, o.total_amount, o.discount_amount, o.grand_total, o.status
        FROM orders o
        JOIN users u ON o.user_id = u.user_id
        ORDER BY o.order_date DESC
    """)
    orders = cursor.fetchall()
    cursor.close()
    conn.close()
    
    def generate():
        data = [['Order ID', 'Date', 'Customer', 'Amount', 'Discount', 'Grand Total', 'Status']]
        for order in orders:
            data.append([
                order['order_id'], 
                order['order_date'].strftime('%Y-%m-%d %H:%M') if order['order_date'] else '',
                order['customer_name'], 
                order['total_amount'], 
                order['discount_amount'], 
                order['grand_total'], 
                order['status']
            ])
        
        output = []
        for row in data:
            output.append(','.join(str(cell) for cell in row))
        
        return '\n'.join(output)
    
    return Response(generate(), mimetype='text/csv',
                   headers={"Content-Disposition": "attachment;filename=orders_report.csv"})

@app.route('/admin/sales-data')
@admin_required
def sales_data():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT 
            DATE(order_date) as date,
            COUNT(*) as order_count,
            COALESCE(SUM(grand_total), 0) as total_sales
        FROM orders
        WHERE order_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        GROUP BY DATE(order_date)
        ORDER BY date ASC
    """)
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return jsonify({
        'labels': [d['date'].strftime('%Y-%m-%d') for d in data],
        'orders': [d['order_count'] for d in data],
        'sales': [float(d['total_sales']) for d in data]
    })

# ---------------------- Main Entry Point ----------------------
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)