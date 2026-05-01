import os

# Configuration
relative_path = os.path.join("deploysmart_ai", ".next", "server", "chunks", "273.js")
line_number = 7
char_position = 10934
context_chars = 100  # Number of characters before and after to show

def extract_context():
    try:
        with open(relative_path, "r", encoding="utf-8") as file:
            lines = file.readlines()

        if line_number > len(lines):
            print(f"Error: File has only {len(lines)} lines.")
            return

        line = lines[line_number - 1]
        start = max(0, char_position - context_chars)
        end = min(len(line), char_position + context_chars)
        snippet = line[start:end]

        print(f"\n🔍 Context from line {line_number}, char {char_position}:\n")
        print(f"...{snippet}...")
    except FileNotFoundError:
        print(f"❌ File not found at: {relative_path}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

if __name__ == "__main__":
    extract_context()
