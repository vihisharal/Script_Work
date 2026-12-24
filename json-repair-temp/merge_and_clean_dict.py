import json
from pathlib import Path

def merge_and_clean_dictionary():
    # तुमचे अचूक इनपुट आणि आउटपुट पत्ते
    input_path = Path("json-repair-temp/Input/raw_data.json")
    output_file = Path("json-repair-temp/output/arkaprakash_dict.json")

    if not input_path.exists():
        print(f"❌ '{input_path}' ही फाईल सापडली नाही! कृपया फोल्डर व फाईलचे नाव तपासा.")
        return

    with open(input_path, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    chunks = raw_data if isinstance(raw_data, list) else [raw_data]
    merged_dict = {}
    duplicate_count = 0

    for chunk in chunks:
        if not isinstance(chunk, dict):
            continue

        for key, entry in chunk.items():
            lemma = entry.get("lemma", key).strip()
            target_key = lemma if (key != lemma and lemma in chunk) else key
            entry["lemma"] = target_key

            if target_key not in merged_dict:
                infl = list(dict.fromkeys([w.strip() for w in entry.get("inflections", []) if w.strip()]))
                if target_key not in infl:
                    infl.insert(0, target_key)
                entry["inflections"] = infl
                merged_dict[target_key] = entry
            else:
                duplicate_count += 1
                existing = merged_dict[target_key]

                existing["inflections"] = list(dict.fromkeys(
                    existing.get("inflections", []) + entry.get("inflections", [])
                ))

                existing_meanings = {s.get("meaning", "").strip() for s in existing.get("senses", [])}
                for sense in entry.get("senses", []):
                    m = sense.get("meaning", "").strip()
                    if m and m not in existing_meanings:
                        existing["senses"].append(sense)
                        existing_meanings.add(m)

                for idx, sense in enumerate(existing["senses"], 1):
                    sense["priority"] = idx

                existing_sandhi = {s.get("combined", "").strip() for s in existing.get("sandhi_exceptions", [])}
                for sandhi in entry.get("sandhi_exceptions", []):
                    comb = sandhi.get("combined", "").strip()
                    if comb and comb not in existing_sandhi:
                        existing["sandhi_exceptions"].append(sandhi)
                        existing_sandhi.add(comb)

    sorted_dict = dict(sorted(merged_dict.items(), key=lambda item: item[0]))

    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(sorted_dict, f, ensure_ascii=False, indent=2)

    print(f"✅ यशस्वी! एकूण अद्वितीय शब्द: {len(sorted_dict)} | एकत्र केलेले डुप्लिकेट: {duplicate_count}")
    print(f"📁 फाईल येथे सेव्ह झाली: {output_file}")

if __name__ == "__main__":
    merge_and_clean_dictionary()
