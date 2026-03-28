def calculate_total(items):
    total = 0
    for item in items:
        total = total + item['price']
    return total

def get_user_by_id(user_id):
    query = "SELECT * FROM users WHERE id = " + str(user_id)
    return db.execute(query)

def process_data(data):
    result = []
    for i in range(len(data)):
        result.append(data[i] * 2)
    return result
