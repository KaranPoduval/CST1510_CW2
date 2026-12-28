<div align="center">

# Earthquake Explorer

**A Streamlit app for exploring a year of earthquakes from around the world.**

[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/built%20with-Streamlit-ff4b4b.svg)](https://streamlit.io/)

[Demo Video](https://youtu.be/xOM33vkTL1E)

<img src="docs/screenshot-dashboard.png" alt="Dashboard with headline numbers and charts" width="800">

</div>

---

## About

Earthquake data is public, but a table of thousands of rows is hard to make sense of. This app turns it into charts and maps, for anyone curious about where earthquakes happen and how strong they are. The data comes from the [USGS Earthquake API](https://earthquake.usgs.gov/fdsnws/event/1/) and covers earthquakes of magnitude 3.5 and above since 1 January 2026.

## Features

* **Secure login** – register and log in with bcrypt-hashed passwords
* **Dashboard** – headline numbers, charts, the most active regions and the strongest earthquakes
* **Magnitude map** – a dot for every earthquake, where bigger and redder means stronger
* **Shaking map** – USGS ShakeMaps showing how far the shaking of big earthquakes spread
* **Data page** – search, filter, sort and download the data
* **Manage page** – add, edit and delete earthquakes
* **Ask AI page** – ask questions about the data using Groq

<img src="docs/screenshot-magnitude.png" alt="Magnitude map" width="400"> <img src="docs/screenshot-shaking.png" alt="Shaking map" width="400">

## Tech Stack

| Area | Tools |
|-|-|
| Language | Python 3.11+ |
| Web app | Streamlit |
| Maps | pydeck |
| Database | SQLite |
| Security | bcrypt, Streamlit secrets |
| Data | pandas, requests |
| AI | Groq API (through the `openai` library) |
| Testing | pytest |

## Getting Started

**Prerequisites:** Python 3.11+ and Git.

```bash
git clone https://github.com/KaranPoduval/CST1510_CW2.git
cd CST1510_CW2
python -m venv .venv
.venv\Scripts\activate             # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
python fetch_data.py               # download the earthquakes
python load_data.py                # load them into the database
python fetch_shakemaps.py          # download the ShakeMaps (takes a few minutes)
streamlit run main.py
```

The app also works without `fetch_shakemaps.py`, but the Shaking map will be empty.

### Configuration

Only the Ask AI page needs an API key. You can get a free one from [console.groq.com](https://console.groq.com). Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and put your key in it. **Never commit this file.**

```toml
AI_API_KEY = "your-key-here"
```

## Usage

1. **Register** a new account and **log in**.
2. Open the **Dashboard** and **Map** to explore the earthquakes. Use the filters to change the magnitude and dates.
3. Search for an earthquake on the **Data** page and note its `row_id`.
4. Use that `row_id` on the **Manage** page to edit or delete it, or add a new one.
5. Ask a question about the data on the **Ask AI** page.

Running `load_data.py` again replaces the earthquakes table, so any changes made on the Manage page are lost.

## Tests

```bash
python -m pytest
```

There are 19 tests covering login, the database, the ShakeMaps, the filters and the AI page. They use a temporary database and a fake AI client, so they don't touch the real data or need an API key.

## Project Structure

```text
CST1510_CW2/
├── main.py                  # Start of the app: login page and tabs
├── views/                   # One file for each tab
│   ├── home.py
│   ├── dashboard.py
│   ├── map.py               # Magnitude and shaking maps
│   ├── data.py
│   ├── manage.py
│   └── ask_ai.py
├── app_model/
│   ├── db.py                # Database connection
│   ├── schema.py            # Table definitions
│   ├── users.py             # Passwords, registration and login
│   ├── session.py           # Remembers who is logged in
│   ├── records.py           # SQL for the earthquakes
│   ├── quakes.py            # Loads the earthquakes, plus shared filters
│   ├── shakemaps.py         # Saves the ShakeMaps and prepares them for the map
│   └── ai.py                # Sends questions to the AI
├── tests/                   # pytest tests
├── DATA/                    # raw.csv and the SQLite database (database not committed)
├── docs/                    # Screenshots
├── fetch_data.py            # Downloads and cleans the earthquakes
├── load_data.py             # Loads them into the database
├── fetch_shakemaps.py       # Downloads the ShakeMaps
├── .streamlit/
│   ├── config.toml          # Theme
│   └── secrets.toml         # API key (not committed)
├── requirements.txt
└── README.md
```

## Security

* Passwords are salted and hashed with **bcrypt**. The passwords themselves are never stored.
* Values typed by users go into SQL through **placeholders**, which prevents SQL injection.
* The API key is kept in `.streamlit/secrets.toml`, which is listed in `.gitignore`.
* Logged-out users can only open the login page. The other pages aren't added until `st.session_state` says they are logged in.

## Author

**Karan Poduval** · ADD-STUDENT-ID · [GitHub](https://github.com/KaranPoduval)
Built for **CST1510**, Middlesex University.

## Acknowledgements

* **Data:** [USGS Earthquake API](https://earthquake.usgs.gov/fdsnws/event/1/) and [USGS ShakeMap](https://earthquake.usgs.gov/data/shakemap/)
* **Template:** the starting code for this app was provided by the CST1510 module team
* **Libraries:** [Streamlit](https://docs.streamlit.io/), [pandas](https://pandas.pydata.org/), [pydeck](https://deckgl.readthedocs.io/), [bcrypt](https://pypi.org/project/bcrypt/), [requests](https://requests.readthedocs.io/), [openai](https://github.com/openai/openai-python), [pytest](https://docs.pytest.org/)
* **AI tools:** Claude helped with the code debugging, comments, and formatting
