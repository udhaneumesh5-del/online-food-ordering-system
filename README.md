# 🍕 FoodieHub - Online Food Ordering System

## How to Run (Step by Step)

### 1. Prerequisites
- Python 3.10+ installed
- MySQL 8.0+ installed

### 2. Create Virtual Environment & Activate
```bash
python -m venv venv
venv\Scripts\activate      # Windows
source venv/bin/activate   # Mac/Linux
3. Install Dependencies
bash
pip install flask mysql-connector-python python-dotenv
4. Create Database
bash
mysql -u root -p
CREATE DATABASE food_ordering;
USE food_ordering;
SOURCE database/schema.sql;
EXIT;
5. Update Database Password in app.py
python
password='1234'  # तुमचा MySQL पासवर्ड येथे बदला
6. Run Application
bash
python app.py
7. Open Browser
text
http://localhost:5000
8. Login Credentials
Role	Email	Password
Admin	admin@example.com	admin123
Customer	rajesh@example.com	password123
Project Run होईल