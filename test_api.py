import requests

url = "http://127.0.0.1:8000/api/check-resume/"

# Update this path to point at any resume PDF/DOCX you actually have
resume_path = r"C:\Users\siris\Downloads\developer2.pdf"

jd_text = """
We are looking for a Full Stack Developer with strong experience in React,
Node.js, Express, and MongoDB. Experience with Django or Flask is a plus.
The ideal candidate should be comfortable with REST API design, Docker,
AWS, CI/CD pipelines, and system design.
"""

with open(resume_path, "rb") as f:
    files = {"resume": f}
    data = {"job_description": jd_text}
    response = requests.post(url, files=files, data=data)

print(response.status_code)
print(response.json())