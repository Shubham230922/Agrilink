#!/usr/bin/env python3
"""
Migration script to add new registration fields to the existing database.
Adds: Aadhar, Role to Users table; State, District, Village to Farmers table.
"""

import sqlite3
import os

DB_PATH = 'database.db'

def migrate():
    if not os.path.exists(DB_PATH):
        print(f"❌ Database file '{DB_PATH}' not found!")
        return
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        print("🔄 Starting migration...")
        
        # Check and add columns to Users table
        cursor.execute("PRAGMA table_info(Users)")
        users_columns = {row[1] for row in cursor.fetchall()}
        
        if 'Aadhar' not in users_columns:
            print("  ➕ Adding Aadhar column to Users...")
            cursor.execute("ALTER TABLE Users ADD COLUMN Aadhar TEXT DEFAULT ''")
        
        if 'Role' not in users_columns:
            print("  ➕ Adding Role column to Users...")
            cursor.execute("ALTER TABLE Users ADD COLUMN Role TEXT DEFAULT 'Farmer' CHECK(Role IN ('Farmer', 'Buyer', 'Admin'))")
        
        # Check and add columns to Farmers table
        cursor.execute("PRAGMA table_info(Farmers)")
        farmers_columns = {row[1] for row in cursor.fetchall()}
        
        if 'State' not in farmers_columns:
            print("  ➕ Adding State column to Farmers...")
            cursor.execute("ALTER TABLE Farmers ADD COLUMN State TEXT DEFAULT ''")
        
        if 'District' not in farmers_columns:
            print("  ➕ Adding District column to Farmers...")
            cursor.execute("ALTER TABLE Farmers ADD COLUMN District TEXT DEFAULT ''")
        
        if 'Village' not in farmers_columns:
            print("  ➕ Adding Village column to Farmers...")
            cursor.execute("ALTER TABLE Farmers ADD COLUMN Village TEXT DEFAULT ''")
        
        conn.commit()
        
        # Verify
        cursor.execute("PRAGMA table_info(Users)")
        users_cols = [row[1] for row in cursor.fetchall()]
        cursor.execute("PRAGMA table_info(Farmers)")
        farmers_cols = [row[1] for row in cursor.fetchall()]
        
        print("\n✅ Migration completed successfully!")
        print(f"  Users columns: {users_cols}")
        print(f"  Farmers columns: {farmers_cols}")
        
        conn.close()
    
    except sqlite3.OperationalError as e:
        print(f"❌ Error: {e}")
        print("  Column may already exist. No action needed.")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

if __name__ == '__main__':
    migrate()
