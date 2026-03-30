from flask import Flask, request, jsonify
from flask_cors import CORS
from sentence_transformers import SentenceTransformer, util
from transformers import pipeline
import torch
import re
import random
import os
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables
load_dotenv()

# Configure Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    gemini_model = genai.GenerativeModel('gemini-1.5-flash')
else:
    print("Warning: GEMINI_API_KEY not found in .env file. AI-driven skill analysis will be disabled.")
    gemini_model = None

app = Flask(__name__)
CORS(app)  # Enable CORS for Flutter web/mobile compatibility

# Load Models
print("Loading Models (SentenceTransformer + QG Pipeline)...")
model = SentenceTransformer('all-MiniLM-L6-v2')

try:
    # Simpler, more stable local model for fallback question generation
    qg_pipe = pipeline("text2text-generation", model="valhalla/t5-small-qg-hl")
except Exception as e:
    print(f"Warning: Could not load local QG model: {e}")
    qg_pipe = None

print("Models loaded successfully.")

# Technical Keyword Dictionary (Extensive for "perfect" detection)
TECH_KEYWORDS = {
    'python', 'java', 'sql', 'javascript', 'cloud', 'aws', 'azure',
    'machine learning', 'ai', 'devops', 'engineer', 'architect', 'managed',
    'react', 'angular', 'vue', 'nodejs', 'docker', 'kubernetes', 'flutter', 'dart', 'swift', 'kotlin',
    'c++', 'c#', 'go', 'rust', 'ruby', 'backend', 'frontend', 'fullstack', 'api', 'rest', 'graphql',
    'mongodb', 'postgresql', 'mysql', 'redis', 'cassandra', 'spark', 'hadoop', 'tensorflow', 'pytorch',
    'scikit-learn', 'pandas', 'numpy', 'git', 'ci/cd', 'linux', 'cybersecurity', 'agile', 'scrum',
    'curriculum', 'litigation', 'pedagogy', 'litigation', 'legal research', 'case management', 'nursing',
    'patient care', 'salesforce', 'crm', 'tableau', 'powerbi'
}

# Field Prediction Dictionary
FIELD_KEYWORDS = {
    'Data Science': ['tensorflow', 'keras', 'pytorch', 'machine learning', 'deep learning', 'flask', 'streamlit', 'pandas', 'numpy', 'scikit-learn', 'data visualization', 'sql'],
    'Web Development': ['react', 'django', 'nodejs', 'react js', 'php', 'laravel', 'magento', 'wordpress', 'javascript', 'angular', 'c#', 'flask', 'html', 'css', 'typescript'],
    'Android Development': ['android', 'flutter', 'kotlin', 'xml', 'java', 'kivy', 'sqlite', 'mobile'],
    'IOS Development': ['ios', 'swift', 'cocoa', 'xcode', 'objective-c', 'mobile'],
    'UI-UX Development': ['ux', 'adobe xd', 'figma', 'zeplin', 'balsamiq', 'ui', 'prototyping', 'wireframes', 'photoshop', 'illustrator']
}

# Skill-specific Course & YouTube Map (Extended for specific gap bridging)
SKILL_RESOURCES = {
    'python': {
        "course": {"name": "Python for Everybody", "url": "https://www.coursera.org/specializations/python"},
        "youtube": {"title": "Python Full Course for Beginners", "url": "https://www.youtube.com/watch?v=rfscVS0vtbw"}
    },
    'java': {
        "course": {"name": "Java Programming Fundamentals", "url": "https://www.coursera.org/specializations/java-programming"},
        "youtube": {"title": "Java Full Course 2024", "url": "https://www.youtube.com/watch?v=A74ToW829Re"}
    },
    'sql': {
        "course": {"name": "SQL for Data Science", "url": "https://www.coursera.org/learn/sql-for-data-science"},
        "youtube": {"title": "SQL Tutorial for Beginners", "url": "https://www.youtube.com/watch?v=HXV3zeQKqGY"}
    },
    'javascript': {
        "course": {"name": "Modern JavaScript (Udemy)", "url": "https://www.udemy.com/course/modern-javascript-from-the-beginning/"},
        "youtube": {"title": "JavaScript Full Course", "url": "https://www.youtube.com/watch?v=PkZNo7MFNFg"}
    },
    'react': {
        "course": {"name": "React - The Complete Guide", "url": "https://www.udemy.com/course/react-the-complete-guide-incl-redux/"},
        "youtube": {"title": "React.js Full Course 2024", "url": "https://www.youtube.com/watch?v=bMknfKXIFA8"}
    },
    'flutter': {
        "course": {"name": "Complete Flutter Bootcamp", "url": "https://www.udemy.com/course/flutter-bootcamp-with-dart/"},
        "youtube": {"title": "Flutter Full Course 2024", "url": "https://www.youtube.com/watch?v=VPvVD8t02U8"}
    },
    'machine learning': {
        "course": {"name": "Machine Learning Specialization", "url": "https://www.coursera.org/specializations/machine-learning-introduction"},
        "youtube": {"title": "ML for Beginners (Synced)", "url": "https://www.youtube.com/watch?v=GwIo3gDZCVQ"}
    },
    'aws': {
        "course": {"name": "AWS Certified Practitioner", "url": "https://www.aws.training/learningobject/curriculum?id=27076"},
        "youtube": {"title": "AWS Cloud Practitioner Full Course", "url": "https://www.youtube.com/watch?v=3hLmDS179YE"}
    },
    'docker': {
        "course": {"name": "Docker & Kubernetes Guide", "url": "https://www.udemy.com/course/docker-and-kubernetes-the-complete-guide/"},
        "youtube": {"title": "Docker Tutorial for Beginners", "url": "https://www.youtube.com/watch?v=pg19Z8LL06w"}
    },
    'kubernetes': {
        "course": {"name": "Kubernetes Certification Course", "url": "https://www.udemy.com/course/certified-kubernetes-administrator-with-practice-tests/"},
        "youtube": {"title": "Kubernetes Full Course (10 Hours)", "url": "https://www.youtube.com/watch?v=X48VuDVv0do"}
    },
    'typescript': {
        "course": {"name": "Understanding TypeScript", "url": "https://www.udemy.com/course/understanding-typescript/"},
        "youtube": {"title": "TypeScript Full Course", "url": "https://www.youtube.com/watch?v=gieEQFIfg7I"}
    },
    'nodejs': {
        "course": {"name": "Node.js Developer Course", "url": "https://www.udemy.com/course/the-complete-node-js-developer-course-2/"},
        "youtube": {"title": "Node.js Full Course", "url": "https://www.youtube.com/watch?v=fBNz5xF-Kx4"}
    },
    'mongodb': {
        "course": {"name": "MongoDB - The Complete Guide", "url": "https://www.udemy.com/course/mongodb-the-complete-guide/"},
        "youtube": {"title": "MongoDB Tutorial for Beginners", "url": "https://www.youtube.com/watch?v=oSIv-E60NiU"}
    }
}

# Curated Resources (Courses & Synced YouTube Videos per Domain)
DOMAIN_RESOURCES = {
    'Data Science': {
        'courses': [
            {"name": "Machine Learning by Andrew Ng", "url": "https://www.coursera.org/learn/machine-learning"},
            {"name": "Data Science Specialization", "url": "https://www.coursera.org/specializations/jhu-data-science"},
        ],
        'videos': [
            {"title": "Data Science Full Course 2024", "url": "https://www.youtube.com/watch?v=-ETQ97mXXF0"},
        ]
    },
    'Web Development': {
        'courses': [
            {"name": "The Web Developer Bootcamp", "url": "https://www.udemy.com/course/the-web-developer-bootcamp/"},
            {"name": "Full Stack Open", "url": "https://fullstackopen.com/en/"}
        ],
        'videos': [
            {"title": "Web Development Full Course 2024", "url": "https://www.youtube.com/watch?v=Xn18v29H1K0"},
        ]
    },
    'Android Development': {
        'courses': [{"name": "Android Kotlin Fundamentals", "url": "https://developer.android.com/courses/kotlin-fundamentals/overview"}],
        'videos': [{"title": "Android App Development for Beginners", "url": "https://www.youtube.com/watch?v=fis26HvvDII"}]
    },
    'IOS Development': {
        'courses': [{"name": "iOS & Swift Bootcamp", "url": "https://www.udemy.com/course/ios-13-app-development-bootcamp/"}],
        'videos': [{"title": "iOS Development Guide 2024", "url": "https://www.youtube.com/watch?v=asB-n7HAnEM"}]
    },
    'UI-UX Development': {
        'courses': [{"name": "Google UX Design Professional Certificate", "url": "https://www.coursera.org/professional-certificates/google-ux-design"}],
        'videos': [{"title": "UI vs UX Design Explained", "url": "https://www.youtube.com/watch?v=5CxXuyhZEPw"}]
    },
    'Software Engineering': {
        'courses': [{"name": "Clean Code & Design Patterns", "url": "https://www.udemy.com/course/clean-code/"}],
        'videos': [{"title": "Software Engineering Best Practices", "url": "https://www.youtube.com/watch?v=Xn18v29H1K0"}]
    }
}

def predict_field(text):
    # Use Gemini for a more accurate domain prediction if possible, otherwise fallback
    if gemini_model:
        try:
            prompt = f"Identify the professional domain of this resume in 2-3 words (e.g. 'Software Engineering', 'Education', 'Legal Services', 'Healthcare'). Resume: {text[:2000]}"
            response = gemini_model.generate_content(prompt)
            return response.text.strip()
        except Exception:
            pass

    text_lower = text.lower()
    scores = {}
    for field, keywords in FIELD_KEYWORDS.items():
        hits = sum(1 for k in keywords if k in text_lower)
        scores[field] = hits
    sorted_fields = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    if sorted_fields[0][1] > 0:
        return sorted_fields[0][0]
    return "General Professional"

def score_resume_writing(text):
    text_lower = text.lower()
    sections = {
        "objective": ["objective", "summary", "profile", "about me"],
        "experience": ["experience", "employment", "work history", "career"],
        "projects": ["projects", "technical projects"],
        "skills": ["skills", "technical skills", "tools"],
        "education": ["education", "academic"],
        "achievements": ["achievements", "awards"],
        "hobbies": ["hobbies", "interests"],
        "declaration": ["declaration"]
    }
    score = 0
    found_sections = []
    weights = [20, 20, 20, 15, 10, 5, 5, 5] 
    for i, (name, keywords) in enumerate(sections.items()):
        if any(k in text_lower for k in keywords):
            score += weights[i]
            found_sections.append(name.title())
    return min(score, 100), found_sections

def detect_career_level(text):
    text_len = len(text)
    exp_keywords = ['senior', 'lead', 'manager', 'principal', 'year', 'years', 'led', 'managed']
    hits = sum(1 for k in exp_keywords if k in text.lower())
    if hits > 15 or (hits > 10 and text_len > 8000): return "Experienced"
    if hits > 5 or text_len > 4000: return "Intermediate"
    return "Fresher"

def repair_fragments(text):
    text = re.sub(r'(\w+)-\s*\n\s*(\w+)', r'\1\2', text)
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    repaired_lines = []
    if lines:
        repaired_lines.append(lines[0])
        for i in range(1, len(lines)):
            current = lines[i]
            previous = repaired_lines[-1]
            if current and (current[0].islower() or not previous.strip().endswith(('.', '!', '?', ':'))):
                repaired_lines[-1] = previous + " " + current
            else:
                repaired_lines.append(current)
    return "\n".join(repaired_lines)

def clean_jd(text):
    text = repair_fragments(text)
    sentences = [s.strip() for s in text.split('\n') if len(s.strip()) > 10]
    if not sentences: sentences = [s.strip() for s in text.split('.') if len(s.strip()) > 10]
    noise_keywords = {'global', 'values', 'vision', 'mission', 'culture', 'inclusive', 'benefits', 'perks'}
    cleaned_sentences = []
    for s in sentences:
        s_lower = s.lower()
        # Generalize: any meaningful sentence that isn't just corporate noise
        noise_hits = sum(1 for k in noise_keywords if k in s_lower)
        if len(s) > 20 and noise_hits == 0:
            cleaned_sentences.append(s)
    if len(cleaned_sentences) < 3:
        requirement_prototype = "Responsible for software development and technical implementation using specific frameworks and tools."
        proto_embedding = model.encode(requirement_prototype, convert_to_tensor=True)
        s_embeddings = model.encode(sentences, convert_to_tensor=True)
        scores = util.cos_sim(s_embeddings, proto_embedding).flatten()
        cleaned_sentences = [sentences[i] for i, score in enumerate(scores) if score > 0.2]
    return cleaned_sentences if cleaned_sentences else sentences

def get_youtube_link(skill):
    search_url = f"https://www.youtube.com/results?search_query={skill.replace(' ', '+')}+tutorial+full+course+2024"
    return {"title": f"{skill.title()} Tutorial Guide", "url": search_url}

def generate_ai_question(text):
    if not qg_pipe:
        return None
    try:
        # Instruction-based prompt for SmolLM2
        messages = [
            {"role": "system", "content": "You are a professional hiring manager. Generate one insightful, challenging interview question based on the candidate's specific experience."},
            {"role": "user", "content": f"Based on this project work: '{text}', ask a technical question that tests deep understanding."}
        ]
        
        # Format for SmolLM2
        prompt = qg_pipe.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        
        raw_result = qg_pipe(
            prompt, 
            max_new_tokens=64, 
            do_sample=True, 
            temperature=0.7, 
            top_p=0.9,
            pad_token_id=qg_pipe.tokenizer.eos_token_id
        )
        
        generated_text = raw_result[0]['generated_text']
        # Extract only the assistant's part
        if "<|im_start|>assistant" in generated_text:
            question = generated_text.split("<|im_start|>assistant")[-1].strip().replace("<|im_end|>", "")
            return question
        return generated_text.split("\n")[-1].strip()
    except Exception as e:
        print(f"Generation error: {e}")
        return None

@app.route('/match', methods=['POST'])
def match_resumes():
    print("\n--- Received Match Request ---")
    data = request.json
    job_description = data.get('job_description', '')
    resumes = data.get('resumes', [])
    if not resumes: return jsonify({"error": "Missing resumes"}), 400

    is_jd_less = not job_description or len(job_description.strip()) < 10

    try:
        if is_jd_less:
            jd_points = ["Software engineering", "Technical execution", "Problem solving", "Framework proficiency", "Agile methodologies"]
            cleaned_job_description = "Focus on software engineering, technical projects, and professional skills."
        else:
            jd_points = clean_jd(job_description)
            cleaned_job_description = " ".join(jd_points)

        jd_embedding = model.encode(cleaned_job_description, convert_to_tensor=True)
        resume_embeddings = model.encode(resumes, convert_to_tensor=True)
        cosine_scores = util.cos_sim(jd_embedding, resume_embeddings)[0]
        jd_points_embeddings = model.encode(jd_points, convert_to_tensor=True)
        
        results = []
        for i, overall_score_tensor in enumerate(cosine_scores):
            overall_score = float(overall_score_tensor.item())
            resume_content = resumes[i]
            res_lower = resume_content.lower()
            jd_lower = job_description.lower()
            generated_interview_questions = []
            
            # --- IMPROVED SKILL GAP DETECTION (Keyword Based) ---
            jd_skills = {k for k in TECH_KEYWORDS if k in jd_lower}
            resume_skills = {k for k in TECH_KEYWORDS if k in res_lower}
            missing_keywords = list(jd_skills - resume_skills)

            # --- EXTRACT ALL IDENTIFIED SKILLS WITH AI PROFICIENCY ANALYSIS ---
            # Improved splitting to capture full blocks of text if periods are missing
            resume_sentences_all = [s.strip() for s in re.split(r'[.\n]', resume_content) if len(s.strip()) > 5]
            identified_skills_with_context = []
            
            # Simple keyword extraction still used as a discovery phase
            resume_skills = {k for k in TECH_KEYWORDS if k in res_lower}
            
            # Initialize baseline field and level
            field = predict_field(resume_content)
            level = detect_career_level(resume_content)
            
            # --- UNIFIED AI ANALYSIS LAYER ---
            if gemini_model:
                try:
                    prompt = f"""
                    Analyze this Resume against the Job Description.
                    JD: {job_description[:1000] if job_description else "General professional analysis"}
                    RESUME: {resume_content[:3000]}
                    
                    Return ONLY a JSON object:
                    {{
                      "domain": "Field name",
                      "career_level": "Senior/Mid/Junior",
                      "skills": [{{"skill": "name", "context": "brief evidence"}}],
                      "fit_narrative": "2-3 sentences explain why match/mismatch",
                      "interview_questions": ["Q1", "Q2", "Q3", "Q4", "Q5"]
                    }}
                    """
                    response = gemini_model.generate_content(prompt)
                    print(f"DEBUG: Gemini raw response: {response.text[:200]}...")
                    clean_response = response.text.replace("```json", "").replace("```", "").strip()
                    import json
                    ai_result = json.loads(clean_response)
                    
                    field = ai_result.get('domain', field)
                    level = ai_result.get('career_level', level)
                    # If JD-less, provide a general professional summary
                    if is_jd_less:
                        fit_narrative = ai_result.get('fit_narrative', f"Professional profile in {field}.")
                    else:
                        fit_narrative = ai_result.get('fit_narrative', f"Analysis complete. Matching profile found in {field}.")
                    
                    identified_skills_with_context = ai_result.get('skills', [])
                    generated_interview_questions = ai_result.get('interview_questions', [])
                except Exception as e:
                    print(f"Gemini analysis failed: {e}. Falling back to keyword logic.")
                    fit_narrative = f"Analysis complete. Matching profile found in {field}."
                    # Fallback to simple keyword extraction
                    resume_skills = {k for k in TECH_KEYWORDS if k in res_lower}
                    for skill in resume_skills:
                        context = next((s for s in resume_sentences_all if skill in s.lower()), "")
                        identified_skills_with_context.append({
                            "skill": skill.title() if len(skill) > 2 else skill.upper(),
                            "context": context.strip()
                        })
            else:
                fit_narrative = f"Analysis complete. Matching profile found in {field}."
                # Fallback to simple keyword extraction
                resume_skills = {k for k in TECH_KEYWORDS if k in res_lower}
                for skill in resume_skills:
                    context = next((s for s in resume_sentences_all if skill in s.lower()), "")
                    identified_skills_with_context.append({
                        "skill": skill.title() if len(skill) > 2 else skill.upper(),
                        "context": context.strip()
                    })
            
            fit_narrative = fit_narrative.replace("\"", "'")
            
            identified_skills_with_context.sort(key=lambda x: x['skill'])

            resume_sentences = [s.strip() for s in resume_content.split('.') if len(s.strip()) > 10]
            if not resume_sentences: resume_sentences = [resume_content]
            resume_sentence_embeddings = model.encode(resume_sentences, convert_to_tensor=True)
            point_scores = util.cos_sim(jd_points_embeddings, resume_sentence_embeddings)
            
            semantic_gaps = []
            matched_with_evidence = []
            
            for j, jd_point in enumerate(jd_points):
                best_match_idx = torch.argmax(point_scores[j])
                best_match_score = point_scores[j][best_match_idx].item()
                if best_match_score < 0.40:
                    semantic_gaps.append(jd_point)
                elif best_match_score > 0.60:
                    matched_with_evidence.append({
                        "point": jd_point[:100],
                        "evidence": resume_sentences[best_match_idx],
                        "score": best_match_score
                    })

            matched_with_evidence.sort(key=lambda x: x['score'], reverse=True)

            # Refine Missing Points for Display (Prioritize missing keywords)
            display_gaps = [s.title() if len(s) > 2 else s.upper() for s in missing_keywords]
            if not display_gaps:
                for p in semantic_gaps[:5]:
                    found = [k for k in TECH_KEYWORDS if k in p.lower()]
                    if found: display_gaps.extend([f.title() for f in found])
                    else: display_gaps.append(p[:40] + "...")
            display_gaps = list(dict.fromkeys(display_gaps))[:8]

            # Map Missing Skills to resources (Courses & YouTube)
            missing_skills_resources = []
            for skill_name in display_gaps:
                search_key = skill_name.lower()
                resource_item = {"skill": skill_name, "course": None, "youtube": None}
                matched_key = next((k for k in SKILL_RESOURCES if k in search_key), None)
                if matched_key:
                    resource_item["course"] = SKILL_RESOURCES[matched_key]["course"]
                    resource_item["youtube"] = SKILL_RESOURCES[matched_key]["youtube"]
                else:
                    resource_item["course"] = {"name": f"Master {skill_name} on Coursera", "url": f"https://www.coursera.org/search?query={search_key}"}
                    resource_item["youtube"] = get_youtube_link(skill_name)
                missing_skills_resources.append(resource_item)

            field = predict_field(resume_content)
            level = detect_career_level(resume_content)
            writing_score, sections_found = score_resume_writing(resume_content)
            resources = DOMAIN_RESOURCES.get(field, DOMAIN_RESOURCES['Software Engineering'])

            # --- DYNAMIC AI INTERVIEW QUESTIONS ---
            if not generated_interview_questions:
                ai_questions = []
                if qg_pipe and matched_with_evidence:
                    # Use top 4 evidence points to generate unique questions
                    for evidence_item in matched_with_evidence[:4]:
                        q = generate_ai_question(evidence_item['evidence'])
                        if q:
                            ai_questions.append(q)
                
                # Fallback/Safety in case AI generation is thin or fails
                if len(ai_questions) < 2:
                    for skill_item in identified_skills_with_context[:2]:
                        ai_questions.append(f"Can you tell me about a time you applied your proficiency in {skill_item['skill']} to solve a complex challenge?")
                
                if not ai_questions:
                    ai_questions = ["Could you walk me through the most challenging project on your resume?"]
            else:
                ai_questions = generated_interview_questions

            results.append({
                "resume_index": i,
                "score": round(overall_score * 100, 2) if not is_jd_less else 0.0,
                "is_jd_less": is_jd_less,
                "matched_points": matched_with_evidence[:8] if not is_jd_less else [],
                "missing_points": display_gaps,
                "missing_skills_courses": missing_skills_resources,
                "tips": [f"Missing key requirement: {display_gaps[0]}" if display_gaps else "Strong profile match!"],
                "fit_summary": fit_narrative,
                "predicted_field": field,
                "career_level": level,
                "resume_writing_score": writing_score,
                "found_sections": sections_found,
                "identified_skills": identified_skills_with_context,
                "recommended_courses": resources['courses'],
                "recommended_videos": resources['videos'],
                "interview_prep": {
                    "technical": ai_questions[:2],
                    "projects": ai_questions[2:5] if len(ai_questions) > 2 else [f"Explain your work with {matched_with_evidence[0]['point']}?" if matched_with_evidence else "Walk through your best project."],
                    "scenarios": [ai_questions[5] if len(ai_questions) > 5 else f"How would you handle a situation where a key library/framework in {field} becomes deprecated mid-project?"],
                    "hr": [f"Where do you see yourself in 3 years as a {field}?"],
                    "revision": [f"Review the core principles of {field}"]
                }
            })

        results.sort(key=lambda x: x['score'], reverse=True)
        return jsonify({"status": "success", "results": results})
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
