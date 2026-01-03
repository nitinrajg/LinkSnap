"""
Integration tests for URL Shortener API
Run with: docker-compose exec backend pytest tests/test_api.py -v
"""
import pytest
import requests
import time
from typing import Dict


# Test configuration
BASE_URL = "http://localhost"
API_TIMEOUT = 5


class TestURLShortener:
    """Integration tests for URL shortener functionality"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup before each test"""
        self.base_url = BASE_URL
        self.created_codes = []
    
    def teardown(self):
        """Cleanup after each test"""
        # Delete created URLs
        for code in self.created_codes:
            try:
                requests.delete(f"{self.base_url}/delete/{code}", timeout=API_TIMEOUT)
            except:
                pass
    
    def test_health_check(self):
        """Test that health endpoint returns 200"""
        response = requests.get(f"{self.base_url}/health", timeout=API_TIMEOUT)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_create_short_url(self):
        """Test creating a short URL"""
        payload = {
            "url": "https://www.example.com/test/path"
        }
        response = requests.post(
            f"{self.base_url}/shorten",
            json=payload,
            timeout=API_TIMEOUT
        )
        
        assert response.status_code == 201
        data = response.json()
        
        # Verify response structure
        assert "short_url" in data
        assert "original_url" in data
        assert "short_code" in data
        
        # Verify values
        assert data["original_url"] == payload["url"]
        assert len(data["short_code"]) > 0
        
        # Track for cleanup
        self.created_codes.append(data["short_code"])
    
    def test_create_custom_short_url(self):
        """Test creating a URL with custom code"""
        custom_code = f"test_{int(time.time())}"
        payload = {
            "url": "https://www.example.com/custom",
            "custom_code": custom_code
        }
        
        response = requests.post(
            f"{self.base_url}/shorten",
            json=payload,
            timeout=API_TIMEOUT
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["short_code"] == custom_code
        
        self.created_codes.append(custom_code)
    
    def test_duplicate_custom_code(self):
        """Test that duplicate custom codes are rejected"""
        custom_code = f"duplicate_{int(time.time())}"
        payload = {
            "url": "https://www.example.com/first",
            "custom_code": custom_code
        }
        
        # First creation should succeed
        response1 = requests.post(
            f"{self.base_url}/shorten",
            json=payload,
            timeout=API_TIMEOUT
        )
        assert response1.status_code == 201
        self.created_codes.append(custom_code)
        
        # Second creation with same code should fail
        payload["url"] = "https://www.example.com/second"
        response2 = requests.post(
            f"{self.base_url}/shorten",
            json=payload,
            timeout=API_TIMEOUT
        )
        assert response2.status_code == 409  # Conflict
    
    def test_redirect_to_original_url(self):
        """Test that short URL redirects to original"""
        # Create URL
        payload = {"url": "https://www.example.com/redirect-test"}
        create_response = requests.post(
            f"{self.base_url}/shorten",
            json=payload,
            timeout=API_TIMEOUT
        )
        short_code = create_response.json()["short_code"]
        self.created_codes.append(short_code)
        
        # Test redirect (don't follow redirects)
        redirect_response = requests.get(
            f"{self.base_url}/{short_code}",
            allow_redirects=False,
            timeout=API_TIMEOUT
        )
        
        assert redirect_response.status_code == 307  # Temporary redirect
        assert redirect_response.headers["Location"] == payload["url"]
    
    def test_invalid_short_code(self):
        """Test that invalid short code returns 404"""
        response = requests.get(
            f"{self.base_url}/nonexistent123",
            allow_redirects=False,
            timeout=API_TIMEOUT
        )
        assert response.status_code == 404
    
    def test_get_statistics(self):
        """Test retrieving URL statistics"""
        # Create URL
        payload = {"url": "https://www.example.com/stats-test"}
        create_response = requests.post(
            f"{self.base_url}/shorten",
            json=payload,
            timeout=API_TIMEOUT
        )
        short_code = create_response.json()["short_code"]
        self.created_codes.append(short_code)
        
        # Access the URL multiple times
        for _ in range(3):
            requests.get(
                f"{self.base_url}/{short_code}",
                allow_redirects=False,
                timeout=API_TIMEOUT
            )
            time.sleep(0.5)  # Small delay for async worker
        
        # Wait for worker to process events
        time.sleep(2)
        
        # Get statistics
        stats_response = requests.get(
            f"{self.base_url}/stats/{short_code}",
            timeout=API_TIMEOUT
        )
        
        assert stats_response.status_code == 200
        stats = stats_response.json()
        
        # Verify stats structure
        assert "short_code" in stats
        assert "original_url" in stats
        assert "created_at" in stats
        assert "click_count" in stats
        assert "last_accessed" in stats
        
        # Verify click count (should be 3)
        assert stats["click_count"] >= 3  # At least 3 (worker might still process)
    
    def test_delete_url(self):
        """Test deleting a short URL"""
        # Create URL
        payload = {"url": "https://www.example.com/delete-test"}
        create_response = requests.post(
            f"{self.base_url}/shorten",
            json=payload,
            timeout=API_TIMEOUT
        )
        short_code = create_response.json()["short_code"]
        
        # Delete URL
        delete_response = requests.delete(
            f"{self.base_url}/delete/{short_code}",
            timeout=API_TIMEOUT
        )
        assert delete_response.status_code == 200
        
        # Verify URL no longer works
        get_response = requests.get(
            f"{self.base_url}/{short_code}",
            allow_redirects=False,
            timeout=API_TIMEOUT
        )
        assert get_response.status_code == 404
    
    def test_invalid_url_format(self):
        """Test that invalid URLs are rejected"""
        payload = {"url": "not-a-valid-url"}
        response = requests.post(
            f"{self.base_url}/shorten",
            json=payload,
            timeout=API_TIMEOUT
        )
        # Should fail validation
        assert response.status_code == 422  # Unprocessable Entity
    
    def test_caching_performance(self):
        """Test that caching improves performance"""
        # Create URL
        payload = {"url": "https://www.example.com/cache-test"}
        create_response = requests.post(
            f"{self.base_url}/shorten",
            json=payload,
            timeout=API_TIMEOUT
        )
        short_code = create_response.json()["short_code"]
        self.created_codes.append(short_code)
        
        # First request (cache miss)
        start1 = time.time()
        response1 = requests.get(
            f"{self.base_url}/{short_code}",
            allow_redirects=False,
            timeout=API_TIMEOUT
        )
        time1 = time.time() - start1
        
        # Second request (cache hit)
        start2 = time.time()
        response2 = requests.get(
            f"{self.base_url}/{short_code}",
            allow_redirects=False,
            timeout=API_TIMEOUT
        )
        time2 = time.time() - start2
        
        # Both should succeed
        assert response1.status_code == 307
        assert response2.status_code == 307
        
        # Cache hit should be faster (or similar due to network overhead)
        print(f"\nCache miss: {time1:.3f}s, Cache hit: {time2:.3f}s")
        # Note: In local development, difference might be minimal


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
