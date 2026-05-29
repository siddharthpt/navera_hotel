from werkzeug.security import generate_password_hash

import mysql.connector

from config import Config
from db import execute, execute_many, fetch_all


SCHEMA = [
    """
    CREATE TABLE IF NOT EXISTS admins (
        id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(80) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS rooms (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(120) NOT NULL,
        slug VARCHAR(140) NOT NULL UNIQUE,
        short_description VARCHAR(255) NOT NULL,
        description TEXT NOT NULL,
        price DECIMAL(10,2) NOT NULL,
        capacity INT NOT NULL DEFAULT 1,
        size_sqft INT NOT NULL DEFAULT 250,
        amenities TEXT NOT NULL,
        image_url VARCHAR(500) NOT NULL,
        is_featured BOOLEAN DEFAULT FALSE,
        is_available BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS bookings (
        id INT AUTO_INCREMENT PRIMARY KEY,
        guest_name VARCHAR(140) NOT NULL,
        email VARCHAR(180) NOT NULL,
        phone VARCHAR(40) NOT NULL,
        room_id INT NULL,
        location VARCHAR(120) NOT NULL,
        arrival DATE NOT NULL,
        departure DATE NOT NULL,
        rooms_count INT NOT NULL DEFAULT 1,
        guests_count INT NOT NULL DEFAULT 1,
        promo_code VARCHAR(80),
        special_request TEXT,
        payment_status ENUM('unpaid','paid','failed','refunded') NOT NULL DEFAULT 'unpaid',
        payment_id VARCHAR(180),
        status ENUM('pending','approved','rejected','cancelled') DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE SET NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS enquiries (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(140) NOT NULL,
        email VARCHAR(180) NOT NULL,
        phone VARCHAR(40),
        subject VARCHAR(180) NOT NULL,
        message TEXT NOT NULL,
        is_read BOOLEAN DEFAULT FALSE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS cms_sections (
        id INT AUTO_INCREMENT PRIMARY KEY,
        section_key VARCHAR(80) NOT NULL UNIQUE,
        title VARCHAR(180) NOT NULL,
        body TEXT NOT NULL,
        image_url VARCHAR(500),
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS gallery_images (
        id INT AUTO_INCREMENT PRIMARY KEY,
        title VARCHAR(160) NOT NULL,
        image_url VARCHAR(500) NOT NULL,
        sort_order INT DEFAULT 0,
        is_active BOOLEAN DEFAULT TRUE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS offers (
        id INT AUTO_INCREMENT PRIMARY KEY,
        title VARCHAR(160) NOT NULL,
        description TEXT NOT NULL,
        badge VARCHAR(80),
        is_active BOOLEAN DEFAULT TRUE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS amenities (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(120) NOT NULL,
        description VARCHAR(255) NOT NULL,
        icon VARCHAR(40) DEFAULT '+',
        is_active BOOLEAN DEFAULT TRUE
    )
    """,
]


ROOMS = [
    ("Standard Room", "standard-room", "A calm private room for elegant everyday stays.", "Designed for solo travelers and couples, with a plush bed, writing desk, rain shower, and peaceful resort-inspired comfort.", 11494, 2, 260, "Wi-Fi, Work desk, Rain shower, Tea station, Smart TV", "", True, True),
    ("Deluxe Room", "deluxe-room", "Warm comfort with extra living space.", "A refined king room with lounge seating, premium linens, blackout curtains, and a spacious bath.", 15000, 2, 360, "King bed, Lounge chair, Wi-Fi, Minibar, City view", "", True, True),
    ("Executive Room", "executive-room", "A polished room for work and rest.", "Includes a larger workstation, espresso setup, late checkout priority, and elevated bath amenities.", 8200, 2, 420, "Executive desk, Espresso, Wi-Fi, Bathrobe, Priority service", "", True, True),
    ("Suite", "suite", "A generous suite with separate lounge.", "A signature suite with bedroom, living area, dining corner, deep soaking tub, and personalized arrival setup.", 22000, 3, 720, "Separate lounge, Dining area, Tub, Butler support, Premium minibar", "", True, True),
    ("Family Room", "family-room", "Space for shared stays and easy mornings.", "A flexible family room with two beds, storage, a sofa nook, child-friendly amenities, and quiet flooring.", 9600, 4, 520, "Two beds, Sofa nook, Wi-Fi, Family amenities, Extra storage", "", False, True),
]


CMS = [
    ("hero", "NAVERA HOTELS", "A refined city stay with warm service.", ""),
    ("about", "Stay Close To Everything, Rest Far From Ordinary", "NAVERA HOTELS blends calm interiors, attentive service, and thoughtful amenities for business trips, family holidays, and weekend escapes.", ""),
    ("dining", "Dining And Wellness", "Begin with a generous breakfast, return for seasonal dining, and slow down with spa-inspired wellness spaces.", ""),
    ("contact", "Visit NAVERA HOTELS", "MG Road, Chennai 600001 | +91 98765 43210 | reservations@naverahotels.com", None),
    ("footer", "NAVERA HOTELS", "Luxury rooms, thoughtful service, and memorable stays.", None),
]


GALLERY = []


OFFERS = [
    ("Weekend Retreat", "Save 18% on Friday to Sunday stays with breakfast included.", "18% OFF", True),
    ("Long Stay Comfort", "Stay five nights or more and receive airport pickup plus laundry credit.", "5+ NIGHTS", True),
    ("Suite Celebration", "Suite guests receive a curated arrival setup and late checkout.", "SUITE", True),
]


AMENITIES = [
    ("High Speed Wi-Fi", "Fast secure internet across rooms and public areas.", "wifi", True),
    ("All-Day Dining", "Breakfast, regional plates, and late evening room service.", "dining", True),
    ("Wellness Spa", "Restorative treatments and calm therapy rooms.", "spa", True),
    ("Airport Transfers", "Pre-arranged pickup and drop support.", "car", True),
    ("Business Desk", "Meeting support and productive work corners.", "work", True),
    ("Concierge", "Local recommendations, reservations, and travel help.", "bell", True),
]


def table_empty(table):
    from db import fetch_one

    row = fetch_one(f"SELECT COUNT(*) AS total FROM {table}")
    return row["total"] == 0


def main():
    server_config = Config.MYSQL.copy()
    database_name = server_config.pop("database")
    connection = mysql.connector.connect(**server_config)
    cursor = connection.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{database_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    connection.commit()
    cursor.close()
    connection.close()

    for statement in SCHEMA:
        execute(statement)

    existing_columns = {
        row["Field"] for row in fetch_all("SHOW COLUMNS FROM bookings")
    }
    if "payment_status" not in existing_columns:
        execute(
            "ALTER TABLE bookings ADD COLUMN payment_status ENUM('unpaid','paid','failed','refunded') NOT NULL DEFAULT 'unpaid' AFTER special_request"
        )
    if "payment_id" not in existing_columns:
        execute("ALTER TABLE bookings ADD COLUMN payment_id VARCHAR(180) AFTER payment_status")

    if table_empty("admins"):
        execute(
            "INSERT INTO admins (username, password_hash) VALUES (%s, %s)",
            ("admin", generate_password_hash("admin123")),
        )

    if table_empty("rooms"):
        execute_many(
            """
            INSERT INTO rooms
            (name, slug, short_description, description, price, capacity, size_sqft, amenities, image_url, is_featured, is_available)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            ROOMS,
        )

    if table_empty("cms_sections"):
        execute_many(
            "INSERT INTO cms_sections (section_key, title, body, image_url) VALUES (%s,%s,%s,%s)",
            CMS,
        )

    if table_empty("gallery_images"):
        execute_many(
            "INSERT INTO gallery_images (title, image_url, sort_order, is_active) VALUES (%s,%s,%s,%s)",
            GALLERY,
        )

    if table_empty("offers"):
        execute_many(
            "INSERT INTO offers (title, description, badge, is_active) VALUES (%s,%s,%s,%s)",
            OFFERS,
        )

    if table_empty("amenities"):
        execute_many(
            "INSERT INTO amenities (name, description, icon, is_active) VALUES (%s,%s,%s,%s)",
            AMENITIES,
        )

    print("NAVERA HOTELS database initialized.")


if __name__ == "__main__":
    main()
