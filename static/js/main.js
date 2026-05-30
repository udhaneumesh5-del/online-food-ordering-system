/* ========================================
   ONLINE FOOD ORDERING SYSTEM - MAIN JAVASCRIPT
   ======================================== */

// ========================================
// CART FUNCTIONS
// ========================================

// Add item to cart
function addToCart(itemId) {
    fetch('/api/add-to-cart', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ item_id: itemId, quantity: 1 })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification(data.message, 'success');
            updateCartCount();
        } else if (data.redirect) {
            window.location.href = '/login';
        } else {
            showNotification(data.message || 'Error adding to cart', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('Something went wrong', 'error');
    });
}

// Update cart quantity
function updateCartQuantity(cartId, quantity) {
    if (quantity < 1) {
        if (confirm('Remove this item from cart?')) {
            removeFromCart(cartId);
        }
        return;
    }
    
    fetch('/api/update-cart', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ cart_id: cartId, quantity: quantity })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            location.reload();
        }
    })
    .catch(error => console.error('Error:', error));
}

// Remove item from cart
function removeFromCart(cartId) {
    if (!confirm('Remove this item from cart?')) return;
    
    fetch('/api/remove-from-cart', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ cart_id: cartId })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            location.reload();
        }
    })
    .catch(error => console.error('Error:', error));
}

// Update cart count in navbar
function updateCartCount() {
    fetch('/api/cart-count')
        .then(response => response.json())
        .then(data => {
            const cartCount = document.querySelector('.cart-count');
            if (cartCount) {
                const count = data.count || 0;
                cartCount.textContent = count > 0 ? count : '';
            }
        })
        .catch(() => {});
}

// ========================================
// ORDER FUNCTIONS
// ========================================

// Place order
function placeOrder() {
    const address = document.getElementById('address')?.value;
    const phone = document.getElementById('phone')?.value;
    const paymentMethod = document.querySelector('input[name="payment_method"]:checked')?.value;
    const couponCode = document.getElementById('coupon-code')?.value;
    
    if (!address || !phone) {
        showNotification('Please fill all fields', 'error');
        return;
    }
    
    showLoading(true);
    
    fetch('/api/place-order', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            address: address,
            phone: phone,
            payment_method: paymentMethod || 'cash',
            coupon_code: couponCode || null
        })
    })
    .then(response => response.json())
    .then(data => {
        showLoading(false);
        if (data.success) {
            window.location.href = `/order-confirmation/${data.order_id}`;
        } else {
            showNotification(data.message || 'Error placing order', 'error');
        }
    })
    .catch(error => {
        showLoading(false);
        console.error('Error:', error);
        showNotification('Something went wrong', 'error');
    });
}

// Track order
function trackOrder() {
    const orderId = document.getElementById('track-order-id')?.value;
    if (!orderId) {
        showNotification('Please enter Order ID', 'error');
        return;
    }
    
    showLoading(true);
    
    fetch(`/api/track-order/${orderId}`)
        .then(response => response.json())
        .then(data => {
            showLoading(false);
            if (data.success) {
                displayTrackingResult(data);
            } else {
                showNotification('Order not found', 'error');
            }
        })
        .catch(error => {
            showLoading(false);
            console.error('Error:', error);
            showNotification('Something went wrong', 'error');
        });
}

// Display tracking result
function displayTrackingResult(order) {
    const resultDiv = document.getElementById('tracking-result');
    if (!resultDiv) return;
    
    resultDiv.style.display = 'block';
    document.getElementById('order-status').textContent = order.status;
    document.getElementById('order-date').textContent = order.order_date;
    document.getElementById('order-total').textContent = order.total_amount;
    document.getElementById('order-address').textContent = order.delivery_address;
    
    // Update timeline
    const statusOrder = ['pending', 'confirmed', 'preparing', 'out_for_delivery', 'delivered'];
    const currentIndex = statusOrder.indexOf(order.status);
    
    document.querySelectorAll('.timeline-step').forEach((step, index) => {
        const circle = step.querySelector('.step-circle');
        if (index < currentIndex) {
            step.classList.add('completed');
            step.classList.remove('active');
        } else if (index === currentIndex) {
            step.classList.add('active');
            step.classList.remove('completed');
        } else {
            step.classList.remove('completed', 'active');
        }
    });
}

// ========================================
// COUPON FUNCTIONS
// ========================================

// Apply coupon
function applyCoupon() {
    const code = document.getElementById('coupon-code')?.value;
    const total = parseFloat(document.getElementById('order-total')?.value || 0);
    
    if (!code) {
        showNotification('Please enter coupon code', 'error');
        return;
    }
    
    showLoading(true);
    
    fetch('/api/apply-coupon', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ coupon_code: code, total: total })
    })
    .then(response => response.json())
    .then(data => {
        showLoading(false);
        if (data.success) {
            document.getElementById('coupon-message').innerHTML = 
                `<span class="alert-success" style="display: inline-block; padding: 8px 15px; border-radius: 5px;">✓ Coupon applied! You saved ₹${data.discount}</span>`;
            document.getElementById('discount-amount').value = data.discount;
            document.getElementById('final-total').textContent = (total - data.discount).toFixed(2);
        } else {
            document.getElementById('coupon-message').innerHTML = 
                `<span class="alert-danger" style="display: inline-block; padding: 8px 15px; border-radius: 5px;">${data.message}</span>`;
        }
    })
    .catch(error => {
        showLoading(false);
        console.error('Error:', error);
    });
}

// ========================================
// ADMIN FUNCTIONS
// ========================================

// Update order status (Admin)
function updateOrderStatus(orderId, status) {
    if (!confirm(`Change order #${orderId} status to "${status}"?`)) return;
    
    fetch('/admin/update-order-status', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ order_id: orderId, status: status })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Order status updated!', 'success');
            setTimeout(() => location.reload(), 1000);
        } else {
            showNotification('Error updating status', 'error');
        }
    })
    .catch(error => console.error('Error:', error));
}

// Delete menu item (Admin)
function deleteItem(itemId) {
    if (!confirm('Are you sure you want to delete this item permanently?')) return;
    
    fetch(`/admin/delete-item/${itemId}`, {
        method: 'POST'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Item deleted!', 'success');
            setTimeout(() => location.reload(), 1000);
        } else {
            showNotification('Error deleting item', 'error');
        }
    })
    .catch(error => console.error('Error:', error));
}

// Update stock quantity (Admin)
function updateStock(itemId, stock) {
    if (stock < 0) {
        showNotification('Stock cannot be negative', 'error');
        return;
    }
    
    fetch('/admin/update-stock', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ item_id: itemId, stock_quantity: stock })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Stock updated!', 'success');
        } else {
            showNotification('Error updating stock', 'error');
        }
    })
    .catch(error => console.error('Error:', error));
}

// Block user (Admin)
function blockUser(userId) {
    if (!confirm('Block this user? They will not be able to login or place orders.')) return;
    
    fetch(`/admin/block-user/${userId}`, { method: 'POST' })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showNotification('User blocked!', 'success');
                setTimeout(() => location.reload(), 1000);
            } else {
                showNotification('Error blocking user', 'error');
            }
        })
        .catch(error => console.error('Error:', error));
}

// Unblock user (Admin)
function unblockUser(userId) {
    fetch(`/admin/unblock-user/${userId}`, { method: 'POST' })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showNotification('User unblocked!', 'success');
                setTimeout(() => location.reload(), 1000);
            } else {
                showNotification('Error unblocking user', 'error');
            }
        })
        .catch(error => console.error('Error:', error));
}

// Delete user (Admin)
function deleteUser(userId) {
    if (!confirm('Delete this user permanently? This action cannot be undone.')) return;
    
    fetch(`/admin/delete-user/${userId}`, { method: 'POST' })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showNotification('User deleted!', 'success');
                setTimeout(() => location.reload(), 1000);
            } else {
                showNotification('Error deleting user', 'error');
            }
        })
        .catch(error => console.error('Error:', error));
}

// Delete coupon (Admin)
function deleteCoupon(couponId) {
    if (!confirm('Delete this coupon?')) return;
    
    fetch(`/admin/delete-coupon/${couponId}`, { method: 'POST' })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showNotification('Coupon deleted!', 'success');
                setTimeout(() => location.reload(), 1000);
            } else {
                showNotification('Error deleting coupon', 'error');
            }
        })
        .catch(error => console.error('Error:', error));
}

// ========================================
// UI HELPER FUNCTIONS
// ========================================

// Show notification
function showNotification(message, type = 'success') {
    // Remove existing notification
    const existing = document.querySelector('.notification');
    if (existing) existing.remove();
    
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.innerHTML = `
        <div style="display: flex; align-items: center; gap: 10px;">
            <span>${type === 'success' ? '✓' : '✗'}</span>
            <span>${message}</span>
        </div>
    `;
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Show/hide loading spinner
function showLoading(show) {
    let spinner = document.getElementById('loading-spinner');
    
    if (show) {
        if (!spinner) {
            spinner = document.createElement('div');
            spinner.id = 'loading-spinner';
            spinner.className = 'spinner-overlay';
            spinner.innerHTML = '<div class="spinner"></div>';
            document.body.appendChild(spinner);
        }
        spinner.style.display = 'flex';
    } else {
        if (spinner) {
            spinner.style.display = 'none';
        }
    }
}

// Add CSS for spinner overlay
const spinnerStyle = document.createElement('style');
spinnerStyle.textContent = `
    .spinner-overlay {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(0,0,0,0.5);
        display: none;
        justify-content: center;
        align-items: center;
        z-index: 9999;
    }
    .spinner {
        border: 4px solid #f3f3f3;
        border-top: 4px solid #ff6b35;
        border-radius: 50%;
        width: 50px;
        height: 50px;
        animation: spin 1s linear infinite;
        background: white;
    }
    @keyframes spin {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    @keyframes slideOut {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(100%); opacity: 0; }
    }
`;
document.head.appendChild(spinnerStyle);

// Form validation helper
function validateForm(formId) {
    const form = document.getElementById(formId);
    if (!form) return true;
    
    const inputs = form.querySelectorAll('input[required], textarea[required], select[required]');
    let isValid = true;
    
    inputs.forEach(input => {
        if (!input.value.trim()) {
            input.style.borderColor = '#dc3545';
            isValid = false;
        } else {
            input.style.borderColor = '#ddd';
        }
    });
    
    if (!isValid) {
        showNotification('Please fill all required fields', 'error');
    }
    
    return isValid;
}

// Format currency
function formatCurrency(amount) {
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        minimumFractionDigits: 0
    }).format(amount);
}

// Debounce function for search inputs
function debounce(func, delay) {
    let timeout;
    return function(...args) {
        clearTimeout(timeout);
        timeout = setTimeout(() => func.apply(this, args), delay);
    };
}

// Search/filter menu items
function filterMenu() {
    const searchTerm = document.getElementById('menu-search')?.value.toLowerCase() || '';
    const categoryFilter = document.getElementById('category-filter')?.value;
    
    document.querySelectorAll('.menu-card').forEach(card => {
        const name = card.querySelector('h3')?.textContent.toLowerCase() || '';
        const category = card.dataset.category || '';
        
        const matchesSearch = name.includes(searchTerm);
        const matchesCategory = !categoryFilter || category === categoryFilter;
        
        card.style.display = (matchesSearch && matchesCategory) ? 'block' : 'none';
    });
}

// ========================================
// INITIALIZATION
// ========================================

// Load cart count on page load
document.addEventListener('DOMContentLoaded', () => {
    updateCartCount();
    
    // Add search debounce if search input exists
    const searchInput = document.getElementById('menu-search');
    if (searchInput) {
        searchInput.addEventListener('input', debounce(filterMenu, 300));
    }
    
    // Add category filter listener
    const categoryFilter = document.getElementById('category-filter');
    if (categoryFilter) {
        categoryFilter.addEventListener('change', filterMenu);
    }
});

// ========================================
// EXPORT FUNCTIONS FOR GLOBAL USE
// ========================================

window.addToCart = addToCart;
window.updateCartQuantity = updateCartQuantity;
window.removeFromCart = removeFromCart;
window.placeOrder = placeOrder;
window.trackOrder = trackOrder;
window.applyCoupon = applyCoupon;
window.updateOrderStatus = updateOrderStatus;
window.deleteItem = deleteItem;
window.updateStock = updateStock;
window.blockUser = blockUser;
window.unblockUser = unblockUser;
window.deleteUser = deleteUser;
window.deleteCoupon = deleteCoupon;
window.showNotification = showNotification;