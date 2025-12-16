# Adaptive Gesture Kiosk System

**A personalized gesture recognition system for touchless interaction**

---

## Installation

### Prerequisites
- Python 3.9 or higher
- Webcam (for gesture recognition)
- pip (Python package manager)

### Setup

```bash
# Clone or navigate to the project directory
cd "c:\Users\hp\OneDrive - K L University\Desktop\HCI\newproject\newproject"

# Install all dependencies
pip install -r requirements.txt
```

---

## How to Run

Run the main application:

```bash
python main.py
```

This will display a menu with three options:

### Option 1: Onboard a New User
Registers a new user and trains their personalized gesture model.

```
Select option: 1
```

**Steps:**
1. Enter your name when prompted
2. Record 5 gestures by pressing `r` for each:
   - **Select** – Add item to order
   - **Confirm** – Start menu / confirm action
   - **Cancel** – Cancel order / logout
   - **Next** – Skip to next item
   - **Checkout** – Complete order
3. A QR code will be saved to `data/users/<UUID>/qrcode.png`

### Option 2: Run Kiosk Mode
Starts the gesture-controlled kiosk interface.

```
Select option: 2
```

**Usage:**
- Scan QR code to authenticate, or press `l` to load the last user
- Use your trained gestures to navigate the menu
- Keyboard fallbacks available for testing

### Option 3: Start Profile Server
Launches the Flask web server to view user profiles on mobile.

```
Select option: 3
```

**Access:**
- Server runs at `http://<your-IP>:5000`
- Scan the user's QR code to view their profile on mobile
- View gesture snapshots, order history, and usage statistics

---

## Project File Structure

```
newproject/
├── main.py
├── requirements.txt
├── audit_bias.py
├── README.md
├── src/
│   ├── gesture_engine.py
│   ├── kiosk.py
│   ├── model_trainer.py
│   ├── onboarding.py
│   └── server.py
└── data/
    └── users/
        └── <UUID>/
            ├── profile.json
            ├── raw_data.npy
            ├── model.h5
            ├── labels.json
            ├── qrcode.png
            └── *.jpg
```

---

## Root Directory Files

### `main.py`
The main entry point for the application. This file provides a menu-driven interface with three options:
1. **Onboard a new user** – Register and train gesture recognition for a new user
2. **Run kiosk mode** – Start the gesture-controlled kiosk interface
3. **Start profile server** – Launch the Flask server for mobile profile access

### `requirements.txt`
Contains all Python package dependencies required to run the project, including:
- OpenCV for computer vision
- MediaPipe for hand tracking
- TensorFlow for machine learning
- Flask for the web server
- NumPy for numerical operations
- Pillow and qrcode for QR code generation

### `audit_bias.py`
A fairness auditing tool for detecting potential bias in gesture recognition across different user demographics. Features:
- Generates demographics templates for testing
- Analyzes accuracy disparities across user groups
- Produces audit reports for GDPR/ethics compliance


---

## Source Directory (`src/`)

### `src/gesture_engine.py`
The core hand tracking module powered by MediaPipe. Responsibilities:
- Initializes MediaPipe hand detection
- Extracts 21 hand landmark coordinates from camera frames
- Normalizes landmark data for consistent model input
- Provides real-time hand position data to other modules

### `src/kiosk.py`
The gesture-controlled kiosk interface for menu ordering. Features:
- QR code scanning for user authentication
- Real-time gesture recognition using loaded user models
- Menu navigation flow (browse items → select/skip → checkout)
- Order management and state transitions
- Visual feedback with gesture confidence display
- Keyboard fallback controls for testing

### `src/model_trainer.py`
Neural network training module for personalized gesture recognition. Contains:
- Model architecture definition (Dense layers with Dropout)
- Training loop with configurable epochs and batch size
- Model saving/loading functionality (`.h5` format)
- Label mapping management for gesture classes

### `src/onboarding.py`
Handles new user registration and gesture data collection. Workflow:
- Collects user information (name, UUID generation)
- Records 5 gesture samples per gesture type (Select, Confirm, Cancel, Next, Checkout)
- Captures hand landmarks and stores as training data
- Triggers model training after data collection
- Generates QR code with profile URL for mobile access

### `src/server.py`
Flask web server for user profile access. Endpoints include:
- Profile page displaying user information
- Gesture snapshots with visual previews
- Order history with items and prices
- Gesture usage statistics
- Static file serving for images and assets

---

## Data Directory (`data/`)

### `data/users/`
Parent directory containing all user-specific data folders, organized by unique UUID.

### `data/users/<UUID>/`
Individual user data directory created during onboarding. Contains:

| File | Description |
|------|-------------|
| `profile.json` | User metadata including name, creation date, order history, and gesture usage statistics |
| `raw_data.npy` | NumPy array containing recorded hand landmark data used for training (biometric data) |
| `model.h5` | Trained TensorFlow/Keras model weights for personalized gesture recognition |
| `labels.json` | Mapping between gesture names and numeric class indices |
| `qrcode.png` | QR code image for kiosk login and mobile profile access |
| `*.jpg` | Snapshot images captured during gesture recording for visual reference |

---

## File Relationships

```
┌─────────────┐
│   main.py   │ ──────────────────────────────────────┐
└──────┬──────┘                                       │
       │ imports                                      │
       ▼                                              ▼
┌──────────────┐    ┌──────────────┐    ┌─────────────────┐
│ onboarding.py│───▶│model_trainer │───▶│ data/users/<ID>/│
└──────────────┘    │     .py      │    │   model.h5      │
       │            └──────────────┘    │   raw_data.npy  │
       │                                │   labels.json   │
       ▼                                │   profile.json  │
┌──────────────┐                        │   qrcode.png    │
│gesture_engine│◀───────────────────────└─────────────────┘
│     .py      │                                ▲
└──────┬───────┘                                │
       │ provides landmarks                     │ loads model
       ▼                                        │
┌──────────────┐                        ┌───────┴───────┐
│   kiosk.py   │◀───────────────────────│   server.py   │
└──────────────┘                        └───────────────┘
       │                                        │
       │ gesture recognition                    │ serves profile
       ▼                                        ▼
   [Kiosk UI]                              [Mobile App]
```

---

## Summary

| Category | Files | Purpose |
|----------|-------|---------|
| **Entry Point** | `main.py` | Application launcher |
| **Core Engine** | `gesture_engine.py` | Hand tracking via MediaPipe |
| **User Flow** | `onboarding.py` | User registration & data collection |
| **ML Pipeline** | `model_trainer.py` | Neural network training |
| **Interface** | `kiosk.py` | Gesture-controlled menu system |
| **Web Services** | `server.py` | Profile viewing via Flask |
| **Utilities** | `audit_bias.py` | Fairness & ethics auditing |
| **Config** | `requirements.txt` | Python dependencies |
| **User Data** | `data/users/<UUID>/` | Per-user models & profiles |
