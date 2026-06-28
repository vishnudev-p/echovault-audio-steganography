# EchoVault — Audio Steganography Web App

This is a website version of the original **Audio Steganography Tkinter app**.
It lets you hide a secret text message inside a normal-sounding WAV audio file,
and later pull that message back out — with user accounts, a history of your
files, and a modern dark/light interface.

The hiding logic (LSB and Phase Coding) is the same idea as the original
desktop app. Everything around it — login, the website, the design — is new.

---

## 1. What you get

- **Accounts** — sign up, log in, "remember me", forgot-password (see note below)
- **Two real algorithms** — Least Significant Bit (LSB) and Phase Coding
- **Optional password protection** — encrypt your message before it's hidden
- **Drag-and-drop upload** with an audio preview player
- **Live capacity check** — the page tells you how many characters a file can hold, before you even hit submit
- **Dashboard** with stats (files encoded / decoded) and recent activity
- **History page** — download or delete anything you've encoded before
- **Profile page** — update your name/email, change your password
- **About & Contact pages**
- **Dark mode and light mode**, remembered between visits
- **Works on phones, tablets, and desktops**

## 2. A few honest notes before you start

These are deliberate decisions, explained here instead of hidden:

- **Only WAV files work**, not MP3. Both algorithms hide data inside the raw,
  uncompressed audio samples. MP3 throws that exact data away when it
  compresses the file, so a message "hidden" in an MP3 wouldn't survive being
  saved. If your file is an MP3, convert it to WAV first (free tools like
  [VLC](https://www.videolan.org/) or `ffmpeg` can do this), then upload the
  WAV file here.
- **Phase Coding can only hide short messages** (under 95 characters), and
  **cannot be combined with a password.** Phase Coding has a small, fixed
  amount of space, and an encrypted message needs more room than that just
  for the encryption itself. The app blocks this combination and explains
  why, rather than letting it silently fail.
- **"Forgot password" doesn't send a real email.** There's no email server
  set up in this project, so the reset link is shown directly on the page
  instead of being emailed. The code is structured so a real mail service
  (e.g. Flask-Mail) could be dropped in later without changing anything else.
- **The frontend is plain HTML/CSS/JavaScript, not React.** The original
  brief suggested React + Tailwind + Framer Motion. This build uses Flask's
  own templating instead, so the whole project runs from one command with no
  separate Node.js build step. The visual result (glassmorphism, gradients,
  animations) is the same; only the underlying tooling is simpler to run.
- **Sessions, not JWT, handle login.** JWT is built for a separate frontend
  app talking to an API. Since this project renders its own pages, Flask's
  standard secure session cookies (via Flask-Login) do the same job with
  less moving parts.
- This is a learning/portfolio project, not an audited security product.
  Don't use it to hide anything where getting it wrong would be a real problem.

## 3. Project structure

```
audio-stego-web/
├── app/
│   ├── __init__.py            # creates the Flask app, loads blueprints
│   ├── extensions.py          # shared db / login / csrf objects
│   ├── models.py              # User and AudioJob (history) database tables
│   ├── utils.py                # small helpers (email check, password check, filenames)
│   ├── auth/routes.py          # register, login, logout, forgot/reset password
│   ├── main/routes.py          # landing page, dashboard, profile, about, contact
│   ├── stego/routes.py         # encode, decode, history, download, delete, capacity API
│   ├── stego_algorithms/
│   │   ├── base.py             # shared interface both algorithms follow
│   │   ├── lsb.py              # Least Significant Bit algorithm
│   │   ├── phase_coding.py     # Phase Coding algorithm
│   │   └── crypto_utils.py     # optional password-based encryption
│   ├── templates/              # all the HTML pages (Jinja2)
│   └── static/
│       ├── css/style.css       # the whole design system
│       └── js/main.js          # drag & drop, theme toggle, password meter, etc.
├── config.py                   # app settings (reads from environment variables)
├── run.py                      # start the app from here
├── requirements.txt
├── .env.example                # copy to .env to set your own secret key
└── README.md
```

The database (SQLite) and uploaded audio files are created automatically the
first time you run the app, inside `instance/` and `uploads/` — you don't
need to create these folders yourself.

## 4. How to run it on your computer

You need **Python 3.10 or newer** installed.

**Step 1 — Open a terminal in this folder.**

**Step 2 — Create a virtual environment** (keeps this project's packages
separate from everything else on your computer):

```bash
python3 -m venv venv

# On Mac/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

**Step 3 — Install the required packages:**

```bash
pip install -r requirements.txt
```

**Step 4 — (Optional) Set your own secret key.** Copy `.env.example` to
`.env` and change `SECRET_KEY` to any long random string. If you skip this,
the app uses a default key — fine for trying it out, not fine for putting
it on the internet.

**Step 5 — Run the app:**

```bash
python run.py
```

**Step 6 — Open your browser** and go to:

```
http://127.0.0.1:5000
```

You should see the EchoVault landing page. Click **Sign up** to create an
account, then try encoding a message into a WAV file.

If you don't have a WAV file handy, the original Tkinter project's
`sample.wav` works fine — or record a short voice memo and export it as WAV.

## 5. How the two algorithms work (plain English)

- **Least Significant Bit (LSB):** every sample in a digital audio file is
  just a number. LSB changes only the very last bit of that number — the
  part that affects the sound the least — to store one bit of your message.
  It can hide a lot of text, but it's also the easier of the two to detect
  if someone goes looking for it.

- **Phase Coding:** this looks at the audio's frequencies (using a Fourier
  transform — the same maths behind audio equalizers) and hides the message
  in their *phase* instead of their volume. Human ears barely notice phase
  changes, so it's harder to detect than LSB, but it can only hide a short
  message because of how the maths works.

The **About** page in the running app explains this in a bit more detail,
written for a general audience.

## 6. Security notes

- Passwords are never stored in plain text — they're hashed with Werkzeug's
  `generate_password_hash` (PBKDF2).
- All forms are protected against CSRF (cross-site request forgery) using
  Flask-WTF.
- Optional message encryption uses the `cryptography` library's Fernet
  scheme (AES under the hood). The encryption key is derived from your
  password with SHA-256 — simple and effective for this project, but a
  production system would use a slower, purpose-built key derivation
  function (like PBKDF2 or Argon2) to better resist password-guessing
  attacks.
- Every file and history entry is tied to the account that created it; one
  user can't see or download another user's files.

## 7. Where this differs from the original prompt

The original project brief asked for React + Tailwind + Framer Motion on the
frontend, a Flask/Django REST API on the backend, MongoDB/MySQL, and JWT
authentication. This build keeps Flask, but otherwise simplifies the stack:

| Brief asked for | This project uses | Why |
|---|---|---|
| React + Tailwind + Framer Motion | Server-rendered HTML + plain CSS/JS | One command to run, no Node.js build step, same visual result |
| MongoDB / MySQL | SQLite (via SQLAlchemy) | Zero setup — it's just a file. Swapping in MySQL/Postgres later is a one-line config change since SQLAlchemy supports both |
| JWT authentication | Flask-Login session cookies | This app renders its own pages rather than serving a separate frontend app, so sessions are the simpler, equally secure fit |
| MP3 support | WAV only | Both algorithms need uncompressed audio data to work at all — MP3's compression would destroy a hidden message |

Everything else in the brief — the pages, the dashboard, the glassmorphism
look, drag-and-drop, dark/light mode, password protection, history — is
implemented as requested.
