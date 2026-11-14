import sys
import time
import threading
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from base import UrlEncoder, UrlStore
from base62_encoder import Base62UrlEncoder
from url_store import InMemUrlStore
from unique_id_generator.snow_flake_id_gen import SnowFlakeIdGen


DEFAULT_BASE_URL = "https://tiny.url/"
SERVER_ID = 13
MACHINE_ID = 2

class UrlShortenerService:
    def __init__(self, encoder: UrlEncoder, id_gen: SnowFlakeIdGen, store: UrlStore):
        self.encoder = encoder
        self.id_gen = id_gen
        self.store = store

    def shorten(self, long_url: str, custom_alias: str | None = None, ttl_seconds: int | None = None) -> str:
        if custom_alias:
            if self.store.exists(custom_alias):
                raise ValueError(f"{custom_alias} short code is unavailable")
            else:
                self.store.save(long_url, custom_alias, ttl_seconds)
                return f"{DEFAULT_BASE_URL}{custom_alias}"

        while True:
            raw_id = self.id_gen.get_id()
            short_code = self.encoder.encode(raw_id)
            if not self.store.exists(short_code):
                break

        self.store.save(long_url, short_code, ttl_seconds)
        return f"{DEFAULT_BASE_URL}{short_code}"

    def resolve(self, short_url: str) -> str | None:
        short_code = short_url.replace(DEFAULT_BASE_URL,"").strip("/")
        long_url = self.store.get(short_code)
        if not long_url:
            raise ValueError(f"Invalid Link: {short_url}")
        return long_url
    
    def get_analytics(self, short_url: str) -> dict | None:
        short_code = short_url.replace(DEFAULT_BASE_URL, "").strip("/")
        return self.store.get_analytics(short_code)

def main():
    print("=== URL Shortener Service Test Suite ===")

    # 1. Initialize dependencies
    encoder = Base62UrlEncoder()
    id_gen = SnowFlakeIdGen(server_id=SERVER_ID, machine_id=MACHINE_ID)
    store = InMemUrlStore()
    service = UrlShortenerService(encoder=encoder, id_gen=id_gen, store=store)

    # Test 1: Standard URL Shortening & Resolution
    print("\n1. Testing Standard Shorten & Resolve:")
    long_url = "https://example.com/very/long/url/for/testing"
    short_url = service.shorten(long_url)
    print(f"   Shortened: {long_url} -> {short_url}")
    resolved = service.resolve(short_url)
    print(f"   Resolved:  {short_url} -> {resolved}")
    assert resolved == long_url, "Resolved URL must match original long URL!"

    # Test 2: Custom Alias
    print("\n2. Testing Custom Alias:")
    custom_alias = "my-docs"
    custom_short = service.shorten("https://docs.python.org", custom_alias=custom_alias)
    print(f"   Custom URL: {custom_short}")
    assert custom_short == f"{DEFAULT_BASE_URL}{custom_alias}"
    assert service.resolve(custom_short) == "https://docs.python.org"

    # Test 3: Duplicate Custom Alias Rejection
    print("\n3. Testing Duplicate Custom Alias Rejection:")
    try:
        service.shorten("https://another.url", custom_alias=custom_alias)
        assert False, "Should have raised ValueError for duplicate alias!"
    except ValueError as e:
        print(f"   Success: Caught expected duplicate error -> {e}")

    # Test 4: Invalid / Non-Existent Link Resolution
    print("\n4. Testing Invalid Link Resolution:")
    try:
        service.resolve(f"{DEFAULT_BASE_URL}nonexistent_code")
        assert False, "Should have raised ValueError for invalid link!"
    except ValueError as e:
        print(f"   Success: Caught expected error -> {e}")

    # Test 5: Click Analytics Tracking
    print("\n5. Testing Click Analytics:")
    stats_url = "https://news.ycombinator.com"
    short_stats = service.shorten(stats_url, custom_alias="hn")
    
    analytics_before = service.get_analytics(short_stats)
    print(f"   Initial clicks: {analytics_before['total_clicks']}")
    assert analytics_before['total_clicks'] == 0, "Initial clicks should be 0"

    # Simulate 3 clicks
    for _ in range(3):
        service.resolve(short_stats)

    analytics_after = service.get_analytics(short_stats)
    print(f"   Clicks after 3 resolves: {analytics_after['total_clicks']}")
    print(f"   Analytics payload: {analytics_after}")
    assert analytics_after['total_clicks'] == 3, "Clicks should be 3 after 3 resolutions"
    assert analytics_after['long_url'] == stats_url

    # Test 6: TTL Expiration
    print("\n6. Testing Link TTL Expiration:")
    temp_url = "https://temporary-promo.com"
    temp_short = service.shorten(temp_url, custom_alias="flash-sale", ttl_seconds=1)
    
    # Immediately accessible
    print(f"   Resolving immediately (before TTL): {service.resolve(temp_short)}")
    
    # Wait for TTL to expire
    print("   Waiting 1.2s for TTL expiration...")
    time.sleep(1.2)
    
    try:
        service.resolve(temp_short)
        assert False, "Should have raised ValueError for expired link!"
    except ValueError as e:
        print(f"   Success: Link expired as expected -> {e}")

    # Test 7: Multi-threaded Concurrency Test
    print("\n7. Testing Concurrency:")

    # 7a. Concurrent Shorten & Resolve across distinct URLs
    print("   7a. Concurrent shorten & resolve for distinct URLs (10 threads)...")
    concurrent_errors = []

    def worker(thread_idx: int):
        try:
            target = f"https://example.com/item_{thread_idx}"
            s_url = service.shorten(target)
            r_url = service.resolve(s_url)
            if r_url != target:
                concurrent_errors.append(f"Mismatch: {r_url} != {target}")
        except Exception as ex:
            concurrent_errors.append(str(ex))

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(concurrent_errors) == 0, f"Concurrent errors occurred: {concurrent_errors}"
    print("       Passed: 10 threads shortened & resolved distinct URLs without errors.")

    # 7b. Concurrent Click Counting on the SAME URL (Race condition test)
    print("   7b. Concurrent clicks on the SAME URL (10 threads x 50 clicks = 500 expected)...")
    shared_url = service.shorten("https://shared-target.com", custom_alias="shared-link")
    
    def clicker():
        for _ in range(50):
            service.resolve(shared_url)

    click_threads = [threading.Thread(target=clicker) for _ in range(10)]
    for t in click_threads:
        t.start()
    for t in click_threads:
        t.join()

    final_clicks = service.get_analytics(shared_url)["total_clicks"]
    print(f"       Total clicks recorded: {final_clicks} / 500")
    assert final_clicks == 500, f"Race condition detected! Expected 500 clicks, but got {final_clicks}."
    print("       Passed: All 500 concurrent clicks accurately recorded.")

    # 7c. Concurrent Custom Alias Collision (Only 1 thread should succeed)
    print("   7c. Concurrent race to claim identical custom alias (10 threads synchronized)...")
    barrier = threading.Barrier(10)
    success_count = 0
    failure_count = 0
    lock = threading.Lock()

    def claim_alias(thread_idx: int):
        nonlocal success_count, failure_count
        barrier.wait()  # Synchronize all threads so they launch at the exact same microsecond
        try:
            service.shorten(f"https://site-{thread_idx}.com", custom_alias="contested-alias")
            with lock:
                success_count += 1
        except ValueError:
            with lock:
                failure_count += 1

    claim_threads = [threading.Thread(target=claim_alias, args=(i,)) for i in range(10)]
    for t in claim_threads:
        t.start()
    for t in claim_threads:
        t.join()

    print(f"       Successes: {success_count}, Failures (rejected): {failure_count}")
    assert success_count == 1, f"Expected exactly 1 thread to succeed, but {success_count} succeeded!"
    assert failure_count == 9, f"Expected 9 threads to be rejected, but {failure_count} were rejected!"
    print("       Passed: Exactly 1 thread claimed the alias; 9 threads properly rejected.")

    print("\nAll test suites passed successfully!")


if __name__ == "__main__":
    main()