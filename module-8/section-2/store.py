"""Part 2: load memories with their embeddings; search inside one partition.
Run: python section-2/store.py load P-10482 P-20177   |   python section-2/store.py search P-10482 "how do we contact him?\""""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common.clients import embed, env, load_memories, memories_file  # noqa: E402
from common.memory import remember, search  # noqa: E402

if __name__ == "__main__":
    command, *args = sys.argv[1:] or ["load", "P-10482", "P-20177"]
    print("store:", "Cosmos DB " + env("COSMOS_ENDPOINT") if env("COSMOS_ENDPOINT") else "local JSON (runs/local-memories.json)")
    if command == "load":
        for policyholder in args:
            memories = load_memories(policyholder)
            vectors = embed([f"{m['subject']}: {m['text']}" for m in memories])
            for memory, vector in zip(memories, vectors):
                remember(memory, vector)
            print(f"  {policyholder}: {len(memories)} memories from {memories_file(policyholder).name}")
    else:
        policyholder, question = args[0], " ".join(args[1:])
        print(f"\n{policyholder} · {question}")
        for m in search(policyholder, question):
            print(f"  {m['similarity']:.3f}  {m['type']:10} {m['subject']:14} {m['observed_at']}  {m['text'][:56]}")
