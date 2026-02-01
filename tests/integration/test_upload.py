"""
Test document upload API.
Uploads a sample document and checks its status.
"""

import requests
import json
import time
from pathlib import Path

# API configuration
API_BASE_URL = "http://localhost:8000"

def test_health_check():
    """Test health check endpoint."""
    print("=" * 60)
    print("Testing Health Check...")
    print("=" * 60)
    
    response = requests.get(f"{API_BASE_URL}/health")
    
    if response.status_code == 200:
        data = response.json()
        print("✅ API is healthy")
        print(f"   Version: {data['version']}")
        print(f"   Database: {data['database']}")
        print(f"   Timestamp: {data['timestamp']}")
    else:
        print(f"❌ Health check failed: {response.status_code}")
        print(response.text)
    
    print()


def test_document_upload():
    """Test document upload."""
    print("=" * 60)
    print("Testing Document Upload...")
    print("=" * 60)
    
    # Prepare test document
    test_file_path = Path("data/sample/employment_contract.txt")
    
    if not test_file_path.exists():
        print(f"❌ Test file not found: {test_file_path}")
        return None
    
    # Prepare metadata
    metadata = {
        "jurisdiction": "US-CA",
        "document_type": "employment_contract",
        "effective_date": "2024-01-01",
        "version": "1.0",
        "access_level": "private"
    }
    
    # Upload document
    with open(test_file_path, 'rb') as f:
        files = {'file': ('employment_contract.txt', f, 'text/plain')}
        data = {'metadata': json.dumps(metadata)}
        
        print(f"📤 Uploading: {test_file_path.name}")
        print(f"   Metadata: {json.dumps(metadata, indent=2)}")
        
        response = requests.post(
            f"{API_BASE_URL}/documents/upload",
            files=files,
            data=data
        )
    
    print()
    
    if response.status_code == 201:
        result = response.json()
        print("✅ Upload successful!")
        print(f"   Document ID: {result['doc_id']}")
        print(f"   Filename: {result['filename']}")
        print(f"   File Size: {result['file_size']} bytes")
        print(f"   Status: {result['status']}")
        print(f"   Message: {result['message']}")
        return result['doc_id']
    else:
        print(f"❌ Upload failed: {response.status_code}")
        print(response.text)
        return None
    
    print()


def test_document_status(doc_id: str):
    """Test document status endpoint."""
    print("=" * 60)
    print("Testing Document Status...")
    print("=" * 60)
    
    print(f"📊 Checking status for: {doc_id}")
    
    response = requests.get(f"{API_BASE_URL}/documents/{doc_id}/status")
    
    if response.status_code == 200:
        status = response.json()
        print("✅ Status retrieved successfully!")
        print(f"   Document ID: {status['doc_id']}")
        print(f"   Filename: {status['filename']}")
        print(f"   Status: {status['status']}")
        print(f"   Chunks Created: {status['chunks_created']}")
        print(f"   Created At: {status['created_at']}")
        
        if status['processing_error']:
            print(f"   ⚠️ Error: {status['processing_error']}")
    else:
        print(f"❌ Status check failed: {response.status_code}")
        print(response.text)
    
    print()


def test_duplicate_upload():
    """Test that duplicate files are rejected."""
    print("=" * 60)
    print("Testing Duplicate Upload Detection...")
    print("=" * 60)
    
    test_file_path = Path("data/sample/employment_contract.txt")
    
    metadata = {
        "jurisdiction": "US-CA",
        "document_type": "employment_contract"
    }
    
    with open(test_file_path, 'rb') as f:
        files = {'file': ('employment_contract.txt', f, 'text/plain')}
        data = {'metadata': json.dumps(metadata)}
        
        print(f"📤 Uploading same file again...")
        response = requests.post(
            f"{API_BASE_URL}/documents/upload",
            files=files,
            data=data
        )
    
    if response.status_code == 400:
        error = response.json()
        if "already exists" in error.get('detail', '').lower():
            print("✅ Duplicate detection working correctly!")
            print(f"   Message: {error['detail']}")
        else:
            print("⚠️ Upload rejected, but not for duplication")
            print(f"   Error: {error['detail']}")
    else:
        print(f"❌ Duplicate was accepted (should have been rejected)")
        print(response.text)
    
    print()


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print(" LegalRAG Document Upload API Tests")
    print("=" * 60 + "\n")
    
    # Test 1: Health check
    test_health_check()
    
    # Test 2: Document upload
    doc_id = test_document_upload()
    
    if doc_id:
        # Small delay
        time.sleep(1)
        
        # Test 3: Document status
        test_document_status(doc_id)
        
        # Test 4: Duplicate detection
        test_duplicate_upload()
    
    print("=" * 60)
    print(" All Tests Complete")
    print("=" * 60)
    print()
    print("✅ API Documentation: http://localhost:8000/docs")
    print("✅ Alternative Docs: http://localhost:8000/redoc")
    print()


if __name__ == "__main__":
    main()
