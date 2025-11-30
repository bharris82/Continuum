import customtkinter as ctk
import google.generativeai as genai
import sqlite3
import json
import threading
import os
from datetime import datetime
import tkinter as tk

# --- Configuration Management ---
CONFIG_FILE = "config.json"
DEFAULT_CATEGORIES = ["Coding", "Writing", "Brainstorming", "Meeting Notes", "General"]
DEFAULT_MODEL = "gemini-pro"
APP_FONT = ("Comic Sans MS", 14)
APP_HEADER_FONT = ("Comic Sans MS", 24, "bold")
SIDEBAR_FONT = ("Comic Sans MS", 12)

def load_config():
    if not os.path.exists(CONFIG_FILE):
        return None
    try:
        with open(CONFIG_FILE, "r") as f:
            config = json.load(f)
            # Backwards compatibility
            if "model" not in config:
                config["model"] = DEFAULT_MODEL
            return config
    except:
        return None

def save_config(api_key, categories, model):
    config = {
        "api_key": api_key,
        "categories": categories,
        "model": model
    }
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=4)
    return config

# --- Database Setup ---
DB_FILE = "continuum.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            category TEXT,
            summary TEXT,
            continuation_prompt TEXT,
            full_content TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def save_chat(title, category, summary, continuation_prompt, full_content):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        INSERT INTO chats (title, category, summary, continuation_prompt, full_content)
        VALUES (?, ?, ?, ?, ?)
    ''', (title, category, summary, continuation_prompt, full_content))
    chat_id = c.lastrowid
    conn.commit()
    conn.close()
    return chat_id

def get_chats():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT id, title, category FROM chats ORDER BY created_at DESC')
    chats = c.fetchall()
    conn.close()
    return chats

def get_chat_details(chat_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('SELECT * FROM chats WHERE id = ?', (chat_id,))
    chat = c.fetchone()
    conn.close()
    return chat

def delete_chat(chat_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('DELETE FROM chats WHERE id = ?', (chat_id,))
    conn.commit()
    conn.close()

# --- UI Frames ---

class ConfigFrame(ctk.CTkFrame):
    def __init__(self, master, title, button_text, on_submit, on_back=None, initial_key="", initial_categories=None, initial_model=None):
        super().__init__(master)
        self.on_submit = on_submit
        self.on_back = on_back

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Center Container
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.grid(row=0, column=0)

        ctk.CTkLabel(self.container, text=title, font=APP_HEADER_FONT).pack(pady=20)

        ctk.CTkLabel(self.container, text="Gemini API Key", font=APP_FONT).pack(anchor="w", pady=(10, 0))
        self.api_key_entry = ctk.CTkEntry(self.container, width=400, show="*", font=APP_FONT)
        self.api_key_entry.pack(pady=(5, 15))
        self.api_key_entry.insert(0, initial_key)
        
        ctk.CTkLabel(self.container, text="Model Name", font=APP_FONT).pack(anchor="w", pady=(5, 0))
        self.model_entry = ctk.CTkEntry(self.container, width=400, font=APP_FONT)
        self.model_entry.pack(pady=(5, 15))
        self.model_entry.insert(0, initial_model if initial_model else DEFAULT_MODEL)

        ctk.CTkLabel(self.container, text="Categories (one per line)", font=APP_FONT).pack(anchor="w", pady=(10, 0))
        self.categories_text = ctk.CTkTextbox(self.container, width=400, height=150, font=APP_FONT)
        self.categories_text.pack(pady=(5, 20))
        
        cats = initial_categories if initial_categories else DEFAULT_CATEGORIES
        self.categories_text.insert("0.0", "\n".join(cats))

        self.error_label = ctk.CTkLabel(self.container, text="", text_color="red")
        self.error_label.pack(pady=(0, 10))

        btn_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        btn_frame.pack(fill="x")

        if on_back:
            ctk.CTkButton(btn_frame, text="Back", command=on_back, fg_color="transparent", border_width=1, text_color=("gray10", "#DCE4EE")).pack(side="left", expand=True, padx=5)
        
        ctk.CTkButton(btn_frame, text=button_text, command=self.submit).pack(side="left", expand=True, padx=5)

    def submit(self):
        key = self.api_key_entry.get().strip()
        model = self.model_entry.get().strip()
        cats_raw = self.categories_text.get("0.0", "end").strip()
        cats = [c.strip() for c in cats_raw.split('\n') if c.strip()]

        if not key:
            self.error_label.configure(text="API Key is required")
            return
        if not model:
            self.error_label.configure(text="Model Name is required")
            return
        if not cats:
            self.error_label.configure(text="At least one category is required")
            return

        self.on_submit(key, cats, model)


class MainAppFrame(ctk.CTkFrame):
    def __init__(self, master, config, on_settings_click):
        super().__init__(master)
        self.config = config
        self.on_settings_click = on_settings_click

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar_frame = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(4, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="Continuum", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        self.new_chat_button = ctk.CTkButton(self.sidebar_frame, text="New Chat", command=self.show_home)
        self.new_chat_button.grid(row=1, column=0, padx=20, pady=10)

        # Category Filter
        filter_options = ["All"] + self.config.get("categories", [])
        self.category_filter = ctk.CTkOptionMenu(self.sidebar_frame, values=filter_options, command=self.filter_chats)
        self.category_filter.grid(row=2, column=0, padx=20, pady=(0, 10))
        self.category_filter.set("All")
        
        self.saved_chats_label = ctk.CTkLabel(self.sidebar_frame, text="Saved Chats", anchor="w")
        self.saved_chats_label.grid(row=3, column=0, padx=20, pady=(10, 0))

        self.scrollable_chat_list = ctk.CTkScrollableFrame(self.sidebar_frame, label_text="")
        self.scrollable_chat_list.grid(row=4, column=0, padx=20, pady=10, sticky="nsew")

        self.settings_btn = ctk.CTkButton(self.sidebar_frame, text="Settings", command=self.on_settings_click, fg_color="transparent", border_width=1, text_color=("gray10", "#DCE4EE"))
        self.settings_btn.grid(row=5, column=0, padx=20, pady=20)

        # Main Content Area
        self.content_area = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.content_area.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.content_area.grid_columnconfigure(0, weight=1)
        self.content_area.grid_rowconfigure(0, weight=1)

        self.load_sidebar_chats()
        self.show_home()

    def update_config(self, new_config):
        self.config = new_config
        # Update filter options if config changes (though frame is usually recreated)
        filter_options = ["All"] + self.config.get("categories", [])
        self.category_filter.configure(values=filter_options)

    def filter_chats(self, choice):
        self.load_sidebar_chats()

    def load_sidebar_chats(self):
        for widget in self.scrollable_chat_list.winfo_children():
            widget.destroy()

        chats = get_chats()
        selected_category = self.category_filter.get()

        for chat_id, title, category in chats:
            if selected_category != "All" and category != selected_category:
                continue
            
            display_title = title
            if len(display_title) > 20:
                display_title = display_title[:17] + "..."

            item_frame = ctk.CTkFrame(self.scrollable_chat_list, fg_color="transparent")
            item_frame.pack(pady=5, padx=5, fill="x")

            btn = ctk.CTkButton(
                item_frame, 
                text=f"{display_title}\n({category})", 
                command=lambda cid=chat_id: self.show_detail(cid),
                fg_color="transparent",
                border_width=1,
                text_color=("gray10", "#DCE4EE"),
                font=SIDEBAR_FONT,
                anchor="w"
            )
            btn.pack(side="left", fill="x", expand=True, padx=(0, 5))

            del_btn = ctk.CTkButton(
                item_frame,
                text="🗑",
                width=30,
                fg_color="#FF5555",
                hover_color="#CC0000",
                command=lambda cid=chat_id: self.delete_chat_action(cid)
            )
            del_btn.pack(side="right")

    def clear_content(self):
        for widget in self.content_area.winfo_children():
            widget.destroy()

    def show_home(self):
        self.clear_content()
        
        header = ctk.CTkLabel(self.content_area, text="Capture Context", font=APP_HEADER_FONT)
        header.pack(pady=(0, 5), anchor="w")

        ctk.CTkLabel(self.content_area, text="Paste conversation history here...", font=APP_FONT, text_color="gray").pack(anchor="w", pady=(0, 15))

        self.input_text = ctk.CTkTextbox(self.content_area, width=800, height=400, font=APP_FONT)
        self.input_text.pack(fill="both", expand=True, pady=(0, 20))

        self.process_btn = ctk.CTkButton(self.content_area, text="Process & Save", command=self.start_processing, height=40)
        self.process_btn.pack(fill="x")
        
        self.status_label = ctk.CTkLabel(self.content_area, text="")
        self.status_label.pack(pady=10)

    def start_processing(self):
        text = self.input_text.get("0.0", "end").strip()
        
        if not text:
            self.status_label.configure(text="Error: Please enter text", text_color="red")
            return

        self.process_btn.configure(state="disabled", text="Processing...")
        self.status_label.configure(text="Sending to Gemini...", text_color="yellow")
        
        thread = threading.Thread(target=self.process_gemini, args=(self.config["api_key"], self.config["categories"], self.config["model"], text))
        thread.start()

    def process_gemini(self, api_key, categories, model_name, text):
        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel(model_name)
            
            cats_str = ", ".join(categories)
            prompt = f"""
            Analyze the following conversation and return a JSON object with these fields:
            - "title": A short, descriptive title.
            - "category": A category for this chat (Choose from: {cats_str}).
            - "summary": A concise summary of the discussion.
            - "continuation_prompt": A comprehensive prompt that I can paste into a new AI session to resume this conversation. It MUST include a detailed summary of the context established so far, key decisions made, code snippets if relevant, and the last few exchanges verbatim, so the new AI has full context to continue exactly where we left off.
            
            Conversation:
            {text}
            
            Return ONLY the JSON.
            """
            
            response = model.generate_content(prompt, generation_config={"response_mime_type": "application/json"})
            result = json.loads(response.text)
            
            chat_id = save_chat(
                result['title'],
                result['category'],
                result['summary'],
                result['continuation_prompt'],
                text
            )
            
            self.after(0, self.on_process_success, chat_id)
            
        except Exception as e:
            error_msg = str(e)
            self.after(0, self.on_process_error, error_msg)

    def on_process_success(self, chat_id):
        self.status_label.configure(text="Saved!", text_color="green")
        self.process_btn.configure(state="normal", text="Process & Save")
        self.load_sidebar_chats()
        self.show_detail(chat_id)

    def on_process_error(self, error_msg):
        self.status_label.configure(text=f"Error: {error_msg}", text_color="red")
        self.process_btn.configure(state="normal", text="Process & Save")

    def delete_chat_action(self, chat_id):
        delete_chat(chat_id)
        self.load_sidebar_chats()
        self.show_home()

    def show_detail(self, chat_id):
        self.clear_content()
        chat = get_chat_details(chat_id)
        if not chat:
            return

        title, category, summary, continuation_prompt, full_content = chat[1], chat[2], chat[3], chat[4], chat[5]

        container = ctk.CTkScrollableFrame(self.content_area, fg_color="transparent")
        container.pack(fill="both", expand=True)

        header_frame = ctk.CTkFrame(container, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 5))

        ctk.CTkLabel(header_frame, text=title, font=APP_HEADER_FONT).pack(side="left", anchor="w")
        
        del_btn = ctk.CTkButton(
            header_frame,
            text="🗑 Delete",
            width=80,
            fg_color="#FF5555",
            hover_color="#CC0000",
            command=lambda cid=chat_id: self.delete_chat_action(cid)
        )
        del_btn.pack(side="right")

        ctk.CTkLabel(container, text=f"Category: {category}", text_color="gray", font=APP_FONT).pack(anchor="w", pady=(0, 20))

        ctk.CTkLabel(container, text="Continuation Prompt (Copy this):", font=APP_FONT).pack(anchor="w")
        prompt_box = ctk.CTkTextbox(container, height=100, font=APP_FONT)
        prompt_box.pack(fill="x", pady=(5, 20))
        prompt_box.insert("0.0", continuation_prompt)
        prompt_box.configure(state="disabled")

        ctk.CTkLabel(container, text="Summary:", font=APP_FONT).pack(anchor="w")
        summary_box = ctk.CTkTextbox(container, height=100, font=APP_FONT)
        summary_box.pack(fill="x", pady=(5, 20))
        summary_box.insert("0.0", summary)
        summary_box.configure(state="disabled")

        ctk.CTkLabel(container, text="Full Conversation:", font=APP_FONT).pack(anchor="w")
        content_box = ctk.CTkTextbox(container, height=300, font=APP_FONT)
        content_box.pack(fill="x", pady=(5, 20))
        content_box.insert("0.0", full_content)
        content_box.configure(state="disabled")


# --- Main Application ---

class ContinuumApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Continuum")
        self.geometry("1100x700")
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")

        if os.path.exists("logo.ico"):
            self.iconbitmap("logo.ico")

        init_db()
        
        self.config = load_config()
        
        self.current_frame = None
        
        if self.config:
            self.show_main_app()
        else:
            self.show_setup()

    def switch_frame(self, frame_class, **kwargs):
        if self.current_frame:
            self.current_frame.destroy()
        self.current_frame = frame_class(self, **kwargs)
        self.current_frame.pack(fill="both", expand=True)

    def show_setup(self):
        self.switch_frame(
            ConfigFrame, 
            title="Welcome to Continuum", 
            button_text="Get Started", 
            on_submit=self.on_setup_complete
        )

    def on_setup_complete(self, api_key, categories, model):
        self.config = save_config(api_key, categories, model)
        self.show_main_app()

    def show_main_app(self):
        self.switch_frame(MainAppFrame, config=self.config, on_settings_click=self.show_settings)

    def show_settings(self):
        self.switch_frame(
            ConfigFrame,
            title="Settings",
            button_text="Save Changes",
            on_submit=self.on_settings_save,
            on_back=self.show_main_app,
            initial_key=self.config["api_key"],
            initial_categories=self.config["categories"],
            initial_model=self.config.get("model", DEFAULT_MODEL)
        )

    def on_settings_save(self, api_key, categories, model):
        self.config = save_config(api_key, categories, model)
        self.show_main_app()

if __name__ == "__main__":
    app = ContinuumApp()
    app.mainloop()
