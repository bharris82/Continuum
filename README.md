# Continuum

**Continuum** is a "Context Repository" desktop application designed to help you save, summarize, and resume your AI conversations. Built with Python and CustomTkinter, it provides a persistent memory for your interactions with LLMs.

![Logo](logo.png)

## Features

-   **Capture Context**: Paste conversation history to generate a structured summary and a "Continuation Prompt".
-   **Continuation Prompts**: Automatically generates a prompt containing context, key decisions, and recent history to help you resume conversations with any AI assistant.
-   **Local Storage**: All chats are saved locally in a SQLite database.
-   **Category Management**: Organize chats by custom categories.
-   **Search & Filter**: Filter saved chats by category.
-   **Dyslexia-Friendly**: Uses accessible fonts and layouts.

## Installation

### Option 1: Standalone Executable (Windows)
If you have the `.exe` file (from the Releases page or built locally), simply run `Continuum.exe`. No installation required.

### Option 2: Run from Source

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/YOUR_USERNAME/Continuum.git
    cd Continuum
    ```

2.  **Run the Setup Script** (Windows):
    ```cmd
    run_app.bat
    ```
    This script will create a virtual environment, install dependencies, and launch the app.

    *Alternatively:*
    ```bash
    pip install -r requirements.txt
    python app.py
    ```

## Configuration

On the first run, you will be asked to provide:
1.  **Google Gemini API Key**: Get one [here](https://aistudio.google.com/app/apikey).
2.  **Categories**: Your preferred organization tags.

These settings are stored locally in `config.json`.

## Building the Executable

To package the app as a standalone `.exe`:

1.  Run `build_exe.bat`.
2.  The output file will be in the `dist/` folder.

## License

[MIT License](LICENSE)
