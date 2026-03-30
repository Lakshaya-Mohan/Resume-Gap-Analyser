import json
import os

def generate_data():
    resumes = [
        "Experienced Python Developer with expertise in Flask, Django, and PostgreSQL. Skilled in building RESTful APIs and microservices. Strong background in data analysis using Pandas and NumPy.",
        "Frontend Engineer proficient in React, TypeScript, and modern CSS frameworks. Developed responsive web applications with Redux state management. Passionate about UI/UX design and performance optimization.",
        "Data Scientist with 3+ years of experience in Machine Learning and Deep Learning. Expert in TensorFlow, PyTorch, and Scikit-learn. Proven track record of delivering predictive models and insights.",
        "Mobile App Developer specialized in Flutter and Dart. Published multiple apps on Play Store and App Store. Familiar with Firebase, State Management (Provider, Bloc), and clean architecture.",
        "DevOps Engineer with a focus on AWS automation and CI/CD pipelines. Proficient in Docker, Kubernetes, and Terraform. Committed to improving system reliability and deployment efficiency."
    ]
    
    jds = [
        "Looking for a Senior Python Engineer to design and implement scalable backend systems. Must be proficient in Flask/Django and SQL. Experience with cloud platforms (AWS/Azure) is a plus.",
        "Hiring a Frontend Developer to build interactive user interfaces using React.js. Should have strong JavaScript skills and experience with responsive design.",
        "Seeking a Data Scientist to join our AI team. The ideal candidate has experience with neural networks and large-scale data processing. Mastery of Python and ML libraries is required.",
        "We are looking for a Flutter Developer to create cross-platform mobile applications. Must be comfortable with Dart and integrating REST APIs.",
        "Requirements for DevOps Role: Strong knowledge of Linux, Docker, and Kubernetes. Experience in setting up automated deployment pipelines and cloud infrastructure management."
    ]
    
    # Matching data
    matching_data = []
    for i in range(len(resumes)):
        # Positive match
        matching_data.append({"text1": resumes[i], "text2": jds[i], "label": 1.0})
        # Negative match (mismatch)
        mismatch_jd = jds[(i + 1) % len(jds)]
        matching_data.append({"text1": resumes[i], "text2": mismatch_jd, "label": 0.0})
        
    # Generation data
    generation_data = []
    for res in resumes:
        generation_data.append({
            "prompt": f"Generate a technical interview question for a candidate with the following experience: {res}",
            "completion": "Can you explain how you would handle complex state transitions in your most recent project, and what trade-offs you considered?"
        })

    with open("dummy_matching_data.json", "w") as f:
        json.dump(matching_data, f, indent=2)
        
    with open("dummy_generation_data.json", "w") as f:
        json.dump(generation_data, f, indent=2)
        
    print("Dummy datasets generated: dummy_matching_data.json, dummy_generation_data.json")

if __name__ == "__main__":
    generate_data()
