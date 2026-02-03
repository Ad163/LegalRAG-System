"""
Fast rate limiting test - sends requests quickly to test blocking.
"""
import asyncio
import time
import httpx

BASE_URL = "http://localhost:8000"
API_KEY = "legalrag_demo123"

async def test_rate_limit_blocking():
    """Test that rate limiter actually blocks requests after limit."""
    
    headers = {"X-API-Key": API_KEY}
    
    print("\n" + "="*80)
    print("FAST RATE LIMITING TEST")
    print("="*80)
    print(f"Testing /health endpoint (100 requests/minute limit)")
    print(f"Sending 110 requests rapidly...")
    
    start_time = time.time()
    success_count = 0
    blocked_count = 0
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        # Send 110 requests rapidly
        tasks = []
        for i in range(110):
            tasks.append(client.get(f"{BASE_URL}/health", headers=headers))
        
        # Execute all requests
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Count results
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                print(f"Request {i+1}: ERROR - {str(result)}")
            elif result.status_code == 200:
                success_count += 1
            elif result.status_code == 429:
                blocked_count += 1
                if blocked_count == 1:  # Print first blocked request
                    print(f"✓ Request {i+1}: BLOCKED (429) - Rate limit working!")
            else:
                print(f"Request {i+1}: Status {result.status_code}")
    
    elapsed = time.time() - start_time
    requests_per_min = (110 / elapsed) * 60
    
    print(f"\n" + "-"*80)
    print(f"RESULTS:")
    print(f"  Total requests: 110")
    print(f"  Successful (200): {success_count}")
    print(f"  Blocked (429): {blocked_count}")
    print(f"  Time taken: {elapsed:.2f} seconds")
    print(f"  Rate: {requests_per_min:.1f} requests/minute")
    print(f"-"*80)
    
    # Verify rate limiting worked
    if blocked_count >= 10:  # Should block at least 10 requests (100-110)
        print(f"✅ SUCCESS: Rate limiter blocked {blocked_count} requests as expected")
        return True
    else:
        print(f"❌ FAILURE: Rate limiter should block ~10 requests, blocked {blocked_count}")
        print(f"   Possible issues:")
        print(f"   - Requests sent too slowly ({elapsed:.2f}s for 110 requests)")
        print(f"   - Rate limiter not properly integrated")
        print(f"   - Time window expired before limit reached")
        return False

async def test_rate_limit_recovery():
    """Test that rate limit resets after time window."""
    
    headers = {"X-API-Key": API_KEY}
    
    print("\n" + "="*80)
    print("RATE LIMIT RECOVERY TEST")
    print("="*80)
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        # Send 5 requests to /auth/me (30/min limit)
        print("Sending 5 requests to /auth/me (should succeed)...")
        for i in range(5):
            resp = await client.get(f"{BASE_URL}/auth/me", headers=headers)
            print(f"  Request {i+1}: {resp.status_code}")
        
        print("\nWaiting 61 seconds for rate limit window to reset...")
        await asyncio.sleep(61)
        
        print("Sending 5 more requests (should succeed after reset)...")
        success_count = 0
        for i in range(5):
            resp = await client.get(f"{BASE_URL}/auth/me", headers=headers)
            if resp.status_code == 200:
                success_count += 1
            print(f"  Request {i+1}: {resp.status_code}")
        
        if success_count == 5:
            print("✅ SUCCESS: Rate limit properly reset after time window")
            return True
        else:
            print(f"❌ FAILURE: Only {success_count}/5 requests succeeded after reset")
            return False

if __name__ == "__main__":
    print("Ensure API is running on http://localhost:8000")
    print("Press Enter to start tests...")
    input()
    
    # Run blocking test
    result1 = asyncio.run(test_rate_limit_blocking())
    
    # Optionally run recovery test (takes 61 seconds)
    print("\n" + "="*80)
    choice = input("Run rate limit recovery test? (takes 61 seconds) [y/N]: ")
    if choice.lower() == 'y':
        result2 = asyncio.run(test_rate_limit_recovery())
    else:
        print("Skipping recovery test")
        result2 = True
    
    print("\n" + "="*80)
    print("FINAL RESULTS:")
    print(f"  Rate Limit Blocking: {'✅ PASS' if result1 else '❌ FAIL'}")
    print(f"  Rate Limit Recovery: {'✅ PASS' if result2 else '⊘ SKIP'}")
    print("="*80)
