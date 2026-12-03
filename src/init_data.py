"""Copy the clean sample CSV files from seed/ into data/.

Run it once after cloning, and again whenever you want fresh test data:
    python init_data.py           copies only files missing from data/
    python init_data.py --reset   overwrites data/ with the seed files
"""
import os
import shutil
import sys

import config


def main():
    reset = "--reset" in sys.argv
    os.makedirs(config.DATA_DIR, exist_ok=True)
    seed_files = sorted(f for f in os.listdir(config.SEED_DIR) if f.endswith(".csv"))
    if not seed_files:
        print("No CSV files in seed/ yet.")
        return
    for name in seed_files:
        target = os.path.join(config.DATA_DIR, name)
        if os.path.exists(target) and not reset:
            print(f"kept     data/{name}")
            continue
        shutil.copyfile(os.path.join(config.SEED_DIR, name), target)
        print(f"copied   data/{name}")
    print("Data ready.")


if __name__ == "__main__":
    main()
