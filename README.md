# 🍽️ KOLACHI RESTAURANT AI AGENT

**AI-Powered Restaurant Management & Customer Assistance System**

A Python-based intelligent restaurant assistant built with Streamlit, Pydantic AI, and Google Gemini. The system helps customers explore the restaurant menu, place orders, make table reservations, track orders, and submit complaints through an AI-powered interface.

---

## 🚀 Project Overview

Kolachi Restaurant AI Agent is an educational project designed to demonstrate how AI agents can automate restaurant operations and improve customer experience.

The application combines an interactive web interface with an AI agent and restaurant management tools.

## ✨ Key Features

- 🤖 AI-powered restaurant chatbot
- 🍔 Digital food menu with images and prices
- 🛒 Customer order management
- 🛵 Order tracking and status updates
- 📅 Table reservation system
- 📝 Customer complaint management
- 📚 Restaurant knowledge base
- 🚚 Delivery fee calculation
- 📊 Interactive Streamlit dashboard

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python 3.11.9 | Main programming language |
| Streamlit | Web application interface |
| Pydantic AI | AI agent framework |
| Google Gemini | Primary AI model |
| OpenRouter | Alternative AI model provider |
| Pandas | Data handling |
| CSV | Local data storage |
| JSON | Restaurant policies and configuration |

## 📂 Project Structure

```text
kolachi_restaurant_ai/
│
├── app.py
├── agent.py
├── tools.py
├── knowledge_base.py
├── menu.csv
├── policies.json
├── kolachi_logo.png
├── requirements.txt
├── README.md
│
├── menu_images/
│   ├── K012.jpg
│   ├── K013.jpg
│   └── ...
│
└── .gitignore
```

## 💻 Installation Guide

### Step 1: Install Python

Install Python 3.11.9:

https://www.python.org/downloads/release/python-3119/

During installation, enable **Add Python to PATH**.

### Step 2: Clone Repository

```bash
git clone https://github.com/waqaskhatri06-cloud/kolachi_restaurant_ai.git
```

### Step 3: Open Project Folder

```bash
cd kolachi_restaurant_ai
```

### Step 4: Create Virtual Environment

```bash
python -m venv .venv
```

### Step 5: Activate Virtual Environment

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 6: Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 7: Configure API Keys

Create a `.env` file in the project root directory.

Add the API keys using the exact environment variable names required by `agent.py`.

You can obtain API credentials from:

- Google AI Studio: https://aistudio.google.com/
- OpenRouter: https://openrouter.ai/

**Important:** Never share or upload your API keys.

### Step 8: Run Application

```bash
streamlit run app.py
```

Open the local URL displayed in your terminal, usually:

http://localhost:8501

## 🤖 AI Agent Responsibilities

The AI agent assists customers with:

1. Restaurant information and FAQs.
2. Menu inquiries and food recommendations.
3. Customer order assistance.
4. Delivery information and calculations.
5. Table reservations.
6. Customer complaints.
7. Restaurant policies.

## 🔐 Security & Data Handling

- API keys are stored in environment variables.
- `.env` files are excluded through `.gitignore`.
- Customer and transaction data should not be committed to the public repository.
- The project uses local CSV files for demonstration data storage.

## 🎯 Project Objective

To demonstrate practical implementation of AI agents in the restaurant industry by combining conversational AI, Python automation, and restaurant management tools.

## 👨‍💻 Developer

**Waqas Ahmed**

GitHub: https://github.com/waqaskhatri06-cloud

Project Repository:

https://github.com/waqaskhatri06-cloud/kolachi_restaurant_ai

---

**Disclaimer:** This is a Kolachi-inspired educational demonstration project. It is not officially affiliated with Kolachi Restaurant. Menu information, prices, and policies are for demonstration purposes.