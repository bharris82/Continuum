import google.generativeai as genai
import json
import os

CONFIG_FILE = "config.json"

def main():
    if not os.path.exists(CONFIG_FILE):
        print("Error: config.json not found. Run the app setup first.")
        return

    try:
        with open(CONFIG_FILE, "r") as f:
            config = json.load(f)
            api_key = config.get("api_key")
            
        if not api_key:
            print("Error: API Key not found in config.json.")
            return

        print(f"Using API Key: {api_key[:5]}...{api_key[-5:]}")
        genai.configure(api_key=api_key)

        print("\nListing available models...")
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                print(f"- {m.name}")

    except Exception as e:
        print(f"\nAn error occurred: {e}")

if __name__ == "__main__":
    main()
