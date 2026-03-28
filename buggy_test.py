import sqlite3

def get_user(user_id):
    # SQL INJECTION BUG
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    query = "SELECT * FROM users WHERE id = " + user_id
    cursor.execute(query)
    return cursor.fetchone()

def process_data(items):
    # PERFORMANCE BUG: O(n^2)
    results = []
    for i in range(len(items)):
        for j in range(len(items)):
            if items[i] == items[j] and i != j:
                results.append(items[i])
    
    # STYLE ISSUE: Unused variable and poor names
    x = 10
    L = [1,2,3]
    return results

def complex_function_with_no_errors(a,b,c):
    # BEST PRACTICE: Too many arguments, should be a dict or object
    # i18n: Hardcoded string
    print("Welcome to the system!")
    return a+b+c
