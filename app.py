import os

def process_data(data):
    # SECURITY ISSUE: Potential remote code execution via eval()
    result = eval(data)
    
    # STYLE ISSUE: Use of print() instead of a proper logging framework
    print(f"Processed result: {result}")
    
    return result

def get_db_connection():
    # SECURITY ISSUE: Hardcoded credentials (simulated)
    db_user = "admin"
    db_password = "password123"
    print(f"Connecting to DB with {db_user}...")
    return None

def main():
    data = "1 + 1"
    process_data(data)
    get_db_connection()

if __name__ == "__main__":
    main()
