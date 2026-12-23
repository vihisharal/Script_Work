import os
import json
import glob
from json_repair import repair_json

def extract_objects(data):
    """JSON डेटा (list किंवा dict) मधून वैयक्तिक JSON objects वेगळे काढते."""
    objects = []
    if isinstance(data, dict):
        objects.append(data)
    elif isinstance(data, list):
        for item in data:
            objects.extend(extract_objects(item))
    return objects

def merge_and_repair_json(
    input_folder="json_repair_marge",
    output_path="json_repair_marge/output/all_merge_valid.json"
):
    unique_objects = []
    seen_hashes = set()
    
    # 'json_repair_marge' फोल्डरमधील सर्व .json फाईल्स शोधा
    search_pattern = os.path.join(input_folder, "*.json")
    json_files = sorted(glob.glob(search_pattern))
    
    print(f"'{input_folder}' फोल्डरमध्ये एकूण {len(json_files)} JSON फाईल्स सापडल्या आहेत.\n")
    
    for file_path in json_files:
        print(f"तपासत आहे: {file_path}")
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                raw_content = f.read().strip()
                
            if not raw_content:
                print("  -> रिकामी फाईल वगळली")
                continue

            # १. JSON दुरुस्त (Repair) आणि Validate करणे
            repaired_data = repair_json(raw_content, return_objects=True)
            
            # २. JSON objects ओळखणे आणि वेगळे करणे
            extracted = extract_objects(repaired_data)
            
            # ३. डुप्लिकेट्स (Repeats) काढून टाकणे
            added_count = 0
            for obj in extracted:
                canonical_str = json.dumps(obj, sort_keys=True, ensure_ascii=False)
                if canonical_str not in seen_hashes:
                    seen_hashes.add(canonical_str)
                    unique_objects.append(obj)
                    added_count += 1
                    
            print(f"  -> पूर्ण ({added_count} नवीन युनिक ऑब्जेक्ट्स जोडले)")
            
        except Exception as e:
            print(f"  -> त्रुटी: {e}")

    # ४. 'json_repair_marge/output' फोल्डर असल्याची खात्री करून आउटपुट सेव्ह करणे
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as out_f:
        json.dump(unique_objects, out_f, indent=4, ensure_ascii=False)
        
    print(f"\n✅ काम पूर्ण झाले! एकूण {len(unique_objects)} युनिक JSON objects '{output_path}' मध्ये सेव्ह केले आहेत.")

if __name__ == "__main__":
    merge_and_repair_json()
