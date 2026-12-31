# ProveIt: AI Career Coach

Don't just list a skill on your resume. Prove it.

<img width="1763" height="843" alt="image" src="https://github.com/user-attachments/assets/7d78df13-79ed-4766-b403-edfa656719cb" />


ProveIt is an AI agent that helps students practise for interviews. It is a learning project built with Python, Streamlit, the Gemini API and MediaPipe.

## Features
- Compares a resume with a job description
- "Prove It" interview: a skill needs 2 good answers to count as proven
- Skill Proof Board, job readiness percentage and weak topic memory
- Typed or spoken answers
- Resume upload from a file or the camera
- Three interviewer styles and a 7-day study plan
- Practice proctoring: camera, entire-screen share, head and eye checks, timer
- Downloadable report

## How to run (Windows PowerShell)
```
pip install -r requirements.txt
$env:GEMINI_API_KEY="your_key"
python -m streamlit run app.py --server.address localhost
```
Then open http://localhost:8501

## Limitations
- This is a practice tool, not a hiring or cheating-proof system.
- Webcam eye tracking can be wrong, and it cannot detect a phone or another person off camera.
- AI scores can be wrong.
- Progress is stored in one local file, so it supports one user at a time.

## Privacy
Camera and screen video are checked inside the browser and are not uploaded by this app.
Resume, job text, typed answers and voice answers are sent to the Gemini API. On the free tier Google may use this data, so use sample data only.
