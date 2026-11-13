import time
import threading

SEQUENCE_BITS = 12
SERVER_BITS = 5
MACHINE_BITS = 5
EPOCH = 1704067200000

class SnowFlakeIdGen:
    '''
    implements snowflake unique id generator
    '''
    def __init__(self, server_id: int, machine_id: int):
        self.server_id = server_id
        self.machine_id = machine_id
        self.sequence : int | None = None
        self.last_ts_ms = -1
        self.lock = threading.Lock()

        self.validate()

    def validate(self):
        if self.server_id < 0 or self.server_id > (1 << SERVER_BITS) - 1:
            raise ValueError("Invalid server id")
        if self.machine_id < 0 or self.machine_id > (1 << MACHINE_BITS) - 1:
            raise ValueError("Invalid machine id")

    def get_id(self) -> int:
        with self.lock:

            # check for seq overflow, 0 it on new milisecond
            current_ts_ms = int(time.time() * 1000)
            if current_ts_ms <= self.last_ts_ms:
                if current_ts_ms < self.last_ts_ms:
                    raise RuntimeError("Clock moved backwards!")
                if self.sequence == (1 << SEQUENCE_BITS) - 1:
                    while int(time.time() * 1000) <= self.last_ts_ms:
                        continue
                    self.sequence = 0
                    current_ts_ms = int(time.time() * 1000)
                else:
                    self.sequence += 1
            else:
                self.sequence = 0

            self.last_ts_ms = current_ts_ms

            return (current_ts_ms - EPOCH) << 22 | self.server_id << 17 | self.machine_id << 12 | self.sequence


def main():
    print("=== Snowflake Unique ID Generator ===")

    # 1. Initialize generator with server_id=1, machine_id=2
    generator = SnowFlakeIdGen(server_id=1, machine_id=2)

    # 2. Sequential ID generation
    print("\n1. Generating 5 sequential IDs:")
    ids = [generator.get_id() for _ in range(5)]
    for i, id_val in enumerate(ids):
        print(f"   ID {i+1}: {id_val} (bits: {bin(id_val)})")

    # Verify monotonic ordering
    assert all(ids[i] < ids[i + 1] for i in range(len(ids) - 1)), "IDs must be monotonically increasing!"
    print("   Monotonic check passed!")

    # 3. Unpack a sample ID to verify component bit allocations
    sample_id = ids[0]
    extracted_seq = sample_id & ((1 << SEQUENCE_BITS) - 1)
    extracted_machine = (sample_id >> 12) & ((1 << 5) - 1)
    extracted_server = (sample_id >> 17) & ((1 << 5) - 1)
    extracted_ts_ms = (sample_id >> 22) + EPOCH

    print("\n2. Bitwise Unpacking of ID 1:")
    print(f"   Full ID:      {sample_id}")
    print(f"   Timestamp ms: {extracted_ts_ms} (approx {time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(extracted_ts_ms / 1000))} UTC)")
    print(f"   Server ID:    {extracted_server} (expected 1)")
    print(f"   Machine ID:   {extracted_machine} (expected 2)")
    print(f"   Sequence:     {extracted_seq}")

    assert extracted_server == 1, "Server ID mismatch!"
    assert extracted_machine == 2, "Machine ID mismatch!"

    # 4. Multithreaded concurrency stress test (check for zero collisions)
    print("\n3. Testing Concurrent Generation (10 threads x 500 IDs each = 5,000 IDs)...")
    collected_ids: list[int] = []
    list_lock = threading.Lock()

    def worker():
        local_ids = [generator.get_id() for _ in range(500)]
        with list_lock:
            collected_ids.extend(local_ids)

    threads = [threading.Thread(target=worker) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    total_generated = len(collected_ids)
    unique_ids = set(collected_ids)
    print(f"   Total IDs generated: {total_generated}")
    print(f"   Unique IDs count:    {len(unique_ids)}")
    assert total_generated == len(unique_ids), "Collision detected! Thread-safety failed!"
    print("   Zero collisions! Thread safety verified successfully.")


if __name__ == "__main__":
    main()
