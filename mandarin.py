import json
import sys
import os
import random
import unicodedata

VOCAB_FILE = 'vocab.json'
USER_STATS_FILE = 'user_stats.json'

def normalize_pinyin(pinyin):
    """Remove tones to match input like 'ma' to 'mā', 'má', etc."""
    normalized = ''.join(c for c in unicodedata.normalize('NFD', pinyin) if unicodedata.category(c) != 'Mn')
    return normalized.lower()

def add(english, pinyin, simplified, entry_type='vocab'):
    new_entry = {
        "simplified": simplified,
        "pinyin": pinyin,
        "english": english,
        "type": entry_type
    }

    vocab = []
    if os.path.exists(VOCAB_FILE):
        with open(VOCAB_FILE, 'r', encoding='utf-8') as f:
            vocab = json.load(f)

    if any(word['simplified'] == simplified for word in vocab):
        print(f"'{simplified}' already exists in your vocabulary.")
        return

    vocab.append(new_entry)

    with open(VOCAB_FILE, 'w', encoding='utf-8') as f:
        json.dump(vocab, f, ensure_ascii=False, indent=2)

    print(f"Added: {simplified} ({pinyin}) → {english}")


def load(new_vocab_file):
    if os.path.exists(VOCAB_FILE):
        with open(VOCAB_FILE, 'r', encoding='utf-8') as f:
            known_vocab = json.load(f)
    else:
        known_vocab = []

    with open(new_vocab_file, 'r', encoding='utf-8') as f:
        new_vocab = json.load(f)

    # Avoid duplicates (by simplified character)
    simplified_set = {word['simplified'] for word in known_vocab}
    merged_vocab = known_vocab + [w for w in new_vocab if w['simplified'] not in simplified_set]

    with open(VOCAB_FILE, 'w', encoding='utf-8') as f:
        json.dump(merged_vocab, f, ensure_ascii=False, indent=2)
    print(f"Loaded {len(new_vocab)} new words. Total: {len(merged_vocab)}")

def search(query):
    if not os.path.exists(VOCAB_FILE):
        print("No vocab file found. Please run `load` first.")
        return

    with open(VOCAB_FILE, 'r', encoding='utf-8') as f:
        vocab = json.load(f)
    results = [w for w in vocab if query.lower() in normalize_pinyin(w['pinyin'])]
    for word in results:
        print(f"{word['simplified']} ({word['pinyin']}): {word['english']}")

def load_stats():
    if os.path.exists(USER_STATS_FILE):
        with open(USER_STATS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    else:
        return {}

def save_stats(stats):
    with open(USER_STATS_FILE, 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)

def study(grammar_only=False, no_confirm=False, no_stats=False, hanzi_mode=False):
    if not os.path.exists(VOCAB_FILE):
        print("No vocab file found. Please run `load` first.")
        return

    with open(VOCAB_FILE, 'r', encoding='utf-8') as f:
        vocab = json.load(f)

    if grammar_only:
        vocab = [w for w in vocab if w.get("type") == "grammar"]
        if not vocab:
            print("No grammar entries found.")
            return

    stats = load_stats() if not no_stats else {}
    random.shuffle(vocab)

    print("Starting study session. Press 'q' at any prompt to quit.\n")

    for word in vocab:
        key = f"{word['simplified']}|{word['english']}"
        if key not in stats:
            stats[key] = {
                "guess_chinese": {"right": 0, "wrong": 0},
                "guess_english": {"right": 0, "wrong": 0}
            }

        if hanzi_mode:
            if not prompt_hanzi(word):
                break
            continue

        show_chinese = random.choice([True, False])
        if show_chinese:
            if not handle_guess_english(word, stats, key, no_confirm or no_stats):
                break
        else:
            if not handle_guess_chinese(word, stats, key, no_confirm or no_stats):
                break

    if not no_stats:
        save_stats(stats)
        print("Session ended. Stats saved to user_stats.json.")
    else:
        print("Session ended. No stats saved.")


def prompt_hanzi(word):
    ans = input(f"What does '{word['simplified']}' mean? Press Enter to reveal or 'q' to quit: ").strip().lower()
    if ans == 'q':
        return False
    print(f"→ {word['pinyin']} — {word['english']}\n")
    return True


def handle_guess_english(word, stats, key, auto_confirm=False):
    ans = input(f"What does '{word['simplified']}' ({word['pinyin']}) mean? Press Enter to reveal or 'q' to quit: ").strip().lower()
    if ans == 'q':
        return False
    print(f"→ {word['english']}\n")
    if auto_confirm:
        return True
    return prompt_correctness(stats[key]["guess_english"])


def handle_guess_chinese(word, stats, key, auto_confirm=False):
    ans = input(f"What is the Chinese for '{word['english']}'? Press Enter to reveal or 'q' to quit: ").strip().lower()
    if ans == 'q':
        return False
    print(f"→ {word['simplified']} ({word['pinyin']})\n")
    if auto_confirm:
        return True
    return prompt_correctness(stats[key]["guess_chinese"])


def prompt_correctness(stats_entry):
    while True:
        correct = input("Were you correct? (y/n, q to quit): ").strip().lower()
        if correct == 'q':
            return False
        if correct == 'y':
            stats_entry["right"] += 1
            return True
        if correct == 'n':
            stats_entry["wrong"] += 1
            return True


# Command-line interface
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 mandarin.py [load/search/study/add] [args]")
        sys.exit(1)

    mode = sys.argv[1]

    if mode == 'load' and len(sys.argv) == 3:
        load(sys.argv[2])
    elif mode == 'search' and len(sys.argv) == 3:
        search(sys.argv[2])
    elif mode == 'study':
        grammar_flag = '--grammar_only' in sys.argv
        no_stats_flag = '--no-stats' in sys.argv
        hanzi_flag = '--hanzi' in sys.argv
        study(grammar_only=grammar_flag, no_stats=no_stats_flag, hanzi_mode=hanzi_flag)
    elif mode == 'add' and (len(sys.argv) == 5 or len(sys.argv) == 6):
        english, pinyin, simplified = sys.argv[2:5]
        entry_type = sys.argv[5] if len(sys.argv) == 6 else 'vocab'
        add(english, pinyin, simplified, entry_type)
    else:
        print("Invalid usage.")
