import json
from pathlib import Path

def merge_and_clean_dictionary(input_file: str, output_file: str = "arkaprakash_dict.json"):
    input_path = Path(input_file)
    if not input_path.exists():
        print(f"❌ '{input_file}' ही फाईल सापडली नाही! कृपया फाईलचे नाव तपासा.")
        return

    with open(input_path, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    # जर डेटा लिस्ट (List of Dicts) स्वरूपात असेल तर यादी घ्या, अन्यथा सिंगल डिक्ट लिस्टमध्ये टाका
    chunks = raw_data if isinstance(raw_data, list) else [raw_data]

    merged_dict = {}
    duplicate_count = 0

    for chunk in chunks:
        if not isinstance(chunk, dict):
            continue

        for key, entry in chunk.items():
            # शब्दाची मुख्य Key आणि आतील 'lemma' यात तफावत असल्यास ती दुरुस्त करणे
            lemma = entry.get("lemma", key).strip()
            
            # जर key आणि lemma वेगळे असतील (उदा. key='पित्तलम्' पण lemma='मांस'), तर अचूक शब्द निवडणे
            target_key = lemma if (key != lemma and lemma in chunk) else key
            entry["lemma"] = target_key

            if target_key not in merged_dict:
                # नवीन शब्द थेट जोडणे (विभक्ती क्रमाने लावून)
                infl = list(dict.fromkeys([w.strip() for w in entry.get("inflections", []) if w.strip()]))
                if target_key not in infl:
                    infl.insert(0, target_key)
                entry["inflections"] = infl
                merged_dict[target_key] = entry
            else:
                # डुप्लिकेट शब्द सापडल्यास जुनी व नवीन माहिती एकत्र (Merge) करणे
                duplicate_count += 1
                existing = merged_dict[target_key]

                # १. सर्व विभक्ती रूपे (Inflections) एकत्र करणे
                combined_infl = list(dict.fromkeys(
                    existing.get("inflections", []) + entry.get("inflections", [])
                ))
                existing["inflections"] = combined_infl

                # २. सर्व संदर्भ अर्थ (Senses) एकत्र करणे (डुप्लिकेट meaning वगळून)
                existing_meanings = {s.get("meaning", "").strip() for s in existing.get("senses", [])}
                for sense in entry.get("senses", []):
                    m = sense.get("meaning", "").strip()
                    if m and m not in existing_meanings:
                        existing["senses"].append(sense)
                        existing_meanings.add(m)

                # ३. प्राधान्यक्रम (Priority) १, २, ३... असे पुन्हा क्रमाने लावणे
                for idx, sense in enumerate(existing["senses"], 1):
                    sense["priority"] = idx

                # ४. संधी अपवाद (Sandhi Exceptions) एकत्र करणे
                existing_sandhi = {s.get("combined", "").strip() for s in existing.get("sandhi_exceptions", [])}
                for sandhi in entry.get("sandhi_exceptions", []):
                    comb = sandhi.get("combined", "").strip()
                    if comb and comb not in existing_sandhi:
                        existing["sandhi_exceptions"].append(sandhi)
                        existing_sandhi.add(comb)

    # सर्व शब्द अकारविल्हे (Alphabetical Order) लावणे
    sorted_dict = dict(sorted(merged_dict.items(), key=lambda item: item[0]))

    # अंतिम JSON फाईल सेव्ह करणे
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(sorted_dict, f, ensure_ascii=False, indent=2)

    print("=" * 60)
    print(f"✅ प्रक्रिया यशस्वीरित्या पूर्ण झाली!")
    print(f"📁 तयार झालेली फाईल : {output_file}")
    print(f"📚 एकूण अद्वितीय (Unique) संस्कृत शब्द : {len(sorted_dict)}")
    print(f"🔄 एकत्र केलेले डुप्लिकेट शब्द : {duplicate_count}")
    print("=" * 60)


if __name__ == "__main__":
    # तुम्ही पाठवलेला संपूर्ण JSON डेटा ज्या फाईलमध्ये सेव्ह केला आहे तिचे नाव येथे द्या
    merge_and_clean_dictionary(
        input_file="raw_data.json", 
        output_file="output/arkaprakash_dict.json"
    )
