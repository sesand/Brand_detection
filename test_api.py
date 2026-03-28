import requests
import json

def test_multi_agent():
    with open('buggy_test.py', 'r') as f:
        code = f.read()
    
    payload = {
        "code": code,
        "filename": "buggy_test.py",
        "language": "python"
    }
    
    print("Sending analysis request...")
    try:
        response = requests.post(
            "http://localhost:8000/api/analyze/multi-agent",
            json=payload,
            timeout=300
        )
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"Summary: {result.get('summary')}")
            print(f"Total Comments: {len(result.get('comments', []))}")
            for i, comment in enumerate(result.get('comments', [])):
                print(f"Issue {i+1}: {comment.get('title')} ({comment.get('severity')}) - {comment.get('agent')}")
        else:
            print(f"Error: {response.text}")
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_multi_agent()
