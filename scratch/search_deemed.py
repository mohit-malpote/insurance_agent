import os
dir_path = "data/policies"
for f in os.listdir(dir_path):
    if f.endswith(".txt"):
        p = os.path.join(dir_path, f)
        with open(p, "r", encoding="utf-8") as file:
            content = file.read()
            if "deemed" in content.lower():
                print(f"{f}: contains 'deemed'")
