import requests
import time
import json

def test_matching_speed():
    url = "http://127.0.0.1:5000/match"
    payload = {
        "job_description": "We are looking for a Python Developer with experience in Flask, SQL, and Machine Learning. Knowledge of React is a plus.",
        "resumes": [
            "John Doe. Python Developer with 5 years of experience in Flask and PostgreSQL. Worked on several ML projects using scikit-learn.",
            "Jane Smith. Senior UI/UX Designer. Expert in Figma and Adobe XD. Looking for creative roles.",
            "Bob Wilson. Fullstack Engineer. Proficient in Javascript, React, Node.js and MongoDB. 3 years exp.",
            "Alice Brown. Data Scientist. Specialized in Python, TensorFlow and Big Data. PhD in CS.",
            "Charlie Davis. Recent graduate with a degree in Computer Science. Basic knowledge of Python and Java."
        ]
    }
    
    print("Sending request to server for 5 resumes...")
    start_time = time.time()
    try:
        response = requests.post(url, json=payload, timeout=60)
        end_time = time.time()
        
        if response.status_code == 200:
            data = response.json()
            print(f"Success! Response received in {end_time - start_time:.2f} seconds.")
            print(f"Results returned for {len(data['results'])} resumes.")
            # Verify if top results have more details than bottom ones
            top_result = data['results'][0]
            last_result = data['results'][-1]
            print(f"Top Result Score: {top_result['score']}")
            print(f"Top Result Match Points: {len(top_result.get('matched_points', []))}")
        else:
            print(f"Error: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_matching_speed()
