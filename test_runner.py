import json
from truthlens import verify_text

BENCHMARK_TEXT = (
    "Water covers approximately 71% of Earth's surface. "
    "The Pacific Ocean is the largest ocean on Earth. "
    "Earth is the fourth planet from the Sun. "
    "Earth has two natural moons. "
    "The speed of light in a vacuum is 299,792,458 meters per second. "
    "The Great Wall of China is visible from the Moon with the naked eye. "
    "Mount Everest is approximately 8,849 meters tall."
)

if __name__ == "__main__":
    output = verify_text(BENCHMARK_TEXT)
    with open("all_claims_results.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)
    print(f"Completed {output['total_claims']} claims in {output['elapsed_seconds']}s")
    for c in output["claims"]:
        print(f"{c['claim_id']} | {c['verdict']:21} | {c['confidence']}% | {c['claim_text']}")