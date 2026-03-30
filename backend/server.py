from flask import Flask, request, jsonify
from flask_cors import CORS
from sentence_transformers import SentenceTransformer, util
from transformers import pipeline
import torch
import re
import random
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)  # Enable CORS for Flutter web/mobile compatibility

# Load Models
print("Loading Advanced Models (DeBERTa + Cross-Encoder + SmolLM2-Instruct)...")

# Global Model Placeholders
model = None
cross_encoder = None
qg_pipe = None

def load_all_models():
    """Load matching models at startup. Question Generation is loaded on-demand to save resources."""
    get_bi_encoder()
    get_cross_encoder()
    # get_qg_pipe()  <-- Removed from startup for "Fast Mode"
    print("Core matching models loaded. QG model will load on-demand.")

def get_bi_encoder():
    global model
    if model is None:
        print("Loading Bi-Encoder (BGE)...")
        try:
            model = SentenceTransformer('BAAI/bge-small-en-v1.5')
            if torch.cuda.is_available():
                model = model.to('cuda')
        except Exception as e:
            print(f"Warning: Could not load Bi-Encoder: {e}")
    return model

def get_cross_encoder():
    global cross_encoder
    if cross_encoder is None:
        CROSS_ENCODER_PATH = "./fine_tuned_deberta_matching"
        try:
            from sentence_transformers import CrossEncoder
            if os.path.exists(CROSS_ENCODER_PATH):
                print(f"Loading Fine-tuned Matching Model from {CROSS_ENCODER_PATH}...")
                cross_encoder = CrossEncoder(CROSS_ENCODER_PATH)
            else:
                print("Loading Base Cross-Encoder (ms-marco-MiniLM)...")
                cross_encoder = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
            
            if torch.cuda.is_available():
                cross_encoder.model.to('cuda')
        except Exception as e:
            print(f"Warning: Could not load Matching Model: {e}")
    return cross_encoder

def get_qg_pipe():
    global qg_pipe
    if qg_pipe is None:
        QG_MODEL_PATH = "./fine_tuned_smollm_qg"
        try:
            print("Loading Question Generation Model (SmolLM2)...")
            model_kwargs = {
                "device_map": "auto",
                "torch_dtype": torch.bfloat16 if torch.cuda.is_available() else torch.float32,
            }
            try:
                import bitsandbytes
                model_kwargs["load_in_8bit"] = True
                print("Using 8-bit quantization for SmolLM2.")
            except ImportError:
                print("bitsandbytes not found, loading without 8-bit quantization.")

            target_model = QG_MODEL_PATH if os.path.exists(QG_MODEL_PATH) else "HuggingFaceTB/SmolLM2-1.7B-Instruct"
            qg_pipe = pipeline("text-generation", model=target_model, **model_kwargs)
        except Exception as e:
            print(f"Warning: Could not load QG Model: {e}")
    return qg_pipe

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
    # Aggressively split by newlines and periods to get concise points
    raw_sentences = []
    for line in text.split('\n'):
        raw_sentences.extend([s.strip() for s in line.split('.') if len(s.strip()) > 15])
    
    noise_keywords = {'global', 'values', 'vision', 'mission', 'culture', 'inclusive', 'benefits', 'perks', 'opportunity', 'equal'}
    cleaned_sentences = []
    for s in raw_sentences:
        s_lower = s.lower()
        noise_hits = sum(1 for k in noise_keywords if k in s_lower)
        # Keep relatively short but meaningful sentences
        if 20 < len(s) < 200 and noise_hits == 0:
            cleaned_sentences.append(s)
            
    if len(cleaned_sentences) < 3:
        # Fallback to a few key requirements if too few points found
        _model = get_bi_encoder()
        requirement_prototype = "Strong technical proficiency, problem solving skills, and professional execution."
        if _model:
            proto_embedding = _model.encode(requirement_prototype, convert_to_tensor=True)
            s_embeddings = _model.encode(raw_sentences, convert_to_tensor=True) if raw_sentences else None
            if s_embeddings is not None:
                scores = util.cos_sim(s_embeddings, proto_embedding).flatten()
                cleaned_sentences = [raw_sentences[i] for i, score in enumerate(scores) if score > 0.3]
    
    return cleaned_sentences if cleaned_sentences else [s for s in raw_sentences if len(s) > 20][:10]

def get_youtube_link(skill):
    # Dynamic YouTube search URL generator
    search_query = skill.replace(' ', '+')
    search_url = f"https://www.youtube.com/results?search_query={search_query}+tutorial+full+course+2024"
    return {"title": f"Master {skill.title()} (Full Course 2024)", "url": search_url}

def generate_ai_question(text):
    _qg_pipe = get_qg_pipe()
    if not _qg_pipe:
        return None
    try:
        with torch.inference_mode():
            # Instruction-based prompt for SmolLM2
            messages = [
                {"role": "system", "content": "You are a senior technical interviewer. Generate one highly specific, challenging interview question based EXCLUSIVELY on the candidate's project work and accomplishments. Do not ask generic 'how to' questions."},
                {"role": "user", "content": f"Resume Text Segment: '{text}'"}
            ]
            
            # Format for SmolLM2
            prompt = _qg_pipe.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            
            raw_result = _qg_pipe(
                prompt, 
                max_new_tokens=64, # Reduced for speed
                do_sample=True, 
                temperature=0.7, 
                top_p=0.9,
                pad_token_id=_qg_pipe.tokenizer.eos_token_id
            )
            
            generated_text = raw_result[0]['generated_text']
            # Extract only the assistant's part
            if "<|im_start|>assistant" in generated_text:
                return generated_text.split("<|im_start|>assistant")[-1].strip().replace("<|im_end|>", "").split("\n")[0]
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
    # New: Optional flag to skip expensive LLM generation
    should_generate_questions = data.get('generate_questions', False) 
    
    if not resumes: return jsonify({"error": "Missing resumes"}), 400

    is_jd_less = not job_description or len(job_description.strip()) < 10

    try:
        # JD Parsing
        if is_jd_less:
            jd_points = ["Software engineering", "Technical execution", "Problem solving", "Framework proficiency", "Agile methodologies"]
            cleaned_job_description = "Focus on software engineering, technical projects, and professional skills."
        else:
            jd_points = clean_jd(job_description)
            cleaned_job_description = " ".join(jd_points)

        _model = get_bi_encoder()
        if not _model:
            return jsonify({"error": "Bi-Encoder (BGE) model not loaded on server."}), 500

        print(f"Phase 1: Scoring {len(resumes)} resumes with Bi-Encoder...")
        with torch.inference_mode():
            jd_embedding = _model.encode(cleaned_job_description, convert_to_tensor=True)
            resume_embeddings = _model.encode(resumes, convert_to_tensor=True)
            cosine_scores = util.cos_sim(jd_embedding, resume_embeddings)[0]
            jd_points_embeddings = _model.encode(jd_points, convert_to_tensor=True)
        
        # Create initial results objects
        initial_results = []
        for i, score_tensor in enumerate(cosine_scores):
            initial_results.append({
                "index": i,
                "score": float(score_tensor.item()),
                "content": resumes[i]
            })
        
        # Sort by initial score to find Top-K
        initial_results.sort(key=lambda x: x['score'], reverse=True)
        top_k_indices = [x['index'] for x in initial_results[:5]] # Tiered processing: Top 5 only
        
        results = []
        _cross_encoder = get_cross_encoder()
        _qg_pipe = get_qg_pipe()

        print(f"Phase 2: Deep analysis for Top {min(5, len(resumes))} matches...")
        for i, item in enumerate(initial_results):
            res_idx = item['index']
            resume_content = item['content']
            is_top_match = res_idx in top_k_indices
            
            res_lower = resume_content.lower()
            jd_lower = job_description.lower()
            
            # Basic analysis (fast)
            jd_skills = {k for k in TECH_KEYWORDS if k in jd_lower}
            resume_skills_set = {k for k in TECH_KEYWORDS if k in res_lower}
            missing_keywords = list(jd_skills - resume_skills_set)
            field = predict_field(resume_content)
            level = detect_career_level(resume_content)
            writing_score, sections_found = score_resume_writing(resume_content)
            
            # --- TIERED PROCESSING: Expensive blocks only for Top matches ---
            matched_with_evidence = []
            generated_interview_questions = []
            
            if is_top_match:
                # 1. Reranking (optional update to score)
                final_score = item['score']
                if _cross_encoder:
                    with torch.inference_mode():
                        # Analyze the complete resume text
                        final_score = float(_cross_encoder.predict([cleaned_job_description, resume_content]))
                        # Blend: 40% Bi-Encoder, 60% Cross-Encoder
                        final_score = (item['score'] * 0.4) + (final_score * 0.6)

                # 2. Evidence extraction (Analyze ALL sentences)
                resume_sentences = [s.strip() for s in re.split(r'[.\n]', resume_content) if len(s.strip()) > 5]
                if resume_sentences:
                    with torch.inference_mode():
                        res_sentence_embs = _model.encode(resume_sentences, convert_to_tensor=True)
                        point_scores = util.cos_sim(jd_points_embeddings, res_sentence_embs)
                    
                    for j, point in enumerate(jd_points):
                        best_score = float(torch.max(point_scores[j]))
                        best_idx = int(torch.argmax(point_scores[j]))
                        if best_score > 0.5:
                            matched_with_evidence.append({
                                "point": point,
                                "evidence": resume_sentences[best_idx],
                                "score": round(best_score, 2)
                            })
                
                # 3. Question Generation (Only if requested and matches found)
                if should_generate_questions and _qg_pipe and matched_with_evidence:
                    print(f"Generating AI question for top match {res_idx}...")
                    q = generate_ai_question(matched_with_evidence[0]['evidence'])
                    if q: generated_interview_questions.append(q)
            else:
                final_score = item['score']
                # Non-top matches get a simple match overview without the heavy LLM burden
            
            # Identify skills with context (fast)
            identified_skills_with_context = []
            for skill in list(resume_skills_set)[:5]:
                identified_skills_with_context.append({"skill": skill.title(), "context": "Experience match"})

            if not generated_interview_questions:
                generated_interview_questions.append(f"Describe your background in {field}.")

            results.append({
                "resume_index": res_idx,
                "score": round(final_score * 100, 2) if not is_jd_less else 0.0,
                "matched_points": matched_with_evidence[:5],
                "missing_points": [s.title() for s in missing_keywords[:3]],
                "fit_summary": f"Targeted profile in {field} at {level} level.",
                "predicted_field": field,
                "career_level": level,
                "resume_writing_score": writing_score,
                "found_sections": sections_found,
                "identified_skills": identified_skills_with_context,
                "interview_prep": {
                    "technical": generated_interview_questions[:1],
                    "projects": ["Tell me about your most successful implementation."],
                    "scenarios": ["How do you handle scope creep?"],
                    "hr": ["Why this role?"],
                    "revision": [f"Deep dive into {field} fundamentals"]
                },
                "tips": [
                    f"Highlight your experience in {field} more prominently in the summary.",
                    "Quantify your project results with specific metrics if possible.",
                    f"Ensure keywords like {', '.join(missing_keywords[:3])} are present if you have that experience."
                ] if missing_keywords else ["Your resume is well-aligned. Focus on technical storytelling during the interview."],
                "recommended_courses": [
                    {"name": f"Mastering {skill.title()}", "url": f"https://www.udemy.com/courses/search/?q={skill.replace(' ', '+')}"}
                    for skill in missing_keywords[:3]
                ],
                "recommended_videos": [
                    get_youtube_link(skill)
                    for skill in missing_keywords[:3]
                ]
            })

        results.sort(key=lambda x: x['score'], reverse=True)
        return jsonify({
            "status": "success", 
            "results": results, 
            "engines": {"bi_encoder": "BGE-Small", "reranker": "Top-5 Tiered DeBERTa", "qg": "Optimized SmolLM2"}
        })

    except Exception as e:
        print(f"Server Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Pre-load models to speed up initial requests
    load_all_models()
    app.run(host='0.0.0.0', port=5000, debug=False)
