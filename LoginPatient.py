import mysql.connector
from datetime import datetime

# ------------------------------
# DB Connection
# ------------------------------
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    passwd="admin123",
    database="nexora_medassist"
)
cursor = conn.cursor()

# ------------------------------
# Create tables if not exists
# ------------------------------
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(255) UNIQUE,
    email VARCHAR(255),
    password VARCHAR(255),
    city VARCHAR(255)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS Login_done_patient (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(255),
    email VARCHAR(255),
    city VARCHAR(255),
    login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

# ------------------------------
# Patient Signup
# ------------------------------
def patient_signup():
    while True:
        print("\n--- Signup ---")
        username = input("Enter Username: ")
        email = input("Enter Email: ")
        password = input("Enter Password: ")
        city = input("Enter City: ")

        try:
            cursor.execute(
                "INSERT INTO users (username, email, password, city) VALUES (%s, %s, %s, %s)",
                (username, email, password, city)
            )
            conn.commit()
            print(f"🎉 Account created successfully for {username}!")

            # Record login in login_done table
            cursor.execute(
                "INSERT INTO Login_done_patient (username, email, city) VALUES (%s, %s, %s)",
                (username, email, city)
            )
            conn.commit()
            break
        except mysql.connector.IntegrityError:
            print("⚠ Username already exists. Try a different one.\n")

# ------------------------------
# Patient Login
# ------------------------------
def patient_login():
    while True:
        print("\n--- Login ---")
        username = input("Enter Username: ")
        password = input("Enter Password: ")

        cursor.execute(
            "SELECT * FROM users WHERE username=%s AND password=%s",
            (username, password)
        )
        result = cursor.fetchone()

        if result:
            print(f"✅ Login successful! Welcome, {username}")

            # Record login in login_done table
            cursor.execute(
                "INSERT INTO Login_done_patient (username, email, city) VALUES (%s, %s, %s)",
                (result[1], result[2], result[4])  # username, email, city
            )
            conn.commit()
            break
        else:
            print("❌ Invalid username or password. Try again.\n")

# ------------------------------
# Main Menu
# ------------------------------
while True:
    print("\n=== Patient System ===")
    print("1. Login")
    print("2. Signup")
    choice = input("Choose an option: ")

    if choice == "1":
        patient_login()
        break
    elif choice == "2":
        patient_signup()
        break
    else:
        print("❌ Invalid option! Try again.")

# Close connection
cursor.close()
conn.close()