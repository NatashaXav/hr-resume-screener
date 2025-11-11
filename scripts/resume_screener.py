"""
AI-Powered HR Resume Screener
Usage: python resume_screener.py --job-description jd.txt --resumes ./resumes_dir/
Requirements: pip install google-generativeai PyMuPDF python-docx python-dotenv
"""

import os, json, argparse, fitz, docx
from datetime import datetime
import google.generativeai as genai

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
if not GEMINI_API_KEY:
    try:
        from dotenv import load_dotenv
        load_dotenv()
        GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
    except:
        pass

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')

def read_text_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        return f.read()

def parse_resume(filepath):
    try:
        if filepath.endswith('.pdf'):
            with fitz.open(filepath) as doc:
                return "".join(page.get_text() for page in doc)
        elif filepath.endswith('.docx'):
            doc = docx.Document(filepath)
            return "\n".join([para.text for para in doc.paragraphs])
        return f"Unsupported: {filepath}"
    except Exception as e:
        return f"Error: {str(e)}"

def screen_resume(job_description, resume_text, filename):
    prompt = f"""You are an expert HR recruiter for the UK market.
Analyze this resume against the job description.

Job Description: {job_description[:1000]}
Resume: {resume_text[:3000]}

Score 0-100 based on:
- Skills (40%)
- Experience (30%)
- Education (15%)
- Achievements (15%)

Return JSON with: fit_score, summary, extracted_skills, missing_skills, overall_assessment"""
    
    try:
        response = model.generate_content(prompt)
        analysis_text = response.text
        
        # Extract JSON
        start = analysis_text.find('{')
        end = analysis_text.rfind('}') + 1
        if start >= 0 and end > start:
            analysis = json.loads(analysis_text[start:end])
        else:
            analysis = json.loads(analysis_text)
        
        analysis.update({"resume_filename": filename, "analysis_date": datetime.now().isoformat()})
        return analysis
    except Exception as e:
        return {"error": str(e), "resume_filename": filename}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--job-description', required=True)
    parser.add_argument('--resumes', required=True)
    parser.add_argument('--output', default='outputs/screening_results.json')
    args = parser.parse_args()
    
    print("AI Resume Screener Initializing...")
    job_description = read_text_file(args.job_description)
    resume_files = [f for f in os.listdir(args.resumes) if f.endswith(('.pdf', '.docx'))]
    
    all_screenings = []
    for filename in resume_files:
        print(f"Processing: {filename}")
        resume_text = parse_resume(os.path.join(args.resumes, filename))
        if "Error" not in resume_text:
            result = screen_resume(job_description, resume_text, filename)
            if "error" not in result:
                all_screenings.append(result)
                print(f"  Score: {result.get('fit_score', 'N/A')}")
    
    all_screenings.sort(key=lambda x: x.get('fit_score', 0), reverse=True)
    
    final_results = {
        "job_description_file": args.job_description,
        "screening_date": datetime.now().isoformat(),
        "total_candidates_screened": len(all_screenings),
        "candidate_rankings": all_screenings
    }
    
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, 'w') as f:
        json.dump(final_results, f, indent=2)
    print(f"✓ Results saved to: {args.output}")

if __name__ == "__main__":
    main()
