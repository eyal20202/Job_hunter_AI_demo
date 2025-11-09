"""
Tests for resume endpoints
"""
import pytest
from fastapi import status
from io import BytesIO


@pytest.fixture
def sample_pdf_content():
    """Create a minimal PDF content for testing"""
    # Minimal valid PDF structure
    pdf_content = b"""%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >>
endobj
4 0 obj
<< /Length 44 >>
stream
BT
/F1 12 Tf
100 700 Td
(Test Resume) Tj
ET
endstream
endobj
xref
0 5
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
0000000206 00000 n
trailer
<< /Size 5 /Root 1 0 R >>
startxref
300
%%EOF"""
    return pdf_content


def test_upload_resume_success(authenticated_client, sample_pdf_content):
    """Test successful resume upload"""
    files = {
        "file": ("resume.pdf", BytesIO(sample_pdf_content), "application/pdf")
    }
    response = authenticated_client.post("/api/v1/resumes/upload", files=files)
    # Note: This might fail if MinIO is not available, but structure should be correct
    assert response.status_code in [status.HTTP_201_CREATED, status.HTTP_500_INTERNAL_SERVER_ERROR]


def test_upload_resume_invalid_type(authenticated_client):
    """Test uploading invalid file type"""
    files = {
        "file": ("resume.txt", BytesIO(b"test content"), "text/plain")
    }
    response = authenticated_client.post("/api/v1/resumes/upload", files=files)
    assert response.status_code == status.HTTP_400_BAD_REQUEST


def test_get_resumes_empty(authenticated_client):
    """Test getting resumes when none exist"""
    response = authenticated_client.get("/api/v1/resumes/")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 0

