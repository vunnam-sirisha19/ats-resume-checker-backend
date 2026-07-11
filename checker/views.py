
import os
import tempfile

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .extract_text import extract_resume_text
from .scorer import score_resume


@api_view(['POST'])
def check_resume(request):
    resume_file = request.FILES.get('resume')
    jd_text = request.data.get('job_description', '')

    if not resume_file:
        return Response({'error': 'No resume file uploaded'}, status=status.HTTP_400_BAD_REQUEST)

    if not jd_text.strip():
        return Response({'error': 'Job description is required'}, status=status.HTTP_400_BAD_REQUEST)

    # save uploaded file temporarily so pdfplumber/docx can read it
    suffix = os.path.splitext(resume_file.name)[1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        for chunk in resume_file.chunks():
            tmp.write(chunk)
        tmp_path = tmp.name

    try:
        resume_text = extract_resume_text(tmp_path)
        result = score_resume(resume_text, jd_text)
        return Response(result, status=status.HTTP_200_OK)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    finally:
        os.remove(tmp_path)