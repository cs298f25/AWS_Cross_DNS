#!/usr/bin/env python3
"""
Script to add students from a CSV file to the database and generate bearer tokens.

Usage:
    python add_students.py students.csv

The CSV file should have three columns (no header row):
    lastname, firstname, email

Output:
    Creates a new file <basename>_tokens.csv with the original data plus a token column.
"""

import argparse
import csv
import hashlib
import os
import secrets
import sqlite3
import sys


def generate_username(email):
    """Generate a username from email address (part before @)."""
    # Extract the local part of the email (before @)
    if "@" in email:
        username = email.split("@")[0].lower()
    else:
        # Fallback if no @ found
        username = email.lower()
    # Remove any non-alphanumeric characters (keep dots, dashes, underscores)
    username = "".join(c for c in username if c.isalnum() or c in "._-")
    return username


def generate_token():
    """Generate a secure random token."""
    # Generate a URL-safe token (32 bytes = 43 characters when base64 encoded)
    return secrets.token_urlsafe(32)


def hash_token(token):
    """Hash a token using SHA-256."""
    return hashlib.sha256(token.encode()).hexdigest()


def add_student_to_database(connection, username):
    """Add a student to the database, returning the student ID."""
    # Check if student already exists
    cursor = connection.execute("SELECT id FROM students WHERE username = ?", (username,))
    existing = cursor.fetchone()
    
    if existing:
        return existing[0]
    
    # Insert new student
    cursor = connection.execute("INSERT INTO students (username) VALUES (?)", (username,))
    return cursor.lastrowid


def add_token_to_database(connection, student_id, token_hash):
    """Add a token hash to the database."""
    # Use INSERT OR REPLACE in case token already exists
    connection.execute(
        "INSERT OR REPLACE INTO student_tokens (student_id, token_hash) VALUES (?, ?)",
        (student_id, token_hash),
    )


def process_csv(input_file, database_path):
    """Process the CSV file and add students to the database."""
    if not os.path.exists(input_file):
        print(f"ERROR: File not found: {input_file}", file=sys.stderr)
        sys.exit(1)
    
    # Generate output filename
    base_name = os.path.splitext(input_file)[0]
    output_file = f"{base_name}_tokens.csv"
    
    # Connect to database
    try:
        connection = sqlite3.connect(database_path)
        connection.execute("PRAGMA foreign_keys = ON")
    except sqlite3.Error as e:
        print(f"ERROR: Failed to connect to database: {e}", file=sys.stderr)
        sys.exit(1)
    
    results = []
    
    try:
        with open(input_file, "r", newline="", encoding="utf-8") as csvfile:
            reader = csv.reader(csvfile)
            
            for row_num, row in enumerate(reader, start=1):
                if len(row) < 3:
                    print(f"WARNING: Row {row_num} has fewer than 3 columns, skipping", file=sys.stderr)
                    continue
                
                lastname = row[0].strip()
                firstname = row[1].strip()
                email = row[2].strip()
                
                if not all([lastname, firstname, email]):
                    print(f"WARNING: Row {row_num} has empty fields, skipping", file=sys.stderr)
                    continue
                
                # Generate username from email and token
                username = generate_username(email)
                token = generate_token()
                token_hash = hash_token(token)
                
                try:
                    # Add student to database
                    student_id = add_student_to_database(connection, username)
                    
                    # Add token to database
                    add_token_to_database(connection, student_id, token_hash)
                    
                    # Store result
                    results.append([lastname, firstname, email, token])
                    
                    print(f"Added student: {username} ({firstname} {lastname}, {email})")
                    
                except sqlite3.IntegrityError as e:
                    print(
                        f"WARNING: Row {row_num} - Integrity error (possibly duplicate): {e}",
                        file=sys.stderr,
                    )
                    continue
                except sqlite3.Error as e:
                    print(f"ERROR: Row {row_num} - Database error: {e}", file=sys.stderr)
                    continue
        
        # Commit all changes
        connection.commit()
        
        # Write output CSV
        with open(output_file, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.writer(csvfile)
            for row in results:
                writer.writerow(row)
        
        print(f"\nSuccessfully processed {len(results)} students")
        print(f"Output file: {output_file}")
        
    except Exception as e:
        connection.rollback()
        print(f"ERROR: Failed to process file: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(
        description="Add students from CSV file to database and generate bearer tokens"
    )
    parser.add_argument(
        "csv_file",
        help="CSV file with columns: lastname, firstname, email (no header row)",
    )
    parser.add_argument(
        "--database",
        default="database/dns.db",
        help="Path to SQLite database file (default: database/dns.db)",
    )
    
    args = parser.parse_args()
    
    process_csv(args.csv_file, args.database)


if __name__ == "__main__":
    main()

